#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Records the plumber sample call (Solana + a homeowner) with Google's Gemini voices.
Run it in the vocallus folder:  python make_plumber_call.py
It asks for a Gemini API key. The key is only used while this runs and is not saved."""
import array, base64, getpass, json, os, sys, time, urllib.error, urllib.request, wave
from pathlib import Path

OUT = Path(__file__).resolve().parent / "Audio" / "plumber-call.wav"
RATE = 24000
START, GAP = 2.7, 0.45  # the call is picked up at 2.7 seconds, then a short pause between lines
SOLANA, CALLER = "Aoede", "Leda"  # Aoede is the voice Solana uses on real calls
WARM = "warm, friendly front desk receptionist on the phone, calm pace"
CASUAL = "a little worried homeowner on the phone, casual"
LINES = [
    (SOLANA, WARM, "Thanks for calling Ace Plumbing. How can I help?"),
    (CALLER, CASUAL, "Hi, my kitchen sink is leaking."),
    (SOLANA, WARM, "Oh no, let's get that fixed. I have tomorrow at nine or one. Which is better?"),
    (CALLER, CASUAL, "Nine works."),
    (SOLANA, WARM, "Great. What's your name, and the address?"),
    (CALLER, CASUAL, "Maria Lopez, twelve Oak Street."),
    (SOLANA, WARM, "You're booked for nine, Maria. The plumber will call when he's on the way."),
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
    track, times = array.array("h", [0]) * int(START * RATE), []
    for n, (voice, style, text) in enumerate(LINES, 1):
        try:
            s = speak(key, voice, style, text)
        except RuntimeError as e:
            print("FAILED on line %d: %s" % (n, str(e)[:300]))
            print("Nothing was saved. Run it again, or send me this message.")
            return 1
        start = len(track)
        track.extend(s)
        times.append({"start": round(start / RATE, 2), "end": round(len(track) / RATE, 2), "who": "Solana" if voice == SOLANA else "Caller", "text": text})
        track.extend([0] * int(GAP * RATE))
        print("Line %d of %d done" % (n, len(LINES)))
    peak = max(map(abs, track)) or 1
    gain = min(3.0, 29000 / peak)
    track = array.array("h", [int(v * gain) for v in track])
    if sys.byteorder == "big":
        track.byteswap()
    OUT.parent.mkdir(exist_ok=True)
    with wave.open(str(OUT), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(track.tobytes())
    OUT.with_suffix(".json").write_text(json.dumps(times, indent=1), encoding="utf-8")
    print("Saved Audio/plumber-call.wav (%.1f seconds). Tell Claude it is done, and he makes the matching video." % (len(track) / RATE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
