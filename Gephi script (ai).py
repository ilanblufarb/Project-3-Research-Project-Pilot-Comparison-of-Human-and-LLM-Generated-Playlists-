from collections import Counter, defaultdict
import csv
from itertools import combinations
import json
import os
import re

# Automatically locate the folder where this Python script is saved
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

slice_files = ["ai_playlists_1000.jsonl"]

label_votes = defaultdict(Counter)
artist_freq = Counter()
edge_weights = Counter()
total_playlists = 0


def clean_name(raw_name: str) -> str:
  cleaned = re.sub(r"\s+", " ", (raw_name or "").strip())
  return cleaned.strip("*").strip()


def normalize_id(clean_artist: str) -> str:
  key = clean_artist.lower()
  key = re.sub(r"[*]+", "", key)
  return re.sub(r"\s+", " ", key).strip()


# 1. Read JSONL line by line and aggregate artist co-occurrences
for filename in slice_files:
  file_path = os.path.join(BASE_DIR, filename)
  print(f"Processing {filename}...")
  with open(file_path, "r", encoding="utf-8") as f:
    for line in f:
      line = line.strip()
      if not line:
        continue
      playlist = json.loads(line)
      total_playlists += 1

      unique_artists = {}
      for track in playlist.get("tracks", []):
        display_name = clean_name(track.get("artist_name", ""))
        if not display_name:
          continue
        aid = normalize_id(display_name)
        if aid:
          unique_artists[aid] = display_name
          label_votes[aid][display_name] += 1

      for aid in unique_artists:
        artist_freq[aid] += 1

      for a1, a2 in combinations(sorted(unique_artists.keys()), 2):
        edge_weights[(a1, a2)] += 1

# 2. Filter out weak ties
MIN_WEIGHT = 3
filtered_edges = {
    pair: w for pair, w in edge_weights.items() if w >= MIN_WEIGHT
}

active_artists = set()
for a1, a2 in filtered_edges:
  active_artists.add(a1)
  active_artists.add(a2)

# 3. Export the aggregated Nodes and Edges tables
nodes_path = os.path.join(BASE_DIR, "nodes_1000_ai.csv")
edges_path = os.path.join(BASE_DIR, "edges_1000_ai.csv")

with open(nodes_path, "w", newline="", encoding="utf-8") as f:
  writer = csv.writer(f)
  writer.writerow(["Id", "Label", "Playlist_Count"])
  for aid in sorted(active_artists):
    best_label = label_votes[aid].most_common(1)[0][0]
    writer.writerow([aid, best_label, artist_freq[aid]])

with open(edges_path, "w", newline="", encoding="utf-8") as f:
  writer = csv.writer(f)
  writer.writerow(["Source", "Target", "Type", "Weight"])
  for (a1, a2), weight in sorted(filtered_edges.items()):
    writer.writerow([a1, a2, "Undirected", weight])

print(
    f"Done! Processed {total_playlists} playlists -> {len(active_artists)}"
    f" nodes and {len(filtered_edges)} edges."
)