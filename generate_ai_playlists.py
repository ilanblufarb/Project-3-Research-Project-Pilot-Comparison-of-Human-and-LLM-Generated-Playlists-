from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import threading
from google import genai
from google.genai import types
from pydantic import BaseModel

# 1. Initialize Gemini API client
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
prompts_path = os.path.join(BASE_DIR, "prompts_5000.json")
output_jsonl = os.path.join(BASE_DIR, "ai_playlists_5000.jsonl")

MAX_BUDGET_USD = 4.0
MAX_WORKERS = 6  # Runs 6 requests in parallel (~6x faster)

total_cost_usd = 0.0
completed_count = 0
lock = threading.Lock()
stop_event = threading.Event()

INPUT_PRICE_PER_M = 0.15
OUTPUT_PRICE_PER_M = 0.60


class Track(BaseModel):
  artist_name: str
  track_name: str


class AIPlaylist(BaseModel):
  tracks: list[Track]


with open(prompts_path, "r", encoding="utf-8") as f:
  prompts = json.load(f)

processed_pids = set()
if os.path.exists(output_jsonl):
  with open(output_jsonl, "r", encoding="utf-8") as f:
    for line in f:
      record = json.loads(line)
      processed_pids.add(record["pid"])

remaining_prompts = [p for p in prompts if p["pid"] not in processed_pids]
print(
    f"Resuming: {len(processed_pids)} already done,"
    f" {len(remaining_prompts)} remaining.",
    flush=True,
)


def process_playlist(item):
  global total_cost_usd, completed_count
  if stop_event.is_set():
    return

  desc_text = (
      f" Description: '{item['description']}'." if item["description"] else ""
  )
  user_prompt = (
      f"Create a Spotify playlist titled '{item['name']}'.{desc_text} "
      f"Provide exactly {item['num_tracks']} songs."
  )

  try:
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are a music curator. Generate realistic Spotify"
                " playlists matching the user's title and requested length."
            ),
            response_mime_type="application/json",
            response_schema=AIPlaylist,
            temperature=0.7,
        ),
    )

    usage = response.usage_metadata
    call_cost = (usage.prompt_token_count / 1_000_000) * INPUT_PRICE_PER_M + (
        usage.candidates_token_count / 1_000_000
    ) * OUTPUT_PRICE_PER_M

    playlist_obj = json.loads(response.text)
    result_record = {
        "pid": item["pid"],
        "name": item["name"],
        "tracks": playlist_obj["tracks"],
    }

    with lock:
      if stop_event.is_set():
        return
      out_f.write(json.dumps(result_record, ensure_ascii=False) + "\n")
      out_f.flush()

      total_cost_usd += call_cost
      completed_count += 1
      total_done = len(processed_pids) + completed_count

      if total_done % 25 == 0:
        print(
            f"Progress: {total_done} / {len(prompts)} | Est. session cost:"
            f" ${total_cost_usd:.4f}",
            flush=True,
        )

      if total_cost_usd >= MAX_BUDGET_USD:
        print(
            f"Reached budget limit (${total_cost_usd:.4f}). Stopping safely.",
            flush=True,
        )
        stop_event.set()

  except Exception as e:
    print(f"Error on pid {item['pid']}: {e}", flush=True)


with open(output_jsonl, "a", encoding="utf-8") as out_f:
  with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = [
        executor.submit(process_playlist, item) for item in remaining_prompts
    ]
    for _ in as_completed(futures):
      if stop_event.is_set():
        break

print(
    f"Batch finished! Total session cost: ${total_cost_usd:.4f}", flush=True
)