# -*- coding: utf-8 -*-
"""Build tmp_release.json for the GitHub Release API.

Usage (from repo root):
    abaqus python tools/make_release_payload.py v0.11.1 "v0.11.1 - scenario dialog crash fix"

The release body is read from docs/RELEASE_NOTES.md (UTF-8); the JSON file
is written to tmp_release.json with ensure_ascii=False so curl can send it
byte-for-byte.
"""
import io
import json
import os
import sys


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES = os.path.join(REPO_ROOT, "docs", "RELEASE_NOTES.md")
OUT = os.path.join(REPO_ROOT, "tmp_release.json")


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "v0.11.1"
    name = sys.argv[2] if len(sys.argv) > 2 else tag
    with io.open(NOTES, encoding="utf-8") as handle:
        body = handle.read()
    payload = {
        "tag_name": tag,
        "target_commitish": "master",
        "name": name,
        "body": body,
        "draft": False,
        "prerelease": False,
    }
    data = json.dumps(payload, ensure_ascii=False)
    with io.open(OUT, "w", encoding="utf-8", newline="") as handle:
        handle.write(data)
    print("wrote %s (%d chars, body %d chars)" % (OUT, len(data), len(body)))


if __name__ == "__main__":
    main()
