#!/usr/bin/env python3
"""Entrypoint for the news-image-20261126 V2 entry.

Copies the rendered entry.png (which sits next to this file) into the
directory named by the MAKEFUN_OUTPUT_DIR environment variable
(default "output"), creating that directory when it does not exist.
Exits 1 with an error on stderr when entry.png is missing.
Standard library only; no network access.
"""

import os
import shutil
import sys


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    if not os.path.isfile(src):
        print("error: entry.png not found next to main.py", file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(src, os.path.join(out_dir, "entry.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
