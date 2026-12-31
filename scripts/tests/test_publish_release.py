"""Tests for the release publisher script.

Builds small fake installers in a temporary folder and checks that only a
complete, unaltered set can be published. No test contacts GitHub, and gh
is always replaced with a mock.
"""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from publish_release import ReleaseError, ReleasePublisher


class ReleasePublisherTests(unittest.TestCase):
    """Checks asset verification and the gh call.

    Each test starts from a valid release folder for v1.2.3 and changes
    one thing.
    """

    def setUp(self) -> None:
        """Create a valid folder with two installers and checksums.

        The folder is removed after each test.
        """
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for arch in ("arm64", "x86_64"):
            name = f"Local-Dictation-1.2.3-macos-{arch}.dmg"
            digest = hashlib.sha256(arch.encode()).hexdigest()
            (self.folder / name).write_bytes(arch.encode())
            (self.folder / f"{name}.sha256").write_text(f"{digest}  {name}\n")
        self.arm = self.folder / "Local-Dictation-1.2.3-macos-arm64.dmg"
        self.arm_sum = self.folder / f"{self.arm.name}.sha256"

    def assert_stopped(self, message: str, tag: str = "v1.2.3") -> None:
        """Expect a ReleaseError and no call to gh.

        The error text must contain the given message.
        """
        with patch("publish_release.subprocess.run") as run:
            with self.assertRaisesRegex(ReleaseError, message):
                ReleasePublisher(tag, self.folder).publish()
        run.assert_not_called()

    @patch("publish_release.subprocess.run")
    def test_publishes_a_complete_release(self, run: MagicMock) -> None:
        """A valid folder is uploaded as a prerelease.

        All four files and the tag check must be passed to gh.
        """
        ReleasePublisher("v1.2.3", self.folder).publish()
        command = run.call_args.args[0]
        self.assertEqual(command[:4], ["gh", "release", "create", "v1.2.3"])
        self.assertEqual(sum(str(self.folder) in part for part in command), 4)
        self.assertIn("--verify-tag", command)
        self.assertIn("--prerelease", command)
        self.assertTrue(run.call_args.kwargs["check"])

    @patch("publish_release.subprocess.run")
    def test_dry_run_does_not_publish(self, run: MagicMock) -> None:
        """A dry run checks the files only.

        gh must not be called.
        """
        ReleasePublisher("v1.2.3", self.folder).publish(dry_run=True)
        run.assert_not_called()

    def test_rejects_invalid_tags(self) -> None:
        """Only plain vX.Y.Z tags are accepted.

        This includes values that look like gh options.
        """
        for tag in ("", "1.2.3", "v1.2", "v1.2.3-beta", "v1.2.3\n", "--draft"):
            with self.subTest(tag=tag):
                self.assert_stopped("Invalid release tag", tag)

    def test_rejects_another_version(self) -> None:
        """Files built for another version are refused.

        The expected names are reported as missing.
        """
        self.assert_stopped("Missing files", "v1.2.4")

    def test_rejects_missing_installer(self) -> None:
        """Both architectures are required.

        A partial build must not be published.
        """
        self.arm.unlink()
        self.assert_stopped("Missing files")

    def test_rejects_unexpected_file(self) -> None:
        """Any extra file stops the release.

        It could be a leftover or an unreviewed build.
        """
        (self.folder / "extra.dmg").write_bytes(b"x")
        self.assert_stopped("Unexpected files")

    def test_rejects_altered_installer(self) -> None:
        """An installer must match its checksum.

        Changed bytes are detected.
        """
        self.arm.write_bytes(b"changed")
        self.assert_stopped("Checksum mismatch")

    def test_rejects_checksum_for_another_file(self) -> None:
        """A checksum file must name its own installer.

        A valid hash with the wrong name is refused.
        """
        text = self.arm_sum.read_text().replace("arm64", "x86_64")
        self.arm_sum.write_text(text)
        self.assert_stopped("Invalid checksum file")


if __name__ == "__main__":
    unittest.main()
