"""Rewrite the "Change log" section at the end of README.md from the git history (date and time in Cairo time).

Run just before every commit, with the commit's first line:
    python scripts/update_changelog.py "Short description of the change" && git add README.md && git commit -m "Short description of the change"
"""
import subprocess
import sys
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
START, END = "<!-- CHANGELOG:START -->", "<!-- CHANGELOG:END -->"
TZ = ZoneInfo("Africa/Cairo")


def main():
    out = subprocess.run(["git", "log", "--format=%h|%aI|%s"], cwd=ROOT, capture_output=True, text=True).stdout.strip().splitlines()
    days = OrderedDict()
    pending = sys.argv[1] if len(sys.argv) > 1 else None          # the commit about to be made (not in the history yet)
    if pending:
        out.insert(0, "|" + datetime.now(TZ).isoformat() + "|" + pending)
    for line in out:
        h, when, subject = line.split("|", 2)
        t = datetime.fromisoformat(when).astimezone(TZ)
        days.setdefault(t.strftime("%A %d %B %Y"), []).append((t.strftime("%H:%M"), subject.replace("|", "/"), h))
    L = [START, "", f"Every change pushed to GitHub, newest first — date and time in Cairo time (UTC+2). {len(out)} changes in total.", ""]
    for day, rows in days.items():
        L += [f"### {day}", "", "| Time | Change |", "|---|---|"]
        L += [f"| {tm} | {s} |" for tm, s, h in rows]
        L.append("")
    L.append(END)
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    block = "\n".join(L)
    if START in text:
        text = text[:text.index(START)] + block + text[text.index(END) + len(END):]
    else:
        text = text.rstrip() + "\n\n## 14. Change log\n\n" + block + "\n"
    readme.write_text(text, encoding="utf-8")
    print(f"change log: {len(out)} commits")


if __name__ == "__main__":
    sys.exit(main())
