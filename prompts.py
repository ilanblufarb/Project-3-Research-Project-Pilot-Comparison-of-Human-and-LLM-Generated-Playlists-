import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
slice_files = [
    "mpd.slice.0-999.json",
    "mpd.slice.1000-1999.json",
    "mpd.slice.2000-2999.json",
    "mpd.slice.3000-3999.json",
    "mpd.slice.4000-4999.json",
]

prompts_data = []

for filename in slice_files:
  file_path = os.path.join(BASE_DIR, filename)
  with open(file_path, "r", encoding="utf-8") as f:
    data = json.load(f)

  for pl in data["playlists"]:
    prompts_data.append({
        "pid": pl["pid"],
        "name": pl["name"],
        "description": pl.get("description", ""),
        "num_tracks": pl["num_tracks"],
    })

output_path = os.path.join(BASE_DIR, "prompts_5000.json")
with open(output_path, "w", encoding="utf-8") as f:
  json.dump(prompts_data, f, ensure_ascii=False, indent=2)

print(f"Extracted {len(prompts_data)} playlist prompts successfully.")