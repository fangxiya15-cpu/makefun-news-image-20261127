#!/usr/bin/env python3
"""Entry point: place the finished news digest at /output/entry.png.

The image itself is rendered by src/compose.py from src/day-20261127.json;
this program only copies the finished file into the grader's output
directory, so two runs always write exactly the same bytes.
"""

import os
import shutil
from pathlib import Path


def main():
    here = Path(__file__).resolve().parent
    source = here / "entry.png"
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    shutil.copyfile(source, target)
    # The grader collects outputs as another user, so the file must be
    # readable by everyone, whatever the caller's umask is.
    os.chmod(target, 0o644)


if __name__ == "__main__":
    main()
