import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

src_path = os.path.join(BASE_DIR, "ai_playlists_5000.jsonl")
dst_path = os.path.join(BASE_DIR, "ai_playlists_4000.jsonl")

seen_pids = set()
kept_count = 0

with (
    open(src_path, "r", encoding="utf-8") as fin,
    open(dst_path, "w", encoding="utf-8") as fout,
):
  for line in fin:
    line = line.strip()
    if not line:
      continue
    rec = json.loads(line)
    pid = rec.get("pid")
    if isinstance(pid, int) and 0 <= pid < 4000 and pid not in seen_pids:
      seen_pids.add(pid)
      fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
      kept_count += 1

print(f"Saved {kept_count} unique AI playlists (pid 0..3999) to {dst_path}")