#!/usr/bin/env python3
"""Switch the site to its launched state once the App Store page is public.

Usage: python3 tools/go_live.py    (exit 0: switched, review and push; 3: not public yet; 0 with a note if already live)

Rebuilds from the committed content/, so nothing unreleased is copied in from the app repo.
"""
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

BUILD = Path(__file__).resolve().parent.parent / "build.py"


def main():
    text = BUILD.read_text()
    if re.search(r'^STORE_STATUS = "live"$', text, re.M):
        print("already live")
        return 0
    app_id = re.search(r'^APP_ID = "(\d+)"$', text, re.M).group(1)
    try:
        urllib.request.urlopen(f"https://apps.apple.com/us/app/id{app_id}", timeout=30).close()
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        print("not public yet")
        return 3
    new, n = re.subn(r'^STORE_STATUS = "\w+"$', 'STORE_STATUS = "live"', text, flags=re.M)
    if n != 1:
        raise SystemExit("STORE_STATUS line not found in build.py")
    BUILD.write_text(new)
    subprocess.run([sys.executable, str(BUILD), "--no-sync"], check=True)
    print("switched to live: review the diff, commit and push")
    return 0


if __name__ == "__main__":
    sys.exit(main())
