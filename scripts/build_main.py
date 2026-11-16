"""Rebuild MAIN.md: body from docs/main_body.md + the global change log from git (Cairo time).
python scripts/build_main.py ["<pending commit message>"]"""
import subprocess, sys, datetime, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
TZ = datetime.timezone(datetime.timedelta(hours=2))
rows = []
if len(sys.argv) > 1:
    rows.append((datetime.datetime.now(TZ), sys.argv[1]))
out = subprocess.run(["git", "log", "--format=%ct|%s"], cwd=ROOT, capture_output=True, text=True).stdout
for line in out.splitlines():
    t, s = line.split("|", 1)
    rows.append((datetime.datetime.fromtimestamp(int(t), TZ), s))
days = collections.OrderedDict()
for d, s in rows:
    days.setdefault(d.strftime("%A %d %B %Y"), []).append((d.strftime("%H:%M"), s.replace("|", "/")))
log = [f"{len(rows)} changes in total.\n"]
for day, items in days.items():
    log += [f"### {day}\n", "| Time | Change |", "|---|---|"] + [f"| {t} | {s} |" for t, s in items] + [""]
body = (ROOT / "docs" / "main_body.md").read_text(encoding="utf-8")
body = body.replace("{{UPDATED}}", rows[0][0].strftime("%Y-%m-%d %H:%M"))
(ROOT / "MAIN.md").write_text(body + "\n" + "\n".join(log), encoding="utf-8")
print("MAIN.md:", len(rows), "changes")
