"""List the prebuilt voices this API key can use (standard library only).

usage: GEMINI_API_KEY=... python3 list_voices.py                 # overview + the 30 classic voices + default
       GEMINI_API_KEY=... python3 list_voices.py --lang en-US --gender female --pitch medium [--search host] [--limit 0]
  --lang takes a prefix (en, en-GB, zh, ja ...); --limit 0 prints every match.
"""
import argparse, collections, json, os, sys, urllib.error, urllib.parse, urllib.request

DEFAULT = "en-us-kira"
ap = argparse.ArgumentParser()
ap.add_argument("--lang"); ap.add_argument("--gender", choices=["female", "male", "neutral"])
ap.add_argument("--pitch", choices=["low", "medium", "high"]); ap.add_argument("--search")
ap.add_argument("--limit", type=int, default=30)
a = ap.parse_args()
key = os.environ.get("GEMINI_API_KEY") or sys.exit("GEMINI_API_KEY is not set")

voices, token = [], None
while True:
    query = {"page_size": 1000, **({"page_token": token} if token else {})}
    request = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/voices?" + urllib.parse.urlencode(query),
                                     headers={"x-goog-api-key": key})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            page = json.load(response)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    voices += page.get("voices", [])
    token = page.get("next_page_token") or page.get("nextPageToken")
    if not token:
        break


def show(rows):
    print("id | name | language | gender | pitch | persona")
    for v in rows:
        print(" | ".join(str(v.get(k, "")) for k in ("id", "display_name", "language_code", "gender", "pitch", "persona")))


if not (a.lang or a.gender or a.pitch or a.search):
    print(f"total voices: {len(voices)}")
    print("by language:", ", ".join(f"{k} {n}" for k, n in collections.Counter(v.get("language_code") for v in voices).most_common()))
    print(f"\ndefault and the 30 classic voices:")
    show([v for v in voices if v["id"] == DEFAULT] + [v for v in voices if "-" not in v["id"]])
    sys.exit()

rows = [v for v in voices
        if (not a.lang or str(v.get("language_code", "")).lower().startswith(a.lang.lower()))
        and (not a.gender or v.get("gender") == a.gender)
        and (not a.pitch or v.get("pitch") == a.pitch)
        and (not a.search or a.search.lower() in json.dumps(v, ensure_ascii=False).lower())]
rows.sort(key=lambda v: (v["id"] != DEFAULT, v.get("language_code", ""), v["id"]))
print(f"matches: {len(rows)}")
show(rows[: a.limit] if a.limit else rows)
