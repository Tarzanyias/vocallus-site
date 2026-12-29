#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds vocallus-email-list.html from ai_receptionist_leads.csv.
Each business gets a card with a one-click Gmail compose link (to / subject / body pre-filled).
Send a few a day, by hand, from your own Gmail."""
import csv
import html
import urllib.parse
from pathlib import Path

DL = Path(__file__).resolve().parent.parent.parent  # -> Downloads
SRC = DL / "ai_receptionist_leads.csv"
OUT = DL / "vocallus-email-list.html"

SITE = "https://vocallus.com"
SIGN = "Rayaan\nVocallus"
# Leave empty until the PO box exists; the page reminds you to add it.
MAILING_ADDRESS = ""

UNSUB = 'If you\'d rather not hear from me, just reply "no" and I won\'t email again.'


def body_for(row):
    pitch = (row.get("pitch_hook") or "").strip()
    name = (row.get("business_name") or "").strip()
    if pitch:
        first = pitch
    else:
        first = (f"Quick question for {name}: when your team is out on a job, "
                 "how many calls go to voicemail?")
    lines = [
        first,
        "",
        "I'm Rayaan, local here in Spring. I built Solana, an AI receptionist for small "
        "businesses: she answers every call you miss, books the job, and sends you a summary. "
        "You keep your number.",
        "",
        f"You can hear her take a real call here: {SITE}",
        "It's free to try, no card needed. If you like her, plans start at $14.99/month and "
        "I'll help you set it up myself.",
        "",
    ]
    if MAILING_ADDRESS:
        lines.append(MAILING_ADDRESS)
        lines.append("")
    lines.append(UNSUB)
    lines.append("")
    lines.append(SIGN)
    return "\n".join(lines)


def gmail_compose(to, subject, body):
    q = urllib.parse.quote
    return ("https://mail.google.com/mail/?view=cm&fs=1&to="
            + q(to) + "&su=" + q(subject) + "&body=" + q(body))


def esc(s):
    return html.escape(s or "", quote=True)


def main():
    with open(SRC, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    good = [r for r in rows if (r.get("score") or "0").strip() not in ("", "0")]
    unscored = [r for r in rows if (r.get("score") or "0").strip() in ("", "0")]

    cards = []
    for i, r in enumerate(good + unscored, 1):
        name = (r.get("business_name") or "").strip()
        email = (r.get("best_email") or "").strip()
        if not email:
            continue
        alts = [e.strip() for e in (r.get("all_emails") or "").split(",") if e.strip()]
        alts = [e for e in alts if e.lower() != email.lower()]
        phone = (r.get("phone") or "").strip()
        site = (r.get("website") or "").strip()
        addr = (r.get("address") or "").strip()
        subject = "Quick question about missed calls at " + name.split(" - ")[0].split(",")[0]
        compose = gmail_compose(email, subject, body_for(r))
        draft = body_for(r).replace("\n", "<br>")

        alt_html = ""
        if alts:
            alt_links = " &middot; ".join(
                f'<a href="{gmail_compose(a, subject, body_for(r))}" target="_blank" rel="noopener">{esc(a)}</a>'
                for a in alts)
            alt_html = ('<div class="alt">Other addresses: ' + alt_links + "</div>")

        cards.append(f"""
      <div class="card">
        <div class="top">
          <div>
            <h2>{i}. {esc(name)}</h2>
            <p class="sub">{esc(email)}{(" &middot; " + esc(phone)) if phone else ""}{(" &middot; " + esc(addr)) if addr else ""}</p>
            {alt_html}
          </div>
          <a class="go" href="{compose}" target="_blank" rel="noopener">Open in Gmail</a>
        </div>
        <details>
          <summary>Preview the email</summary>
          <div class="draft"><b>Subject:</b> {esc(subject)}<br><br>{draft}</div>
        </details>
      </div>""")

    addr_warn = ""
    if not MAILING_ADDRESS:
        addr_warn = ("<p class=\"warn\"><b>Before you send:</b> US law (CAN-SPAM) says every sales email needs "
                     "a real mailing address and an easy way to opt out. Get your PO box first and add it to the "
                     "signature (edit MAILING_ADDRESS at the top of this script and re-run it). The opt-out line "
                     "is already in each email.</p>")

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vocallus - cold email drafts</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:#f5f5f6; color:#111; font:500 15px/1.55 "Plus Jakarta Sans",system-ui,sans-serif;
         -webkit-font-smoothing:antialiased; }}
  main {{ max-width: 860px; margin:0 auto; padding:36px 20px 80px; }}
  h1 {{ font-size:clamp(26px,4vw,38px); letter-spacing:-.03em; margin:0 0 6px; }}
  .lead {{ color:#5a5b61; margin:0 0 18px; }}
  .rules {{ background:#fff; border:1px solid #e4e4e6; border-radius:14px; padding:18px 20px; margin:0 0 28px; }}
  .rules h2 {{ font-size:15px; margin:0 0 8px; }}
  .rules li {{ margin:6px 0; color:#3d3e42; }}
  .warn {{ background:#fef3c7; border:1px solid #f59e0b; border-radius:12px; padding:12px 16px; margin:0 0 28px;
           font-size:14px; color:#78350f; }}
  .card {{ background:#fff; border:1px solid #e4e4e6; border-radius:16px; padding:20px; margin-bottom:14px; }}
  .top {{ display:flex; justify-content:space-between; align-items:flex-start; gap:16px; flex-wrap:wrap; }}
  .card h2 {{ font-size:17px; margin:0 0 4px; letter-spacing:-.01em; }}
  .sub {{ color:#5a5b61; font-size:13.5px; margin:0; }}
  .alt {{ color:#8a8b90; font-size:12.5px; margin-top:4px; }}
  .alt a {{ color:#55565b; }}
  .go {{ display:inline-block; background:#111; color:#fff; text-decoration:none; font-weight:600;
         padding:10px 18px; border-radius:10px; white-space:nowrap; }}
  .go:hover {{ background:#262626; }}
  details {{ margin-top:12px; }}
  summary {{ cursor:pointer; font-size:13.5px; font-weight:600; color:#55565b; }}
  .draft {{ margin-top:10px; background:#fafafa; border:1px solid #eee; border-radius:10px;
            padding:14px; font-size:13.5px; color:#3d3e42; }}
  .done {{ margin-top:22px; color:#8a8b90; font-size:13px; }}
</style>
</head>
<body>
<main>
  <h1>Cold email drafts</h1>
  <p class="lead">{len(good)} scored leads, plus {len(unscored)} unscored. Click "Open in Gmail", check it reads well, press send.</p>

  <div class="rules">
    <h2>The rules for this to be safe</h2>
    <ul>
      <li><b>Send from your own Gmail</b>, a few a day (3-5). The Namecheap mailbox is for support and replies only - their terms ban cold outreach.</li>
      <li><b>Send yourself a copy first</b> (put your own address in Bcc) and check it doesn't look like spam.</li>
      <li><b>Never email the same business twice</b> if they didn't reply. One follow-up after ~4 days, then stop.</li>
      <li><b>If someone replies "no"</b> - never email them again from any address.</li>
    </ul>
  </div>
  {addr_warn}
  {''.join(cards)}
  <p class="done">Drafts are also on the phone-call list if you'd rather call: vocallus-call-list.html</p>
</main>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUT} with {len(cards)} businesses.")


if __name__ == "__main__":
    main()
