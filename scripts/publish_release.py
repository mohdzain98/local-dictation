#!/usr/bin/env python3
"""Verify release installers and publish them as a GitHub prerelease.

Runs in the release workflow after the tagged build has finished. It checks
the tag, the exact set of installers and their SHA-256 files, then calls gh.
Uses only the standard library, and never creates or moves a tag.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

NOTES = (
    "Early-access build. See the README for installation, model setup, "
    "signing status and permissions."
)


class ReleaseError(Exception):
    """A release check that failed.

    Raised before anything is published, with a message that is safe to
    show in the workflow log.
    """


class ReleaseAssets:
    """The installers and checksum files expected for one version.

    Rejects missing, unexpected or altered files, so a partial build can
    never be published. Add new platforms to SUFFIXES.
    """

    SUFFIXES = ("macos-arm64.dmg", "macos-x86_64.dmg")

    def __init__(self, directory: Path, version: str) -> None:
        self._directory = directory
        self._installers = [f"Local-Dictation-{version}-{s}" for s in self.SUFFIXES]

    def verify(self) -> list[Path]:
        """Return every file to upload once all checks pass.

        Raises ReleaseError on the first problem found.
        """
        if not self._directory.is_dir():
            raise ReleaseError(f"Asset folder not found: {self._directory}")
        expected = {n for i in self._installers for n in (i, f"{i}.sha256")}
        found = {p.name for p in self._directory.iterdir()}
        if missing := sorted(expected - found):
            raise ReleaseError(f"Missing files: {', '.join(missing)}")
        if extra := sorted(found - expected):
            raise ReleaseError(f"Unexpected files: {', '.join(extra)}")
        for name in self._installers:
            self._verify_checksum(name)
        return [self._directory / name for name in sorted(expected)]

    def _verify_checksum(self, name: str) -> None:
        """Compare one installer with its .sha256 file.

        The file must hold a single line naming that same installer.
        """
        line = (self._directory / f"{name}.sha256").read_text(encoding="utf-8").strip()
        match = re.fullmatch(r"([0-9a-f]{64}) [ *](\S+)", line)
        if match is None or match[2] != name:
            raise ReleaseError(f"Invalid checksum file: {name}.sha256")
        with (self._directory / name).open("rb") as installer:
            actual = hashlib.file_digest(installer, "sha256").hexdigest()
        if actual != match[1]:
            raise ReleaseError(f"Checksum mismatch: {name}")


class ReleasePublisher:
    """Publishes verified assets for an existing version tag.

    Uses the gh command line tool, which reads GH_TOKEN and GH_REPO from
    the environment.
    """

    def __init__(self, tag: str, directory: Path) -> None:
        if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag) is None:
            raise ReleaseError(f"Invalid release tag: {tag!r}")
        self._tag = tag
        self._assets = ReleaseAssets(directory, tag.removeprefix("v"))

    def command(self) -> list[str]:
        """Verify the assets and return the gh command to run.

        --verify-tag makes gh fail if the tag does not exist on GitHub.
        """
        files = [str(path) for path in self._assets.verify()]
        return [
            "gh", "release", "create", self._tag, *files,
            "--verify-tag", "--prerelease", "--generate-notes", "--notes", NOTES,
        ]  # fmt: skip

    def publish(self, dry_run: bool = False) -> None:
        """Create the prerelease, or only print the plan for a dry run.

        Raises CalledProcessError when gh fails.
        """
        command = self.command()
        if dry_run:
            print(f"Checks passed. Would publish {self._tag}.")
            return
        subprocess.run(command, check=True)
        print(f"Published {self._tag}.")


def main() -> int:
    """Read the arguments, publish, and return the exit code.

    The tag defaults to GITHUB_REF_NAME, which GitHub Actions sets.
    """
    parser = argparse.ArgumentParser(description="Verify and publish a release.")
    parser.add_argument("directory", type=Path, help="folder with the installers")
    parser.add_argument("--tag", default=os.environ.get("GITHUB_REF_NAME", ""))
    parser.add_argument("--dry-run", action="store_true", help="check, do not publish")
    args = parser.parse_args()
    try:
        ReleasePublisher(args.tag, args.directory).publish(args.dry_run)
    except ReleaseError as error:
        print(f"Release stopped: {error}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as error:
        print(f"gh failed with exit code {error.returncode}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
