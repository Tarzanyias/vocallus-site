#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Records the 3 Max voice samples (Sofia, Marcus, James) with Google's Gemini voices.
Run it in the vocallus folder:  python make_max_voices.py
It asks for a Gemini API key. The key is only used while this runs."""
import base64, getpass, json, os, sys, time, urllib.error, urllib.request, wave
from pathlib import Path

OUT = Path(__file__).resolve().parent / "Audio"
LINE = "Hello, I'm a voice from Vocallus."
MODELS = ["gemini-2.5-flash-preview-tts", "gemini-2.5-flash-tts"]
VOICES = [("sofia", "Sulafat"), ("marcus", "Algieba"), ("james", "Orus")]  # same voices as server.js


def ask(key, model, voice):
    body = {"contents": [{"parts": [{"text": "Say in a warm, friendly, professional tone: " + LINE}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model,
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=120) as r:
        resp = json.load(r)
    for c in resp.get("candidates", []):
        for p in (c.get("content") or {}).get("parts", []):
            if (p.get("inlineData") or {}).get("data"):
                return base64.b64decode(p["inlineData"]["data"])
    raise RuntimeError("no audio came back")


def speak(key, voice):
    err = "unknown error"
    for model in MODELS:
        for _ in range(3):
            try:
                return ask(key, model, voice)
            except urllib.error.HTTPError as e:
                try:
                    err = json.loads(e.read().decode())["error"]["message"]
                except Exception:
                    err = "HTTP %d" % e.code
                if e.code == 429:
                    print("   Google says slow down, waiting 30 seconds...")
                    time.sleep(30)
                    continue
                break
            except Exception as e:
                err = str(e)
                time.sleep(2)
    raise RuntimeError(err)


def main():
    key = os.environ.get("GEMINI_API_KEY", "").strip() or getpass.getpass("Paste your Gemini API key (it stays hidden), then Enter: ").strip()
    if not key:
        print("No key, nothing made.")
        return 1
    OUT.mkdir(exist_ok=True)
    bad = 0
    for name, voice in VOICES:
        try:
            pcm = speak(key, voice)
        except RuntimeError as e:
            bad += 1
            print("FAILED %s: %s" % (name, str(e)[:250]))
            continue
        with wave.open(str(OUT / (name + ".wav")), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
            w.writeframes(pcm)
        print("Saved Audio/%s.wav" % name)
    print("All 3 done." if not bad else "%d failed. Run it again." % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
