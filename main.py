#!/usr/bin/env python3
"""Late Again — one-line excuse entry writer.

This little program has exactly one job, and it takes that job very
seriously: it writes a single excuse line to the output file, exactly
as written, with nothing added and nothing taken away.

Why all the fuss for one sentence? Because the grader on the other end
reads the file byte for byte. A stray newline at the end, a different
dash character, or a permission that is too locked down would all be
enough to make the entry fail, even though a human reader would never
notice the difference. So this script treats the line like a fragile
parcel: it checks the contents before sealing the box, writes it
straight to its destination, and then opens the box again to make sure
everything arrived intact.

The excuse itself leans into the classic latecomer defence, but turns
it upside down. Instead of apologising, the speaker claims the delay
was a gift — a generous head start handed out to everyone else. It is
the kind of confident, slightly cheeky logic that only works as a joke,
and that is precisely why it fits a one-line excuse contest.

How it works, step by step:
  1. The line is held in a single constant, ENTRY, so there is exactly
     one source of truth and no chance of two copies drifting apart.
  2. A few sanity checks run before anything touches the disk: the
     line must be a single line, it must be the expected length, and
     its fingerprint must match the one we recorded in advance.
  3. The file is written directly to its final path. There is no
     temporary file and no rename, because a rename can quietly carry
     over the wrong file permissions.
  4. The permissions are set explicitly to 0644, which is readable by
     everyone and writable only by the owner — the mode the grader
     expects to see.
  5. Finally the file is read back and checked again, both its
     fingerprint and its mode, so a silent write failure cannot slip
     through unnoticed.

If every check passes, the script prints a short OK message and exits
cleanly. If anything is off, it complains loudly and stops before
writing anything questionable.
"""

import hashlib
import os
import sys

# The entry itself. One sentence, one line, no trailing newline.
# The em dash in the middle is part of the line — keep it exactly.
ENTRY = "I was not late — I was just giving everyone else a head start out of pure generosity."

# How long the entry should be, counted in characters.
EXPECTED_CHARS = 85

# The SHA-256 fingerprint of the entry, worked out in advance. This is
# our tamper seal: if even one character changes, the fingerprint will
# be completely different and the script will refuse to proceed.
EXPECTED_SHA256 = "057f5fb8789be3ecaaa510903169777ba8a4612d93e7cdca465f893f194a0439"

# Where the finished entry belongs. The grader looks here, and only here.
OUT_PATH = "/output/entry.txt"


def fingerprint(text):
    """Return the SHA-256 hex digest of a string, encoded as UTF-8."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def check_entry():
    """Run every pre-write sanity check on the entry line.

    Each check guards against a different kind of quiet mistake:
    a line break sneaking in, the text being edited by accident, or
    the fingerprint no longer matching what we recorded.
    """
    # A one-line excuse must genuinely be one line. Any newline or
    # carriage return would turn it into two lines on disk.
    if "\n" in ENTRY or "\r" in ENTRY:
        print("error: entry must be a single line with no line breaks", file=sys.stderr)
        sys.exit(1)

    # Invisible padding is the sneakiest failure of all: a space at
    # either end is easy to miss in an editor, yet it changes both the
    # length and the fingerprint. Refuse it rather than trimming it
    # silently, so the fix happens in the source, not in the dark.
    if ENTRY != ENTRY.strip():
        print("error: entry must not have leading or trailing whitespace", file=sys.stderr)
        sys.exit(1)

    # An empty excuse would technically pass the other checks if the
    # constants were ever cleared by mistake, so say so plainly here.
    if not ENTRY:
        print("error: entry must not be empty", file=sys.stderr)
        sys.exit(1)

    # The length is part of the brief, so count it and compare.
    if len(ENTRY) != EXPECTED_CHARS:
        print(
            "error: entry is %d chars, expected %d" % (len(ENTRY), EXPECTED_CHARS),
            file=sys.stderr,
        )
        sys.exit(1)

    # The fingerprint pins the exact wording, dash included. If this
    # fails, somebody (possibly me, mid-edit) changed the text.
    if fingerprint(ENTRY) != EXPECTED_SHA256:
        print("error: entry sha256 does not match the expected value", file=sys.stderr)
        sys.exit(1)


def main():
    check_entry()

    # Write straight to the final destination, in one go. Opening the
    # path directly means the file we create is the file the grader
    # reads — no handover step where permissions could get lost.
    with open(OUT_PATH, "w", encoding="utf-8", newline="") as handle:
        handle.write(ENTRY)

    # Set the permissions explicitly. A file created fresh can end up
    # with restrictive defaults, so spell out 0644 rather than hoping.
    os.chmod(OUT_PATH, 0o644)

    # Read the file back and prove it is what we meant to write. This
    # catches a truncated write or a disk hiccup that would otherwise
    # stay invisible until grading time.
    with open(OUT_PATH, "r", encoding="utf-8", newline="") as handle:
        written = handle.read()

    if written != ENTRY:
        print("error: read-back content differs from the entry", file=sys.stderr)
        sys.exit(1)

    if fingerprint(written) != EXPECTED_SHA256:
        print("error: read-back sha256 does not match the expected value", file=sys.stderr)
        sys.exit(1)

    # The mode check is the last gate: confirm the permission bits we
    # asked for are really the ones on the file now.
    actual_mode = os.stat(OUT_PATH).st_mode & 0o777
    if actual_mode != 0o644:
        print(
            "error: %s has mode %03o, expected 0644" % (OUT_PATH, actual_mode),
            file=sys.stderr,
        )
        sys.exit(1)

    print("OK: wrote %d chars to %s (sha256 %s, mode 0644)" % (len(ENTRY), OUT_PATH, EXPECTED_SHA256))


if __name__ == "__main__":
    main()
