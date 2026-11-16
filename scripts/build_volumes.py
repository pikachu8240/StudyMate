"""docs/1E_Course_Study_Assistant_Volume_1_and_2.md = docs/volume_body.md + every commit split by volume (Cairo time)."""
import subprocess, sys, datetime, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
TZ = datetime.timezone(datetime.timedelta(hours=2))
rows = [(datetime.datetime.now(TZ), sys.argv[1])] if len(sys.argv) > 1 else []
for line in subprocess.run(["git", "log", "--format=%ct|%s"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines():
    t, s = line.split("|", 1)
    rows.append((datetime.datetime.fromtimestamp(int(t), TZ), s))
rows.sort()
cut = datetime.datetime(2026, 11, 11, 15, 0, tzinfo=TZ)            # volume 2 starts with the accounts + exams work
out = []
for title, part in (("### Volume 1", [r for r in rows if r[0] < cut]), ("### Volume 2", [r for r in rows if r[0] >= cut])):
    out += [f"{title} — {len(part)} changes", "", "| Date | Time | Change |", "|---|---|---|"]
    out += [f"| {d:%Y-%m-%d} | {d:%H:%M} | {s.replace('|', '/')} |" for d, s in part] + [""]
body = (ROOT / "docs" / "volume_body.md").read_text(encoding="utf-8").replace("{{UPDATED}}", max(r[0] for r in rows).strftime("%Y-%m-%d %H:%M"))
(ROOT / "docs" / "1E_Course_Study_Assistant_Volume_1_and_2.md").write_text(body + "\n".join(out), encoding="utf-8")
print("volumes:", len(rows))
