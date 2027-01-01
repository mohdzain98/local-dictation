# Spoken commands: what the engine writes

Test for step 3b of [v0.2.md](v0.2.md): "Collect real output first. The rules depend on where the engine puts
punctuation. If they do not match the real output, propose a change before coding."

## Summary

- The plan's rule, a command counts only with punctuation (or the start or end of text) on both sides, misses commands
  that were said correctly. "New line" and "bullet point" often arrive without it.
- Pausing does not reliably add punctuation.
- "New paragraph" and "scratch that" had punctuation in every take.
- A "make ..." trigger phrase was written correctly in all three takes.

## How it was tested

Invented sentences, each dictated in one hold of the shortcut on a MacBook Air M1, into a text field. No spoken
commands are implemented yet, so the command words appear as text. The output below is copied as the engine wrote it.
No audio was saved.

This is a small sample: one speaker, one machine and one to three takes per case.

## Results

"Rule" says whether the rule in the plan would treat the words as a command.

### New line

| Engine output | Rule |
| --- | --- |
| Buy some milk new line, call the plumber. (paused around "new line") | Misses |
| Meeting is on Monday. New line, get the reports. | Works |
| This one ends with the command new line. | Misses |
| The meeting is on Monday, new line, bring the reports. | Works |
| Buy some milk, new line called the plumber. (no pause after "milk") | Misses |
| Buy some milk, new line called the plumber... (paused after "milk") | Misses |

In the last two, "call the" was also heard as "called the".

### New paragraph

| Engine output | Rule |
| --- | --- |
| Thank you for your message, new paragraph, I will reply tomorrow. (twice) | Works |
| Is the room free? New paragraph. We will need it tomorrow. | Works |

### Bullet point

| Engine output | Rule |
| --- | --- |
| Bullet Point Apple Bullet Point Mango Bullet Point Grape. | Misses |
| Bullet point Apple, bullet point, mango, bullet point grape. | Misses two of three |
| Here is the list: Bullet Points, Mango and Apple... | Misses (also plural) |

The item normally follows the command directly, so requiring punctuation after "bullet point" works against it.

### Scratch that

| Engine output | Rule |
| --- | --- |
| Let us meet at 5, scratch that, let us meet at 6. (with pause) | Works |
| Let us meet at 5, scratch that. Let us meet at 6. (without pause) | Works |
| Please do not scratch that surface. | Correctly ignored |

### Trigger phrases (asked to say them without pausing)

| Engine output | Command words written correctly |
| --- | --- |
| Buy some milk, insert new line, call the plumber... | Yes |
| Thanks for your message. Inside new paragraph, I will reply tomorrow. | No, "insert" became "Inside" |
| Insert bullet point, apple, insert bullet point, mango. | Yes |
| Buy some milk, make new line, call the plumber. | Yes |
| Thanks for your message, make new paragraph, I will reply tomorrow. | Yes |
| Make bullet point apple, make bullet point mango. | Yes |

## Proposed change

| Say | Result | Needs punctuation around it |
| --- | --- | --- |
| "make new line" | Line break | No |
| "make new paragraph" | Blank line | No |
| "make bullet point" | New line starting with `- ` | No |
| "scratch that" | Deletes back to the previous sentence boundary | Yes, as in the plan |

- Only the singular phrase counts, matched as whole words, ignoring case.
- The other rules in the plan stay. Commands remain off by default.
- "Scratch that" keeps the punctuation rule because it deletes text, and the rule protects sentences such as "do not
  scratch that surface". If the engine leaves the punctuation out, the words are typed and nothing is deleted.

**Trade-off:** saying one of the "make" phrases as ordinary speech would trigger it.

## Not tested yet

- Two "scratch that" commands in a row, and "scratch that" at the end of a dictation.
- "Add a new line of code", "a good bullet point" and "a new paragraph of our lives" as ordinary text.
- Ordinary speech containing the "make" phrases.
- One take began with "new line", and those words were missing from the output. The cause is not known.
