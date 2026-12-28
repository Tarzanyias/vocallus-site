#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Records the sample call for the homepage play button (Solana + a caller) with Google's Gemini voices.
Run it in the vocallus folder:  python make_sample_call.py
It asks for a Gemini API key. The key is only used while this runs and is not saved."""
import array, base64, getpass, json, os, sys, time, urllib.error, urllib.request, wave
from pathlib import Path

OUT = Path(__file__).resolve().parent / "Audio" / "sample-call.wav"
RATE = 24000
LENGTH = 18.0  # same as the phone video
SOLANA, CALLER = "Aoede", "Leda"  # Aoede is the voice Solana uses on real calls
WARM = "warm, friendly front desk receptionist on the phone, calm pace"
CASUAL = "casual customer on the phone, relaxed"
# start second (matches the words in the video), voice, style, words
LINES = [
    (2.7, SOLANA, WARM, "Thanks for calling Bright Smile Dental. How can I help?"),
    (6.2, CALLER, CASUAL, "Can I get a cleaning on Thursday?"),
    (8.5, SOLANA, WARM, "Sure. I have ten thirty or two o'clock. Which is better?"),
    (11.9, CALLER, CASUAL, "Two works. It's Maria."),
    (13.7, SOLANA, WARM, "You're all set. See you Thursday!"),
]
MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview"]


def ask(key, model, voice, style, text):
    part = {"text": text}
    if model.startswith("gemini-3.8"):
        part["speech_metadata"] = {"style": style}
    body = {"contents": [{"role": "user", "parts": [part]}],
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


def samples(raw):
    """Google sends plain sound data, or sometimes a WAV file. Returns the sound with quiet ends cut off."""
    if raw[:4] == b"RIFF":  # read the sound only: Google adds hidden data after it, which plays as a loud buzz
        i = 12
        while i + 8 <= len(raw):
            size = int.from_bytes(raw[i + 4:i + 8], "little")
            if raw[i:i + 4] == b"data":
                raw = raw[i + 8:i + 8 + size]
                break
            i += 8 + size + (size & 1)
    a = array.array("h")
    a.frombytes(raw[:len(raw) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    loud = [i for i in range(0, len(a), 120) if max(map(abs, a[i:i + 120])) > 500]
    if not loud:
        raise RuntimeError("the recording was silent")
    return a[max(0, loud[0] - 960):min(len(a), loud[-1] + 3600)]


def speak(key, voice, style, text):
    err = "unknown error"
    for model in MODELS:
        for _ in range(3):
            try:
                return samples(ask(key, model, voice, style, text))
            except urllib.error.HTTPError as e:
                try:
                    err = json.loads(e.read().decode())["error"]["message"]
                except Exception:
                    err = "HTTP %d" % e.code
                if e.code == 429:
                    print("   Google says slow down, waiting 30 seconds...")
                    time.sleep(30)
                    continue
                break  # try the next model
            except Exception as e:
                err = str(e)
                time.sleep(2)
    raise RuntimeError(err)


def main():
    key = os.environ.get("GEMINI_API_KEY", "").strip() or getpass.getpass("Paste your Gemini API key (it stays hidden), then Enter: ").strip()
    if not key:
        print("No key, nothing made.")
        return 1
    track = array.array("h", [0]) * int(LENGTH * RATE)
    end = 0
    for n, (at, voice, style, text) in enumerate(LINES, 1):
        try:
            s = speak(key, voice, style, text)
        except RuntimeError as e:
            print("FAILED on line %d: %s" % (n, str(e)[:300]))
            print("Nothing was saved. Run it again, or send me this message.")
            return 1
        start = max(int(at * RATE), end + int(0.2 * RATE))
        if start + len(s) > len(track):
            track.extend([0] * (start + len(s) - len(track)))
        track[start:start + len(s)] = s
        end = start + len(s)
        print("Line %d of %d done (%.1f to %.1f seconds)" % (n, len(LINES), start / RATE, end / RATE))
    peak = max(map(abs, track)) or 1
    gain = min(3.0, 29000 / peak)
    track = array.array("h", [int(v * gain) for v in track])
    if sys.byteorder == "big":
        track.byteswap()
    OUT.parent.mkdir(exist_ok=True)
    with wave.open(str(OUT), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(track.tobytes())
    print("Saved Audio/sample-call.wav (%.1f seconds). The site plays sample-call.mp3, so ask Claude to swap it in." % (len(track) / RATE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
