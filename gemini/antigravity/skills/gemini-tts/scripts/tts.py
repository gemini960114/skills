"""Text to speech with gemini-3.8-flash-tts (default voice: Kira; any voice id works, see list_voices.py).

usage: GEMINI_API_KEY=... python tts.py OUT.wav|OUT.mp3 (--text "..." | -f script.txt)
         [--voice en-us-kira] [--style "how to say it (not spoken)"]
"""
import argparse, os, struct, subprocess, sys
from google import genai
from google.genai import types

ap = argparse.ArgumentParser()
ap.add_argument("out")
src = ap.add_mutually_exclusive_group(required=True)
src.add_argument("--text"); src.add_argument("-f", "--file")
ap.add_argument("--voice", default="en-us-kira")
ap.add_argument("--style", default="Calm, confident presenter. Warm but understated, unhurried.")
ap.add_argument("--model", default="gemini-3.8-flash-tts")
a = ap.parse_args()
text = a.text if a.text is not None else open(a.file, encoding="utf-8").read()
text = text.strip()
if not text:
    sys.exit("empty text")
if not os.environ.get("GEMINI_API_KEY"):
    sys.exit("GEMINI_API_KEY is not set")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
# The style goes in speech_metadata.style: directions written into the text get read aloud.
contents = [types.Content(role="user", parts=[types.Part(
    text="## Transcript:\n" + text, speech_metadata=types.SpeechMetadata(style=a.style))])]
config = types.GenerateContentConfig(response_modalities=["audio"], speech_config=types.SpeechConfig(
    voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=a.voice))))

pcm, rate = bytearray(), 24000
for chunk in client.models.generate_content_stream(model=a.model, contents=contents, config=config):
    part = chunk.parts[0] if chunk.parts else None
    if part and part.inline_data and part.inline_data.data:
        pcm.extend(part.inline_data.data)
        mime = part.inline_data.mime_type or ""
        if "rate=" in mime:
            rate = int(mime.split("rate=")[1].split(";")[0])
if not pcm:
    sys.exit("no audio returned")

wav = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(pcm), b"WAVE", b"fmt ", 16, 1, 1,
                  rate, rate * 2, 2, 16, b"data", len(pcm)) + bytes(pcm)
if a.out.lower().endswith(".wav"):
    open(a.out, "wb").write(wav)
else:  # any other extension: let ffmpeg encode it
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", "pipe:0", a.out], input=wav, check=True)
print(f"{a.out}  {len(pcm) / 2 / rate:.2f}s  voice={a.voice}")
