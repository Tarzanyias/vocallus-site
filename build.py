#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py — static site generator for Vocallus.

Run from the project root:

    python build.py

Produces:

    index.html
    Pages/products.html
    Pages/solutions.html
    Pages/pricing.html
    Pages/resources.html
    Pages/login.html
    Pages/signup.html
    Pages/talk-to-sales.html
    Pages/dashboard.html       <- sidebar layout, simulated data

Images (auto-managed in Images/):
    solana.png     — hero image (downloaded once from the original CDN URL)
    logo.png       — brand mark (generated with Pillow if missing)
    favicon.png    — same mark, used as the tab icon
    gicon.png      — Google "G" icon for the signup form (downloaded once)

Everything is idempotent — cached images stay cached, and re-running
overwrites the HTML cleanly.
"""

from __future__ import annotations

import io
import sys
import urllib.request
from pathlib import Path
from string import Template

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
PAGES_DIR = ROOT / "Pages"
IMAGES_DIR = ROOT / "Images"

SITE_NAME = "Vocallus"
AGENT_NAME = "Solana"

HERO_IMAGE = "solana.png"
HERO_URL = (
    "https://cdn.prod.website-files.com/6899ec2c2b29c1edf8c20f15/"
    "69d7d901954c2651717221cc_image7.png"
)

GOOGLE_ICON = "gicon.png"
GOOGLE_URL = (
    "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c1/"
    "Google_%22G%22_logo.svg/3840px-Google_%22G%22_logo.svg.png"
)

LOGO_IMAGE = "logo.png"
FAVICON_IMAGE = "favicon.png"

BRAND_TOP = (17, 17, 17)     # #111111
BRAND_BOT = (38, 38, 38)     # #262626


# ---------------------------------------------------------------------------
# Image management
# ---------------------------------------------------------------------------


def _download(url: str, dest: Path) -> bool:
    """Download url -> dest, return True on success."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        dest.write_bytes(data)
        return True
    except Exception as exc:
        print(f"    [warn] download failed for {dest.name}: {exc}")
        dest.unlink(missing_ok=True)
        return False


def _make_mark(size: int):
    """Draw the Vocallus mark: white V on a black rounded square."""
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    grad = Image.new("RGBA", (size, size))
    gd = ImageDraw.Draw(grad)
    steps = max(size - 1, 1)
    for y in range(size):
        t = y / steps
        color = tuple(
            int(BRAND_TOP[i] + (BRAND_BOT[i] - BRAND_TOP[i]) * t) for i in range(3)
        ) + (255,)
        gd.line([(0, y), (size, y)], fill=color)

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, size - 1, size - 1], radius=int(size * 0.22), fill=255
    )
    img.paste(grad, (0, 0), mask)

    d = ImageDraw.Draw(img)
    stroke = max(int(size * 0.115), 2)
    pts = [
        (int(size * 0.30), int(size * 0.30)),
        (int(size * 0.50), int(size * 0.70)),
        (int(size * 0.70), int(size * 0.30)),
    ]
    d.line(pts, fill=(255, 255, 255, 255), width=stroke, joint="curve")
    cap = stroke / 2.0
    for p in (pts[0], pts[-1]):
        d.ellipse(
            [p[0] - cap, p[1] - cap, p[0] + cap, p[1] + cap],
            fill=(255, 255, 255, 255),
        )
    return img


def ensure_images() -> None:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    # --- solana.png (hero) -------------------------------------------------
    hero = IMAGES_DIR / HERO_IMAGE
    if hero.exists() and hero.stat().st_size > 0:
        print(f"  [ok]   Images/{HERO_IMAGE} (cached)")
    elif _download(HERO_URL, hero):
        print(f"  [get]  Images/{HERO_IMAGE}")

    # --- gicon.png (Google) ------------------------------------------------
    gicon = IMAGES_DIR / GOOGLE_ICON
    if gicon.exists() and gicon.stat().st_size > 0:
        print(f"  [ok]   Images/{GOOGLE_ICON} (cached)")
    else:
        try:
            from PIL import Image
            req = urllib.request.Request(
                GOOGLE_URL, headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
            img = Image.open(io.BytesIO(raw))
            if img.mode != "RGBA":
                img = img.convert("RGBA")
            img.save(gicon, "PNG", optimize=True)
            print(f"  [get]  Images/{GOOGLE_ICON}")
        except ImportError:
            print("  [warn] Pillow missing; skipping gicon.png generation")
        except Exception as exc:
            print(f"  [warn] could not fetch gicon.png: {exc}")

    # --- logo.png + favicon.png -------------------------------------------
    need_logo = not (IMAGES_DIR / LOGO_IMAGE).exists()
    need_fav = not (IMAGES_DIR / FAVICON_IMAGE).exists()
    if need_logo or need_fav:
        try:
            mark = _make_mark(512)
            if need_logo:
                mark.save(IMAGES_DIR / LOGO_IMAGE, "PNG", optimize=True)
                print(f"  [new]  Images/{LOGO_IMAGE}")
            if need_fav:
                mark.save(IMAGES_DIR / FAVICON_IMAGE, "PNG", optimize=True)
                print(f"  [new]  Images/{FAVICON_IMAGE}")
        except ImportError:
            print("  [warn] Pillow missing; skipping logo/favicon generation")
    else:
        print(f"  [ok]   Images/{LOGO_IMAGE} (cached)")
        print(f"  [ok]   Images/{FAVICON_IMAGE} (cached)")


# ---------------------------------------------------------------------------
# Shared CSS
# ---------------------------------------------------------------------------

SHARED_CSS = """
    /* --- Fonts --------------------------------------------------------- */
    body {
      font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont,
                   "Segoe UI", Roboto, sans-serif;
      -webkit-font-smoothing: antialiased;
      -moz-osx-font-smoothing: grayscale;
    }
    .font-inter { font-family: 'Inter', sans-serif; }

    /* --- Selection ----------------------------------------------------- */
    ::selection { background-color: #D4D4D4; color: #111111; }

    /* --- Primary button ------------------------------------------------ */
    .btn-primary {
      background-color: #111111;
      color: #FFFFFF;
      transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .btn-primary:hover {
      background-color: #262626;
      transform: translateY(-1px);
    }
    .btn-primary:active { transform: translateY(0); }

    /* --- Nav dropdowns ------------------------------------------------- */
    .nav-trigger {
      background: transparent; border: 0; cursor: pointer;
      font: inherit;
    }
    .nav-dropdown { position: relative; }
    .nav-menu {
      position: absolute; top: 100%; left: 0;
      padding-top: 10px; min-width: 236px;
      opacity: 0; visibility: hidden;
      transform: translateY(-6px);
      transition: opacity .18s ease, transform .18s ease, visibility .18s;
      z-index: 40;
    }
    .nav-dropdown:hover .nav-menu,
    .nav-dropdown.is-open .nav-menu {
      opacity: 1; visibility: visible; transform: translateY(0);
    }
    .nav-dropdown:hover .nav-chevron,
    .nav-dropdown.is-open .nav-chevron { transform: rotate(180deg); }
    .nav-menu-inner { overflow: hidden; }

    /* --- Hash-active dropdown child ----------------------------------- */
    .nav-menu a.nav-hash-active {
      background-color: #111111 !important;
      color: #ffffff !important;
    }

    /* --- Page transitions --------------------------------------------- */
    /* Smooth fade only — no curve, no slide. */
    @keyframes pageFadeIn {
      from { opacity: 0; }
      to   { opacity: 1; }
    }
    main, .page-body {
      animation: pageFadeIn .28s ease-out both;
    }
    body.is-leaving { opacity: 0; transition: opacity .16s ease; }
    @media (prefers-reduced-motion: reduce) {
      main, .page-body { animation: none; }
      body.is-leaving { opacity: 1; transition: none; }
    }

    /* --- Hero fit ------------------------------------------------------ */
    .hero-fit { min-height: calc(100vh - 5rem); display: flex; align-items: center; }
    @media (max-width: 1023px) {
      .hero-fit { min-height: auto; padding-top: 2rem; padding-bottom: 2rem; }
    }

    /* --- Smooth scroll ------------------------------------------------- */
    html { scroll-behavior: smooth; }

    /* --- Dashboard ----------------------------------------------------- */
    .custom-scrollbar::-webkit-scrollbar { width: 8px; }
    .custom-scrollbar::-webkit-scrollbar-track { background: #f1f1f1; }
    .custom-scrollbar::-webkit-scrollbar-thumb {
      background: #c1c1c1; border-radius: 4px;
    }
    .custom-scrollbar::-webkit-scrollbar-thumb:hover { background: #a8a8a8; }
    .spark-bar { transition: height .3s cubic-bezier(0.16, 1, 0.3, 1); }

    @media (prefers-reduced-motion: reduce) {
      main, .page-body { animation: none; }
      body.is-leaving { opacity: 1; transition: none; }
      html { scroll-behavior: auto; }
    }
"""


# ---------------------------------------------------------------------------
# Shared JS — dropdowns, transitions, hash highlight
# ---------------------------------------------------------------------------

SHARED_JS = """
  <script>
    (function () {
      /* -------- Dropdown menus -------- */
      var dropdowns = document.querySelectorAll('[data-dropdown]');

      function setOpen(dd, open) {
        dd.classList.toggle('is-open', open);
        var t = dd.querySelector('.nav-trigger');
        if (t) t.setAttribute('aria-expanded', open ? 'true' : 'false');
      }
      function closeAll(except) {
        dropdowns.forEach(function (dd) { if (dd !== except) setOpen(dd, false); });
      }

      dropdowns.forEach(function (dd) {
        var trigger = dd.querySelector('.nav-trigger');
        if (!trigger) return;
        trigger.addEventListener('click', function (e) {
          e.preventDefault(); e.stopPropagation();
          var willOpen = !dd.classList.contains('is-open');
          closeAll(dd);
          setOpen(dd, willOpen);
        });
      });

      document.addEventListener('click', function (e) {
        if (!e.target.closest('[data-dropdown]')) closeAll(null);
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') closeAll(null);
      });

      /* -------- Hash highlight in dropdowns -------- */
      function updateHashHighlight() {
        var hash = window.location.hash;
        document.querySelectorAll('.nav-menu a').forEach(function (a) {
          var href = a.getAttribute('href') || '';
          var idx = href.indexOf('#');
          var linkHash = idx >= 0 ? href.substring(idx) : '';
          a.classList.toggle('nav-hash-active', !!hash && linkHash === hash);
        });
      }
      window.addEventListener('hashchange', updateHashHighlight);
      window.addEventListener('load', updateHashHighlight);

      /* -------- Smooth page transitions -------- */
      var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (reduce) return;

      document.addEventListener('click', function (e) {
        if (e.defaultPrevented) return;
        if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;

        var link = e.target.closest('a[href]');
        if (!link) return;
        var href = link.getAttribute('href');
        if (!href || href.charAt(0) === '#') return;
        if (/^(https?:|mailto:|tel:)/i.test(href)) return;
        if (link.target && link.target !== '_self') return;
        if (link.hasAttribute('download')) return;

        // Same-page navigation: let the browser handle it directly.
        try {
          var target = new URL(link.href, window.location.href);
          if (target.pathname === window.location.pathname) return;
        } catch (err) { /* fall through */ }

        e.preventDefault();
        document.body.classList.add('is-leaving');
        window.setTimeout(function () { window.location.href = href; }, 180);
        window.setTimeout(function () {
          document.body.classList.remove('is-leaving');
        }, 3000);
      });

      

      /* -------- Demo auth --------
         Sign in  ->  any email + password "123456"      -> account "demo"
         Sign up  ->  type "i" in all three fields       -> account "demo"
         Legacy   ->  full name "rat"                    -> account "rat" */

      /* -------- Lucide (if loaded) -------- */
      if (window.lucide && lucide.createIcons) lucide.createIcons();
    })();
  </script>
"""


# ---------------------------------------------------------------------------
# Head template
# ---------------------------------------------------------------------------

HEAD = Template("""<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>${title}</title>
  <meta name="description" content="${description}">
  <link rel="icon" type="image/png" href="${favicon}">

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">

  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/lucide/0.260.0/lucide.min.js"></script>

  <style>${css}</style>
</head>""")


# ---------------------------------------------------------------------------
# Marketing shell
# ---------------------------------------------------------------------------

MARKETING_SHELL = Template("""<!DOCTYPE html>
<html lang="en">
${head}
<body class="bg-white text-neutral-900 min-h-screen flex flex-col justify-between">

${header}

  <main class="flex-1 ${main_class}">
${content}
  </main>

${footer}

${scripts}

</body>
</html>""")


# ---------------------------------------------------------------------------
# Dashboard shell
# ---------------------------------------------------------------------------

DASHBOARD_SHELL = Template("""<!DOCTYPE html>
<html lang="en">
${head}
<body class="font-inter flex h-screen overflow-hidden text-gray-800 bg-[#f2f2f2]">

${content}

${scripts}
</body>
</html>""")


# ---------------------------------------------------------------------------
# Link context
# ---------------------------------------------------------------------------


class Ctx:
    """Resolves site-relative paths for the current page depth."""

    def __init__(self, depth: int) -> None:
        self.depth = depth

    def u(self, target: str) -> str:
        if target.startswith(("#", "http://", "https://", "mailto:", "tel:")):
            return target
        return ("../" * self.depth) + target

    def img(self, filename: str) -> str:
        return self.u(f"Images/{filename}")


# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------

NAV_ITEMS = [
    {
        "label": "Products",
        "href": "Pages/products.html",
        "children": [
            ("Overview", "Pages/products.html"),
            ("Call answering", "Pages/products.html#answering"),
            ("Message capture", "Pages/products.html#messages"),
            ("Call summaries", "Pages/products.html#summaries"),
        ],
    },
    {
        "label": "Solutions",
        "href": "Pages/solutions.html",
        "children": [
            ("Healthcare & dental", "Pages/solutions.html#healthcare"),
            ("Home services", "Pages/solutions.html#home-services"),
            ("Legal & professional", "Pages/solutions.html#legal"),
            ("Salons & spas", "Pages/solutions.html#salons"),
            ("Property management", "Pages/solutions.html#property"),
        ],
    },
    {"label": "Pricing", "href": "Pages/pricing.html", "children": []},
]

CHEVRON = (
    '<svg class="nav-chevron w-3.5 h-3.5 text-neutral-400 stroke-[2.5] '
    'transition-transform duration-200" fill="none" stroke="currentColor" '
    'viewBox="0 0 24 24" aria-hidden="true">'
    '<path stroke-linecap="round" stroke-linejoin="round" '
    'd="M19.5 8.25l-7.5 7.5-7.5-7.5" /></svg>'
)


def _is_active(current_page: str, href: str) -> bool:
    if not current_page or "#" in href:
        return False
    href = href.split("#", 1)[0]
    if not href:
        return False
    return Path(current_page).name == Path(href).name


def render_header(ctx: Ctx, current_page: str = "") -> str:
    parts = []
    for item in NAV_ITEMS:
        label, href, children = item["label"], item["href"], item.get("children") or []
        url = ctx.u(href)
        active = _is_active(current_page, href)
        trigger_state = (
            "bg-[#111111] text-white"
            if active
            else "text-[#111111] hover:bg-neutral-50 hover:text-neutral-600"
        )

        if not children:
            parts.append(
                f'          <a href="{url}" '
                f'class="rounded-lg px-3 py-2 transition-colors {trigger_state}">'
                f"{label}</a>"
            )
            continue

        child_lines = []
        for child_label, child_href in children:
            child_state = (
                "bg-[#111111] text-white"
                if _is_active(current_page, child_href)
                else "text-neutral-700 hover:bg-neutral-50 hover:text-[#111111]"
            )
            child_lines.append(
                f'              <a href="{ctx.u(child_href)}" '
                f'class="block rounded-lg px-3.5 py-2 text-[14.5px] font-medium '
                f'transition-colors {child_state}">{child_label}</a>'
            )

        parts.append(
            '          <div class="nav-dropdown relative" data-dropdown>\n'
            '            <button type="button" aria-haspopup="true" '
            'aria-expanded="false" class="nav-trigger inline-flex items-center '
            f'gap-1.5 rounded-lg px-3 py-2 transition-colors {trigger_state}">\n'
            f"              <span>{label}</span>\n"
            f"              {CHEVRON}\n"
            "            </button>\n"
            '            <div class="nav-menu" role="menu">\n'
            '              <div class="nav-menu-inner rounded-2xl border '
            'border-neutral-100 bg-white p-2 shadow-lg shadow-neutral-200/60">\n'
            + "\n".join(child_lines) + "\n"
            "              </div>\n"
            "            </div>\n"
            "          </div>"
        )

    return f"""  <header class="w-full bg-white/95 backdrop-blur-md sticky top-0 z-30 border-b border-neutral-100">
    <div class="max-w-[1400px] mx-auto px-6 lg:px-12 h-20 flex items-center justify-between">

      <div class="flex items-center gap-10">
        <a href="{ctx.u('index.html')}" class="flex items-center gap-2.5 select-none hover:opacity-90 transition">
          <img src="{ctx.img(LOGO_IMAGE)}" alt="" class="h-9 w-9" />
          <span class="font-extrabold text-2xl tracking-tighter text-black">{SITE_NAME}</span>
        </a>

        <nav class="hidden md:flex items-center gap-1 text-[15px] font-medium text-[#111111]">
{chr(10).join(parts)}
        </nav>
      </div>

      <div class="flex items-center gap-3 sm:gap-4 text-[15px] font-medium">
        <a href="{ctx.u('Pages/login.html')}" class="px-2 py-1.5 text-neutral-700 hover:text-black transition">
          Sign in
        </a>
        <a href="{ctx.u('Pages/talk-to-sales.html')}" class="hidden sm:inline-flex items-center justify-center px-4 py-2 border border-neutral-200/90 rounded-xl text-neutral-800 font-medium hover:bg-neutral-50 transition shadow-xs">
          Talk to Sales
        </a>
        <a href="{ctx.u('Pages/signup.html')}" class="btn-primary inline-flex items-center justify-center px-5 py-2 rounded-xl font-semibold shadow-sm">
          Try for free
        </a>
      </div>

    </div>
  </header>"""


# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------


def render_footer(ctx: Ctx) -> str:
    def link(label, href):
        return (
            f'<li><a href="{ctx.u(href)}" class="text-[14.5px] text-neutral-500 '
            f'hover:text-[#111111] transition-colors">{label}</a></li>'
        )

    product_links = "\n              ".join([
        link("Products", "Pages/products.html"),
        link("Solutions", "Pages/solutions.html"),
        link("Pricing", "Pages/pricing.html"),
        link("Resources", "Pages/resources.html"),
    ])
    company_links = "\n              ".join([
        link("Dashboard", "Pages/dashboard.html"),
        link("Talk to Sales", "Pages/talk-to-sales.html"),
        link("Sign up", "Pages/signup.html"),
        link("Sign in", "Pages/login.html"),
    ])

    return f"""  <footer class="border-t border-neutral-100 bg-white">
    <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-16">
      <div class="grid grid-cols-1 md:grid-cols-12 gap-10">

        <div class="md:col-span-5">
          <a href="{ctx.u('index.html')}" class="flex items-center gap-2.5 select-none">
            <img src="{ctx.img(LOGO_IMAGE)}" alt="" class="h-8 w-8" />
            <span class="font-extrabold text-xl tracking-tighter text-black">{SITE_NAME}</span>
          </a>
          <p class="mt-4 text-[14.5px] leading-[1.65] text-neutral-500 max-w-[340px]">
            Answer every call, 24/7, with {AGENT_NAME} — the AI receptionist built
            directly into your business phone system.
          </p>
        </div>

        <div class="md:col-span-3">
          <p class="text-[12.5px] font-semibold uppercase tracking-[0.08em] text-neutral-400">Product</p>
          <ul class="mt-5 space-y-3.5">
              {product_links}
          </ul>
        </div>

        <div class="md:col-span-2">
          <p class="text-[12.5px] font-semibold uppercase tracking-[0.08em] text-neutral-400">Company</p>
          <ul class="mt-5 space-y-3.5">
              {company_links}
          </ul>
        </div>

        <div class="md:col-span-2">
          <p class="text-[12.5px] font-semibold uppercase tracking-[0.08em] text-neutral-400">Contact</p>
          <ul class="mt-5 space-y-3.5">
            <li><a href="mailto:hello@vocallus.example" class="text-[14.5px] text-neutral-500 hover:text-[#111111] transition-colors">hello@vocallus.example</a></li>
            <li><a href="tel:+15550000000" class="text-[14.5px] text-neutral-500 hover:text-[#111111] transition-colors">(555) 000-0000</a></li>
          </ul>
        </div>

      </div>

      <div class="mt-14 pt-6 border-t border-neutral-100 flex flex-col sm:flex-row items-center justify-between gap-3">
        <p class="text-[13px] text-neutral-400">&copy; 2026 {SITE_NAME}. All rights reserved.</p>
        <div class="flex items-center gap-5 text-[13px] text-neutral-400">
          <a href="{ctx.u('Pages/privacy.html')}" class="hover:text-[#111111] transition-colors">Privacy</a>
          <a href="{ctx.u('Pages/terms.html')}" class="hover:text-[#111111] transition-colors">Terms</a>
          <a href="{ctx.u('Pages/privacy.html')}#security" class="hover:text-[#111111] transition-colors">Security</a>
        </div>
      </div>
    </div>
  </footer>"""


# ---------------------------------------------------------------------------
# Section helpers
# ---------------------------------------------------------------------------


def eyebrow(text, dark=False):
    if dark:
        return (
            '<span class="inline-flex items-center rounded-full bg-white border '
            'border-white px-3.5 py-1.5 text-[13px] font-semibold text-[#111111]">'
            f"{text}</span>"
        )
    return (
        '<span class="inline-flex self-start items-center rounded-full bg-[#111111] border '
        'border-[#111111] px-3.5 py-1.5 text-[13px] font-semibold text-white">'
        f"{text}</span>"
    )


def section_wrap(anchor, inner, bg="bg-white"):
    return f"""
    <section id="{anchor}" class="scroll-mt-24 {bg}">
      <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-20 lg:py-28">
        {inner}
      </div>
    </section>
"""


def bullet_list(items):
    return "\n".join(
        f'<li class="flex items-start gap-3">'
        f'<span class="mt-[9px] w-2 h-2 rounded-full bg-[#111111] shrink-0"></span>'
        f'<span class="text-[15.5px] leading-[1.6] text-[#55565B]">'
        f'<strong class="text-[#111111] font-semibold">{t}</strong> {d}</span></li>'
        for t, d in items
    )


def section_centered(anchor, eyebrow_text, heading, lead, cards=None, bg="bg-white"):
    cards_html = ""
    if cards:
        cells = "\n".join(
            f'<div class="rounded-3xl border border-neutral-100 bg-white p-8 '
            f'shadow-xs hover:shadow-md hover:-translate-y-0.5 transition">'
            f'<div class="w-12 h-12 rounded-2xl bg-[#111111] flex items-center '
            f'justify-center mb-6"><span class="text-white font-bold text-[15px]">'
            f"{i:02d}</span></div>"
            f'<h3 class="text-[19px] font-bold tracking-tight text-[#111111]">{t}</h3>'
            f'<p class="mt-3 text-[15.5px] leading-[1.6] text-[#55565B]">{d}</p></div>'
            for i, (t, d) in enumerate(cards, 1)
        )
        cards_html = f"""
        <div class="mt-14 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {cells}
        </div>"""

    inner = f"""
        <div class="max-w-[760px] mx-auto text-center">
          {eyebrow(eyebrow_text)}
          <h2 class="mt-5 text-3xl sm:text-4xl lg:text-[44px] font-bold leading-[1.12] tracking-[-0.03em] text-[#111111]">{heading}</h2>
          <p class="mt-5 text-[17px] sm:text-[18px] leading-[1.6] text-[#55565B] max-w-[640px] mx-auto">{lead}</p>
        </div>{cards_html}"""
    return section_wrap(anchor, inner, bg)


def stat_visual(big, sublabel, tint="neutral"):
    bg = "bg-neutral-50 border-neutral-100" if tint == "neutral" else "bg-white border-neutral-100"
    return f"""<div class="rounded-3xl {bg} border p-10 lg:p-12 flex items-center justify-center min-h-[320px]">
              <div class="text-center">
                <div class="text-[80px] lg:text-[110px] font-extrabold leading-none tracking-[-0.05em] text-[#111111]">{big}</div>
                <p class="mt-3 text-[15px] font-semibold text-[#55565B] tracking-[-0.01em]">{sublabel}</p>
              </div>
            </div>"""


def card_visual(title, lines, tint="neutral"):
    bg = "bg-neutral-50 border-neutral-100" if tint == "neutral" else "bg-white border-neutral-100"
    rows = "\n".join(
        f'<div class="flex items-center justify-between rounded-xl bg-white px-4 py-3 border border-neutral-100">'
        f'<span class="text-[14px] font-medium text-[#55565B]">{k}</span>'
        f'<span class="text-[14px] font-semibold text-[#111111]">{v}</span></div>'
        for k, v in lines
    )
    return f"""<div class="rounded-3xl {bg} border p-7 lg:p-9">
              <p class="text-[13px] font-semibold uppercase tracking-[0.08em] text-[#111111] mb-4">{title}</p>
              <div class="space-y-2.5">{rows}</div>
            </div>"""


def section_split(anchor, eyebrow_text, heading, lead, items, visual, reverse=False, bg="bg-white"):
    order_copy = "lg:order-2" if reverse else ""
    order_vis = "lg:order-1" if reverse else ""
    inner = f"""
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-16 items-center">
          <div class="lg:col-span-6 {order_copy}">
            {eyebrow(eyebrow_text)}
            <h2 class="mt-5 text-3xl sm:text-4xl lg:text-[42px] font-bold leading-[1.12] tracking-[-0.03em] text-[#111111]">{heading}</h2>
            <p class="mt-5 text-[17px] leading-[1.6] text-[#55565B]">{lead}</p>
            <ul class="mt-7 space-y-3.5">{bullet_list(items)}</ul>
          </div>
          <div class="lg:col-span-6 {order_vis}">{visual}</div>
        </div>"""
    return section_wrap(anchor, inner, bg)


def section_dark(anchor, eyebrow_text, heading, lead, items):
    bullets = "\n".join(
        f'<li class="flex items-start gap-3">'
        f'<span class="mt-[9px] w-2 h-2 rounded-full bg-white shrink-0"></span>'
        f'<span class="text-[15.5px] leading-[1.6] text-neutral-300">'
        f'<strong class="text-white font-semibold">{t}</strong> {d}</span></li>'
        for t, d in items
    )
    return f"""
    <section id="{anchor}" class="scroll-mt-24 bg-[#0A0A0A] text-white">
      <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-20 lg:py-28">
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-16 items-center">
          <div class="lg:col-span-6">
            {eyebrow(eyebrow_text, dark=True)}
            <h2 class="mt-5 text-3xl sm:text-4xl lg:text-[42px] font-bold leading-[1.12] tracking-[-0.03em] text-white">{heading}</h2>
            <p class="mt-5 text-[17px] leading-[1.6] text-neutral-400">{lead}</p>
          </div>
          <div class="lg:col-span-6"><ul class="space-y-3.5">{bullets}</ul></div>
        </div>
      </div>
    </section>
"""


def section_small_grid(anchor, eyebrow_text, heading, lead, items, bg="bg-neutral-50"):
    cells = "\n".join(
        f'<div class="rounded-2xl bg-white border border-neutral-100 p-6 shadow-xs hover:shadow-sm transition">'
        f'<h3 class="text-[16.5px] font-bold tracking-tight text-[#111111]">{t}</h3>'
        f'<p class="mt-2 text-[14.5px] leading-[1.6] text-[#55565B]">{d}</p></div>'
        for t, d in items
    )
    inner = f"""
        <div class="text-center max-w-[720px] mx-auto">
          {eyebrow(eyebrow_text)}
          <h2 class="mt-5 text-3xl sm:text-4xl lg:text-[40px] font-bold leading-[1.14] tracking-[-0.03em] text-[#111111]">{heading}</h2>
          <p class="mt-4 text-[16.5px] leading-[1.6] text-[#55565B]">{lead}</p>
        </div>
        <div class="mt-12 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">{cells}</div>"""
    return section_wrap(anchor, inner, bg)


def page_hero(heading, lead):
    return f"""
      <section class="bg-white">
        <div class="max-w-[1400px] mx-auto px-6 lg:px-12 pt-16 lg:pt-24 pb-10 lg:pb-14">
          <div class="max-w-[780px]">
            <h1 class="text-4xl sm:text-5xl lg:text-[52px] font-bold leading-[1.08] tracking-[-0.035em] text-[#111111]">{heading}</h1>
            <p class="mt-6 text-[17px] sm:text-[18px] leading-[1.58] text-[#55565B] max-w-[620px]">{lead}</p>
          </div>
        </div>
      </section>"""


# ---------------------------------------------------------------------------
# Forms
# ---------------------------------------------------------------------------


def form_field(label, name, type_="text", placeholder="", required=True,
               autocomplete="", textarea=False):
    req = " required" if required else ""
    ac = f' autocomplete="{autocomplete}"' if autocomplete else ""
    cls = (
        "w-full rounded-xl border border-neutral-200 bg-white px-4 py-3 "
        "text-[15px] text-neutral-900 placeholder:text-neutral-400 outline-none "
        "transition focus:border-neutral-500 focus:ring-4 focus:ring-neutral-100"
    )
    if textarea:
        control = f'<textarea name="{name}" rows="4" placeholder="{placeholder}"{req} class="{cls}"></textarea>'
    else:
        control = f'<input type="{type_}" name="{name}" placeholder="{placeholder}"{req}{ac} class="{cls}" />'
    return f"""              <label class="block">
                <span class="block text-[13.5px] font-semibold text-[#111111] mb-1.5">{label}</span>
                {control}
              </label>"""


def form_page(ctx, eyebrow_text, heading, lead, fields, submit_label, footnote, google=False, google_label="Sign up with Google"):
    google_html = ""
    if google:
        google_html = (
            '                <button type="button" class="w-full inline-flex '
            'items-center justify-center gap-2.5 rounded-xl border border-neutral-200 '
            'bg-white px-6 py-3.5 font-bold text-[16px] tracking-[-0.01em] '
            'text-neutral-800 shadow-xs hover:bg-neutral-50 transition">\n'
            f'                  <img src="{ctx.img(GOOGLE_ICON)}" alt="" class="h-5 w-5 select-none" />\n'
            f"                  {google_label}\n"
            "                </button>\n"
            '                <div class="pt-1"></div>\n'
        )
    return f"""
      <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-16 lg:py-24 w-full">
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-16 items-center">
          <div class="lg:col-span-6 flex flex-col justify-center">
            {eyebrow(eyebrow_text)}
            <h1 class="mt-5 text-4xl sm:text-5xl lg:text-[52px] font-bold leading-[1.08] tracking-[-0.035em] text-[#111111]">{heading}</h1>
            <p class="mt-6 text-[17px] sm:text-[18px] leading-[1.58] text-[#55565B] max-w-[520px]">{lead}</p>
          </div>

          <div class="lg:col-span-6 flex justify-center lg:justify-end">
            <div class="w-full max-w-[460px] rounded-3xl border border-neutral-100 bg-white p-8 sm:p-10 shadow-sm">
              <form class="space-y-5" action="#" method="post" data-demo-form novalidate>
{google_html}{chr(10).join(fields)}
                <button type="submit" class="btn-primary w-full inline-flex items-center justify-center px-6 py-3.5 rounded-xl font-bold text-[16px] tracking-[-0.01em] shadow-sm hover:shadow-md">
                  {submit_label}
                </button>
              </form>
              <p class="mt-6 text-center text-[13.5px] text-neutral-500">{footnote}</p>
            </div>
          </div>
        </div>
      </div>"""


# ---------------------------------------------------------------------------
# Pricing grid
# ---------------------------------------------------------------------------


def pricing_grid(ctx, plans):
    cards = []
    for plan in plans:
        highlight = plan.get("highlight", False)
        border = "border-neutral-300 ring-2 ring-neutral-100" if highlight else "border-neutral-100"
        badge = (
            '<span class="inline-flex items-center rounded-full bg-[#111111] '
            'border border-[#111111] px-3 py-1 text-[12px] font-semibold text-white">Most popular</span>'
            if highlight else ""
        )
        features = "\n".join(
            f'              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]">'
            f'<span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>{f}</li>'
            for f in plan["features"]
        )
        btn_class = (
            "btn-primary" if highlight
            else "border border-neutral-200/90 text-neutral-800 hover:bg-neutral-50"
        )
        cards.append(
            f"""          <div class="rounded-3xl border {border} bg-white p-8 shadow-xs flex flex-col">
            <div class="flex items-center justify-between gap-3">
              <h3 class="text-[19px] font-bold tracking-tight text-[#111111]">{plan['name']}</h3>
              {badge}
            </div>
            <p class="mt-2.5 text-[15.5px] leading-[1.6] text-[#55565B]">{plan['blurb']}</p>
            <div class="mt-6 flex items-end gap-1.5">
              <span class="text-[40px] font-extrabold leading-none tracking-[-0.04em] text-[#111111]">${plan['price']}</span>
              <span class="pb-1 text-[14px] font-medium text-neutral-500">/ month</span>
            </div>
            <ul class="mt-7 space-y-3 flex-1">
{features}
            </ul>
            <div class="mt-8">
              <a href="{ctx.u('Pages/signup.html')}" class="{btn_class} inline-flex w-full items-center justify-center px-6 py-3 rounded-xl font-bold text-[15.5px] tracking-[-0.01em] transition shadow-xs">
                {plan['cta']}
              </a>
            </div>
          </div>"""
        )
    return f"""
        <div class="mt-20 grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
{chr(10).join(cards)}
        </div>"""


# ---------------------------------------------------------------------------
# Page builders
# ---------------------------------------------------------------------------


def page_index(ctx: Ctx):
    title = "Home"
    description = (
        f"Avoid missed calls with {AGENT_NAME}, {SITE_NAME}'s 24/7 AI virtual "
        f"receptionist — answering, capturing, booking, and texting callers."
    )
    hero = f"""
      <section class="hero-fit bg-white">
        <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-10 lg:py-16 w-full">
          <div class="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-16 items-center">
            <div class="lg:col-span-6 flex flex-col justify-center">
              <h1 class="text-4xl sm:text-5xl lg:text-[54px] xl:text-[58px] font-bold leading-[1.08] tracking-[-0.035em] text-[#111111]">
                Answer calls 24/7 with {AGENT_NAME}
              </h1>
              <p class="mt-6 text-[17px] sm:text-[18px] leading-[1.58] text-[#55565B] max-w-[560px]">
                Avoid missed calls and opportunities with {AGENT_NAME}, {SITE_NAME}'s 24/7 AI virtual receptionist. She answers calls, takes messages, books appointments, and texts callers &mdash; right inside your business phone system. No extra tools. No separate dashboard.
              </p>
              <p class="mt-6 text-[16px] sm:text-[17px] font-bold tracking-tight text-[#111111]">
                Try {SITE_NAME} free
              </p>
              <div class="mt-7 flex flex-wrap items-center gap-4">
                <a href="{ctx.u('Pages/signup.html')}" class="btn-primary inline-flex items-center justify-center px-7 py-3.5 rounded-xl font-bold text-[16px] tracking-[-0.01em] shadow-sm hover:shadow-md">
                  Get started today
                </a>
                <a href="{ctx.u('Pages/dashboard.html')}" class="inline-flex items-center justify-center px-7 py-3.5 rounded-xl font-bold text-[16px] tracking-[-0.01em] border border-neutral-200 text-neutral-800 hover:bg-neutral-50 transition">
                  See the dashboard
                </a>
              </div>
            </div>
            <div class="lg:col-span-6 flex justify-center lg:justify-end">
              <div class="bg-neutral-50 w-full rounded-3xl p-6 sm:p-10 lg:p-12 flex items-center justify-center shadow-xs border border-neutral-100">
                <div class="w-full flex items-center justify-center">
                  <img src="{ctx.img(HERO_IMAGE)}" alt="{AGENT_NAME} call summary and scheduling card" class="w-full h-auto object-contain drop-shadow-sm select-none rounded-xl" loading="eager" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>"""

    strip = f"""
      <section class="bg-neutral-50">
        <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-20 lg:py-24">
          <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
            <a href="{ctx.u('Pages/products.html')}" class="group rounded-3xl bg-white border border-neutral-100 p-8 shadow-xs hover:shadow-md hover:-translate-y-0.5 transition">
              <h3 class="text-[19px] font-bold tracking-tight text-[#111111]">Products</h3>
              <p class="mt-3 text-[15.5px] leading-[1.6] text-[#55565B]">See how {AGENT_NAME} answers, captures, and summarizes every call.</p>
              <span class="mt-6 inline-flex items-center gap-1.5 text-[14px] font-semibold text-[#111111] group-hover:gap-2.5 transition-all">Explore &rarr;</span>
            </a>
            <a href="{ctx.u('Pages/solutions.html')}" class="group rounded-3xl bg-white border border-neutral-100 p-8 shadow-xs hover:shadow-md hover:-translate-y-0.5 transition">
              <h3 class="text-[19px] font-bold tracking-tight text-[#111111]">Solutions</h3>
              <p class="mt-3 text-[15.5px] leading-[1.6] text-[#55565B]">Built for clinics, home services, legal, salons, and property teams.</p>
              <span class="mt-6 inline-flex items-center gap-1.5 text-[14px] font-semibold text-[#111111] group-hover:gap-2.5 transition-all">Explore &rarr;</span>
            </a>
            <a href="{ctx.u('Pages/pricing.html')}" class="group rounded-3xl bg-white border border-neutral-100 p-8 shadow-xs hover:shadow-md hover:-translate-y-0.5 transition">
              <h3 class="text-[19px] font-bold tracking-tight text-[#111111]">Pricing</h3>
              <p class="mt-3 text-[15.5px] leading-[1.6] text-[#55565B]">Simple plans that scale with your call volume. Free demo included.</p>
              <span class="mt-6 inline-flex items-center gap-1.5 text-[14px] font-semibold text-[#111111] group-hover:gap-2.5 transition-all">Explore &rarr;</span>
            </a>
          </div>
        </div>
      </section>"""

    return title, description, hero + strip, ""


def shot_visual(ctx, file, alt, w, h):
    return (f'<figure class="rounded-3xl bg-[#FFF6F0] border border-[#F8E4D8] p-4 sm:p-7"><img src="{ctx.img(file)}" alt="{alt}" '
            f'width="{w}" height="{h}" loading="lazy" class="w-full h-auto rounded-2xl border border-neutral-200 bg-white" />'
            f'<figcaption class="mt-3 text-center text-[13px] text-[#55565B]">Shown with sample data</figcaption></figure>')


def page_products(ctx: Ctx):
    title = "Products"
    description = (
        f"{AGENT_NAME} answers your calls, books appointments, takes messages, and "
        f"sends you a summary of each call."
    )
    body = (
        page_hero(
            f"Meet {AGENT_NAME}, the AI receptionist for your business phone",
            f"{AGENT_NAME} answers calls day and night, answers questions about your business, books appointments and takes messages. You see everything she did in one place.",
        )
        + section_split(
            "answering", "Call answering",
            "She picks up when you can't",
            f"{AGENT_NAME} answers around the second ring, like a person at the front desk. She already knows your services, hours and location.",
            [
                ("24 hours a day.", "Nights, weekends and holidays included."),
                ("Natural conversation.", "Callers can interrupt, ask questions and change their mind."),
                ("Your calls, your choice.", "Send her every call, or only the ones you miss."),
                ("After hours, you decide.", "She can take a message, book the next open time, or ring your phone."),
            ],
            visual=shot_visual(ctx, "product-number.webp", "The Number page, where you choose which calls Solana gets", 1200, 1000),
        )
        + section_split(
            "booking", "Calendar",
            "Appointments go straight on your calendar",
            f"{AGENT_NAME} checks your open times while the caller is on the phone, then books one that fits.",
            [
                ("Only open times.", "She never offers a time you're closed or already booked."),
                ("The right length.", "Set how long each service takes and she books that much time."),
                ("Built in.", "Your Vocallus calendar updates as soon as she books."),
            ],
            visual=shot_visual(ctx, "product-calendar.webp", "The Vocallus calendar with booked appointments", 1200, 1000),
            reverse=True, bg="bg-neutral-50",
        )
        + section_split(
            "messages", "Messages and summaries",
            "Know what every call was about",
            f"After each call, {AGENT_NAME} writes a short summary and sends you an alert, so you don't have to listen back to anything.",
            [
                ("Messages.", "The caller's name, number and reason for calling."),
                ("Summaries.", "What they wanted and what she did about it."),
                ("Full conversation.", "Read every word in your call history."),
                ("Alerts.", "Turn on notifications to hear about calls right away."),
            ],
            visual=shot_visual(ctx, "product-call.webp", "A finished call with its summary, booking and conversation", 1200, 1000),
        )
    )
    return title, description, body, ""


def page_solutions(ctx: Ctx):
    title = "Solutions"
    description = (
        f"{AGENT_NAME} answers calls for clinics, home services, law firms, salons "
        f"and property teams."
    )
    body = (
        page_hero(
            "Built for businesses that can't always get to the phone",
            f"Tell {AGENT_NAME} what you do and how you want calls handled. She answers, books and takes messages while you work.",
        )
        + section_small_grid(
            "healthcare", "Healthcare & dental",
            "Never miss a patient call again",
            "Appointments, common questions and messages, handled while your front desk is with patients.",
            [
                ("Appointments", "booked into open times with the patient's name and number."),
                ("Common questions", "hours, location and the insurance plans you list."),
                ("Refill requests", "taken as a message for your staff."),
                ("After hours", "take a message, book for later, or ring your phone."),
            ],
        )
        + section_split(
            "home-services", "Home services",
            "Catch every job while your crews are on site",
            f"Your techs can't answer with their hands full. {AGENT_NAME} picks up, finds out what's wrong and books the visit.",
            [
                ("Job details.", "What's wrong, the address and the best number to call."),
                ("Estimates.", "Callers can book an estimate during the call."),
                ("After hours.", "Send late calls to your phone, or have her take a message."),
                ("Alerts.", "You get a summary when the call ends."),
            ],
            visual=card_visual("Example call", [
                ("Caller", "My AC stopped working"), ("Solana", "I can book 9:00 tomorrow"),
                ("Booked", "Tomorrow 9:00 AM"), ("Service", "AC repair"),
            ]),
            reverse=True,
        )
        + section_dark(
            "legal", "Legal & professional",
            "New clients get a careful first call",
            f"{AGENT_NAME} asks the questions you choose, books the consultation and sends you the details.",
            [
                ("Your questions.", "Write what she should ask each new caller."),
                ("Consultations.", "Booked straight onto your calendar."),
                ("No legal advice.", "You set what she can and can't say."),
                ("Conversation history.", "Read the whole call before you call back."),
            ],
        )
        + section_small_grid(
            "salons", "Salons & spas",
            "Fill your chairs without stopping to answer",
            f"{AGENT_NAME} books appointments while you're with a client.",
            [
                ("Booking", "callers pick an open time during the call."),
                ("Service lengths", "color gets a longer slot than a trim."),
                ("Changes", "she takes a message so you can move the visit."),
                ("Preferences", "she notes the stylist a caller asks for."),
            ],
        )
        + section_split(
            "property", "Property management",
            "Every tenant request, written down",
            f"{AGENT_NAME} takes maintenance calls at any hour and sends you what happened and who called.",
            [
                ("Maintenance requests.", "The unit, the problem and a number to call back."),
                ("Late calls.", "Ring your phone after hours, or take a message."),
                ("Showings.", "Booked into the times you're open."),
                ("Call history.", "Look back at any request."),
            ],
            visual=card_visual("New message", [
                ("Caller", "Unit 4B"), ("Reason", "Water heater leaking"),
                ("Call back", "(555) 010-0142"), ("Received", "9:14 PM"),
            ]),
            reverse=True, bg="bg-neutral-50",
        )
    )
    return title, description, body, ""


def page_resources(ctx: Ctx):
    title = "Resources"
    description = "Guides to help you stop missing calls and pick the right receptionist."
    G = [
        ("stop-missing-calls", "How to stop missing calls", "Seven ways a small business can answer more calls."),
        ("receptionist-cost-vs-ai", "What a receptionist costs", "In-house, answering service or AI, side by side."),
        ("best-ai-receptionist-for-dental-offices", "AI receptionists for dental offices", "What to look for and what to ask."),
        ("vocallus-vs-smith-ai", "Vocallus vs Smith.ai", "How the two compare, and who each one fits."),
        ("vocallus-vs-ruby", "Vocallus vs Ruby", "AI answering compared with live receptionists."),
        ("vocallus-vs-goodcall", "Vocallus vs Goodcall", "Two AI options, compared."),
        ("faq", "Common questions", "Setup, phone numbers, minutes and pricing."),
    ]
    cells = "".join(
        f'<a href="{ctx.u("Pages/" + f + ".html")}" class="group block rounded-3xl border border-neutral-200 bg-white p-8 hover:border-neutral-400 transition">'
        f'<h2 class="text-[19px] font-bold tracking-tight text-[#111111] group-hover:underline underline-offset-4">{t}</h2>'
        f'<p class="mt-3 text-[15.5px] leading-[1.6] text-[#55565B]">{d}</p></a>' for f, t, d in G)
    body = (
        page_hero("Guides for answering more calls", "Short reads for business owners.")
        + f'<section id="articles" class="bg-white"><div class="max-w-[1400px] mx-auto px-6 lg:px-12 pb-20 lg:pb-28">'
          f'<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">{cells}</div></div></section>'
    )
    return title, description, body, ""


def page_pricing(ctx: Ctx):
    title = "Pricing"
    description = (
        "Simple, predictable pricing for a 24/7 AI receptionist. Start with "
        "a free demo, cancel anytime."
    )
    inner = f"""
        <div class="text-center max-w-[720px] mx-auto">
          {eyebrow("Pricing")}
          <h2 class="mt-5 text-3xl sm:text-4xl lg:text-[44px] font-bold leading-[1.12] tracking-[-0.03em] text-[#111111]">Simple pricing that scales with your call volume</h2>
          <p class="mt-5 text-[17px] leading-[1.6] text-[#55565B]">Every plan includes a free demo, unlimited users, and no setup fees. Upgrade, downgrade, or cancel whenever you like.</p>
        </div>
        """ + pricing_grid(ctx, [
        {"name": "Starter", "blurb": "For solo operators and single-line businesses.",
         "price": "49", "cta": "Try for free",
         "features": ["Up to 100 answered calls / month", "24/7 call answering",
                      "Message capture & email delivery", "Custom greeting"]},
        {"name": "Growth", "blurb": "For teams that book appointments all day long.",
         "price": "129", "cta": "Try for free", "highlight": True,
         "features": ["Up to 500 answered calls / month", "Everything in Starter",
                      "Calendar booking & rescheduling", "Two-way SMS follow-ups",
                      "Call summaries in your inbox"]},
        {"name": "Scale", "blurb": "For multi-location and high-volume operations.",
         "price": "299", "cta": "Talk to Sales",
         "features": ["Unlimited answered calls", "Everything in Growth",
                      "Multi-location routing", "CRM & helpdesk integrations",
                      "Dedicated onboarding"]},
    ])
    body = section_wrap("pricing", inner)
    return title, description, body, ""


def page_login(ctx: Ctx):
    title = "Sign in"
    description = f"Sign in to your {SITE_NAME} inbox."
    content = form_page(
        ctx,
        "Welcome back",
        f"Sign in to your {SITE_NAME} inbox",
        "Pick up right where you left off — every call, message, and booking in one place.",
        [
            form_field("Email", "email", "email", "you@company.com", autocomplete="email"),
            form_field("Password", "password", "password", "••••••••", autocomplete="current-password"),
        ],
        "Sign in",
        f'New to {SITE_NAME}? <a href="{ctx.u("Pages/signup.html")}" class="font-semibold text-[#111111] hover:underline">Try for free</a>',
        google=True,
        google_label="Sign in with Google",
    )
    return title, description, content, ""


def page_signup(ctx: Ctx):
    title = "Sign up"
    description = f"Try {SITE_NAME} free."
    content = form_page(
        ctx,
        "Free demo",
        f"Try {SITE_NAME} free",
        f"Set up {AGENT_NAME} in minutes. Everything stays inside your existing phone system.",
        [
            form_field("Full name", "name", "text", "Jordan Rivera", autocomplete="name"),
            form_field("Email", "email", "email", "you@company.com", autocomplete="email"),
            form_field("Company", "company", "text", "Acme Services", autocomplete="organization"),
        ],
        "Create my account",
        f'Already have an account? <a href="{ctx.u("Pages/login.html")}" class="font-semibold text-[#111111] hover:underline">Sign in</a>',
        google=True,
    )
    return title, description, content, ""


def page_talk_to_sales(ctx: Ctx):
    title = "Talk to Sales"
    description = "Tell us about your call volume and we'll show you the right plan."
    content = form_page(
        ctx,
        "Talk to Sales",
        "Let's find the right plan for your call volume",
        "Tell us a little about your business and we'll get back to you within one business day.",
        [
            form_field("Full name", "name", "text", "Jordan Rivera", autocomplete="name"),
            form_field("Work email", "email", "email", "you@company.com", autocomplete="email"),
            form_field("Company", "company", "text", "Acme Services", autocomplete="organization"),
            form_field("Monthly call volume", "volume", "text", "e.g. 400 calls / month", required=False),
            form_field("What are you trying to solve?", "message", placeholder="We miss about a third of our calls after 5pm…", required=False, textarea=True),
        ],
        "Request a demo",
        "Prefer email? Reach us at sales@vocallus.example",
    )
    return title, description, content, ""


# ---------------------------------------------------------------------------
# Dashboard page
# ---------------------------------------------------------------------------

DASHBOARD_BODY = r"""
    <!-- Sidebar -->
    <nav class="w-[88px] bg-[#f2f2f2] border-r border-gray-200 flex flex-col justify-between items-center py-6 flex-shrink-0 z-10">
        <div class="flex flex-col items-center w-full space-y-4">
            <a href="../index.html" class="mb-2 select-none">
                <img src="../Images/logo.png" alt="Vocallus" class="w-9 h-9 rounded-xl" />
            </a>

            <div class="flex flex-col w-full items-center space-y-2">
                <a href="dashboard.html" data-panel="home" class="dash-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl bg-gray-200/80 text-gray-900 transition-colors">
                    <div class="dash-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full opacity-100 transition-opacity"></div>
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5L12 3l9 7.5V20a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg>
                    <span class="text-[11px] font-semibold tracking-tight">Home</span>
                </a>

                <a href="solana.html" class="flex flex-col items-center justify-center w-full py-2.5 rounded-xl text-gray-500 hover:text-gray-900 hover:bg-gray-100 transition-colors">
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
                    <span class="text-[11px] font-medium tracking-tight">Solana</span>
                </a>

                <a href="dashboard.html#number" data-panel="number" class="dash-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl text-gray-500 hover:text-gray-900 hover:bg-gray-100 transition-colors">
                    <div class="dash-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full opacity-0 transition-opacity"></div>
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15.05 5A5 5 0 0 1 19 8.95"></path><path d="M15.05 1A9 9 0 0 1 23 8.94"></path><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>
                    <span class="text-[11px] font-medium tracking-tight">Number</span>
                </a>

                <a href="history.html" class="flex flex-col items-center justify-center w-full py-2.5 rounded-xl text-gray-500 hover:text-gray-900 hover:bg-gray-100 transition-colors">
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>
                    <span class="text-[11px] font-medium tracking-tight">History</span>
                </a>

                <a href="dashboard.html#finances" data-panel="finances" class="dash-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl text-gray-500 hover:text-gray-900 hover:bg-gray-100 transition-colors">
                    <div class="dash-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full opacity-0 transition-opacity"></div>
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="1" x2="12" y2="23"></line><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>
                    <span class="text-[11px] font-medium tracking-tight">Finances</span>
                </a>
            </div>
        </div>

        <div class="flex flex-col w-full items-center space-y-4">
            <a href="#" class="text-gray-500 hover:text-gray-800 relative p-2 transition-colors">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path><path d="M13.73 21a2 2 0 0 1-3.46 0"></path></svg>
                <span class="absolute top-1.5 right-1.5 w-2 h-2 bg-[#ff5a00] rounded-full border-2 border-[#f2f2f2]"></span>
            </a>
            <button id="signout-btn" title="Sign out" class="text-gray-500 hover:text-gray-800 p-2 transition-colors">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>
            </button>
        </div>
    </nav>

    <!-- Main -->
    <main class="flex-1 overflow-y-auto custom-scrollbar bg-white relative rounded-tl-3xl shadow-[-5px_0_15px_-3px_rgba(0,0,0,0.1)]">
        <div id="panel-home" class="panel max-w-[1200px] mx-auto px-8 py-8">

            <!-- Welcome Banner -->
            <div class="bg-white rounded-3xl shadow-[0_2px_10px_rgba(0,0,0,0.05)] border border-gray-100 p-8 mb-8 flex justify-between items-center relative overflow-hidden h-[180px]">
                <div class="z-10 mt-[-20px]">
                    <p id="today-date" class="text-gray-800 text-[22px] mb-2 font-medium">—</p>
                    <h1 class="text-[32px] font-semibold text-gray-900">Good Morning, <span id="user-name">Taymoor A.</span></h1>
                    <p class="text-gray-500 text-[15px] mt-2">Solana handled <span class="font-semibold text-gray-900" id="banner-calls">14</span> calls for you overnight.</p>
                </div>
                <div class="absolute right-0 top-0 bottom-0 w-[400px] pointer-events-none flex items-center justify-end">
                    <svg width="400" height="180" viewBox="0 0 400 180" xmlns="http://www.w3.org/2000/svg" class="absolute right-0">
                        <path d="M 200 40 Q 230 20 260 40 Q 290 20 320 50" stroke="#f3f4f6" stroke-width="4" fill="none" stroke-linecap="round"/>
                        <circle cx="250" cy="50" r="40" fill="#f9fafb" />
                        <circle cx="300" cy="60" r="30" fill="#f9fafb" />
                        <path d="M 360 30 L 260 70 L 320 90 Z" fill="#d4d4d4" />
                        <path d="M 360 30 L 320 90 L 310 110 L 340 80 Z" fill="#a3a3a3" />
                        <path d="M 330 80 L 350 140 L 380 90 Z" fill="#22c55e" />
                        <path d="M 330 80 L 320 120 L 340 125 Z" fill="#16a34a" />
                        <path d="M 230 80 L 250 120 L 290 100 Z" fill="#3b82f6" />
                        <path d="M 230 80 L 240 105 L 260 100 Z" fill="#2563eb" />
                    </svg>
                </div>
            </div>

            <!-- Stat Cards -->
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 mb-8">
                <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6">
                    <div class="flex items-center justify-between mb-4">
                        <div class="w-10 h-10 rounded-xl bg-black flex items-center justify-center">
                            <svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>
                        </div>
                        <span class="text-[12px] font-semibold text-green-700 bg-green-100 px-2 py-1 rounded-full">+18%</span>
                    </div>
                    <div class="text-[13px] text-gray-500 font-medium">Calls answered</div>
                    <div class="text-[28px] font-semibold text-gray-900 mt-1" data-stat="answered">0</div>
                    <div class="text-[12px] text-gray-400 mt-1">Today</div>
                </div>
                <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6">
                    <div class="flex items-center justify-between mb-4">
                        <div class="w-10 h-10 rounded-xl bg-black flex items-center justify-center">
                            <svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
                        </div>
                        <span class="text-[12px] font-semibold text-gray-600 bg-gray-200 px-2 py-1 rounded-full">0 missed</span>
                    </div>
                    <div class="text-[13px] text-gray-500 font-medium">Messages captured</div>
                    <div class="text-[28px] font-semibold text-gray-900 mt-1" data-stat="messages">0</div>
                    <div class="text-[12px] text-gray-400 mt-1">Today</div>
                </div>
                <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6">
                    <div class="flex items-center justify-between mb-4">
                        <div class="w-10 h-10 rounded-xl bg-black flex items-center justify-center">
                            <svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>
                        </div>
                        <span class="text-[12px] font-semibold text-green-700 bg-green-100 px-2 py-1 rounded-full">+4</span>
                    </div>
                    <div class="text-[13px] text-gray-500 font-medium">Appointments booked</div>
                    <div class="text-[28px] font-semibold text-gray-900 mt-1" data-stat="appointments">0</div>
                    <div class="text-[12px] text-gray-400 mt-1">This week</div>
                </div>
                <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6">
                    <div class="flex items-center justify-between mb-4">
                        <div class="w-10 h-10 rounded-xl bg-black flex items-center justify-center">
                            <svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>
                        </div>
                        <span class="text-[12px] font-semibold text-gray-600 bg-gray-200 px-2 py-1 rounded-full">avg</span>
                    </div>
                    <div class="text-[13px] text-gray-500 font-medium">Avg. call duration</div>
                    <div class="text-[28px] font-semibold text-gray-900 mt-1" data-stat="duration">0:00</div>
                    <div class="text-[12px] text-gray-400 mt-1">Last 24h</div>
                </div>
            </div>

            <!-- Two Column Layout -->
            <div class="flex flex-col lg:flex-row gap-8">
                <div class="flex-1 w-full lg:w-[68%]">
                    <div class="bg-white rounded-3xl border border-gray-100 p-7 mb-8 shadow-[0_2px_10px_rgba(0,0,0,0.03)]">
                        <div class="flex items-center justify-between mb-6">
                            <div>
                                <h2 class="text-[19px] font-semibold text-gray-900">Call volume</h2>
                                <p class="text-[13px] text-gray-500 mt-0.5">Last 7 days</p>
                            </div>
                            <div class="flex items-center gap-2">
                                <span class="inline-flex items-center gap-1.5 text-[13px] text-gray-600"><span class="w-2.5 h-2.5 rounded-full bg-black"></span> Answered</span>
                                <span class="inline-flex items-center gap-1.5 text-[13px] text-gray-600 ml-3"><span class="w-2.5 h-2.5 rounded-full bg-gray-300"></span> Missed</span>
                            </div>
                        </div>
                        <div id="chart" class="flex items-end justify-between gap-3 h-[180px]"></div>
                        <div id="chart-labels" class="flex justify-between gap-3 mt-3 text-[12px] text-gray-400 font-medium"></div>
                    </div>

                    <div class="relative mb-6">
                        <i data-lucide="search" class="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-500 w-5 h-5"></i>
                        <input id="call-search" type="text" placeholder="Search calls, callers, or transcripts" class="w-full pl-12 pr-4 py-[14px] rounded-2xl border border-gray-300 focus:outline-none focus:border-gray-400 hover:border-gray-400 text-[15px] shadow-sm">
                    </div>

                    <div class="flex justify-between items-center border-b border-gray-200 mb-0">
                        <div class="flex space-x-8">
                            <button data-tab="all" class="tab-btn text-black font-medium pb-4 border-b-2 border-black text-[15px]">All calls</button>
                            <button data-tab="answered" class="tab-btn text-gray-600 hover:text-black font-medium pb-4 text-[15px]">Answered</button>
                            <button data-tab="missed" class="tab-btn text-gray-600 hover:text-black font-medium pb-4 text-[15px]">Missed</button>
                            <button data-tab="appointment" class="tab-btn text-gray-600 hover:text-black font-medium pb-4 text-[15px]">Booked</button>
                            <button data-tab="transferred" class="tab-btn text-gray-600 hover:text-black font-medium pb-4 text-[15px] flex items-center">
                                Transferred <span class="bg-[#ff5a00] text-white text-[11px] rounded-full w-5 h-5 flex items-center justify-center ml-2 leading-none">2</span>
                            </button>
                        </div>
                        <button class="flex items-center text-gray-600 border border-gray-300 rounded-full px-4 py-1.5 text-[15px] hover:bg-gray-50 transition-colors mb-2 font-medium">
                            <i data-lucide="sliders-horizontal" class="w-4 h-4 mr-2 text-green-600"></i> Filters
                        </button>
                    </div>

                    <div id="call-list" class="flex flex-col"></div>
                </div>

                <div class="w-full lg:w-[32%] flex flex-col gap-6">
                    <div class="bg-[#f9fafb] rounded-[24px] border border-gray-100 p-6 pt-8 pb-8">
                        <div class="flex items-center mb-6">
                            <div class="w-16 h-16 rounded-full overflow-hidden bg-white flex items-center justify-center mr-4 relative border border-gray-200">
                                <img src="../Images/logo.png" class="w-full h-full object-cover">
                                <span class="absolute bottom-0 right-0 w-4 h-4 bg-green-500 rounded-full border-2 border-[#f9fafb]"></span>
                            </div>
                            <div>
                                <h2 class="font-medium text-lg">Solana</h2>
                                <p class="text-[13px] text-gray-500 mt-1">Online &amp; answering</p>
                            </div>
                        </div>
                        <div class="space-y-4">
                            <div>
                                <div class="flex justify-between items-center group cursor-pointer mb-1">
                                    <span class="text-[15px] font-medium">Current number</span>
                                    <div class="bg-white border border-gray-200 rounded-full p-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
                                        <i data-lucide="pencil" class="w-3.5 h-3.5 text-gray-500"></i>
                                    </div>
                                </div>
                                <div class="text-[15px] text-gray-700">(555) 000-0000</div>
                            </div>
                            <div class="pt-4">
                                <a href="#" class="text-[15px] font-medium text-black hover:underline decoration-1 underline-offset-2">Configure Solana</a>
                                <div class="mt-3 flex items-center w-full">
                                    <div class="flex-1 bg-gray-200 h-1.5 rounded-full overflow-hidden flex"><div class="bg-black w-[85%] h-full rounded-full"></div></div>
                                    <span class="text-xs font-medium text-gray-600 ml-3">85%</span>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="bg-[#f9fafb] rounded-[24px] border border-gray-100 p-6 pb-8">
                        <div class="flex justify-between items-center mb-6">
                            <span class="font-medium text-[19px] text-gray-900">Live activity</span>
                            <span class="flex items-center gap-1.5 text-[12px] font-semibold text-green-700">
                                <span class="relative flex h-2 w-2">
                                    <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-500 opacity-75"></span>
                                    <span class="relative inline-flex rounded-full h-2 w-2 bg-green-600"></span>
                                </span>
                                Live
                            </span>
                        </div>
                        <div id="activity-feed" class="space-y-5"></div>
                    </div>

                    <div class="bg-[#f9fafb] rounded-[24px] border border-gray-100 p-6 flex justify-between items-center cursor-pointer hover:bg-gray-100 transition-colors">
                        <div>
                            <div class="font-medium text-[15px] text-gray-500">Plan</div>
                            <div class="font-semibold text-[19px] text-gray-900 mt-0.5">Growth</div>
                        </div>
                        <i data-lucide="chevron-right" class="w-5 h-5 text-gray-500"></i>
                    </div>

                    <div class="bg-[#f9fafb] rounded-[24px] border border-gray-100 p-6">
                        <div class="flex justify-between items-center mb-3">
                            <span class="font-medium text-[19px] text-gray-900">Minutes used</span>
                            <span class="text-[14px] font-semibold text-gray-900">142 / 500</span>
                        </div>
                        <div class="w-full bg-gray-200 h-2 rounded-full overflow-hidden"><div class="bg-black h-full rounded-full" style="width: 28.4%"></div></div>
                        <p class="text-[13px] text-gray-500 mt-3">Resets on November 1</p>
                    </div>

                    <div class="bg-[#f9fafb] rounded-[24px] border border-gray-100 p-6 flex justify-between items-center cursor-pointer hover:bg-gray-100 transition-colors">
                        <span class="font-medium text-[19px] text-gray-900">Settings</span>
                        <i data-lucide="chevron-down" class="w-5 h-5 text-gray-500"></i>
                    </div>

                    <div class="bg-[#f9fafb] rounded-[24px] border border-gray-100 p-6">
                        <a href="#" class="text-[15px] font-medium text-gray-900 underline decoration-gray-300 hover:no-underline flex items-center">
                            Help &amp; support <i data-lucide="external-link" class="w-4 h-4 ml-1"></i>
                        </a>
                    </div>
                </div>
            </div>
        </div>

        <div id="panel-solana" class="panel hidden max-w-[1200px] mx-auto px-8 py-8">
            <div class="mb-8">
                <h1 class="text-[32px] font-semibold text-gray-900">Solana</h1>
                <p class="text-gray-500 text-[15px] mt-1">Configure your AI receptionist.</p>
            </div>
            <div class="bg-white rounded-3xl border border-gray-100 p-8 shadow-[0_2px_10px_rgba(0,0,0,0.04)]">
                <h2 class="text-[19px] font-semibold text-gray-900 mb-5">Agent status</h2>
                <div class="flex items-center gap-4 mb-6">
                    <div class="w-14 h-14 rounded-full bg-black flex items-center justify-center text-white text-lg font-bold relative">
                        S
                        <span class="absolute bottom-0 right-0 w-3.5 h-3.5 bg-green-500 rounded-full border-2 border-white"></span>
                    </div>
                    <div>
                        <div class="font-medium text-gray-900">Online</div>
                        <div class="text-[13px] text-gray-500">Answering calls 24/7</div>
                    </div>
                </div>
                <div class="space-y-3">
                    <div class="flex items-center justify-between rounded-xl bg-[#f9fafb] border border-gray-100 px-4 py-3">
                        <span class="text-[14px] font-medium text-gray-700">Greeting</span>
                        <span class="text-[14px] text-gray-500">Hi, thanks for calling&hellip;</span>
                    </div>
                    <div class="flex items-center justify-between rounded-xl bg-[#f9fafb] border border-gray-100 px-4 py-3">
                        <span class="text-[14px] font-medium text-gray-700">Voice</span>
                        <span class="text-[14px] text-gray-500">Aria</span>
                    </div>
                    <div class="flex items-center justify-between rounded-xl bg-[#f9fafb] border border-gray-100 px-4 py-3">
                        <span class="text-[14px] font-medium text-gray-700">Language</span>
                        <span class="text-[14px] text-gray-500">English (US)</span>
                    </div>
                </div>
            </div>
        </div>

        <div id="panel-number" class="panel hidden max-w-[1200px] mx-auto px-8 py-8">
            <div class="mb-8">
                <h1 class="text-[32px] font-semibold text-gray-900">Number</h1>
                <p class="text-gray-500 text-[15px] mt-1">The phone number Solana answers.</p>
            </div>
            <div class="bg-white rounded-3xl border border-gray-100 p-8 shadow-[0_2px_10px_rgba(0,0,0,0.04)]">
                <div class="flex items-center justify-between mb-6 flex-wrap gap-4">
                    <div>
                        <div class="text-[13px] text-gray-500 font-medium">Current number</div>
                        <div class="text-[24px] font-semibold text-gray-900 mt-1">(555) 000-0000</div>
                    </div>
                    <button class="btn-primary inline-flex items-center justify-center px-5 py-2.5 rounded-xl font-semibold text-[14px]">
                        Change number
                    </button>
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <div class="rounded-xl bg-[#f9fafb] border border-gray-100 px-4 py-3">
                        <div class="text-[12px] text-gray-500 font-medium">Forwarding</div>
                        <div class="text-[14px] text-gray-900 font-medium mt-0.5">On</div>
                    </div>
                    <div class="rounded-xl bg-[#f9fafb] border border-gray-100 px-4 py-3">
                        <div class="text-[12px] text-gray-500 font-medium">Voicemail</div>
                        <div class="text-[14px] text-gray-900 font-medium mt-0.5">Disabled</div>
                    </div>
                    <div class="rounded-xl bg-[#f9fafb] border border-gray-100 px-4 py-3">
                        <div class="text-[12px] text-gray-500 font-medium">Area code</div>
                        <div class="text-[14px] text-gray-900 font-medium mt-0.5">555</div>
                    </div>
                </div>
            </div>
        </div>

        <div id="panel-calls" class="panel hidden max-w-[1200px] mx-auto px-8 py-8">
            <div class="mb-8">
                <h1 class="text-[32px] font-semibold text-gray-900">Calls</h1>
                <p class="text-gray-500 text-[15px] mt-1">Every call Solana has handled.</p>
            </div>
            <div class="bg-white rounded-3xl border border-gray-100 p-8 shadow-[0_2px_10px_rgba(0,0,0,0.04)]">
                <p class="text-gray-500 text-[15px]">A full call history will appear here. For now, see the list on the Home tab.</p>
            </div>
        </div>

        <div id="panel-finances" class="panel hidden max-w-[1200px] mx-auto px-8 py-8">
            <div class="mb-8">
                <h1 class="text-[32px] font-semibold text-gray-900">Finances</h1>
                <p class="text-gray-500 text-[15px] mt-1">Billing, plan, and usage.</p>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-5">
                <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6">
                    <div class="text-[13px] text-gray-500 font-medium">Plan</div>
                    <div class="text-[24px] font-semibold text-gray-900 mt-1">Growth</div>
                </div>
                <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6">
                    <div class="text-[13px] text-gray-500 font-medium">Minutes used</div>
                    <div class="text-[24px] font-semibold text-gray-900 mt-1">142 / 500</div>
                </div>
                <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6">
                    <div class="text-[13px] text-gray-500 font-medium">Next billing</div>
                    <div class="text-[24px] font-semibold text-gray-900 mt-1">Nov 1</div>
                </div>
            </div>
        </div>
    </main>
"""

DASHBOARD_JS = """
  <script>
    // ============================================================
    // SIMULATED DATA — swap each block for a Firebase read when ready.
    // ============================================================
    // TODO: getAuth().currentUser
    const mockUser = { displayName: 'Taymoor A.' };

    // TODO: Firestore query on `calls` ordered by createdAt desc.
    const mockCalls = [
        { id: 'c1', type: 'answered', caller: 'Maya R.', phone: '(415) 555-0128',
          postedAt: '6 hours ago', duration: '2:47',
          summary: 'Reschedule her Thursday appointment to Friday at 10am.',
          tags: ['Appointment', 'Reschedule'],
          action: { label: 'Moved to Fri 10:00', kind: 'booked' }, verified: true },
        { id: 'c2', type: 'answered', caller: 'Unknown', phone: '(628) 555-0114',
          postedAt: '5 hours ago', duration: '0:52',
          summary: 'Asked whether you offer emergency after-hours service. Said Solana would have someone call back within the hour.',
          tags: ['After hours', 'FAQ'],
          action: { label: 'Callback queued', kind: 'transfer' }, verified: true },
        { id: 'c3', type: 'missed', caller: 'Daniel K.', phone: '(510) 555-0177',
          postedAt: '4 hours ago', duration: '—',
          summary: 'Caller hung up before Solana finished the greeting.',
          tags: ['Missed'], action: null, verified: false },
        { id: 'c4', type: 'appointment', caller: 'Patricia L.', phone: '(650) 555-0142',
          postedAt: '3 hours ago', duration: '3:12',
          summary: 'Booked a new consultation for Tuesday at 2:15pm and confirmed by text.',
          tags: ['Booked', 'New client'],
          action: { label: 'Tue 14:15 confirmed', kind: 'booked' }, verified: true },
        { id: 'c5', type: 'answered', caller: 'Marcus B.', phone: '(415) 555-0199',
          postedAt: '2 hours ago', duration: '1:35',
          summary: 'Wants a quote for a recurring monthly service. Left email and asked for a call back tomorrow morning.',
          tags: ['Quote', 'Sales'],
          action: { label: 'Callback requested', kind: 'transfer' }, verified: true },
        { id: 'c6', type: 'transferred', caller: 'Nina S.', phone: '(925) 555-0101',
          postedAt: '48 min ago', duration: '0:38',
          summary: 'Urgent — water heater leaking. Warm-transferred to your on-call line.',
          tags: ['Urgent', 'Transfer'],
          action: { label: 'Rang on-call', kind: 'transfer' }, verified: true },
    ];

    // TODO: aggregated rollup doc.
    const mockStats = { answered: 14, messages: 9, appointments: 6, duration: '2:11' };

    // TODO: 7-day aggregation query.
    const mockChart = [
        { day: 'Mon', answered: 9, missed: 1 },
        { day: 'Tue', answered: 12, missed: 2 },
        { day: 'Wed', answered: 15, missed: 0 },
        { day: 'Thu', answered: 11, missed: 3 },
        { day: 'Fri', answered: 18, missed: 1 },
        { day: 'Sat', answered: 14, missed: 2 },
        { day: 'Sun', answered: 16, missed: 1 },
    ];

    // TODO: Firestore onSnapshot on tenant activity.
    const mockActivity = [
        { time: 'Just now', text: 'Solana answered a call from Maya R.', kind: 'call' },
        { time: '3 min ago', text: 'New appointment booked for Tuesday.', kind: 'booking' },
        { time: '12 min ago', text: 'Text confirmation sent to Nina S.', kind: 'sms' },
        { time: '1 hr ago', text: 'Missed call logged from Daniel K.', kind: 'missed' },
        { time: '2 hr ago', text: 'Message captured from Marcus B.', kind: 'message' },
    ];

    // ============================================================
    // RENDER
    // ============================================================
    document.getElementById('today-date').textContent = new Date().toLocaleDateString('en-US', {
        weekday: 'long', month: 'long', day: 'numeric'
    });
    document.getElementById('user-name').textContent = mockUser.displayName;
    document.getElementById('banner-calls').textContent = mockStats.answered;

    function countUp(el, target) {
        const start = performance.now(), duration = 700;
        function tick(t) {
            const p = Math.min((t - start) / duration, 1);
            const eased = 1 - Math.pow(1 - p, 3);
            el.textContent = Math.round(target * eased);
            if (p < 1) requestAnimationFrame(tick);
        }
        requestAnimationFrame(tick);
    }
    countUp(document.querySelector('[data-stat="answered"]'), mockStats.answered);
    countUp(document.querySelector('[data-stat="messages"]'), mockStats.messages);
    countUp(document.querySelector('[data-stat="appointments"]'), mockStats.appointments);
    document.querySelector('[data-stat="duration"]').textContent = mockStats.duration;

    (function renderChart() {
        const chart = document.getElementById('chart');
        const labels = document.getElementById('chart-labels');
        const max = Math.max(...mockChart.map(d => d.answered + d.missed));
        mockChart.forEach(d => {
            const total = d.answered + d.missed;
            const h = (total / max) * 100;
            const ap = total === 0 ? 0 : (d.answered / total) * 100;
            const col = document.createElement('div');
            col.className = 'flex-1 h-full flex flex-col justify-end gap-0.5';
            col.innerHTML = `
                <div class="spark-bar rounded-t-md bg-gray-300" style="height: ${h * (1 - ap/100)}%"></div>
                <div class="spark-bar rounded-b-md bg-black" style="height: ${h * (ap/100)}%"></div>
            `;
            chart.appendChild(col);
            const lbl = document.createElement('div');
            lbl.className = 'flex-1 text-center';
            lbl.textContent = d.day;
            labels.appendChild(lbl);
        });
    })();

    const callList = document.getElementById('call-list');
    let currentFilter = 'all';
    let currentSearch = '';

    function renderCalls() {
        callList.innerHTML = '';
        const filtered = mockCalls.filter(c => {
            const matchesTab = currentFilter === 'all' || c.type === currentFilter;
            const n = currentSearch.toLowerCase();
            const matchesSearch = !n
                || c.caller.toLowerCase().includes(n)
                || c.phone.toLowerCase().includes(n)
                || c.summary.toLowerCase().includes(n)
                || c.tags.some(t => t.toLowerCase().includes(n));
            return matchesTab && matchesSearch;
        });

        if (!filtered.length) {
            callList.innerHTML = `<div class="py-16 text-center"><p class="text-gray-400 text-[15px]">No calls match your filters.</p></div>`;
            return;
        }

        const tagClass = 'bg-[#f2f2f2] text-gray-600 text-[13px] px-3 py-1 rounded-full font-medium';
        filtered.forEach(c => {
            const actionHtml = c.action
                ? `<span class="inline-flex items-center gap-1.5 text-[12.5px] font-semibold text-gray-800 bg-gray-100 border border-gray-200 px-2.5 py-1 rounded-full">
                       <span class="w-1.5 h-1.5 rounded-full ${c.action.kind === 'booked' ? 'bg-green-500' : 'bg-orange-500'}"></span>
                       ${c.action.label}
                   </span>` : '';
            const row = document.createElement('div');
            row.className = 'bg-white p-6 pb-8 border-b border-gray-200 relative group';
            row.innerHTML = `
                <div class="absolute right-6 top-6 flex space-x-2">
                    <button class="p-2 rounded-full hover:bg-gray-100 text-gray-500 transition-colors border border-transparent hover:border-gray-200"><i data-lucide="thumbs-down" class="w-[18px] h-[18px]"></i></button>
                    <button class="p-2 rounded-full hover:bg-gray-100 text-gray-500 transition-colors border border-transparent hover:border-gray-200"><i data-lucide="heart" class="w-[18px] h-[18px]"></i></button>
                </div>
                <div class="text-[13px] text-gray-500 mb-2">${c.postedAt} <span class="mx-1">•</span> Duration: ${c.duration}</div>
                <h2 class="text-xl font-medium text-gray-900 mb-2 hover:text-black cursor-pointer w-4/5">${c.caller}<span class="text-[13px] font-normal text-gray-400 ml-2">${c.phone}</span></h2>
                <p class="text-[15px] text-gray-800 mb-4 leading-[1.6]">${c.summary}</p>
                <div class="flex flex-wrap gap-2 mb-4">${c.tags.map(t => `<span class="${tagClass}">${t}</span>`).join('')}</div>
                <div class="flex items-center justify-between gap-4 flex-wrap">
                    <div class="flex items-center text-[13px] text-gray-600 space-x-4">
                        ${c.verified
                            ? `<div class="flex items-center text-gray-800 font-medium"><svg class="w-4 h-4 mr-1 text-blue-600" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/></svg>Verified caller</div>`
                            : `<div class="flex items-center text-gray-500 font-medium"><svg class="w-4 h-4 mr-1 text-gray-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>Unverified</div>`}
                    </div>
                    ${actionHtml}
                </div>
            `;
            callList.appendChild(row);
        });
        if (window.lucide) lucide.createIcons();
    }

    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => {
                b.classList.remove('text-black', 'border-b-2', 'border-black');
                b.classList.add('text-gray-600');
            });
            btn.classList.remove('text-gray-600');
            btn.classList.add('text-black', 'border-b-2', 'border-black');
            currentFilter = btn.dataset.tab;
            renderCalls();
        });
    });
    document.getElementById('call-search').addEventListener('input', e => {
        currentSearch = e.target.value.trim();
        renderCalls();
    });
    renderCalls();

    (function renderActivity() {
        const feed = document.getElementById('activity-feed');
        const iconMap = {
            call:    { icon: 'phone',         bg: 'bg-black' },
            booking: { icon: 'calendar',      bg: 'bg-black' },
            sms:     { icon: 'message-circle', bg: 'bg-gray-700' },
            missed:  { icon: 'phone-missed',  bg: 'bg-gray-400' },
            message: { icon: 'mail',          bg: 'bg-gray-700' },
        };
        mockActivity.forEach(a => {
            const conf = iconMap[a.kind] || iconMap.call;
            const el = document.createElement('div');
            el.className = 'flex items-start gap-3';
            el.innerHTML = `
                <div class="w-8 h-8 rounded-full ${conf.bg} flex items-center justify-center flex-shrink-0 mt-0.5">
                    <i data-lucide="${conf.icon}" class="w-4 h-4 text-white"></i>
                </div>
                <div class="flex-1 min-w-0">
                    <p class="text-[14px] text-gray-800 leading-[1.5]">${a.text}</p>
                    <p class="text-[12px] text-gray-400 mt-0.5">${a.time}</p>
                </div>
            `;
            feed.appendChild(el);
        });
        if (window.lucide) lucide.createIcons();
    })();

    document.getElementById('signout-btn').addEventListener('click', () => {
        try { localStorage.removeItem('vocallus_user'); } catch (e) {}
        window.location.href = 'login.html';
    });

    // Sidebar tab switching — swap panels, no reload.
    (function () {
        var tabs = document.querySelectorAll('.dash-tab');
        var panels = document.querySelectorAll('.panel');

        function activate(name) {
            tabs.forEach(function (t) {
                var on = t.dataset.panel === name;
                t.classList.toggle('bg-gray-200/80', on);
                t.classList.toggle('text-gray-900', on);
                t.classList.toggle('text-gray-500', !on);
                var bar = t.querySelector('.dash-bar');
                if (bar) {
                    bar.classList.toggle('opacity-100', on);
                    bar.classList.toggle('opacity-0', !on);
                }
            });
            panels.forEach(function (p) {
                p.classList.toggle('hidden', p.id !== 'panel-' + name);
            });
        }

        tabs.forEach(function (t) {
            t.addEventListener('click', function (e) {
                var href = t.getAttribute('href') || '';
                // Real navigation links (solana.html, history.html) let the
                // browser handle it — only intercept in-page tab links.
                if (href.indexOf('#') === -1) return;
                e.preventDefault();
                activate(t.dataset.panel);
                if (history.replaceState) {
                    history.replaceState(null, '', '#' + t.dataset.panel);
                }
            });
        });

        // Activate the panel matching the URL hash on load.
        var initialHash = (window.location.hash || '').replace('#', '');
        if (initialHash && document.getElementById('panel-' + initialHash)) {
            activate(initialHash);
        }
    })();
  </script>
"""


def page_dashboard(_ctx: Ctx):
    """The dashboard uses a completely different shell — handled in render()."""
    return "Dashboard", "Your Vocallus dashboard.", DASHBOARD_BODY, ""


# ---------------------------------------------------------------------------
# Page registry
# ---------------------------------------------------------------------------

PAGES = [
    ("index.html",               page_index),
    ("Pages/products.html",      page_products),
    ("Pages/solutions.html",     page_solutions),
    ("Pages/pricing.html",       page_pricing),
    ("Pages/resources.html",     page_resources),
    ("Pages/login.html",         page_login),
    ("Pages/signup.html",        page_signup),
    ("Pages/talk-to-sales.html", page_talk_to_sales),
    ("Pages/dashboard.html",     page_dashboard),
]


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render_page(path: str, builder) -> str:
    depth = len(Path(path).parts) - 1
    ctx = Ctx(depth)

    title, description, content, main_class = builder(ctx)

    head = HEAD.substitute(
        title=title,
        description=description,
        css=SHARED_CSS,
        favicon=ctx.img(FAVICON_IMAGE),
    )

    # Dashboard uses its own shell.
    if Path(path).name == "dashboard.html":
        return DASHBOARD_SHELL.substitute(
            head=head,
            content=content,
            scripts=SHARED_JS + DASHBOARD_JS,
        )

    return MARKETING_SHELL.substitute(
        head=head,
        header=render_header(ctx, path),
        footer=render_footer(ctx),
        main_class=main_class,
        content=content,
        scripts=SHARED_JS,
    )


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def build() -> None:
    print(f"Building {SITE_NAME} …\n")

    PAGES_DIR.mkdir(parents=True, exist_ok=True)

    print("Images:")
    ensure_images()

    print("\nPages:")
    for rel_path, builder in PAGES:
        out = ROOT / rel_path
        out.parent.mkdir(parents=True, exist_ok=True)
        html = render_page(rel_path, builder)
        out.write_text(html, encoding="utf-8")
        print(f"  [write] {rel_path}  ({len(html):,} bytes)")

    # Clean up the old product.html from earlier builds.
    stale = PAGES_DIR / "product.html"
    if stale.exists():
        stale.unlink()
        print(f"\n  [del]  Pages/product.html (replaced by products.html)")

    print(f"\nDone. {len(PAGES)} pages written to {ROOT}")
    print("Open index.html in your browser to preview.")




# --- edit.py: Solana page + History page + sidebar nav ---

# ---- sidebar helper (used by solana.html and history.html) ----
SIDEBAR_TPL = '''    <nav class="w-[88px] bg-[#f2f2f2] border-r border-gray-200 flex flex-col justify-between items-center py-6 flex-shrink-0 z-10">
        <div class="flex flex-col items-center w-full space-y-4">
            <a href="../index.html" class="mb-2 select-none">
                <img src="../Images/logo.png" alt="Vocallus" class="w-9 h-9 rounded-xl" />
            </a>

            <div class="flex flex-col w-full items-center space-y-2">
                <a href="dashboard.html" data-nav="home" class="app-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl transition-colors __HOME_CLS__">
                    <div class="app-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full transition-opacity __HOME_BAR__"></div>
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5L12 3l9 7.5V20a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg>
                    <span class="text-[11px] font-medium tracking-tight">Home</span>
                </a>

                <a href="solana.html" data-nav="solana" class="app-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl transition-colors __SOLANA_CLS__">
                    <div class="app-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full transition-opacity __SOLANA_BAR__"></div>
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
                    <span class="text-[11px] font-medium tracking-tight">Solana</span>
                </a>

                <a href="dashboard.html#number" data-nav="number" class="app-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl transition-colors __NUMBER_CLS__">
                    <div class="app-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full transition-opacity __NUMBER_BAR__"></div>
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15.05 5A5 5 0 0 1 19 8.95"></path><path d="M15.05 1A9 9 0 0 1 23 8.94"></path><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>
                    <span class="text-[11px] font-medium tracking-tight">Number</span>
                </a>

                <a href="history.html" data-nav="history" class="app-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl transition-colors __HISTORY_CLS__">
                    <div class="app-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full transition-opacity __HISTORY_BAR__"></div>
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>
                    <span class="text-[11px] font-medium tracking-tight">History</span>
                </a>

                <a href="dashboard.html#finances" data-nav="finances" class="app-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl transition-colors __FINANCES_CLS__">
                    <div class="app-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full transition-opacity __FINANCES_BAR__"></div>
                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="1" x2="12" y2="23"></line><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>
                    <span class="text-[11px] font-medium tracking-tight">Finances</span>
                </a>
            </div>
        </div>

        <div class="flex flex-col w-full items-center space-y-4">
            <a href="#" class="text-gray-500 hover:text-gray-800 relative p-2 transition-colors">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path><path d="M13.73 21a2 2 0 0 1-3.46 0"></path></svg>
                <span class="absolute top-1.5 right-1.5 w-2 h-2 bg-[#ff5a00] rounded-full border-2 border-[#f2f2f2]"></span>
            </a>
            <button id="signout-btn" title="Sign out" class="text-gray-500 hover:text-gray-800 p-2 transition-colors">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>
            </button>
        </div>
    </nav>'''

def _render_sidebar(active):
    html = SIDEBAR_TPL
    for name in ("home", "solana", "number", "history", "finances"):
        if name == active:
            cls = "bg-gray-200/80 text-gray-900"
            bar = "opacity-100"
        else:
            cls = "text-gray-500 hover:text-gray-900 hover:bg-gray-100"
            bar = "opacity-0"
        html = html.replace("__" + name.upper() + "_CLS__", cls)
        html = html.replace("__" + name.upper() + "_BAR__", bar)
    return html


# ---- solana.html ----
SOLANA_BODY_TPL = '''{sidebar}
    <aside class="w-[320px] bg-[#f9fafb] border-r border-gray-200 flex flex-col flex-shrink-0">
        <div class="p-5 border-b border-gray-200">
            <div class="flex items-center gap-3 mb-2">
                <img src="../Images/logo.png" alt="" class="w-11 h-11 rounded-2xl" />
                <div class="flex-1">
                    <div class="font-semibold text-[15px] text-gray-900" id="agent-name-display">Solana</div>
                    <div class="text-[12px] text-gray-500">AI receptionist</div>
                </div>
            </div>
        </div>

        <div class="flex-1 overflow-y-auto custom-scrollbar p-5 space-y-6">
            <div>
                <label class="block text-[12px] font-semibold uppercase tracking-wide text-gray-500 mb-2">Agent name</label>
                <input id="agent-name" type="text" value="Solana" placeholder="What should your Solana be called?"
                       class="w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-gray-400 bg-white">
            </div>

            <div>
                <label class="block text-[12px] font-semibold uppercase tracking-wide text-gray-500 mb-2">System prompt</label>
                <p class="text-[12px] text-gray-400 mb-2">How your agent should greet and respond.</p>
                <textarea id="system-prompt" rows="11" placeholder="You are Solana, the friendly AI receptionist for Acme Services. Greet callers warmly, ask how you can help, and book appointments when requested."
                          class="w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[13.5px] leading-[1.6] focus:outline-none focus:border-gray-400 bg-white resize-none">You are Solana, the friendly AI receptionist for Acme Services. Greet callers warmly, ask how you can help, and book appointments when requested. Keep answers short and confirm any booking by repeating the day and time back to the caller.</textarea>
            </div>

            <button id="save-prompt"
                    class="w-full btn-primary rounded-xl py-3 font-semibold text-[14px]">
                Save changes
            </button>

            <div>
                <div class="text-[12px] font-semibold uppercase tracking-wide text-gray-500 mb-3">Presets</div>
                <div class="space-y-2">
                    <button data-preset="voice" class="preset-btn w-full text-left rounded-xl border border-gray-200 bg-white px-3.5 py-3 hover:border-gray-400 transition">
                        <div class="text-[13.5px] font-semibold text-gray-900">Voice assistant</div>
                        <div class="text-[12px] text-gray-500 mt-0.5">Warm, friendly, conversational</div>
                    </button>
                    <button data-preset="booking" class="preset-btn w-full text-left rounded-xl border border-gray-200 bg-white px-3.5 py-3 hover:border-gray-400 transition">
                        <div class="text-[13.5px] font-semibold text-gray-900">Booking agent</div>
                        <div class="text-[12px] text-gray-500 mt-0.5">Focused on scheduling appointments</div>
                    </button>
                    <button data-preset="support" class="preset-btn w-full text-left rounded-xl border border-gray-200 bg-white px-3.5 py-3 hover:border-gray-400 transition">
                        <div class="text-[13.5px] font-semibold text-gray-900">Support agent</div>
                        <div class="text-[12px] text-gray-500 mt-0.5">Answers FAQs, escalates when needed</div>
                    </button>
                </div>
            </div>
        </div>
    </aside>

    <main class="flex-1 overflow-y-auto custom-scrollbar bg-white relative rounded-tl-3xl shadow-[-5px_0_15px_-3px_rgba(0,0,0,0.1)]">
        <div class="max-w-[1100px] mx-auto px-8 py-8">

            <div class="flex items-center justify-between mb-8 flex-wrap gap-4">
                <div>
                    <h1 class="text-[26px] font-semibold text-gray-900">Test your Solana</h1>
                    <p class="text-gray-500 text-[14px] mt-0.5">Try your agent before connecting a phone number.</p>
                </div>
                <div class="flex bg-gray-100 rounded-full p-1">
                    <button data-mode="call" class="mode-btn px-5 py-2 rounded-full text-[14px] font-semibold bg-white shadow-sm text-gray-900">Call</button>
                    <button data-mode="text" class="mode-btn px-5 py-2 rounded-full text-[14px] font-medium text-gray-500">Text</button>
                </div>
            </div>

            <!-- Setup card: shown when no key is set -->
            <div id="api-setup" class="rounded-3xl border border-gray-100 p-7 mb-8 bg-[#f9fafb]">
                <div class="mb-6">
                    <h2 class="text-[18px] font-semibold text-gray-900">Connect an AI provider</h2>
                    <p class="text-[14px] text-gray-500 mt-1">Choose a provider and paste your API key.</p>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-6" id="provider-grid">
                    <button data-provider="openai" class="provider-card relative rounded-2xl border-2 border-gray-200 bg-white p-4 hover:border-gray-300 transition text-left">
                        <img src="../Images/cha.png" alt="" class="w-8 h-8 rounded-lg mb-3">
                        <div class="text-[14px] font-semibold text-gray-900">OpenAI</div>
                        <div class="text-[12px] text-gray-500 mt-0.5">GPT models</div>
                    </button>
                    <button data-provider="gemini" class="provider-card relative rounded-2xl border-2 border-gray-200 bg-white p-4 hover:border-gray-300 transition text-left">
                        <img src="../Images/gem.png" alt="" class="w-8 h-8 rounded-lg mb-3">
                        <div class="text-[14px] font-semibold text-gray-900">Gemini</div>
                        <div class="text-[12px] text-gray-500 mt-0.5">Google models</div>
                    </button>
                    <button data-provider="claude" class="provider-card relative rounded-2xl border-2 border-gray-200 bg-white p-4 hover:border-gray-300 transition text-left">
                        <img src="../Images/cla.png" alt="" class="w-8 h-8 rounded-lg mb-3">
                        <div class="text-[14px] font-semibold text-gray-900">Claude</div>
                        <div class="text-[12px] text-gray-500 mt-0.5">Anthropic models</div>
                    </button>
                </div>

                <div class="mb-5">
                    <label class="block text-[13px] font-semibold text-gray-700 mb-2">API key</label>
                    <input id="api-key" type="password" placeholder="Paste your API key"
                           class="w-full rounded-xl border border-gray-200 px-3.5 py-3 text-[14px] focus:outline-none focus:border-gray-400 bg-white">
                    <p id="key-hint" class="text-[12px] text-gray-400 mt-1.5">Pick a provider to see the expected key format.</p>
                </div>

                <div class="mb-5">
                    <label class="block text-[13px] font-semibold text-gray-700 mb-2">Model</label>

                </div>

                <div id="api-error" class="hidden rounded-xl bg-red-50 border border-red-200 p-4 mb-5">
                    <div class="flex items-start gap-3">
                        <svg class="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
                        <div>
                            <div id="api-error-title" class="text-[14px] font-semibold text-red-800">Invalid API key</div>
                            <div id="api-error-msg" class="text-[13px] text-red-700 mt-1">Check the key and try again.</div>
                        </div>
                    </div>
                </div>

                <button id="save-key" class="btn-primary px-6 py-3 rounded-xl font-semibold text-[14px]">
                    Save and continue
                </button>
            </div>

            <!-- Chat preview: shown after key is set -->
            <div id="chat-preview" class="hidden rounded-3xl border border-gray-100 bg-[#f9fafb] p-7">

                <div id="call-view">
                    <div class="text-center py-10">
                        <img src="../Images/logo.png" alt="" class="w-20 h-20 mx-auto rounded-3xl mb-4">
                        <div class="text-[22px] font-semibold text-gray-900">Test call</div>
                        <div class="text-[14px] text-gray-500 mt-1.5">Solana will answer as configured.</div>
                        <button id="start-call" class="mt-8 btn-primary inline-flex items-center gap-2 px-7 py-3.5 rounded-xl font-semibold text-[14px]">
                            <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>
                            Start test call
                        </button>
                    </div>
                </div>

                <div id="text-view" class="hidden">
                    <div class="space-y-4 mb-6" id="chat-log">
                        <div class="flex items-start gap-3">
                            <img src="../Images/logo.png" alt="" class="w-8 h-8 rounded-xl flex-shrink-0">
                            <div class="bg-white rounded-2xl rounded-tl-sm border border-gray-100 px-4 py-3 max-w-[70%]">
                                <p class="text-[14px] text-gray-800 leading-[1.5]">Hi, thanks for reaching out to Acme Services. How can I help today?</p>
                            </div>
                        </div>
                        <div class="flex items-start gap-3 justify-end">
                            <div class="bg-black text-white rounded-2xl rounded-tr-sm px-4 py-3 max-w-[70%]">
                                <p class="text-[14px] leading-[1.5]">Can I book a consultation for next Tuesday?</p>
                            </div>
                        </div>
                        <div class="flex items-start gap-3">
                            <img src="../Images/logo.png" alt="" class="w-8 h-8 rounded-xl flex-shrink-0">
                            <div class="bg-white rounded-2xl rounded-tl-sm border border-gray-100 px-4 py-3 max-w-[70%]">
                                <p class="text-[14px] text-gray-800 leading-[1.5]">Of course. Next Tuesday at 10am or 2pm are both open. Which works best?</p>
                            </div>
                        </div>
                    </div>
                    <div class="flex items-center gap-3">
                        <input type="text" placeholder="Type a message to test your Solana"
                               class="flex-1 rounded-xl border border-gray-200 px-4 py-3 text-[14px] focus:outline-none focus:border-gray-400">
                        <button class="btn-primary px-5 py-3 rounded-xl font-semibold text-[14px]">Send</button>
                    </div>
                </div>


        </div>
    </main>'''
SOLANA_JS = '''  <script>
    (function () {
      var PROVIDERS = {
        openai: {
          name: 'OpenAI', icon: '../Images/cha.png',
          keyPrefixes: ['sk-'], hint: 'OpenAI keys start with "sk-".',
          defaultModel: 'gpt-5-nano'
        },
        gemini: {
          name: 'Gemini', icon: '../Images/gem.png',
          keyPrefixes: ['AIza', 'AQ.'], hint: 'Gemini keys start with "AIza" or "AQ.".',
          defaultModel: 'gemini-3.5-flash-lite'
        },
        claude: {
          name: 'Claude', icon: '../Images/cla.png',
          keyPrefixes: ['sk-ant-'], hint: 'Claude keys start with "sk-ant-".',
          defaultModel: 'claude-haiku-4-5-20251001'
        }
      };

      var currentProvider = null;
      var chatHistory = [];

      var providerBtns = document.querySelectorAll('.provider-card');
      var keyInput  = document.getElementById('api-key');
      var keyHint   = document.getElementById('key-hint');
      var errorBox  = document.getElementById('api-error');
      var errorTitle= document.getElementById('api-error-title');
      var errorMsg  = document.getElementById('api-error-msg');
      var setupCard = document.getElementById('api-setup');
      var previewCard = document.getElementById('chat-preview');
      var saveBtn   = document.getElementById('save-key');

      function showError(t, m) {
        errorTitle.textContent = t; errorMsg.textContent = m;
        errorBox.classList.remove('hidden');
      }
      function hideError() { errorBox.classList.add('hidden'); }

      function selectProvider(id) {
        currentProvider = id;
        var p = PROVIDERS[id];
        providerBtns.forEach(function (b) {
          var on = b.dataset.provider === id;
          b.classList.toggle('border-black', on);
          b.classList.toggle('ring-2', on);
          b.classList.toggle('ring-black/10', on);
          b.classList.toggle('border-gray-200', !on);
          b.classList.toggle('ring-0', !on);
        });
        keyHint.textContent = p.hint;
        hideError();
      }

      providerBtns.forEach(function (b) {
        b.addEventListener('click', function () { selectProvider(b.dataset.provider); });
      });

      saveBtn.addEventListener('click', function () {
        hideError();
        var key = keyInput.value.trim();
        var provider = currentProvider;
        if (!provider) { showError('No provider selected', 'Pick OpenAI, Gemini, or Claude above.'); return; }
        var p = PROVIDERS[provider];
        if (!key) { showError('API key required', 'Paste a key from your ' + p.name + ' account.'); return; }
        var ok = p.keyPrefixes.some(function (pre) { return key.indexOf(pre) === 0; });
        if (key.length < 8 || !ok) { showError('Invalid API key', 'The key was rejected. ' + p.hint); return; }

        try {
          localStorage.setItem('vocallus_ai', JSON.stringify({
            provider: provider, model: p.defaultModel,
            key: key, configured: true
          }));
        } catch (e) {}

        setupCard.classList.add('hidden');
        previewCard.classList.remove('hidden');
      });

      document.getElementById('disconnect').addEventListener('click', function () {
        try { localStorage.removeItem('vocallus_ai'); } catch (e) {}
        setupCard.classList.remove('hidden');
        previewCard.classList.add('hidden');
        currentProvider = null;
        providerBtns.forEach(function (b) {
          b.classList.remove('border-black', 'ring-2', 'ring-black/10');
          b.classList.add('border-gray-200', 'ring-0');
        });
        keyInput.value = '';
      });

      /* Restore saved provider */
      try {
        var saved = JSON.parse(localStorage.getItem('vocallus_ai') || 'null');
        if (saved && saved.configured) {
          selectProvider(saved.provider);
          keyInput.value = saved.key || '';
          setupCard.classList.add('hidden');
          previewCard.classList.remove('hidden');
        }
      } catch (e) {}

      /* -------- Chat -------- */
      var chatLog = document.getElementById('chat-log');
      var chatInput = document.getElementById('chat-input');
      var chatSend = document.getElementById('chat-send');

      function getAgent() {
        try { return JSON.parse(localStorage.getItem('vocallus_agent') || 'null') || {}; }
        catch (e) { return {}; }
      }

      function pushBubble(role, text) {
        var wrap = document.createElement('div');
        wrap.className = role === 'user'
          ? 'flex items-start gap-3 justify-end'
          : 'flex items-start gap-3';
        wrap.innerHTML = role === 'user'
          ? '<div class="bg-black text-white rounded-2xl rounded-tr-sm px-4 py-3 max-w-[70%]"><p class="text-[14px] leading-[1.5]"></p></div>'
          : '<img src="../Images/logo.png" alt="" class="w-8 h-8 rounded-xl flex-shrink-0"><div class="bg-white rounded-2xl rounded-tl-sm border border-gray-100 px-4 py-3 max-w-[70%]"><p class="text-[14px] text-gray-800 leading-[1.5]"></p></div>';
        wrap.querySelector('p').textContent = text;
        chatLog.appendChild(wrap);
        chatLog.scrollTop = chatLog.scrollHeight;
        return wrap;
      }

      function askAI(userText) {
        var cfg = null;
        try { cfg = JSON.parse(localStorage.getItem('vocallus_ai') || 'null'); } catch (e) {}
        if (!cfg) return Promise.reject(new Error('no config'));
        var agent = getAgent();
        var sys = agent.prompt || 'You are Solana, a friendly AI receptionist. Keep replies short and helpful.';
        var name = agent.name || 'Solana';

        chatHistory.push({ role: 'user', content: userText });

        // Try our Netlify function first — it handles CORS and hides nothing
        // it shouldn't. Falls back to a direct call for providers that allow
        // browser origins (Gemini and Claude both do).
        var tryFn = fetch('/.netlify/functions/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            provider: cfg.provider, model: cfg.model, key: cfg.key,
            system: sys, name: name, messages: chatHistory
          })
        }).then(function (r) {
          if (!r.ok) throw new Error('fn ' + r.status);
          return r.json();
        }).then(function (j) { return j.reply; });

        return tryFn.catch(function () {
          return directCall(cfg, sys, name);
        }).catch(function () {
          return '(Demo reply) I would normally answer via ' + cfg.provider +
                 ' using model ' + cfg.model + '. Once this is deployed to Netlify, ' +
                 'the real response will come through.';
        });
      }

      function directCall(cfg, sys, name) {
        if (cfg.provider === 'gemini') {
          var url = 'https://generativelanguage.googleapis.com/v1beta/models/' +
                    cfg.model + ':generateContent?key=' + encodeURIComponent(cfg.key);
          return fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              systemInstruction: { parts: [{ text: sys }] },
              contents: chatHistory.map(function (m) {
                return { role: m.role === 'user' ? 'user' : 'model',
                         parts: [{ text: m.content }] };
              })
            })
          }).then(function (r) { return r.json(); })
            .then(function (j) {
              var t = j.candidates && j.candidates[0] &&
                      j.candidates[0].content &&
                      j.candidates[0].content.parts &&
                      j.candidates[0].content.parts[0].text;
              if (!t) throw new Error('no text');
              return t;
            });
        }
        if (cfg.provider === 'claude') {
          return fetch('https://api.anthropic.com/v1/messages', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'x-api-key': cfg.key,
              'anthropic-version': '2023-06-01',
              'anthropic-dangerous-direct-browser-access': 'true'
            },
            body: JSON.stringify({
              model: cfg.model, max_tokens: 512, system: sys,
              messages: chatHistory
            })
          }).then(function (r) { return r.json(); })
            .then(function (j) {
              var t = j.content && j.content[0] && j.content[0].text;
              if (!t) throw new Error('no text');
              return t;
            });
        }
        // OpenAI does not permit browser calls — the Netlify function handles it.
        return Promise.reject(new Error('openai requires function'));
      }

      function handleSend() {
        var text = (chatInput.value || '').trim();
        if (!text) return;
        chatInput.value = '';
        pushBubble('user', text);
        var thinking = pushBubble('assistant', '…');

        askAI(text).then(function (reply) {
          thinking.querySelector('p').textContent = reply;
          chatHistory.push({ role: 'assistant', content: reply });
        }).catch(function () {
          thinking.querySelector('p').textContent = 'Something went wrong.';
        });
      }

      chatSend.addEventListener('click', handleSend);
      chatInput.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') handleSend();
      });

      /* -------- Call / Text toggle -------- */
      var callView = document.getElementById('call-view');
      var textView = document.getElementById('text-view');
      document.querySelectorAll('.mode-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
          var mode = btn.dataset.mode;
          document.querySelectorAll('.mode-btn').forEach(function (b) {
            var on = b.dataset.mode === mode;
            b.classList.toggle('bg-white', on); b.classList.toggle('shadow-sm', on);
            b.classList.toggle('text-gray-900', on); b.classList.toggle('font-semibold', on);
            b.classList.toggle('text-gray-500', !on); b.classList.toggle('font-medium', !on);
          });
          callView.classList.toggle('hidden', mode !== 'call');
          textView.classList.toggle('hidden', mode !== 'text');
        });
      });

      /* -------- Sub-sidebar -------- */
      var nameInput = document.getElementById('agent-name');
      var promptArea = document.getElementById('system-prompt');
      var nameDisplay = document.getElementById('agent-name-display');

      try {
        var agent = JSON.parse(localStorage.getItem('vocallus_agent') || 'null');
        if (agent) {
          if (agent.name) { nameInput.value = agent.name; nameDisplay.textContent = agent.name; }
          if (agent.prompt) promptArea.value = agent.prompt;
        }
      } catch (e) {}

      nameInput.addEventListener('input', function () {
        nameDisplay.textContent = nameInput.value || 'Solana';
      });

      document.getElementById('save-prompt').addEventListener('click', function () {
        try {
          localStorage.setItem('vocallus_agent', JSON.stringify({
            name: nameInput.value.trim() || 'Solana',
            prompt: promptArea.value.trim()
          }));
        } catch (e) {}
        this.textContent = 'Saved';
        var self = this;
        setTimeout(function () { self.textContent = 'Save changes'; }, 1200);
      });

      var PRESETS = {
        voice: 'You are Solana, a warm and friendly AI receptionist. Greet callers by name when possible, use natural conversational language, and always confirm the reason for the call before wrapping up.',
        booking: 'You are Solana, a booking-focused AI receptionist. Capture the caller\\'s name, preferred date, preferred time, and reason for visit, then confirm the appointment slot back to them.',
        support: 'You are Solana, a helpful support agent. Answer common questions clearly and briefly. If something is outside your knowledge, offer to take a callback message.'
      };
      document.querySelectorAll('.preset-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
          promptArea.value = PRESETS[btn.dataset.preset] || '';
          promptArea.focus();
        });
      });

      document.getElementById('signout-btn').addEventListener('click', function () {
        try {
          localStorage.removeItem('vocallus_user');
          localStorage.removeItem('vocallus_ai');
          localStorage.removeItem('vocallus_agent');
        } catch (e) {}
        window.location.href = 'login.html';
      });

      if (window.lucide) lucide.createIcons();
    })();
  </script>
'''

def page_solana(_ctx):
    body = SOLANA_BODY_TPL.replace("{sidebar}", _render_sidebar("solana"))
    return "Solana", "Configure and test your Solana agent.", body, ""


# ---- history.html ----
HISTORY_BODY_TPL = '''{sidebar}
    <main class="flex-1 overflow-y-auto custom-scrollbar bg-white relative rounded-tl-3xl shadow-[-5px_0_15px_-3px_rgba(0,0,0,0.1)]">
        <div class="max-w-[1100px] mx-auto px-8 py-8">

            <div class="flex items-center justify-between mb-8 flex-wrap gap-4">
                <div>
                    <h1 class="text-[28px] font-semibold text-gray-900">History</h1>
                    <p class="text-gray-500 text-[14px] mt-0.5">Every call and text Solana has handled.</p>
                </div>
                <div class="flex bg-gray-100 rounded-full p-1">
                    <button data-filter="all" class="hist-filter px-5 py-2 rounded-full text-[14px] font-semibold bg-white shadow-sm text-gray-900">All</button>
                    <button data-filter="call" class="hist-filter px-5 py-2 rounded-full text-[14px] font-medium text-gray-500">Calls</button>
                    <button data-filter="text" class="hist-filter px-5 py-2 rounded-full text-[14px] font-medium text-gray-500">Texts</button>
                </div>
            </div>

            <div id="history-list" class="space-y-3"></div>
        </div>
    </main>'''
HISTORY_JS = '''
  <script>
    (function () {
      var EVENTS = [
        { id: 1, kind: 'call', caller: 'Maya R.', phone: '(415) 555-0128',
          time: '6 hours ago', duration: '2:47',
          preview: 'Reschedule her Thursday appointment to Friday at 10am.',
          tags: ['Appointment'] },
        { id: 2, kind: 'text', caller: 'Nina S.', phone: '(925) 555-0101',
          time: '5 hours ago', duration: '—',
          preview: 'Sent confirmation: "You\'re all set for tomorrow at 10. Reply C to cancel."',
          tags: ['Confirmation'] },
        { id: 3, kind: 'call', caller: 'Daniel K.', phone: '(510) 555-0177',
          time: '4 hours ago', duration: '0:22',
          preview: 'Hung up before greeting finished. Marked as missed.',
          tags: ['Missed'] },
        { id: 4, kind: 'text', caller: 'Marcus B.', phone: '(415) 555-0199',
          time: '3 hours ago', duration: '—',
          preview: 'Quote follow-up sent with pricing for the recurring plan.',
          tags: ['Quote'] },
        { id: 5, kind: 'call', caller: 'Patricia L.', phone: '(650) 555-0142',
          time: '2 hours ago', duration: '3:12',
          preview: 'Booked new consultation for Tuesday at 2:15pm.',
          tags: ['Booked'] },
        { id: 6, kind: 'call', caller: 'Unknown', phone: '(628) 555-0114',
          time: '1 hour ago', duration: '0:52',
          preview: 'Asked about emergency after-hours service. Callback queued.',
          tags: ['FAQ'] }
      ];

      var list = document.getElementById('history-list');
      var currentFilter = 'all';

      function render() {
        list.innerHTML = '';
        var filtered = EVENTS.filter(function (e) {
          return currentFilter === 'all' || e.kind === currentFilter;
        });

        if (!filtered.length) {
          list.innerHTML = ''
            + '<div class="py-20 text-center">'
            + '  <div class="w-14 h-14 mx-auto rounded-2xl bg-gray-100 flex items-center justify-center mb-4">'
            + '    <svg class="w-6 h-6 text-gray-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>'
            + '  </div>'
            + '  <p class="text-[16px] font-medium text-gray-700">Call history will appear here</p>'
            + '  <p class="text-[13.5px] text-gray-400 mt-1">Once Solana starts handling calls and texts, they\'ll show up in this list.</p>'
            + '</div>';
          return;
        }

        filtered.forEach(function (e) {
          var isCall = e.kind === 'call';
          var iconSvg = isCall
            ? '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path>'
            : '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>';
          var bg = isCall ? 'bg-black' : 'bg-gray-700';

          var row = document.createElement('div');
          row.className = 'rounded-2xl border border-gray-100 bg-white p-5 hover:shadow-sm transition';
          row.innerHTML = `
            <div class="flex items-start gap-4">
              <div class="w-10 h-10 rounded-xl ${bg} flex items-center justify-center flex-shrink-0">
                <svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${iconSvg}</svg>
              </div>
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2 flex-wrap">
                  <div class="font-semibold text-[15px] text-gray-900">${e.caller}</div>
                  <div class="text-[13px] text-gray-400">${e.phone}</div>
                  <div class="text-[12px] text-gray-400 ml-auto">${e.time}</div>
                </div>
                <p class="text-[14px] text-gray-700 mt-1.5 leading-[1.55]">${e.preview}</p>
                <div class="flex items-center gap-2 mt-3 flex-wrap">
                  ${e.tags.map(function (t) { return '<span class="bg-[#f2f2f2] text-gray-600 text-[12px] px-2.5 py-0.5 rounded-full font-medium">' + t + '</span>'; }).join('')}
                  ${isCall ? '<span class="text-[12px] text-gray-400 ml-1">' + e.duration + '</span>' : ''}
                </div>
              </div>
            </div>
          `;
          list.appendChild(row);
        });
      }

      document.querySelectorAll('.hist-filter').forEach(function (btn) {
        btn.addEventListener('click', function () {
          document.querySelectorAll('.hist-filter').forEach(function (b) {
            var on = b === btn;
            b.classList.toggle('bg-white', on);
            b.classList.toggle('shadow-sm', on);
            b.classList.toggle('text-gray-900', on);
            b.classList.toggle('font-semibold', on);
            b.classList.toggle('text-gray-500', !on);
            b.classList.toggle('font-medium', !on);
          });
          currentFilter = btn.dataset.filter;
          render();
        });
      });

      document.getElementById('signout-btn').addEventListener('click', function () {
        try { localStorage.removeItem('vocallus_user'); } catch (e) {}
        window.location.href = 'login.html';
      });

      render();
    })();
  </script>
'''

def page_history(_ctx):
    body = HISTORY_BODY_TPL.replace("{sidebar}", _render_sidebar("history"))
    return "History", "Every call and text Solana has handled.", body, ""


# ---- wrap render_page so solana / history use the dashboard shell ----
_prev_render_page_2__u3 = render_page

def render_page(path, builder):
    name = Path(path).name
    if name in ("solana.html", "history.html"):
        depth = len(Path(path).parts) - 1
        ctx = Ctx(depth)
        title, description, content, _main = builder(ctx)
        head = HEAD.substitute(
            title=title,
            description=description,
            css=SHARED_CSS,
            favicon=ctx.img(FAVICON_IMAGE),
        )
        extra = (SOLANA_JS + _PROVIDER_SELECT_JS) if name == "solana.html" else HISTORY_JS
        return DASHBOARD_SHELL.substitute(
            head=head,
            content=content,
            scripts=SHARED_JS + extra,
        )
    return _prev_render_page_2__u3(path, builder)


# ---- wrap ensure_images to also create the provider icons ----
_prev_ensure_images = ensure_images

def ensure_images():
    _prev_ensure_images()
    _generate_provider_icons()


def _generate_provider_icons():
    icons = [
        ("cha.png", (26, 26, 26),   (60, 60, 60),   "G", (255, 255, 255)),
        ("gem.png", (66, 133, 244), (155, 114, 203), "\u25c6", (255, 255, 255)),
        ("cla.png", (217, 119, 87), (191, 87, 62),   "C", (255, 255, 255)),
    ]
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("  [warn] Pillow missing; skipping provider icons")
        return

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    for filename, top, bottom, letter, letter_color in icons:
        path = IMAGES_DIR / filename
        if path.exists() and path.stat().st_size > 0:
            print(f"  [ok]   Images/{filename} (cached)")
            continue

        size = 128
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        grad = Image.new("RGBA", (size, size))
        gd = ImageDraw.Draw(grad)
        for y in range(size):
            t = y / (size - 1)
            color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,)
            gd.line([(0, y), (size, y)], fill=color)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, size-1, size-1], radius=int(size*0.24), fill=255)
        img.paste(grad, (0, 0), mask)
        d = ImageDraw.Draw(img)

        font = None
        for p in ("arial.ttf", "/System/Library/Fonts/Helvetica.ttc",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            try:
                font = ImageFont.truetype(p, int(size * 0.5))
                break
            except (OSError, IOError):
                pass
        if font is None:
            font = ImageFont.load_default()

        try:
            bbox = d.textbbox((0, 0), letter, font=font)
            w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
            d.text(((size-w)/2 - bbox[0], (size-h)/2 - bbox[1]), letter,
                   font=font, fill=letter_color)
        except Exception:
            r = size // 6
            d.ellipse([size//2 - r, size//2 - r, size//2 + r, size//2 + r],
                      fill=letter_color)
        img.save(path, "PNG", optimize=True)
        print(f"  [new]  Images/{filename}")


# ---- register the new pages ----
PAGES = [
    ("index.html",               page_index),
    ("Pages/products.html",      page_products),
    ("Pages/solutions.html",     page_solutions),
    ("Pages/pricing.html",       page_pricing),
    ("Pages/resources.html",     page_resources),
    ("Pages/login.html",         page_login),
    ("Pages/signup.html",        page_signup),
    ("Pages/talk-to-sales.html", page_talk_to_sales),
    ("Pages/dashboard.html",     page_dashboard),
    ("Pages/solana.html",        page_solana),
    ("Pages/history.html",       page_history),
]

# --- end edit.py: Solana page + History page + sidebar nav ---


# --- edit.py: bulletproof provider selection ---

_PROVIDER_SELECT_JS = '''
  <script>
    (function () {
      if (window.__vocallusProviderSelect) return;
      window.__vocallusProviderSelect = true;

      // Inject the CSS once. .selected is a plain class, so Tailwind
      // doesn't need to know about it — the browser applies it directly.
      var style = document.createElement('style');
      style.textContent =
        '.provider-card{position:relative;transition:border-color .15s ease,box-shadow .15s ease;}' +
        '.provider-card.selected{border-color:#111111 !important;box-shadow:0 0 0 3px rgba(17,17,17,.10) !important;}' +
        '.provider-card .selected-badge{display:none !important;}' +
        '.provider-card.selected .selected-badge{display:inline-flex !important;}';
      document.head.appendChild(style);

      // Event delegation in the capture phase, so nothing else can stop
      // the click before we see it.
      document.addEventListener('click', function (e) {
        var card = e.target && e.target.closest ? e.target.closest('.provider-card') : null;
        if (!card) return;
        var cards = document.querySelectorAll('.provider-card');
        for (var i = 0; i < cards.length; i++) {
          cards[i].classList.toggle('selected', cards[i] === card);
        }
      }, true);

      // If a provider was already saved, mark it selected on load.
      try {
        var saved = JSON.parse(localStorage.getItem('vocallus_ai') || 'null');
        if (saved && saved.provider) {
          var match = document.querySelector('.provider-card[data-provider="' + saved.provider + '"]');
          if (match) match.classList.add('selected');
        }
      } catch (e) {}
    })();
  </script>
'''


import re

# --- edit.py: Firebase v10 + Calendar + Pricing ---

FIREBASE_SCRIPT = '''
  <!-- Firebase v10 modular SDK + helpers -->
  <script type="module">
    import { initializeApp } from 'https://www.gstatic.com/firebasejs/10.12.0/firebase-app.js';
    import {
      getAuth, onAuthStateChanged, signInWithPopup, GoogleAuthProvider,
      signInWithEmailAndPassword, createUserWithEmailAndPassword,
      signOut, updateProfile, sendPasswordResetEmail
    } from 'https://www.gstatic.com/firebasejs/10.12.0/firebase-auth.js';
    import {
      getFirestore, doc, getDoc, setDoc, updateDoc, deleteDoc,
      collection, onSnapshot, addDoc, query, where, orderBy, serverTimestamp
    } from 'https://www.gstatic.com/firebasejs/10.12.0/firebase-firestore.js';

    const firebaseConfig = {
      apiKey: "AIzaSyBqMft1lyqV3C1iD8V_X941fnQhHJXOOfU",
      authDomain: "vocallus-aa81e.firebaseapp.com",
      projectId: "vocallus-aa81e",
      storageBucket: "vocallus-aa81e.firebasestorage.app",
      messagingSenderId: "997486177218",
      appId: "1:997486177218:web:7c4741dbd450549140845b",
      measurementId: "G-XXWMQ90D50"
    };

    const app  = initializeApp(firebaseConfig);
    const auth = getAuth(app);
    const db   = getFirestore(app);

    window.__fb = {
      app, auth, db,
      onAuthStateChanged, signInWithPopup, GoogleAuthProvider,
      signInWithEmailAndPassword, createUserWithEmailAndPassword,
      signOut, updateProfile, sendPasswordResetEmail,
      doc, getDoc, setDoc, updateDoc, deleteDoc,
      collection, onSnapshot, addDoc, query, where, orderBy, serverTimestamp
    };

    window.dispatchEvent(new Event('firebase-ready'));
  </script>
  <script>
    // Tiny helper every page script uses to wait for the module above.
    window.whenFirebase = function (cb) {
      if (window.__fb) return cb(window.__fb);
      window.addEventListener('firebase-ready', function () { cb(window.__fb); }, { once: true });
    };
    // Auth guards
    window.requireAuth = function () {
      window.whenFirebase(function (fb) {
        fb.onAuthStateChanged(fb.auth, function (user) {
          if (!user) { window.location.replace('login.html'); }
        });
      });
    };
    window.redirectIfAuthed = function (dest) {
      window.whenFirebase(function (fb) {
        fb.onAuthStateChanged(fb.auth, function (user) {
          if (user) { window.location.replace(dest || 'dashboard.html'); }
        });
      });
    };
  </script>
'''

# ---------- render_page: inject Firebase into every page ----------
_prev_render_page_1__u2 = render_page

def render_page(path, builder):
    html = _prev_render_page_1__u2(path, builder)
    if "<!-- Firebase v10 modular SDK" not in html and "</head>" in html:
        html = html.replace("</head>", FIREBASE_SCRIPT + "\n</head>", 1)
    return html


# ---------- header: signed-in Dashboard button ----------
_prev_render_header_2__u4 = render_header

def render_header(ctx, current_page=""):
    html = _prev_render_header_2__u4(ctx, current_page)
    # Add a script that flips "Sign in"/"Try for free" to "Dashboard" when authed.
    swap = '''
    <script>
      window.whenFirebase && window.whenFirebase(function (fb) {
        fb.onAuthStateChanged(fb.auth, function (user) {
          var login  = document.querySelector('a[href$="login.html"].px-2');
          var signup = document.querySelector('a[href$="signup.html"].btn-primary, a[href$="signup.html"][class*="btn-primary"]');
          if (user) {
            if (login)  login.style.display = 'none';
            if (signup) {
              signup.textContent = 'Dashboard';
              signup.setAttribute('href', 'Pages/dashboard.html');
            }
          }
        });
      });
    </script>'''
    if "</header>" in html and "whenFirebase && window.whenFirebase" not in html:
        html = html.replace("</header>", swap + "\n</header>", 1)
    return html


# ---------- shared default system prompt ----------
DEFAULT_PROMPT = (
    "You are Solana, a friendly AI receptionist. Keep replies short and "
    "helpful. Greet the caller warmly, capture their name and reason for "
    "calling, and confirm any appointment back to them."
)


# ---------- login page ----------
LOGIN_BODY = '''
      <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-16 lg:py-24 w-full">
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-16 items-center">
          <div class="lg:col-span-6 flex flex-col justify-center">
            <span class="inline-flex self-start items-center rounded-full bg-[#111111] border border-[#111111] px-3.5 py-1.5 text-[13px] font-semibold text-white">Welcome back</span>
            <h1 class="mt-5 text-4xl sm:text-5xl lg:text-[52px] font-bold leading-[1.08] tracking-[-0.035em] text-[#111111]">Sign in to Vocallus</h1>
            <p class="mt-6 text-[17px] sm:text-[18px] leading-[1.58] text-[#55565B] max-w-[520px]">Pick up right where you left off.</p>
          </div>
          <div class="lg:col-span-6 flex justify-center lg:justify-end">
            <div class="w-full max-w-[460px] rounded-3xl border border-neutral-100 bg-white p-8 sm:p-10 shadow-sm">
              <button type="button" id="google-signin" class="w-full inline-flex items-center justify-center gap-2.5 rounded-xl border border-neutral-200 bg-white px-6 py-3.5 font-bold text-[16px] text-neutral-800 shadow-xs hover:bg-neutral-50 transition mb-5">
                <img src="../Images/gicon.png" alt="" class="h-5 w-5">
                Sign in with Google
              </button>
              <div class="flex items-center gap-3 mb-5">
                <div class="flex-1 h-px bg-neutral-200"></div>
                <span class="text-[12px] font-semibold text-neutral-400 uppercase tracking-wider">or</span>
                <div class="flex-1 h-px bg-neutral-200"></div>
              </div>
              <form id="login-form" class="space-y-5" novalidate>
                <label class="block">
                  <span class="block text-[13.5px] font-semibold text-[#111111] mb-1.5">Email</span>
                  <input type="email" name="email" placeholder="you@company.com" required autocomplete="email" class="w-full rounded-xl border border-neutral-200 bg-white px-4 py-3 text-[15px] outline-none focus:border-neutral-500 focus:ring-4 focus:ring-neutral-100">
                </label>
                <label class="block">
                  <span class="block text-[13.5px] font-semibold text-[#111111] mb-1.5">Password</span>
                  <input type="password" name="password" placeholder="********" required autocomplete="current-password" class="w-full rounded-xl border border-neutral-200 bg-white px-4 py-3 text-[15px] outline-none focus:border-neutral-500 focus:ring-4 focus:ring-neutral-100">
                </label>
                <div id="login-error" class="hidden rounded-xl bg-red-50 border border-red-200 p-3.5 text-[13.5px] text-red-700"></div>
                <button type="submit" class="btn-primary w-full inline-flex items-center justify-center px-6 py-3.5 rounded-xl font-bold text-[16px] shadow-sm">Sign in</button>
              </form>
              <p class="mt-6 text-center text-[13.5px] text-neutral-500">
                New to Vocallus? <a href="signup.html" class="font-semibold text-[#111111] hover:underline">Try for free</a>
              </p>
            </div>
          </div>
        </div>
      </div>
'''

LOGIN_JS = '''
  <script>
    window.redirectIfAuthed && window.redirectIfAuthed('dashboard.html');
    window.whenFirebase && window.whenFirebase(function (fb) {
      var errEl = document.getElementById('login-error');
      function showErr(msg) { errEl.textContent = msg; errEl.classList.remove('hidden'); }
      function hideErr() { errEl.classList.add('hidden'); }

      document.getElementById('google-signin').addEventListener('click', function () {
        hideErr();
        var provider = new fb.GoogleAuthProvider();
        fb.signInWithPopup(fb.auth, provider)
          .then(function () { window.location.href = 'dashboard.html'; })
          .catch(function (e) { showErr(e.message || String(e)); });
      });

      document.getElementById('login-form').addEventListener('submit', function (e) {
        e.preventDefault();
        hideErr();
        var email = this.email.value.trim();
        var pw = this.password.value;
        fb.signInWithEmailAndPassword(fb.auth, email, pw)
          .then(function () { window.location.href = 'dashboard.html'; })
          .catch(function (e) { showErr(e.message || String(e)); });
      });
    });
  </script>
'''

def page_login(ctx):
    return "Sign in", "Sign in to your Vocallus inbox.", LOGIN_BODY, ""


# ---------- signup page ----------
SIGNUP_BODY = '''
      <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-16 lg:py-24 w-full">
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-16 items-center">
          <div class="lg:col-span-6 flex flex-col justify-center">
            <span class="inline-flex self-start items-center rounded-full bg-[#111111] border border-[#111111] px-3.5 py-1.5 text-[13px] font-semibold text-white">Free demo</span>
            <h1 class="mt-5 text-4xl sm:text-5xl lg:text-[52px] font-bold leading-[1.08] tracking-[-0.035em] text-[#111111]">Try Vocallus free</h1>
            <p class="mt-6 text-[17px] sm:text-[18px] leading-[1.58] text-[#55565B] max-w-[520px]">Set up Solana in minutes.</p>
          </div>
          <div class="lg:col-span-6 flex justify-center lg:justify-end">
            <div class="w-full max-w-[460px] rounded-3xl border border-neutral-100 bg-white p-8 sm:p-10 shadow-sm">
              <button type="button" id="google-signup" class="w-full inline-flex items-center justify-center gap-2.5 rounded-xl border border-neutral-200 bg-white px-6 py-3.5 font-bold text-[16px] text-neutral-800 shadow-xs hover:bg-neutral-50 transition mb-5">
                <img src="../Images/gicon.png" alt="" class="h-5 w-5">
                Sign up with Google
              </button>
              <div class="flex items-center gap-3 mb-5">
                <div class="flex-1 h-px bg-neutral-200"></div>
                <span class="text-[12px] font-semibold text-neutral-400 uppercase tracking-wider">or</span>
                <div class="flex-1 h-px bg-neutral-200"></div>
              </div>
              <form id="signup-form" class="space-y-5" novalidate>
                <label class="block">
                  <span class="block text-[13.5px] font-semibold text-[#111111] mb-1.5">Full name</span>
                  <input type="text" name="name" placeholder="Jordan Rivera" required autocomplete="name" class="w-full rounded-xl border border-neutral-200 bg-white px-4 py-3 text-[15px] outline-none focus:border-neutral-500 focus:ring-4 focus:ring-neutral-100">
                </label>
                <label class="block">
                  <span class="block text-[13.5px] font-semibold text-[#111111] mb-1.5">Email</span>
                  <input type="email" name="email" placeholder="you@company.com" required autocomplete="email" class="w-full rounded-xl border border-neutral-200 bg-white px-4 py-3 text-[15px] outline-none focus:border-neutral-500 focus:ring-4 focus:ring-neutral-100">
                </label>
                <label class="block">
                  <span class="block text-[13.5px] font-semibold text-[#111111] mb-1.5">Company</span>
                  <input type="text" name="company" placeholder="Acme Services" required autocomplete="organization" class="w-full rounded-xl border border-neutral-200 bg-white px-4 py-3 text-[15px] outline-none focus:border-neutral-500 focus:ring-4 focus:ring-neutral-100">
                </label>
                <label class="block">
                  <span class="block text-[13.5px] font-semibold text-[#111111] mb-1.5">Password</span>
                  <input type="password" name="password" placeholder="At least 6 characters" required minlength="6" autocomplete="new-password" class="w-full rounded-xl border border-neutral-200 bg-white px-4 py-3 text-[15px] outline-none focus:border-neutral-500 focus:ring-4 focus:ring-neutral-100">
                </label>
                <div id="signup-error" class="hidden rounded-xl bg-red-50 border border-red-200 p-3.5 text-[13.5px] text-red-700"></div>
                <button type="submit" class="btn-primary w-full inline-flex items-center justify-center px-6 py-3.5 rounded-xl font-bold text-[16px] shadow-sm">Create my account</button>
              </form>
              <p class="mt-6 text-center text-[13.5px] text-neutral-500">
                Already have an account? <a href="login.html" class="font-semibold text-[#111111] hover:underline">Sign in</a>
              </p>
            </div>
          </div>
        </div>
      </div>
'''

SIGNUP_JS = '''
  <script>
    window.redirectIfAuthed && window.redirectIfAuthed('dashboard.html');
    window.whenFirebase && window.whenFirebase(function (fb) {
      var errEl = document.getElementById('signup-error');
      function showErr(m) { errEl.textContent = m; errEl.classList.remove('hidden'); }
      function hideErr() { errEl.classList.add('hidden'); }

      function ensureUserDoc(user, extra) {
        var ref = fb.doc(fb.db, 'users', user.uid);
        return fb.getDoc(ref).then(function (snap) {
          if (!snap.exists()) {
            var data = Object.assign({
              name: (extra && extra.name) || user.displayName || '',
              email: user.email || '',
              company: (extra && extra.company) || '',
              plan: 'none',
              agentName: 'Solana',
              systemPrompt: 'You are Solana, a friendly AI receptionist. Keep replies short and helpful. Greet the caller warmly, capture their name and reason for calling, and confirm any appointment back to them.',
              createdAt: fb.serverTimestamp()
            }, {});
            return fb.setDoc(ref, data);
          }
          return Promise.resolve();
        });
      }

      document.getElementById('google-signup').addEventListener('click', function () {
        hideErr();
        var provider = new fb.GoogleAuthProvider();
        fb.signInWithPopup(fb.auth, provider)
          .then(function (res) { return ensureUserDoc(res.user); })
          .then(function () { window.location.href = 'dashboard.html'; })
          .catch(function (e) { showErr(e.message || String(e)); });
      });

      document.getElementById('signup-form').addEventListener('submit', function (e) {
        e.preventDefault();
        hideErr();
        var name = this.name.value.trim();
        var email = this.email.value.trim();
        var company = this.company.value.trim();
        var pw = this.password.value;
        if (pw.length < 6) { showErr('Password must be at least 6 characters.'); return; }

        fb.createUserWithEmailAndPassword(fb.auth, email, pw)
          .then(function (cred) {
            return fb.updateProfile(cred.user, { displayName: name })
              .then(function () { return ensureUserDoc(cred.user, { name: name, company: company }); });
          })
          .then(function () { window.location.href = 'dashboard.html'; })
          .catch(function (e) { showErr(e.message || String(e)); });
      });
    });
  </script>
'''

def page_signup(ctx):
    return "Sign up", "Try Vocallus free.", SIGNUP_BODY, ""


# ---------- Solana page (working chat, Firestore) ----------
SOLANA_BODY_TPL_NEW = '''{sidebar}
    <aside class="w-[320px] bg-[#f9fafb] border-r border-gray-200 flex flex-col flex-shrink-0">
        <div class="p-5 border-b border-gray-200">
            <div class="flex items-center gap-3 mb-2">
                <img src="../Images/logo.png" alt="" class="w-11 h-11 rounded-2xl">
                <div class="flex-1">
                    <div class="font-semibold text-[15px] text-gray-900" id="agent-name-display">Solana</div>
                    <div class="text-[12px] text-gray-500">AI receptionist</div>
                </div>
            </div>
        </div>
        <div class="flex-1 overflow-y-auto custom-scrollbar p-5 space-y-6">
            <div>
                <label class="block text-[12px] font-semibold uppercase tracking-wide text-gray-500 mb-2">Agent name</label>
                <input id="agent-name" type="text" placeholder="Solana" class="w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-gray-400 bg-white">
            </div>
            <div>
                <label class="block text-[12px] font-semibold uppercase tracking-wide text-gray-500 mb-2">System prompt</label>
                <p class="text-[12px] text-gray-400 mb-2">How your agent should greet and respond.</p>
                <textarea id="system-prompt" rows="11" placeholder="You are Solana..." class="w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[13.5px] leading-[1.6] focus:outline-none focus:border-gray-400 bg-white resize-none"></textarea>
            </div>
            <button id="save-prompt" class="w-full btn-primary rounded-xl py-3 font-semibold text-[14px]">Save changes</button>
        </div>
    </aside>

    <main class="flex-1 overflow-y-auto custom-scrollbar bg-white relative rounded-tl-3xl border-l border-gray-200">
        <div class="max-w-[1100px] mx-auto px-8 py-8">
            <div class="flex items-center justify-between mb-8 flex-wrap gap-4">
                <div>
                    <h1 class="text-[26px] font-semibold text-gray-900">Test your Solana</h1>
                    <p class="text-gray-500 text-[14px] mt-0.5">Try your agent before connecting a phone number.</p>
                </div>
                <div class="flex bg-gray-100 rounded-full p-1">
                    <button data-mode="call" class="mode-btn px-5 py-2 rounded-full text-[14px] font-semibold bg-white shadow-sm text-gray-900">Call</button>
                    <button data-mode="text" class="mode-btn px-5 py-2 rounded-full text-[14px] font-medium text-gray-500">Text</button>
                </div>
            </div>

            <div id="api-setup" class="rounded-3xl border border-gray-100 p-7 mb-8 bg-[#f9fafb]">
                <div class="mb-6">
                    <h2 class="text-[18px] font-semibold text-gray-900">Connect an AI provider</h2>
                    <p class="text-[14px] text-gray-500 mt-1">Gemini is required for phone calls.</p>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-6" id="provider-grid">
                    <button data-provider="openai" class="provider-card rounded-2xl border-2 border-gray-200 bg-white p-4 hover:border-gray-300 transition text-left">
                        <img src="../Images/cha.png" alt="" class="w-8 h-8 rounded-lg mb-3">
                        <div class="text-[14px] font-semibold text-gray-900">OpenAI</div>
                        <div class="text-[12px] text-gray-500 mt-0.5">GPT models</div>
                    </button>
                    <button data-provider="gemini" class="provider-card rounded-2xl border-2 border-gray-200 bg-white p-4 hover:border-gray-300 transition text-left">
                        <img src="../Images/gem.png" alt="" class="w-8 h-8 rounded-lg mb-3">
                        <div class="text-[14px] font-semibold text-gray-900">Gemini <span class="ml-1 text-[10px] font-bold uppercase tracking-wider text-gray-500">Required for phone calls</span></div>
                        <div class="text-[12px] text-gray-500 mt-0.5">Google models</div>
                    </button>
                    <button data-provider="claude" class="provider-card rounded-2xl border-2 border-gray-200 bg-white p-4 hover:border-gray-300 transition text-left">
                        <img src="../Images/cla.png" alt="" class="w-8 h-8 rounded-lg mb-3">
                        <div class="text-[14px] font-semibold text-gray-900">Claude</div>
                        <div class="text-[12px] text-gray-500 mt-0.5">Anthropic models</div>
                    </button>
                </div>

                <div class="mb-5">
                    <label class="block text-[13px] font-semibold text-gray-700 mb-2">API key</label>
                    <input id="api-key" type="password" placeholder="Paste your API key" class="w-full rounded-xl border border-gray-200 px-3.5 py-3 text-[14px] focus:outline-none focus:border-gray-400 bg-white">
                    <p id="key-hint" class="text-[12px] text-gray-400 mt-1.5">Pick a provider to see the expected key format.</p>
                    <div id="key-saved" class="hidden mt-3 flex items-center justify-between rounded-xl bg-white border border-gray-200 px-4 py-3">
                        <div>
                            <div class="text-[12px] font-semibold text-gray-500 uppercase tracking-wide">Saved key</div>
                            <div id="key-masked" class="text-[14px] font-mono text-gray-900 mt-0.5">----</div>
                        </div>
                        <button id="key-replace" class="text-[13px] font-semibold text-gray-700 underline hover:text-black">Replace key</button>
                    </div>
                </div>

                <div id="api-error" class="hidden rounded-xl bg-red-50 border border-red-200 p-4 mb-5">
                    <div class="flex items-start gap-3">
                        <svg class="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
                        <div>
                            <div id="api-error-title" class="text-[14px] font-semibold text-red-800">Error</div>
                            <div id="api-error-msg" class="text-[13px] text-red-700 mt-1"></div>
                        </div>
                    </div>
                </div>

                <button id="save-key" class="btn-primary px-6 py-3 rounded-xl font-semibold text-[14px]">Save and continue</button>
            </div>

            <div class="rounded-2xl border border-gray-100 bg-[#f9fafb] p-5 mb-8">
                <div class="text-[12px] font-semibold uppercase tracking-wide text-gray-500 mb-1">Your Solana number</div>
                <div id="solana-number" class="text-[16px] font-semibold text-gray-900">Loading&hellip;</div>
            </div>

            <div id="chat-preview" class="rounded-3xl border border-gray-100 bg-[#f9fafb] p-7">
                <div id="call-view">
                    <div class="text-center py-10">
                        <img src="../Images/logo.png" alt="" class="w-20 h-20 mx-auto rounded-3xl mb-4">
                        <div class="text-[22px] font-semibold text-gray-900">Test call</div>
                        <div class="text-[14px] text-gray-500 mt-1.5">Phone calls launch after you subscribe.</div>
                        <button id="start-call" class="mt-8 btn-primary inline-flex items-center gap-2 px-7 py-3.5 rounded-xl font-semibold text-[14px]">
                            Start test call
                        </button>
                    </div>
                </div>
                <div id="text-view" class="hidden">
                    <div class="space-y-4 mb-6" id="chat-log"></div>
                    <div class="flex items-center gap-3">
                        <input id="chat-input" type="text" placeholder="Type a message to test your Solana" class="flex-1 rounded-xl border border-gray-200 px-4 py-3 text-[14px] focus:outline-none focus:border-gray-400">
                        <button id="chat-send" class="btn-primary px-5 py-3 rounded-xl font-semibold text-[14px]">Send</button>
                    </div>
                </div>
            </div>
        </div>
    </main>'''


SOLANA_JS = '''
  <script>
    window.requireAuth && window.requireAuth();
    window.whenFirebase && window.whenFirebase(function (fb) {
      var PROVIDERS = {
        openai: { name:'OpenAI', keyPrefixes:['sk-'], hint:'OpenAI keys start with "sk-".' },
        gemini: { name:'Gemini', keyPrefixes:['AIza','AQ.'], hint:'Gemini keys start with "AIza" or "AQ.".' },
        claude: { name:'Claude', keyPrefixes:['sk-ant-'], hint:'Claude keys start with "sk-ant-".' }
      };
      var uid = null, currentProvider = null;
      var $ = function (id) { return document.getElementById(id); };

      var providerBtns = document.querySelectorAll('.provider-card');
      var keyInput = $('api-key'), keyHint = $('key-hint');
      var errBox = $('api-error'), errTitle = $('api-error-title'), errMsg = $('api-error-msg');
      var setupCard = $('api-setup'), preview = $('chat-preview');
      var savedBox = $('key-saved'), masked = $('key-masked'), replaceBtn = $('key-replace');

      function showErr(t, m) { errTitle.textContent = t; errMsg.textContent = m; errBox.classList.remove('hidden'); }
      function hideErr() { errBox.classList.add('hidden'); }
      function maskKey(k) { return k.slice(0,4) + '••••••' + k.slice(-4); }

      function selectProvider(id) {
        currentProvider = id;
        var p = PROVIDERS[id];
        providerBtns.forEach(function (b) {
          var on = b.dataset.provider === id;
          b.classList.toggle('border-black', on);
          b.classList.toggle('ring-2', on);
          b.classList.toggle('ring-black/10', on);
          b.classList.toggle('border-gray-200', !on);
        });
        keyHint.textContent = p.hint;
        hideErr();
      }

      providerBtns.forEach(function (b) {
        b.addEventListener('click', function () { selectProvider(b.dataset.provider); });
      });

      function loadUser() {
        return fb.getDoc(fb.doc(fb.db, 'users', uid)).then(function (snap) {
          if (!snap.exists()) return;
          var d = snap.data();
          if (d.agentName) { $('agent-name').value = d.agentName; $('agent-name-display').textContent = d.agentName; }
          if (d.systemPrompt) $('system-prompt').value = d.systemPrompt;
          $('solana-number').textContent = d.phoneNumber || 'No number yet — one is assigned after you subscribe.';
        });
      }
      function loadKey() {
        return fb.getDoc(fb.doc(fb.db, 'users', uid, 'private', 'ai')).then(function (snap) {
          if (!snap.exists()) return;
          var d = snap.data();
          if (d && d.provider) {
            selectProvider(d.provider);
            keyInput.value = '';
            masked.textContent = maskKey(d.apiKey || '');
            savedBox.classList.remove('hidden');
            keyInput.style.display = 'none';
          }
        });
      }

      fb.onAuthStateChanged(fb.auth, function (user) {
        if (!user) return;
        uid = user.uid;
        loadUser();
        loadKey();
      });

      $('save-prompt').addEventListener('click', function () {
        if (!uid) return;
        var btn = this; btn.textContent = 'Saving…';
        fb.updateDoc(fb.doc(fb.db, 'users', uid), {
          agentName: $('agent-name').value.trim() || 'Solana',
          systemPrompt: $('system-prompt').value.trim()
        }).then(function () {
          btn.textContent = 'Saved';
          setTimeout(function () { btn.textContent = 'Save changes'; }, 1200);
        }).catch(function (e) { btn.textContent = 'Save changes'; showErr('Save failed', e.message); });
      });

      $('agent-name').addEventListener('input', function () {
        $('agent-name-display').textContent = this.value || 'Solana';
      });

      $('save-key').addEventListener('click', function () {
        hideErr();
        if (!uid) { showErr('Not signed in', 'Please sign in again.'); return; }
        var key = keyInput.value.trim();
        if (!currentProvider) { showErr('No provider selected', 'Pick a provider above.'); return; }
        var p = PROVIDERS[currentProvider];
        var ok = p.keyPrefixes.some(function (pre) { return key.indexOf(pre) === 0; });
        if (key.length < 8 || !ok) { showErr('Invalid API key', p.hint); return; }
        var model = currentProvider === 'gemini' ? 'gemini-2.5-flash'
                  : currentProvider === 'openai' ? 'gpt-4o-mini'
                  : 'claude-3-5-haiku-20241022';
        fb.setDoc(fb.doc(fb.db, 'users', uid, 'private', 'ai'), {
          provider: currentProvider, apiKey: key, model: model
        }).then(function () {
          masked.textContent = maskKey(key);
          savedBox.classList.remove('hidden');
          keyInput.value = '';
          keyInput.style.display = 'none';
        }).catch(function (e) { showErr('Could not save key', e.message); });
      });

      replaceBtn.addEventListener('click', function () {
        savedBox.classList.add('hidden');
        keyInput.style.display = '';
        keyInput.focus();
      });

      /* ---- Text chat ---- */
      var chatLog = $('chat-log'), chatInput = $('chat-input'), chatSend = $('chat-send');
      var history = [];

      function bubble(role, text) {
        var el = document.createElement('div');
        el.className = role === 'user' ? 'flex justify-end' : 'flex items-start gap-3';
        el.innerHTML = role === 'user'
          ? '<div class="bg-black text-white rounded-2xl rounded-tr-sm px-4 py-3 max-w-[70%]"><p class="text-[14px] leading-[1.5]"></p></div>'
          : '<img src="../Images/logo.png" alt="" class="w-8 h-8 rounded-xl flex-shrink-0"><div class="bg-white rounded-2xl rounded-tl-sm border border-gray-100 px-4 py-3 max-w-[70%]"><p class="text-[14px] text-gray-800 leading-[1.5]"></p></div>';
        el.querySelector('p').textContent = text;
        chatLog.appendChild(el);
        chatLog.scrollTop = chatLog.scrollHeight;
        return el;
      }

      function send() {
        var text = (chatInput.value || '').trim();
        if (!text || !uid) return;
        chatInput.value = '';
        bubble('user', text);
        var thinking = bubble('assistant', '…');
        history.push({ role: 'user', content: text });

        var keySnap, promptVal, agentName;
        Promise.all([
          fb.getDoc(fb.doc(fb.db, 'users', uid, 'private', 'ai')),
          fb.getDoc(fb.doc(fb.db, 'users', uid))
        ]).then(function (arr) {
          var keyDoc = arr[0], userDoc = arr[1];
          if (!keyDoc.exists()) throw new Error('No API key saved. Add one above.');
          var kd = keyDoc.data();
          if (kd.provider !== 'gemini') throw new Error('Text test only works with Gemini. Save a Gemini key.');
          var ud = userDoc.exists() ? userDoc.data() : {};
          promptVal = ud.systemPrompt || 'You are Solana, a friendly AI receptionist.';
          agentName = ud.agentName || 'Solana';

          var url = 'https://generativelanguage.googleapis.com/v1beta/models/' +
                    (kd.model || 'gemini-2.5-flash') + ':generateContent?key=' +
                    encodeURIComponent(kd.apiKey);

          var body = {
            systemInstruction: { parts: [{ text: promptVal }] },
            contents: history.map(function (m) {
              return { role: m.role === 'user' ? 'user' : 'model', parts: [{ text: m.content }] };
            })
          };
          return fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
          }).then(function (r) { return r.json(); });
        }).then(function (j) {
          var t = j.candidates && j.candidates[0] && j.candidates[0].content
               && j.candidates[0].content.parts && j.candidates[0].content.parts[0].text;
          if (!t) throw new Error((j.error && j.error.message) || 'No reply from Gemini.');
          thinking.querySelector('p').textContent = t;
          history.push({ role: 'assistant', content: t });
        }).catch(function (e) {
          thinking.querySelector('p').textContent = 'Error: ' + (e.message || e);
        });
      }
      chatSend.addEventListener('click', send);
      chatInput.addEventListener('keydown', function (e) { if (e.key === 'Enter') send(); });

      /* ---- Call / Text toggle ---- */
      document.querySelectorAll('.mode-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
          var mode = btn.dataset.mode;
          document.querySelectorAll('.mode-btn').forEach(function (b) {
            var on = b.dataset.mode === mode;
            b.classList.toggle('bg-white', on); b.classList.toggle('shadow-sm', on);
            b.classList.toggle('text-gray-900', on); b.classList.toggle('font-semibold', on);
            b.classList.toggle('text-gray-500', !on); b.classList.toggle('font-medium', !on);
          });
          $('call-view').classList.toggle('hidden', mode !== 'call');
          $('text-view').classList.toggle('hidden', mode !== 'text');
        });
      });

      /* ---- Sign out ---- */
      var so = document.getElementById('signout-btn');
      if (so) so.addEventListener('click', function () {
        fb.signOut(fb.auth).then(function () { window.location.href = 'login.html'; });
      });
    });
  </script>
'''

def page_solana(_ctx):
    body = SOLANA_BODY_TPL_NEW.replace("{sidebar}", _render_sidebar("solana"))
    return "Solana", "Configure and test your Solana agent.", body, ""


# ---------- Calendar page ----------
CALENDAR_BODY = '''{sidebar}
    <main class="flex-1 overflow-y-auto custom-scrollbar bg-white relative rounded-tl-3xl border-l border-gray-200">
        <div class="max-w-[1200px] mx-auto px-8 py-8">
            <div class="flex items-center justify-between mb-6 flex-wrap gap-4">
                <div>
                    <h1 class="text-[26px] font-semibold text-gray-900">Calendar</h1>
                    <p class="text-gray-500 text-[14px] mt-0.5">Bookings from Solana and manual appointments.</p>
                </div>
                <div class="flex items-center gap-2">
                    <button id="prev-week" class="px-3.5 py-2 rounded-lg border border-gray-200 text-[13.5px] font-medium hover:bg-gray-50">Prev</button>
                    <button id="today-btn" class="px-3.5 py-2 rounded-lg border border-gray-200 text-[13.5px] font-medium hover:bg-gray-50">Today</button>
                    <button id="next-week" class="px-3.5 py-2 rounded-lg border border-gray-200 text-[13.5px] font-medium hover:bg-gray-50">Next</button>
                </div>
            </div>

            <div class="flex items-center gap-2 mb-6">
                <button data-view="week" class="view-btn px-4 py-2 rounded-lg text-[13.5px] font-semibold bg-black text-white">Week</button>
                <button data-view="list" class="view-btn px-4 py-2 rounded-lg text-[13.5px] font-medium border border-gray-200">Upcoming</button>
                <div id="week-label" class="ml-auto text-[14px] font-medium text-gray-700"></div>
            </div>

            <div id="week-view">
                <div class="overflow-x-auto rounded-2xl border border-gray-100">
                    <table class="w-full min-w-[900px] table-fixed border-collapse">
                        <thead><tr id="cal-head" class="bg-[#f9fafb]"></tr></thead>
                        <tbody id="cal-body"></tbody>
                    </table>
                </div>
            </div>

            <div id="list-view" class="hidden">
                <div id="upcoming-list" class="space-y-3"></div>
            </div>

            <div class="mt-8 rounded-2xl border border-gray-100 bg-[#f9fafb] p-6">
                <div class="flex items-center justify-between mb-4">
                    <h2 class="text-[16px] font-semibold text-gray-900">Business hours</h2>
                    <div class="text-[13px] text-gray-500">Slot length: <span id="slot-length">30</span> min</div>
                </div>
                <div id="hours-grid" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3"></div>
                <button id="save-hours" class="mt-4 btn-primary px-5 py-2.5 rounded-xl font-semibold text-[13.5px]">Save hours</button>
            </div>
        </div>
    </main>

    <div id="modal" class="hidden fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
        <div class="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl">
            <div class="flex items-center justify-between mb-4">
                <h3 id="modal-title" class="text-[18px] font-semibold text-gray-900">New appointment</h3>
                <button id="modal-close" class="text-gray-400 hover:text-gray-700 text-xl leading-none">×</button>
            </div>
            <form id="appt-form" class="space-y-4">
                <label class="block">
                    <span class="block text-[13px] font-semibold text-gray-700 mb-1">Title</span>
                    <input name="title" required class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[14px]">
                </label>
                <label class="block">
                    <span class="block text-[13px] font-semibold text-gray-700 mb-1">Customer name</span>
                    <input name="customerName" class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[14px]">
                </label>
                <label class="block">
                    <span class="block text-[13px] font-semibold text-gray-700 mb-1">Customer phone</span>
                    <input name="customerPhone" class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[14px]">
                </label>
                <div class="grid grid-cols-2 gap-3">
                    <label class="block">
                        <span class="block text-[13px] font-semibold text-gray-700 mb-1">Start</span>
                        <input type="datetime-local" name="start" required class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[14px]">
                    </label>
                    <label class="block">
                        <span class="block text-[13px] font-semibold text-gray-700 mb-1">End</span>
                        <input type="datetime-local" name="end" required class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[14px]">
                    </label>
                </div>
                <label class="block">
                    <span class="block text-[13px] font-semibold text-gray-700 mb-1">Notes</span>
                    <textarea name="notes" rows="2" class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[14px]"></textarea>
                </label>
                <div class="flex items-center justify-between gap-3 pt-2">
                    <button type="button" id="appt-delete" class="hidden text-[13.5px] font-semibold text-red-600 hover:underline">Delete</button>
                    <div class="flex items-center gap-2 ml-auto">
                        <button type="button" id="modal-cancel" class="px-4 py-2 rounded-lg border border-gray-200 text-[13.5px] font-medium">Cancel</button>
                        <button type="submit" class="btn-primary px-5 py-2 rounded-lg font-semibold text-[13.5px]">Save</button>
                    </div>
                </div>
            </form>
        </div>
    </div>'''

CALENDAR_JS = '''
  <script>
    window.requireAuth && window.requireAuth();
    window.whenFirebase && window.whenFirebase(function (fb) {
      var uid = null;
      var currentWeekStart = startOfWeek(new Date());
      var appts = [];
      var hours = defaultHours();
      var slotMin = 30;
      var editingId = null;
      var $ = function (id) { return document.getElementById(id); };

      function startOfWeek(d) {
        var x = new Date(d); x.setHours(0,0,0,0);
        var day = x.getDay();
        var diff = day === 0 ? -6 : 1 - day;
        x.setDate(x.getDate() + diff);
        return x;
      }
      function addDays(d, n) { var x = new Date(d); x.setDate(x.getDate() + n); return x; }
      function fmtDay(d) { return d.toLocaleDateString('en-US', { weekday:'short', month:'short', day:'numeric' }); }
      function pad(n) { return (n < 10 ? '0' : '') + n; }
      function toLocalInput(d) { return d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate())+'T'+pad(d.getHours())+':'+pad(d.getMinutes()); }
      function defaultHours() {
        var w = { closed:false, open:'09:00', close:'17:00' };
        var c = { closed:true,  open:'09:00', close:'17:00' };
        return { mon:w, tue:w, wed:w, thu:w, fri:w, sat:c, sun:c };
      }

      var DAYS = ['mon','tue','wed','thu','fri','sat','sun'];

      function renderHead() {
        var head = $('cal-head');
        head.innerHTML = '<th class="w-[80px] py-3 text-[12px] font-semibold text-gray-500 border-b border-gray-200"></th>';
        for (var i = 0; i < 7; i++) {
          var d = addDays(currentWeekStart, i);
          var th = document.createElement('th');
          th.className = 'py-3 text-[12px] font-semibold text-gray-700 border-b border-l border-gray-200';
          th.textContent = fmtDay(d);
          head.appendChild(th);
        }
        var end = addDays(currentWeekStart, 6);
        $('week-label').textContent = currentWeekStart.toLocaleDateString('en-US', { month:'short', day:'numeric' }) + ' – ' + end.toLocaleDateString('en-US', { month:'short', day:'numeric', year:'numeric' });
      }

      function renderBody() {
        var body = $('cal-body');
        body.innerHTML = '';
        for (var h = 7; h < 20; h++) {
          for (var m = 0; m < 60; m += slotMin) {
            var tr = document.createElement('tr');
            var timeCell = document.createElement('td');
            timeCell.className = 'text-[11px] text-gray-400 align-top py-2 pl-2 border-b border-gray-100 w-[80px]';
            timeCell.textContent = (m === 0) ? (h + ':00') : '';
            tr.appendChild(timeCell);

            for (var d = 0; d < 7; d++) {
              var day = addDays(currentWeekStart, d);
              var slotStart = new Date(day); slotStart.setHours(h, m, 0, 0);
              var slotEnd = new Date(slotStart); slotEnd.setMinutes(slotEnd.getMinutes() + slotMin);

              var key = DAYS[d];
              var isClosed = hours[key] && hours[key].closed;
              var td = document.createElement('td');
              td.className = 'align-top border-b border-l border-gray-100 relative h-[38px] cursor-pointer hover:bg-gray-50 ' + (isClosed ? 'bg-gray-50' : '');
              td.dataset.start = slotStart.toISOString();
              td.dataset.end = slotEnd.toISOString();

              var match = appts.find(function (a) {
                return a.start && a.end && new Date(a.start) < slotEnd && new Date(a.end) > slotStart;
              });
              if (match) {
                td.classList.remove('cursor-pointer', 'hover:bg-gray-50');
                var chip = document.createElement('div');
                chip.className = 'absolute inset-x-1 top-0.5 rounded-md bg-black text-white text-[11px] px-2 py-1 truncate cursor-pointer';
                chip.textContent = match.title || 'Appointment';
                chip.title = match.title || '';
                chip.addEventListener('click', function (e) { e.stopPropagation(); openEdit(match.id); });
                td.appendChild(chip);
                if (match.source === 'ai') {
                  var badge = document.createElement('span');
                  badge.className = 'absolute right-1 bottom-0.5 text-[9px] font-semibold uppercase tracking-wider text-white bg-green-600 rounded px-1';
                  badge.textContent = 'AI';
                  td.appendChild(badge);
                }
              }
              tr.appendChild(td);
            }
            body.appendChild(tr);
          }
        }
      }

      function renderList() {
        var wrap = $('upcoming-list');
        wrap.innerHTML = '';
        var now = new Date();
        var upcoming = appts.filter(function (a) { return new Date(a.start) >= now; })
                            .sort(function (a, b) { return new Date(a.start) - new Date(b.start); });
        if (!upcoming.length) {
          wrap.innerHTML = '<div class="py-16 text-center text-gray-400 text-[15px]">No upcoming appointments.</div>';
          return;
        }
        upcoming.forEach(function (a) {
          var row = document.createElement('div');
          row.className = 'rounded-2xl border border-gray-100 bg-white p-5 hover:shadow-sm transition cursor-pointer flex items-start gap-4';
          row.innerHTML =
            '<div class="w-10 h-10 rounded-xl bg-black flex items-center justify-center flex-shrink-0">' +
              '<svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>' +
            '</div>' +
            '<div class="flex-1">' +
              '<div class="flex items-center gap-2 flex-wrap">' +
                '<div class="font-semibold text-[15px] text-gray-900"></div>' +
                (a.source === 'ai' ? '<span class="text-[10px] font-bold uppercase tracking-wider text-white bg-green-600 rounded px-1.5 py-0.5">Booked by Solana</span>' : '') +
                '<div class="text-[12px] text-gray-400 ml-auto">' + new Date(a.start).toLocaleString() + '</div>' +
              '</div>' +
              '<p class="text-[13.5px] text-gray-600 mt-1"></p>' +
            '</div>';
          row.querySelector('div.font-semibold').textContent = a.title || 'Appointment';
          row.querySelector('p').textContent = (a.customerName || '') + (a.customerPhone ? ' · ' + a.customerPhone : '');
          row.addEventListener('click', function () { openEdit(a.id); });
          wrap.appendChild(row);
        });
      }

      function renderHours() {
        var grid = $('hours-grid');
        grid.innerHTML = '';
        DAYS.forEach(function (k) {
          var h = hours[k] || { closed:true, open:'09:00', close:'17:00' };
          var cell = document.createElement('div');
          cell.className = 'rounded-xl border border-gray-200 bg-white p-3';
          cell.innerHTML =
            '<div class="flex items-center justify-between mb-2">' +
              '<span class="text-[12.5px] font-semibold uppercase tracking-wide text-gray-600">' + k + '</span>' +
              '<label class="inline-flex items-center gap-1.5 text-[12px] text-gray-500">' +
                '<input type="checkbox" data-day="'+k+'" data-field="closed" ' + (h.closed ? 'checked' : '') + ' class="rounded">' +
                'Closed' +
              '</label>' +
            '</div>' +
            '<div class="grid grid-cols-2 gap-2">' +
              '<input type="time" data-day="'+k+'" data-field="open" value="'+h.open+'" ' + (h.closed ? 'disabled' : '') + ' class="rounded-lg border border-gray-200 px-2 py-1.5 text-[12.5px]">' +
              '<input type="time" data-day="'+k+'" data-field="close" value="'+h.close+'" ' + (h.closed ? 'disabled' : '') + ' class="rounded-lg border border-gray-200 px-2 py-1.5 text-[12.5px]">' +
            '</div>';
          grid.appendChild(cell);
        });
        grid.querySelectorAll('input').forEach(function (inp) {
          inp.addEventListener('change', function () {
            var d = inp.dataset.day, f = inp.dataset.field;
            if (!hours[d]) hours[d] = { open:'09:00', close:'17:00', closed:false };
            hours[d][f] = (inp.type === 'checkbox') ? inp.checked : inp.value;
            renderHours();
          });
        });
      }

      function openNew(startISO, endISO) {
        editingId = null;
        $('modal-title').textContent = 'New appointment';
        $('appt-delete').classList.add('hidden');
        var f = $('appt-form'); f.reset();
        if (startISO) f.start.value = toLocalInput(new Date(startISO));
        if (endISO)   f.end.value   = toLocalInput(new Date(endISO));
        $('modal').classList.remove('hidden');
      }
      function openEdit(id) {
        var a = appts.find(function (x) { return x.id === id; });
        if (!a) return;
        editingId = id;
        $('modal-title').textContent = 'Edit appointment';
        $('appt-delete').classList.remove('hidden');
        var f = $('appt-form');
        f.title.value = a.title || '';
        f.customerName.value = a.customerName || '';
        f.customerPhone.value = a.customerPhone || '';
        f.start.value = toLocalInput(new Date(a.start));
        f.end.value = toLocalInput(new Date(a.end));
        f.notes.value = a.notes || '';
        $('modal').classList.remove('hidden');
      }
      function closeModal() { $('modal').classList.add('hidden'); editingId = null; }

      $('modal-close').addEventListener('click', closeModal);
      $('modal-cancel').addEventListener('click', closeModal);
      $('modal').addEventListener('click', function (e) { if (e.target === $('modal')) closeModal(); });

      $('appt-form').addEventListener('submit', function (e) {
        e.preventDefault();
        if (!uid) return;
        var f = e.target;
        var data = {
          title: f.title.value.trim(),
          customerName: f.customerName.value.trim(),
          customerPhone: f.customerPhone.value.trim(),
          start: new Date(f.start.value),
          end: new Date(f.end.value),
          notes: f.notes.value.trim()
        };
        if (editingId) {
          fb.updateDoc(fb.doc(fb.db, 'users', uid, 'appointments', editingId), data)
            .then(closeModal);
        } else {
          data.source = 'manual';
          data.createdAt = fb.serverTimestamp();
          fb.addDoc(fb.collection(fb.db, 'users', uid, 'appointments'), data)
            .then(closeModal);
        }
      });

      $('appt-delete').addEventListener('click', function () {
        if (!uid || !editingId) return;
        fb.deleteDoc(fb.doc(fb.db, 'users', uid, 'appointments', editingId))
          .then(closeModal);
      });

      $('prev-week').addEventListener('click', function () { currentWeekStart = addDays(currentWeekStart, -7); renderHead(); renderBody(); });
      $('next-week').addEventListener('click', function () { currentWeekStart = addDays(currentWeekStart, 7); renderHead(); renderBody(); });
      $('today-btn').addEventListener('click', function () { currentWeekStart = startOfWeek(new Date()); renderHead(); renderBody(); });

      document.querySelectorAll('.view-btn').forEach(function (b) {
        b.addEventListener('click', function () {
          var v = b.dataset.view;
          document.querySelectorAll('.view-btn').forEach(function (x) {
            var on = x.dataset.view === v;
            x.classList.toggle('bg-black', on); x.classList.toggle('text-white', on);
            x.classList.toggle('font-semibold', on);
            x.classList.toggle('border', !on); x.classList.toggle('border-gray-200', !on);
            x.classList.toggle('font-medium', !on);
          });
          $('week-view').classList.toggle('hidden', v !== 'week');
          $('list-view').classList.toggle('hidden', v !== 'list');
          if (v === 'list') renderList();
        });
      });

      $('cal-body').addEventListener('click', function (e) {
        var td = e.target.closest('td');
        if (!td || !td.dataset.start) return;
        openNew(td.dataset.start, td.dataset.end);
      });

      $('save-hours').addEventListener('click', function () {
        if (!uid) return;
        fb.updateDoc(fb.doc(fb.db, 'users', uid), { hours: hours, appointmentLength: slotMin });
      });

      fb.onAuthStateChanged(fb.auth, function (user) {
        if (!user) return;
        uid = user.uid;
        fb.getDoc(fb.doc(fb.db, 'users', uid)).then(function (snap) {
          if (snap.exists()) {
            var d = snap.data();
            if (d.hours) hours = Object.assign(hours, d.hours);
            if (d.appointmentLength) slotMin = d.appointmentLength;
          }
          renderHours();
          renderHead(); renderBody();
          fb.onSnapshot(fb.collection(fb.db, 'users', uid, 'appointments'), function (s) {
            appts = [];
            s.forEach(function (doc) {
              var x = doc.data(); x.id = doc.id;
              x.start = x.start && x.start.toDate ? x.start.toDate() : x.start;
              x.end   = x.end   && x.end.toDate   ? x.end.toDate()   : x.end;
              appts.push(x);
            });
            renderBody();
            if (!$('list-view').classList.contains('hidden')) renderList();
          });
        });
      });
    });
  </script>
'''

def page_calendar(_ctx):
    body = CALENDAR_BODY.replace("{sidebar}", _render_sidebar("calendar"))
    return "Calendar", "Your Vocallus appointment calendar.", body, ""


# ---------- extend the sidebar to include Calendar ----------
_SIDEBAR_TPL = SIDEBAR_TPL
def _render_sidebar(active):
    html = _SIDEBAR_TPL
    # Insert Calendar between Solana and Number if missing
    if 'data-nav="calendar"' not in html:
        solana_block = re.search(r'(\s*<a href="solana\.html".*?</a>\s*)', html, re.DOTALL)
        if solana_block:
            cal = (
                '\n                <a href="calendar.html" data-nav="calendar" class="app-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl transition-colors __CALENDAR_CLS__">\n'
                '                    <div class="app-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full transition-opacity __CALENDAR_BAR__"></div>\n'
                '                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>\n'
                '                    <span class="text-[11px] font-medium tracking-tight">Calendar</span>\n'
                '                </a>\n'
            )
            html = html[:solana_block.end()] + cal + html[solana_block.end():]
    for name in ("home","solana","calendar","number","history","finances"):
        if name == active:
            cls, bar = "bg-gray-200/80 text-gray-900", "opacity-100"
        else:
            cls, bar = "text-gray-500 hover:text-gray-900 hover:bg-gray-100", "opacity-0"
        html = html.replace("__" + name.upper() + "_CLS__", cls)
        html = html.replace("__" + name.upper() + "_BAR__", bar)
    return html


# ---------- Pricing ----------
NEW_PRICING = '''
        <div class="text-center max-w-[720px] mx-auto">
          <span class="inline-flex items-center rounded-full bg-[#111111] border border-[#111111] px-3.5 py-1.5 text-[13px] font-semibold text-white">Pricing</span>
          <h2 class="mt-5 text-3xl sm:text-4xl lg:text-[44px] font-bold leading-[1.12] tracking-[-0.03em] text-[#111111]">Simple pricing that scales</h2>
          <p class="mt-5 text-[17px] leading-[1.6] text-[#55565B]">Two plans. Cancel anytime.</p>
        </div>
        <div class="mt-20 grid grid-cols-1 lg:grid-cols-2 gap-6 items-start max-w-[900px] mx-auto" id="pricing-cards">
          <div class="rounded-3xl border border-gray-300 ring-2 ring-black/5 bg-white p-8 shadow-xs flex flex-col">
            <div class="flex items-center justify-between gap-3">
              <h3 class="text-[19px] font-bold tracking-tight text-[#111111]">Pro</h3>
              <span class="inline-flex items-center rounded-full bg-[#111111] border border-[#111111] px-3 py-1 text-[12px] font-semibold text-white">Most popular</span>
            </div>
            <p class="mt-2.5 text-[15.5px] leading-[1.6] text-[#55565B]">Bring your own Gemini API key.</p>
            <div class="mt-6 flex items-end gap-1.5">
              <span class="text-[40px] font-extrabold leading-none tracking-[-0.04em] text-[#111111]">$15</span>
              <span class="pb-1 text-[14px] font-medium text-neutral-500">/ month</span>
            </div>
            <ul class="mt-7 space-y-3 flex-1">
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Bring your own Gemini API key</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>1 phone number</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Calendar booking</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Call history</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Up to 300 minutes / month</li>
            </ul>
            <div class="mt-8">
              <button data-plan="pro" class="plan-btn btn-primary inline-flex w-full items-center justify-center px-6 py-3 rounded-xl font-bold text-[15.5px] tracking-[-0.01em] shadow-xs">Choose Pro</button>
            </div>
          </div>
          <div class="rounded-3xl border border-neutral-100 bg-white p-8 shadow-xs flex flex-col">
            <h3 class="text-[19px] font-bold tracking-tight text-[#111111]">Max</h3>
            <p class="mt-2.5 text-[15.5px] leading-[1.6] text-[#55565B]">AI included — no API key needed.</p>
            <div class="mt-6 flex items-end gap-1.5">
              <span class="text-[40px] font-extrabold leading-none tracking-[-0.04em] text-[#111111]">$99</span>
              <span class="pb-1 text-[14px] font-medium text-neutral-500">/ month</span>
            </div>
            <ul class="mt-7 space-y-3 flex-1">
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>AI included (no API key)</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>1 phone number</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Calendar booking</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Call history</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Up to 1,500 minutes / month</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Priority support</li>
            </ul>
            <div class="mt-8">
              <button data-plan="max" class="plan-btn inline-flex w-full items-center justify-center px-6 py-3 rounded-xl font-bold text-[15.5px] border border-neutral-200 text-neutral-800 hover:bg-neutral-50 transition shadow-xs">Choose Max</button>
            </div>
          </div>
        </div>
        <script>
          window.STRIPE_PRO_LINK = "";
          window.STRIPE_MAX_LINK = "";
          window.whenFirebase && window.whenFirebase(function (fb) {
            document.querySelectorAll('.plan-btn').forEach(function (btn) {
              btn.addEventListener('click', function () {
                var plan = btn.dataset.plan;
                var user = fb.auth.currentUser;
                if (!user) { window.location.href = 'signup.html?plan=' + plan; return; }
                var link = plan === 'pro' ? window.STRIPE_PRO_LINK : window.STRIPE_MAX_LINK;
                if (!link) { alert('Checkout coming soon'); return; }
                var u = encodeURIComponent(user.uid);
                var e = encodeURIComponent(user.email || '');
                window.location.href = link + '?client_reference_id=' + u + '&prefilled_email=' + e;
              });
            });
          });
        </script>
'''

def page_pricing(_ctx):
    return ("Pricing", "Simple pricing for Vocallus.",
            section_wrap("pricing", NEW_PRICING), "")


# ---------- Dashboard: real data ----------
DASH_JS_PATCH = '''
  <script>
    window.requireAuth && window.requireAuth();
    window.whenFirebase && window.whenFirebase(function (fb) {
      fb.onAuthStateChanged(fb.auth, function (user) {
        if (!user) return;
        var nameEl = document.getElementById('user-name');
        if (nameEl) nameEl.textContent = user.displayName || (user.email || '').split('@')[0] || 'there';
        fb.getDoc(fb.doc(fb.db, 'users', user.uid)).then(function (snap) {
          if (!snap.exists()) return;
          var d = snap.data();
          // Update any element that shows plan or current number.
          document.querySelectorAll('[data-bind="plan"]').forEach(function (el) {
            el.textContent = (d.plan && d.plan !== 'none') ? d.plan[0].toUpperCase() + d.plan.slice(1) : 'None';
          });
          document.querySelectorAll('[data-bind="number"]').forEach(function (el) {
            el.textContent = d.phoneNumber || 'None';
          });
          document.querySelectorAll('[data-bind="agentName"]').forEach(function (el) {
            el.textContent = d.agentName || 'Solana';
          });
        });
        var so = document.getElementById('signout-btn');
        if (so) so.addEventListener('click', function () {
          fb.signOut(fb.auth).then(function () { window.location.href = 'login.html'; });
        });
      });
    });
  </script>
'''


# ---------- Final PAGES rebind ----------
PAGES = [
    ("index.html",               page_index),
    ("Pages/products.html",      page_products),
    ("Pages/solutions.html",     page_solutions),
    ("Pages/pricing.html",       page_pricing),
    ("Pages/resources.html",     page_resources),
    ("Pages/login.html",         page_login),
    ("Pages/signup.html",        page_signup),
    ("Pages/talk-to-sales.html", page_talk_to_sales),
    ("Pages/dashboard.html",     page_dashboard),
    ("Pages/solana.html",        page_solana),
    ("Pages/history.html",       page_history),
    ("Pages/calendar.html",      page_calendar),
]

# ---------- render_page picks the right extra JS ----------
_prev_render_page2__u1 = render_page

GA_TRACKING = '<script async src="https://www.googletagmanager.com/gtm.js?id=G-XXWMQ90D50"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag("js",new Date());</script>'

def render_page(path, builder):
    html = _prev_render_page2__u1(path, builder)
    name = Path(path).name
    # GA tracking - injected on every page, deduplicated on its own
    if "</body>" in html and GA_TRACKING[:60] not in html:
        html = html.replace("</body>", GA_TRACKING + "\n</body>", 1)
    extra = ""
    if name == "login.html":     extra = LOGIN_JS
    elif name == "signup.html":  extra = SIGNUP_JS
    elif name == "solana.html":  extra = SOLANA_JS
    elif name == "calendar.html":extra = CALENDAR_JS
    elif name == "dashboard.html": extra = DASH_JS_PATCH
    if extra and "</body>" in html and extra.strip()[:30] not in html:
        html = html.replace("</body>", extra + "\n</body>", 1)
    # Tag dashboard elements with data-bind
    if name == "dashboard.html":
        html = html.replace('id="user-name"', 'id="user-name" data-bind="agentName"', 1)
        # "Growth" plan chip
        html = html.replace('>Growth<', ' data-bind="plan">None<')
    return html

# --- end edit.py: Firebase v10 + Calendar + Pricing ---




# --- edit.py: real Firestore data ---

BRIDGE = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run"

# Shared helper script — every app page loads Firebase via
# window.whenFirebase; this adds an authed bridge fetch.
BRIDGE_HELPER = '''
  <script>
    window.bridgeFetch = async function (path, opts) {
      if (!window.__fb) throw new Error('Firebase not ready');
      var user = window.__fb.auth.currentUser;
      if (!user) throw new Error('Not signed in');
      var token = await user.getIdToken();
      opts = opts || {};
      opts.headers = Object.assign({}, opts.headers || {}, {
        'Authorization': 'Bearer ' + token
      });
      if (opts.body && typeof opts.body === 'object') {
        opts.headers['Content-Type'] = 'application/json';
        opts.body = JSON.stringify(opts.body);
      }
      return fetch('__BRIDGE__' + path, opts);
    };
  </script>
'''.replace('__BRIDGE__', BRIDGE)


# ---------------------------------------------------------------------------
# Dashboard — new markup
# ---------------------------------------------------------------------------

DASH_HOME = '''
    <div id="panel-home" class="panel max-w-[1200px] mx-auto px-8 py-8">

      <div class="va-head">
        <div>
          <p id="today-date" class="va-date"></p>
          <h1>Good morning, <span id="greeting-name">there</span></h1>
          <p id="banner-line">&nbsp;</p>
        </div>
      </div>

      <div id="va-hero" class="va-hero">
        <img src="../Images/voices/solana.webp" alt="" class="va-orb" width="56" height="56">
        <div class="va-hero-t">
          <div class="va-hero-l"><span id="va-dot"></span><span id="va-state">&nbsp;</span></div>
          <div id="va-num" class="va-hero-n">&nbsp;</div>
        </div>
        <div class="va-hero-b">
          <button id="va-copy" type="button" class="va-btn" hidden>Copy number</button>
          <a id="va-cta" href="solana.html" class="va-btn va-dark">Test Solana</a>
        </div>
      </div>
      <div hidden><span id="right-agent-name">Solana</span><span id="right-number"></span><span id="right-plan"></span></div>

      <div class="va-stats">
        <div class="va-card va-stat"><div class="va-lab">Calls today</div><div id="stat-calls" class="va-big">0</div><div class="va-sub">All calls to your number</div></div>
        <div class="va-card va-stat"><div class="va-lab">Booked by Solana</div><div id="stat-appts" class="va-big">0</div><div class="va-sub">This week</div></div>
        <div class="va-card va-stat"><div class="va-lab">Average call</div><div id="stat-avg" class="va-big">0</div><div class="va-sub">Last 7 days</div></div>
        <div class="va-card va-stat"><div class="va-lab">Minutes used</div><div id="stat-minutes" class="va-big">0</div><div class="va-meter"><div id="minutes-bar" style="width:0%"></div></div><div class="va-sub">of <span id="stat-limit">0</span> this month</div></div>
      </div>

      <div class="va-two">
        <section class="va-card">
          <div class="va-ch"><h2>Calls</h2><span class="va-sub">Last 7 days</span></div>
          <div id="chart" class="va-chart" role="img" aria-label="Calls per day, last 7 days"></div>
          <div id="chart-labels" class="va-days"></div>
        </section>
        <section class="va-card">
          <div class="va-ch"><h2>Coming up</h2><a href="calendar.html">Calendar</a></div>
          <div id="activity-feed"><div class="va-none">Loading</div></div>
        </section>
      </div>

      <section class="va-card va-calls">
        <div class="va-ch">
          <h2>Recent calls</h2>
          <label class="va-search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg><input id="call-search" type="tel" placeholder="Search by number" aria-label="Search calls by phone number"></label>
          <a href="history.html">See all</a>
        </div>
        <div id="call-list"></div>
      </section>
    </div>
'''

DASH_NUMBER = '''
    <div id="panel-number" class="panel hidden max-w-[1200px] mx-auto px-8 py-8">
      <div class="mb-8">
        <h1 class="text-[32px] font-semibold text-gray-900">Number</h1>
        <p class="text-gray-500 text-[15px] mt-1">The phone number Solana answers.</p>
      </div>

      <div id="number-has" class="hidden">
        <div class="bg-white rounded-3xl border border-gray-100 p-8 shadow-[0_2px_10px_rgba(0,0,0,0.04)] mb-6">
          <div class="text-[13px] text-gray-500 font-medium mb-2">Your Solana number</div>
          <div class="flex items-center gap-3 flex-wrap">
            <div id="number-value" class="text-[32px] font-semibold text-gray-900 tracking-tight">(000) 000-0000</div>
            <button id="copy-number" class="px-3.5 py-2 rounded-lg border border-gray-200 text-[13px] font-semibold hover:bg-gray-50">Copy</button>
          </div>
          <p class="text-[14px] text-gray-500 mt-3">Solana answers this number 24/7.</p>
        </div>

        <div class="bg-[#f9fafb] rounded-3xl border border-gray-100 p-8">
          <h2 class="text-[18px] font-semibold text-gray-900 mb-2">Keep your existing business number</h2>
          <p class="text-[14px] text-gray-600 mb-5">Enter the number your customers already know, then forward it to your Solana number.</p>
          <div class="flex items-center gap-3 flex-wrap mb-5">
            <input id="forward-from" type="tel" placeholder="(555) 123-4567" class="flex-1 min-w-[220px] rounded-xl border border-gray-200 px-4 py-3 text-[15px] focus:outline-none focus:border-gray-400 bg-white">
            <button id="save-forward" class="btn-primary px-5 py-3 rounded-xl font-semibold text-[14px]">Save number</button>
          </div>
          <div class="rounded-2xl bg-white border border-gray-200 p-5">
            <div class="text-[13px] font-semibold text-gray-700 uppercase tracking-wide mb-2">How to forward</div>
            <p class="text-[14px] leading-[1.6] text-gray-600">Turn on call forwarding from your current phone line to your Solana number. Most carriers: dial <span class="font-mono font-semibold text-gray-900">*72</span> then your Solana number, and <span class="font-mono font-semibold text-gray-900">*73</span> to turn it off. Some carriers differ — check with yours.</p>
          </div>
          <p id="forward-saved" class="hidden text-[13px] font-semibold text-green-700 mt-3">Saved.</p>
        </div>
      </div>

      <div id="number-none" class="hidden">
        <div id="plan-required" class="hidden bg-white rounded-3xl border border-gray-100 p-10 text-center shadow-[0_2px_10px_rgba(0,0,0,0.04)]">
          <h2 class="text-[22px] font-semibold text-gray-900 mb-2">Choose a plan to get your Solana number</h2>
          <p class="text-[15px] text-gray-500 mb-6">You need an active plan before we can assign a phone number.</p>
          <a href="pricing.html" class="btn-primary inline-flex items-center justify-center px-6 py-3 rounded-xl font-semibold text-[15px]">See plans</a>
        </div>

        <div id="plan-active" class="hidden grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div class="bg-white rounded-3xl border border-gray-100 p-8 shadow-[0_2px_10px_rgba(0,0,0,0.04)]">
            <h2 class="text-[18px] font-semibold text-gray-900 mb-2">Get a new number</h2>
            <p class="text-[14px] text-gray-500 mb-5">Pick an area code and we&rsquo;ll show available numbers.</p>
            <div class="flex items-center gap-3 mb-5">
              <input id="area-code" type="text" inputmode="numeric" maxlength="3" placeholder="832" class="w-[120px] rounded-xl border border-gray-200 px-4 py-3 text-[15px] text-center tracking-widest focus:outline-none focus:border-gray-400">
              <button id="search-numbers" class="btn-primary px-5 py-3 rounded-xl font-semibold text-[14px]">Search</button>
            </div>
            <div id="search-status" class="text-[13px] text-gray-500"></div>
            <div id="search-results" class="mt-4 space-y-2 max-h-[320px] overflow-y-auto custom-scrollbar"></div>
          </div>

          <div class="bg-white rounded-3xl border border-gray-100 p-8 shadow-[0_2px_10px_rgba(0,0,0,0.04)]">
            <h2 class="text-[18px] font-semibold text-gray-900 mb-2">Use my existing number</h2>
            <p class="text-[14px] text-gray-500 mb-5">You still get a Solana number — you just forward your current line to it.</p>
            <button id="switch-to-buy" class="inline-flex items-center justify-center px-5 py-3 rounded-xl border border-neutral-200 text-neutral-800 font-semibold text-[14px] hover:bg-neutral-50">Get a Solana number first</button>
          </div>
        </div>
      </div>
    </div>
'''

DASH_FINANCES = '''
    <div id="panel-finances" class="panel hidden max-w-[1200px] mx-auto px-8 py-8">
      <div class="mb-8">
        <h1 class="text-[32px] font-semibold text-gray-900">Finances</h1>
        <p class="text-gray-500 text-[15px] mt-1">Plan and usage.</p>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-5">
        <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6">
          <div class="text-[13px] text-gray-500 font-medium">Current plan</div>
          <div id="fin-plan" class="text-[24px] font-semibold text-gray-900 mt-1">None</div>
        </div>
        <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6">
          <div class="text-[13px] text-gray-500 font-medium">Minutes used</div>
          <div class="text-[24px] font-semibold text-gray-900 mt-1"><span id="fin-minutes">0</span> / <span id="fin-limit">0</span></div>
        </div>
        <div class="bg-[#f9fafb] rounded-[20px] border border-gray-100 p-6 flex items-center">
          <a href="pricing.html" class="btn-primary inline-flex items-center justify-center px-5 py-3 rounded-xl font-semibold text-[14px] w-full">Change plan</a>
        </div>
      </div>
    </div>
'''


# ---------------------------------------------------------------------------
# Dashboard JS — real Firestore
# ---------------------------------------------------------------------------

DASH_JS = '''
  <script>
    window.requireAuth && window.requireAuth();
    window.whenFirebase && window.whenFirebase(function (fb) {
      var $ = function (id) { return document.getElementById(id); };
      var uid = null, user = null, plan = 'none';
      var calls = [];
      var appts = [];
      var PLAN_LIMITS = { none: 0, pro: 300, max: 1500 };
      var bridgeBase = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run";

      /* ---------- helpers ---------- */
      function fmtPhone(n) {
        if (!n) return '';
        var digits = String(n).replace(/\\D/g, '');
        if (digits.length === 11 && digits[0] === '1') digits = digits.slice(1);
        if (digits.length === 10) return '(' + digits.slice(0,3) + ') ' + digits.slice(3,6) + '-' + digits.slice(6);
        return n;
      }
      function timeAgo(ts) {
        if (!ts) return '';
        var d = ts.toDate ? ts.toDate() : new Date(ts);
        var s = Math.floor((Date.now() - d.getTime()) / 1000);
        if (s < 60) return 'just now';
        if (s < 3600) return Math.floor(s/60) + ' min ago';
        if (s < 86400) return Math.floor(s/3600) + ' hr ago';
        return Math.floor(s/86400) + ' d ago';
      }
      function fmtDur(sec) {
        sec = sec || 0;
        var m = Math.floor(sec/60), s = sec % 60;
        return m + ':' + (s < 10 ? '0' : '') + s;
      }
      function startOfDay(d) { var x = new Date(d); x.setHours(0,0,0,0); return x; }
      function startOfWeek(d) {
        var x = startOfDay(d);
        var day = x.getDay();
        var diff = day === 0 ? -6 : 1 - day;
        x.setDate(x.getDate() + diff);
        return x;
      }
      function startOfMonth(d) { var x = new Date(d.getFullYear(), d.getMonth(), 1); return x; }
      function asDate(ts) { return ts && ts.toDate ? ts.toDate() : (ts ? new Date(ts) : null); }
      function greeting() {
        var h = new Date().getHours();
        if (h < 12) return 'Good morning';
        if (h < 18) return 'Good afternoon';
        return 'Good evening';
      }

      /* ---------- banner ---------- */
      var g = new Date();
      $('today-date').textContent = g.toLocaleDateString('en-US', { weekday:'long', month:'long', day:'numeric' });

      /* ---------- user doc ---------- */
      function applyUser(d) {
        plan = d.plan || 'none';
        var first = (d.name || '').split(' ')[0] || user.displayName && user.displayName.split(' ')[0] || 'there';
        document.querySelector('#panel-home h1').innerHTML = greeting() + ', <span id="greeting-name">' + first + '</span>';
        $('right-agent-name').textContent = d.agentName || 'Solana';
        $('right-number').textContent = d.phoneNumber ? fmtPhone(d.phoneNumber) : 'None';
        $('right-plan').textContent = plan === 'none' ? 'None' : plan.charAt(0).toUpperCase() + plan.slice(1);
        $('fin-plan').textContent = plan === 'none' ? 'None' : plan.charAt(0).toUpperCase() + plan.slice(1);
        $('fin-limit').textContent = PLAN_LIMITS[plan] || 0;

        /* Number panel */
        if (d.phoneNumber) {
          $('number-has').classList.remove('hidden');
          $('number-none').classList.add('hidden');
          $('number-value').textContent = fmtPhone(d.phoneNumber);
          if (d.forwardingFrom) $('forward-from').value = d.forwardingFrom;
        } else {
          $('number-has').classList.add('hidden');
          $('number-none').classList.remove('hidden');
          if (plan === 'none') {
            $('plan-required').classList.remove('hidden');
            $('plan-active').classList.add('hidden');
          } else {
            $('plan-required').classList.add('hidden');
            $('plan-active').classList.remove('hidden');
          }
        }
      }

      /* ---------- stats + chart ---------- */
      function recompute() {
        var now = new Date();
        var dayStart = startOfDay(now).getTime();
        var weekStart = startOfWeek(now).getTime();
        var monthStart = startOfMonth(now).getTime();
        var sevenDaysAgo = dayStart - 6 * 86400000;

        var todayCalls = calls.filter(function (c) {
          var t = asDate(c.startedAt); return t && t.getTime() >= dayStart;
        });
        $('stat-calls').textContent = todayCalls.length;
        var hers = todayCalls.filter(function (c) { return ['answered-by-you', 'missed', 'forwarded', 'after-hours', 'out-of-minutes'].indexOf(c.status) === -1 && c.answeredBy !== 'person'; }).length;
        $('banner-line').textContent = todayCalls.length
          ? ('Solana answered ' + hers + ' call' + (hers === 1 ? '' : 's') + ' today')
          : 'No calls yet today';

        var aiBookings = appts.filter(function (a) {
          if (a.source !== 'ai') return false;
          var t = asDate(a.createdAt); return t && t.getTime() >= weekStart;
        });
        $('stat-appts').textContent = aiBookings.length;

        var last7 = calls.filter(function (c) {
          var t = asDate(c.startedAt); return t && t.getTime() >= sevenDaysAgo;
        });
        var totalSec = last7.reduce(function (s, c) { return s + (c.durationSec || 0); }, 0);
        var avg = last7.length ? Math.round(totalSec / last7.length) : 0;
        $('stat-avg').textContent = fmtDur(avg);

        var monthCalls = calls.filter(function (c) {
          var t = asDate(c.startedAt); return t && t.getTime() >= monthStart;
        });
        var monthSec = monthCalls.reduce(function (s, c) { return s + (c.durationSec || 0); }, 0);
        var minutes = Math.round(monthSec / 60);
        $('stat-minutes').textContent = minutes;
        $('stat-limit').textContent = PLAN_LIMITS[plan] || 0;
        $('fin-minutes').textContent = minutes;
        var pct = PLAN_LIMITS[plan] ? Math.min(100, (minutes / PLAN_LIMITS[plan]) * 100) : 0;
        $('minutes-bar').style.width = pct + '%';

        /* chart: last 7 days */
        var counts = [];
        for (var i = 6; i >= 0; i--) {
          var d0 = startOfDay(new Date(Date.now() - i * 86400000));
          var d1 = d0.getTime() + 86400000;
          var n = calls.filter(function (c) {
            var t = asDate(c.startedAt); return t && t.getTime() >= d0.getTime() && t.getTime() < d1;
          }).length;
          counts.push({ day: d0.toLocaleDateString('en-US', { weekday:'short' }), n: n });
        }
        var chart = $('chart'), labels = $('chart-labels');
        chart.innerHTML = ''; labels.innerHTML = '';
        var max = Math.max.apply(null, counts.map(function (c) { return c.n; }).concat([1]));
        var total = counts.reduce(function (t, c) { return t + c.n; }, 0);
        counts.forEach(function (c, i) {
          var col = document.createElement('div');
          col.className = 'va-col' + (i === 6 ? ' va-now' : '');
          col.title = c.day + ': ' + c.n + (c.n === 1 ? ' call' : ' calls');
          col.innerHTML = '<span>' + (c.n || '') + '</span><i style="height:' + (c.n ? Math.max(4, (c.n / max) * 82) : 0) + '%"></i>';
          chart.appendChild(col);
          var lbl = document.createElement('div');
          lbl.textContent = i === 6 ? 'Today' : c.day;
          labels.appendChild(lbl);
        });
        chart.setAttribute('aria-label', 'Calls per day, last 7 days: ' + counts.map(function (c) { return c.day + ' ' + c.n; }).join(', '));
        if (!total) chart.insertAdjacentHTML('beforeend', '<div class="va-none va-mid">No calls in the last 7 days</div>');

        renderCalls();
        renderActivity();
      }

      /* ---------- recent calls ---------- */
      var searchQ = '';
      function renderCalls() {
        var list = $('call-list');
        var sorted = calls.slice().sort(function (a, b) {
          var ta = asDate(a.startedAt), tb = asDate(b.startedAt);
          return (tb ? tb.getTime() : 0) - (ta ? ta.getTime() : 0);
        });
        if (searchQ) {
          sorted = sorted.filter(function (c) {
            return (c.from || '').replace(/\\D/g, '').indexOf(searchQ.replace(/\\D/g, '')) !== -1;
          });
        }
        sorted = sorted.slice(0, 20);

        if (!sorted.length) {
          list.innerHTML = '<div class="py-16 text-center"><p class="text-gray-400 text-[15px]">No calls yet — call your Solana number to test it.</p></div>';
          return;
        }

        list.innerHTML = '';
        sorted.forEach(function (c) {
          var row = document.createElement('div');
          row.className = 'bg-white p-6 pb-8 border-b border-gray-200';
          var dur = c.durationSec ? fmtDur(c.durationSec) : '—';
          var status = c.status || 'completed';
          var tag = status === 'missed' ? 'bg-red-50 text-red-700' :
                    status === 'in_progress' ? 'bg-blue-50 text-blue-700' :
                    'bg-green-50 text-green-700';
          row.innerHTML =
            '<div class="flex items-center gap-3 flex-wrap mb-2">' +
              '<div class="text-[15px] font-semibold text-gray-900">' + (fmtPhone(c.from) || 'Unknown') + '</div>' +
              '<div class="text-[13px] text-gray-500">' + timeAgo(c.startedAt) + '</div>' +
              '<span class="ml-auto text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full ' + tag + '">' + status.replace('_',' ') + '</span>' +
            '</div>' +
            '<div class="text-[13px] text-gray-500">Duration: ' + dur + '</div>';
          list.appendChild(row);
        });
      }
      $('call-search').addEventListener('input', function (e) {
        searchQ = e.target.value.trim();
        renderCalls();
      });

      /* ---------- activity feed ---------- */
      function renderActivity() {            // next appointments
        var feed = $('activity-feed'), now = Date.now();
        var next = appts.map(function (a) { return { a: a, t: asDate(a.start), e: asDate(a.end) }; })
          .filter(function (x) { return x.t && (x.e || x.t).getTime() >= now; })
          .sort(function (x, y) { return x.t - y.t; }).slice(0, 4);
        if (!next.length) { feed.innerHTML = '<div class="va-none">Nothing booked yet. Appointments Solana books show up here.</div>'; return; }
        feed.innerHTML = '';
        next.forEach(function (x) {
          var el = document.createElement('a');
          el.className = 'va-next';
          el.href = 'calendar.html#date=' + x.t.getFullYear() + '-' + ('0' + (x.t.getMonth() + 1)).slice(-2) + '-' + ('0' + x.t.getDate()).slice(-2);
          el.innerHTML = '<div class="va-tile"><b></b><span></span></div><div class="va-grow"><div class="va-t1"></div><div class="va-t2"></div></div>';
          el.querySelector('b').textContent = x.t.getDate();
          el.querySelector('.va-tile span').textContent = x.t.toLocaleDateString('en-US', { weekday: 'short' });
          el.querySelector('.va-t1').textContent = x.a.customerName || x.a.title || 'Appointment';
          el.querySelector('.va-t2').textContent = x.t.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }) + (x.a.customerName && x.a.title ? ' · ' + x.a.title : '');
          feed.appendChild(el);
        });
      }

      /* ---------- auth + subscriptions ---------- */
      fb.onAuthStateChanged(fb.auth, function (u) {
        if (!u) return;
        user = u; uid = u.uid;

        fb.onSnapshot(fb.doc(fb.db, 'users', uid), function (snap) {
          if (snap.exists()) applyUser(snap.data());
        });

        fb.onSnapshot(fb.collection(fb.db, 'users', uid, 'calls'), function (s) {
          calls = [];
          s.forEach(function (d) { var x = d.data(); x.id = d.id; calls.push(x); });
          recompute();
        });

        fb.onSnapshot(fb.collection(fb.db, 'users', uid, 'appointments'), function (s) {
          appts = [];
          s.forEach(function (d) { var x = d.data(); x.id = d.id; appts.push(x); });
          recompute();
        });

        var so = document.getElementById('signout-btn');
        if (so) so.addEventListener('click', function () {
          fb.signOut(fb.auth).then(function () { window.location.href = 'login.html'; });
        });
      });

      /* ---------- Number tab actions ---------- */
      $('copy-number').addEventListener('click', function () {
        var val = $('number-value').textContent;
        navigator.clipboard.writeText(val).then(function () {
          var b = $('copy-number'); b.textContent = 'Copied';
          setTimeout(function () { b.textContent = 'Copy'; }, 1200);
        });
      });

      $('save-forward').addEventListener('click', function () {
        if (!uid) return;
        var val = $('forward-from').value.trim();
        fb.updateDoc(fb.doc(fb.db, 'users', uid), { forwardingFrom: val }).then(function () {
          var s = $('forward-saved'); s.classList.remove('hidden');
          setTimeout(function () { s.classList.add('hidden'); }, 1500);
        });
      });

      $('search-numbers').addEventListener('click', async function () {
        var ac = ($('area-code').value || '').trim();
        if (!/^\\d{3}$/.test(ac)) { $('search-status').textContent = 'Enter a 3-digit area code.'; return; }
        $('search-status').textContent = 'Searching…';
        $('search-results').innerHTML = '';
        try {
          var r = await window.bridgeFetch('/api/numbers/search?areaCode=' + ac);
          var data = await r.json();
          if (!r.ok) throw new Error(data.error || ('Search failed (' + r.status + ')'));
          data = data.numbers || [];
          $('search-status').textContent = data.length + ' number' + (data.length === 1 ? '' : 's') + ' available';
          data.forEach(function (item) {
            var row = document.createElement('div');
            row.className = 'flex items-center justify-between rounded-xl border border-gray-200 bg-white px-4 py-3';
            row.innerHTML = '<div><div class="font-semibold text-[15px] text-gray-900">' + (item.friendlyName || item.phoneNumber) + '</div><div class="text-[12px] text-gray-500">' + ((item.locality || '') + (item.region ? ', ' + item.region : '')) + '</div></div><button class="btn-primary px-4 py-2 rounded-lg font-semibold text-[13px]">Choose</button>';
            row.querySelector('button').addEventListener('click', async function () {
              if (!confirm('Assign ' + (item.friendlyName || item.phoneNumber) + ' to your account?')) return;
              try {
                var resp = await window.bridgeFetch('/api/numbers/buy', {
                  method: 'POST',
                  body: { phoneNumber: item.phoneNumber }
                });
                var j = await resp.json();
                if (!resp.ok) throw new Error(j.error || ('Purchase failed (' + resp.status + ')'));
                $('search-status').textContent = 'Number assigned!';
              } catch (err) {
                $('search-status').textContent = err.message || String(err);
              }
            });
            $('search-results').appendChild(row);
          });
        } catch (err) {
          $('search-status').textContent = err.message || String(err);
        }
      });

      $('switch-to-buy').addEventListener('click', function () {
        $('area-code').focus();
      });
    });
  </script>
'''


# ---------------------------------------------------------------------------
# History page — real data
# ---------------------------------------------------------------------------

HISTORY_BODY_V2 = '''{sidebar}
    <main class="flex-1 overflow-y-auto custom-scrollbar bg-white relative rounded-tl-3xl border-l border-gray-200">
        <div class="max-w-[1100px] mx-auto px-8 py-8">
            <div class="flex items-center justify-between mb-8 flex-wrap gap-4">
                <div>
                    <h1 class="text-[28px] font-semibold text-gray-900">History</h1>
                    <p class="text-gray-500 text-[14px] mt-0.5">Every call Solana has handled.</p>
                </div>
                <div class="flex bg-gray-100 rounded-full p-1">
                    <button data-range="all" class="hist-filter px-5 py-2 rounded-full text-[14px] font-semibold bg-white shadow-sm text-gray-900">All</button>
                    <button data-range="today" class="hist-filter px-5 py-2 rounded-full text-[14px] font-medium text-gray-500">Today</button>
                    <button data-range="week" class="hist-filter px-5 py-2 rounded-full text-[14px] font-medium text-gray-500">This week</button>
                </div>
            </div>
            <div id="history-list" class="space-y-3"></div>
        </div>
    </main>'''


HISTORY_JS_V2 = '''
  <script>
    window.requireAuth && window.requireAuth();
    window.whenFirebase && window.whenFirebase(function (fb) {
      var uid = null, calls = [], range = 'all';
      var $ = function (id) { return document.getElementById(id); };

      function asDate(ts) { return ts && ts.toDate ? ts.toDate() : (ts ? new Date(ts) : null); }
      function fmtPhone(n) {
        if (!n) return '';
        var d = String(n).replace(/\\D/g, '');
        if (d.length === 11 && d[0] === '1') d = d.slice(1);
        if (d.length === 10) return '(' + d.slice(0,3) + ') ' + d.slice(3,6) + '-' + d.slice(6);
        return n;
      }
      function fmtDur(sec) {
        sec = sec || 0; var m = Math.floor(sec/60), s = sec % 60;
        return m + ':' + (s < 10 ? '0' : '') + s;
      }
      function startOfDay(d) { var x = new Date(d); x.setHours(0,0,0,0); return x; }
      function startOfWeek(d) {
        var x = startOfDay(d); var day = x.getDay();
        var diff = day === 0 ? -6 : 1 - day;
        x.setDate(x.getDate() + diff); return x;
      }

      function render() {
        var list = $('history-list');
        var now = new Date();
        var dayStart = startOfDay(now).getTime();
        var weekStart = startOfWeek(now).getTime();
        var filtered = calls.slice().sort(function (a, b) {
          var ta = asDate(a.startedAt), tb = asDate(b.startedAt);
          return (tb ? tb.getTime() : 0) - (ta ? ta.getTime() : 0);
        }).filter(function (c) {
          var t = asDate(c.startedAt); if (!t) return false;
          if (range === 'today') return t.getTime() >= dayStart;
          if (range === 'week') return t.getTime() >= weekStart;
          return true;
        });

        if (!filtered.length) {
          list.innerHTML = '<div class="py-20 text-center"><div class="w-14 h-14 mx-auto rounded-2xl bg-gray-100 flex items-center justify-center mb-4"><svg class="w-6 h-6 text-gray-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg></div><p class="text-[16px] font-medium text-gray-700">No calls in this range</p><p class="text-[13.5px] text-gray-400 mt-1">Call your Solana number to test it.</p></div>';
          return;
        }

        list.innerHTML = '';
        filtered.forEach(function (c) {
          var t = asDate(c.startedAt);
          var row = document.createElement('div');
          row.className = 'rounded-2xl border border-gray-100 bg-white p-5 hover:shadow-sm transition';
          row.innerHTML =
            '<div class="flex items-start gap-4">' +
              '<div class="w-10 h-10 rounded-xl bg-black flex items-center justify-center flex-shrink-0"><svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg></div>' +
              '<div class="flex-1 min-w-0">' +
                '<div class="flex items-center gap-2 flex-wrap">' +
                  '<div class="font-semibold text-[15px] text-gray-900">' + (fmtPhone(c.from) || 'Unknown') + '</div>' +
                  '<div class="text-[12px] text-gray-400 ml-auto">' + (t ? t.toLocaleString() : '') + '</div>' +
                '</div>' +
                '<div class="text-[13px] text-gray-500 mt-1">Duration: ' + fmtDur(c.durationSec) + ' · Status: ' + ((c.status || 'completed').replace('_',' ')) + '</div>' +
              '</div>' +
            '</div>';
          list.appendChild(row);
        });
      }

      document.querySelectorAll('.hist-filter').forEach(function (b) {
        b.addEventListener('click', function () {
          document.querySelectorAll('.hist-filter').forEach(function (x) {
            var on = x === b;
            x.classList.toggle('bg-white', on); x.classList.toggle('shadow-sm', on);
            x.classList.toggle('text-gray-900', on); x.classList.toggle('font-semibold', on);
            x.classList.toggle('text-gray-500', !on); x.classList.toggle('font-medium', !on);
          });
          range = b.dataset.range;
          render();
        });
      });

      fb.onAuthStateChanged(fb.auth, function (u) {
        if (!u) return;
        uid = u.uid;
        fb.onSnapshot(fb.collection(fb.db, 'users', uid, 'calls'), function (s) {
          calls = [];
          s.forEach(function (d) { var x = d.data(); x.id = d.id; calls.push(x); });
          render();
        });
        var so = document.getElementById('signout-btn');
        if (so) so.addEventListener('click', function () {
          fb.signOut(fb.auth).then(function () { window.location.href = 'login.html'; });
        });
      });
    });
  </script>
'''

def page_history(_ctx):
    body = HISTORY_BODY_V2.replace("{sidebar}", _render_sidebar("history"))
    return "History", "Every call Solana has handled.", body, ""


# ---------------------------------------------------------------------------
# Dashboard page — assemble fresh
# ---------------------------------------------------------------------------

def page_dashboard(_ctx):
    sidebar = _render_sidebar("home")
    body = sidebar + DASH_HOME + DASH_NUMBER + DASH_FINANCES
    return "Dashboard", "Your Vocallus dashboard.", body, ""


# ---------------------------------------------------------------------------
# Custom render: dashboard + history get our new JS
# ---------------------------------------------------------------------------

_prev_rp_final = render_page

def render_page(path, builder):
    html = _prev_rp_final(path, builder)
    name = Path(path).name
    extra = ""
    if name == "dashboard.html": extra = DASH_JS
    elif name == "history.html": extra = HISTORY_JS_V2
    if extra and "</body>" in html:
        html = html.replace("</body>", extra + "\n</body>", 1)
    if BRIDGE_HELPER not in html:
        html = html.replace("</head>", BRIDGE_HELPER + "\n</head>", 1)
    return html


PAGES = [
    ("index.html",               page_index),
    ("Pages/products.html",      page_products),
    ("Pages/solutions.html",     page_solutions),
    ("Pages/pricing.html",       page_pricing),
    ("Pages/resources.html",     page_resources),
    ("Pages/login.html",         page_login),
    ("Pages/signup.html",        page_signup),
    ("Pages/talk-to-sales.html", page_talk_to_sales),
    ("Pages/dashboard.html",     page_dashboard),
    ("Pages/solana.html",        page_solana),
    ("Pages/history.html",       page_history),
    ("Pages/calendar.html",      page_calendar),
]

# --- end edit.py: real Firestore data ---




# --- edit.py: unified sidebar + smooth transitions + real prompts ---

# ---------- CSS: fade transitions + auth gate ----------
_FADE_CSS = '''
    /* page transitions */
    body { transition: opacity .15s ease; }
    body.is-leaving { opacity: 0; }
    main, .page-body { opacity: 1; transition: opacity .2s ease; }
    body:not(.auth-ready) main, body:not(.auth-ready) .page-body { opacity: 0; }
    @media (prefers-reduced-motion: reduce) {
      body, main, .page-body { transition: none; }
      body:not(.auth-ready) main, body:not(.auth-ready) .page-body { opacity: 1; }
    }
'''

# ---------- Shared sidebar renderer ----------
_SIDEBAR_ITEMS = [
    ("home",     "dashboard.html",          "Home",     '<path d="M3 10.5L12 3l9 7.5V20a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline>', "2.2"),
    ("solana",   "solana.html",             "Solana",   '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>', "2"),
    ("calendar", "calendar.html",           "Calendar", '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line>', "2"),
    ("number",   "dashboard.html#number",   "Number",   '<path d="M15.05 5A5 5 0 0 1 19 8.95"></path><path d="M15.05 1A9 9 0 0 1 23 8.94"></path><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path>', "2"),
    ("history",  "history.html",            "History",  '<circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline>', "2"),
    ("finances", "dashboard.html#finances", "Finances", '<line x1="12" y1="1" x2="12" y2="23"></line><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path>', "2"),
]

def _render_sidebar(active):
    items_html = []
    for key, href, label, path, sw in _SIDEBAR_ITEMS:
        on = (key == active)
        cls = "bg-gray-200/80 text-gray-900" if on else "text-gray-500 hover:text-gray-900 hover:bg-gray-100"
        bar = "opacity-100" if on else "opacity-0"
        items_html.append(
            '                <a href="' + href + '" data-nav="' + key + '" class="app-tab relative flex flex-col items-center justify-center w-full py-2.5 rounded-xl transition-colors ' + cls + '">\n'
            '                    <div class="app-bar absolute left-0 top-1/2 -translate-y-1/2 w-1.5 h-8 bg-gray-900 rounded-r-full transition-opacity ' + bar + '"></div>\n'
            '                    <svg class="w-5 h-5 mb-1" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="' + sw + '" stroke-linecap="round" stroke-linejoin="round">' + path + '</svg>\n'
            '                    <span class="text-[11px] font-medium tracking-tight">' + label + '</span>\n'
            '                </a>'
        )
    items = "\n".join(items_html)
    return '''    <nav class="w-[88px] bg-[#f2f2f2] border-r border-gray-200 flex flex-col justify-between items-center py-6 flex-shrink-0 z-10">
        <div class="flex flex-col items-center w-full space-y-4">
            <a href="../index.html" class="mb-2 select-none">
                <img src="../Images/logo.png" alt="Vocallus" class="w-9 h-9 rounded-xl" />
            </a>
            <div class="flex flex-col w-full items-center space-y-2">
''' + items + '''
            </div>
        </div>
        <div class="flex flex-col w-full items-center space-y-4">
            <a href="#" class="text-gray-500 hover:text-gray-800 relative p-2 transition-colors">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path><path d="M13.73 21a2 2 0 0 1-3.46 0"></path></svg>
            </a>
            <button id="signout-btn" title="Sign out" class="text-gray-500 hover:text-gray-800 p-2 transition-colors">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>
            </button>
        </div>
    </nav>'''


# ---------- inject fade CSS + auth gate + smooth nav JS ----------
_prev_rp = render_page

_APP_PAGES = {"dashboard.html", "solana.html", "calendar.html", "history.html"}

_AUTH_GATE_JS = '''
  <script>
    // Hide main until Firebase auth resolves; then fade in.
    document.body.classList.remove('auth-ready');
    window.whenFirebase && window.whenFirebase(function (fb) {
      fb.onAuthStateChanged(fb.auth, function (user) {
        if (!user) { window.location.replace('login.html'); return; }
        requestAnimationFrame(function () {
          requestAnimationFrame(function () {
            document.body.classList.add('auth-ready');
          });
        });
      });
    });
    // Smooth internal link navigation
    (function () {
      var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      document.addEventListener('click', function (e) {
        if (reduce) return;
        if (e.defaultPrevented) return;
        if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        var a = e.target.closest('a[href]');
        if (!a) return;
        var href = a.getAttribute('href');
        if (!href || href.charAt(0) === '#') return;
        if (/^(https?:|mailto:|tel:)/i.test(href)) return;
        if (a.target && a.target !== '_self') return;
        try {
          var url = new URL(a.href, location.href);
          if (url.pathname === location.pathname && url.hash) return; // same page + hash: let default handle
        } catch (err) {}
        e.preventDefault();
        document.body.classList.add('is-leaving');
        setTimeout(function () { window.location.href = href; }, 150);
      });
      window.addEventListener('pageshow', function () {
        document.body.classList.remove('is-leaving');
      });
    })();
    // Hash-panel switching on dashboard
    (function () {
      if (!/dashboard\.html$/.test(location.pathname)) return;
      function activate(name) {
        document.querySelectorAll('.dash-tab').forEach(function (t) {
          var on = t.dataset.panel === name;
          t.classList.toggle('bg-gray-200/80', on);
          t.classList.toggle('text-gray-900', on);
          t.classList.toggle('text-gray-500', !on);
          var bar = t.querySelector('.dash-bar');
          if (bar) { bar.classList.toggle('opacity-100', on); bar.classList.toggle('opacity-0', !on); }
        });
        document.querySelectorAll('.panel').forEach(function (p) {
          p.classList.toggle('hidden', p.id !== 'panel-' + name);
        });
      }
      document.querySelectorAll('.app-tab[data-nav]').forEach(function (t) {
        t.addEventListener('click', function (e) {
          var href = t.getAttribute('href') || '';
          if (href.indexOf('dashboard.html#') !== 0) return; // other pages: default nav
          e.preventDefault();
          var p = href.split('#')[1];
          activate(p);
          history.replaceState(null, '', '#' + p);
        });
      });
      var initial = (location.hash || '').replace('#', '');
      if (initial && document.getElementById('panel-' + initial)) activate(initial);
      else activate('home');
    })();
  </script>
'''

def render_page(path, builder):
    html = _prev_rp(path, builder)
    name = Path(path).name
    # Inject fade CSS once
    if "page transitions" not in html:
        html = html.replace("</style>", _FADE_CSS + "\n  </style>", 1)
    # Inject auth gate + smooth nav on app pages
    if name in _APP_PAGES and "Hide main until Firebase auth resolves" not in html:
        html = html.replace("</body>", _AUTH_GATE_JS + "\n</body>", 1)
    return html


# ---------- Solana page: default prompt + live name swap + default Gemini ----------
_prev_solana = page_solana

DEFAULT_PROMPT = (
    "You are {NAME}, the friendly receptionist for {BUSINESS}. Greet callers warmly, "
    "ask how you can help, and keep every reply short and natural, like a real person "
    "on the phone. If they want an appointment, find a day and time that works, get "
    "their name, and confirm the day and time back to them. If you can't help with "
    "something, offer to take a message and say someone will call them back."
)

SOLANA_EXTRA_JS = '''
  <script>
    window.whenFirebase && window.whenFirebase(function (fb) {
      var $ = function (id) { return document.getElementById(id); };
      var DEFAULT_TPL = %DEFAULT_TPL%;
      var uid = null, business = 'our business', prevName = 'Solana';
      var nameInput = $('agent-name'), promptArea = $('system-prompt');
      if (!nameInput || !promptArea) return;

      function buildDefault(name, biz) {
        return DEFAULT_TPL.replace('{NAME}', name || 'Solana').replace('{BUSINESS}', biz || 'our business');
      }

      function applyUser(d) {
        business = (d && d.company) || 'our business';
        var name = (d && d.agentName) || 'Solana';
        var prompt = (d && d.systemPrompt) || buildDefault(name, business);
        if (!nameInput.value) nameInput.value = name;
        if (!promptArea.value) promptArea.value = prompt;
        prevName = name;
        var disp = $('agent-name-display');
        if (disp) disp.textContent = name;
      }

      fb.onAuthStateChanged(fb.auth, function (u) {
        if (!u) return;
        uid = u.uid;
        fb.getDoc(fb.doc(fb.db, 'users', uid)).then(function (snap) {
          if (snap.exists()) applyUser(snap.data());
          else applyUser({});
        });
      });

      // Live name -> prompt swap + sidebar card
      nameInput.addEventListener('input', function () {
        var oldName = prevName;
        var newName = nameInput.value || 'Solana';
        // Replace whole-word occurrences of oldName in the prompt
        if (oldName && oldName.length >= 2) {
          var re = new RegExp('\\\\b' + oldName.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&') + '\\\\b', 'gi');
          promptArea.value = promptArea.value.replace(re, newName);
        }
        prevName = newName;
        var disp = $('agent-name-display');
        if (disp) disp.textContent = newName;
      });

      // Reset to default
      var resetLink = document.createElement('button');
      resetLink.type = 'button';
      resetLink.className = 'mt-2 text-[12.5px] font-medium text-gray-500 hover:text-black underline';
      resetLink.textContent = 'Reset to default';
      resetLink.addEventListener('click', function () {
        promptArea.value = buildDefault(nameInput.value || 'Solana', business);
      });
      promptArea.parentNode.appendChild(resetLink);

      // Save both
      var saveBtn = $('save-prompt');
      if (saveBtn) {
        saveBtn.addEventListener('click', function () {
          if (!uid) return;
          var btn = this; btn.textContent = 'Saving…';
          fb.updateDoc(fb.doc(fb.db, 'users', uid), {
            agentName: nameInput.value.trim() || 'Solana',
            systemPrompt: promptArea.value.trim()
          }).then(function () {
            btn.textContent = 'Saved';
            setTimeout(function () { btn.textContent = 'Save changes'; }, 1200);
          }).catch(function () { btn.textContent = 'Save changes'; });
        });
      }

      // Presets use current agent name
      var PRESETS = {
        voice: 'You are {NAME}, a warm and friendly AI receptionist. Greet callers by name when possible, use natural conversational language, and always confirm the reason for the call before wrapping up.',
        booking: 'You are {NAME}, a booking-focused AI receptionist. Capture the caller\\'s name, preferred date, preferred time, and reason for visit, then confirm the appointment slot back to them.',
        support: 'You are {NAME}, a helpful support agent. Answer common questions clearly and briefly. If something is outside your knowledge, offer to take a callback message.'
      };
      document.querySelectorAll('.preset-btn').forEach(function (b) {
        b.addEventListener('click', function () {
          var tpl = PRESETS[b.dataset.preset] || '';
          promptArea.value = tpl.replace(/\\{NAME\\}/g, nameInput.value || 'Solana');
        });
      });

      // Default Gemini selected if no saved key
      fb.getDoc(fb.doc(fb.db, 'users', uid, 'private', 'ai')).then(function (snap) {
        var provider = snap.exists() ? (snap.data().provider || 'gemini') : 'gemini';
        var card = document.querySelector('.provider-card[data-provider="' + provider + '"]');
        if (card) card.click();
      }).catch(function () {
        var card = document.querySelector('.provider-card[data-provider="gemini"]');
        if (card) card.click();
      });
    });
  </script>
'''.replace("%DEFAULT_TPL%", repr(DEFAULT_PROMPT))

def page_solana(ctx):
    title, desc, body, main = _prev_solana(ctx)
    # Remove "Required for phone calls" if present
    body = body.replace(' <span class="ml-1 text-[10px] font-bold uppercase tracking-wider text-gray-500">Required for phone calls</span>', '')
    return title, desc, body, main


# ---------- final render: inject solana extra script ----------
_prev_rp2 = render_page

def render_page(path, builder):
    html = _prev_rp2(path, builder)
    if Path(path).name == "solana.html" and "Reset to default" not in html:
        html = html.replace("</body>", SOLANA_EXTRA_JS + "\n</body>", 1)
    return html


# Rebind PAGES so our page_solana is used
PAGES = [
    ("index.html",               page_index),
    ("Pages/products.html",      page_products),
    ("Pages/solutions.html",     page_solutions),
    ("Pages/pricing.html",       page_pricing),
    ("Pages/resources.html",     page_resources),
    ("Pages/login.html",         page_login),
    ("Pages/signup.html",        page_signup),
    ("Pages/talk-to-sales.html", page_talk_to_sales),
    ("Pages/dashboard.html",     page_dashboard),
    ("Pages/solana.html",        page_solana),
    ("Pages/history.html",       page_history),
    ("Pages/calendar.html",      page_calendar),
]

# --- end edit.py: unified sidebar + smooth transitions + real prompts ---




# --- edit.py: bug fixes for calendar/panel/buy/key ---

# ---------------------------------------------------------------------------
# 1. render_page: route ALL four app pages through DASHBOARD_SHELL,
#    no marketing header or footer.
# ---------------------------------------------------------------------------

_prev_rp_bugfix = render_page

_APP_PAGES_FIX = {"dashboard.html", "solana.html", "calendar.html", "history.html"}

def render_page(path, builder):
    name = Path(path).name

    if name in _APP_PAGES_FIX:
        depth = len(Path(path).parts) - 1
        ctx = Ctx(depth)
        title, description, content, _main = builder(ctx)
        head = HEAD.substitute(
            title=title,
            description=description,
            css=SHARED_CSS,
            favicon=ctx.img(FAVICON_IMAGE),
        )
        extra = ""
        if name == "dashboard.html":  extra = DASH_JS
        elif name == "solana.html":   extra = SOLANA_JS
        elif name == "history.html":  extra = HISTORY_JS_V2
        elif name == "calendar.html": extra = CALENDAR_JS

        html = DASHBOARD_SHELL.substitute(
            head=head,
            content=content,
            scripts=SHARED_JS + extra,
        )
        if "page transitions" not in html:
            html = html.replace("</style>", _FADE_CSS + "\n  </style>", 1)
        if "Hide main until Firebase auth resolves" not in html:
            html = html.replace("</body>", _AUTH_GATE_JS + "\n</body>", 1)
        if name == "dashboard.html" and "PANEL_FIX_MARKER" not in html:
            html = html.replace("</body>", _DASH_PANEL_FIX_JS + "\n</body>", 1)
        if name == "solana.html" and "SOLANA_KEY_FIX_MARKER" not in html:
            html = html.replace("</body>", _SOLANA_KEY_FIX_JS + "\n</body>", 1)
        return html

    return _prev_rp_bugfix(path, builder)


# ---------------------------------------------------------------------------
# 2. Dashboard panel switching — works with .app-tab[data-nav]
# ---------------------------------------------------------------------------

_DASH_PANEL_FIX_JS = '''
  <script>
    /* PANEL_FIX_MARKER */
    (function () {
      var path = window.location.pathname.replace(/\\\\/g, '/');
      if (!/dashboard\\.html$/.test(path)) return;

      function activate(name) {
        document.querySelectorAll('.panel').forEach(function (p) {
          p.classList.toggle('hidden', p.id !== 'panel-' + name);
        });
        document.querySelectorAll('.app-tab[data-nav]').forEach(function (t) {
          var on = t.dataset.nav === name;
          t.classList.toggle('bg-gray-200/80', on);
          t.classList.toggle('text-gray-900', on);
          t.classList.toggle('text-gray-500', !on);
          var bar = t.querySelector('.app-bar');
          if (bar) {
            bar.classList.toggle('opacity-100', on);
            bar.classList.toggle('opacity-0', !on);
          }
        });
      }

      document.querySelectorAll('.app-tab[data-nav]').forEach(function (t) {
        t.addEventListener('click', function (e) {
          var href = t.getAttribute('href') || '';
          var i = href.indexOf('#');
          if (i === -1) return;
          var target = href.slice(0, i);
          if (target && target !== 'dashboard.html') return;
          var panel = href.slice(i + 1);
          if (!document.getElementById('panel-' + panel)) return;
          e.preventDefault();
          activate(panel);
          if (history.replaceState) history.replaceState(null, '', '#' + panel);
        });
      });

      var initial = (location.hash || '').replace('#', '') || 'home';
      if (!document.getElementById('panel-' + initial)) initial = 'home';
      activate(initial);

      window.addEventListener('hashchange', function () {
        var h = (location.hash || '').replace('#', '') || 'home';
        if (document.getElementById('panel-' + h)) activate(h);
      });
    })();
  </script>
'''


# ---------------------------------------------------------------------------
# 3. Number buy — read data.numbers, disable Choose, live switch
# ---------------------------------------------------------------------------

_DASH_PANEL_FIX_JS += '''
  <script>
    /* NUMBER_BUY_FIX_MARKER */
    window.whenFirebase && window.whenFirebase(function (fb) {
      var $ = function (id) { return document.getElementById(id); };
      var searchBtn = $('search-numbers');
      if (!searchBtn) return;

      searchBtn.addEventListener('click', async function () {
        var ac = ($('area-code').value || '').trim();
        var status = $('search-status');
        var results = $('search-results');
        results.innerHTML = '';
        if (!/^\\d{3}$/.test(ac)) { status.textContent = 'Enter a 3-digit area code.'; return; }
        status.textContent = 'Searching…';
        searchBtn.disabled = true;
        try {
          var r = await window.bridgeFetch('/api/numbers/search?areaCode=' + ac);
          var data = await r.json();
          if (!r.ok) throw new Error(data.error || ('Search failed (' + r.status + ')'));
          var list = (data && data.numbers) ? data.numbers : [];
          if (!list.length) {
            status.textContent = 'No numbers in that area code, try another.';
            return;
          }
          status.textContent = list.length + ' number' + (list.length === 1 ? '' : 's') + ' available';
          list.forEach(function (item) {
            var row = document.createElement('div');
            row.className = 'flex items-center justify-between rounded-xl border border-gray-200 bg-white px-4 py-3';
            row.innerHTML =
              '<div>' +
                '<div class="font-semibold text-[15px] text-gray-900">' + (item.friendlyName || item.phoneNumber) + '</div>' +
                '<div class="text-[12px] text-gray-500">' + ((item.locality || '') + (item.region ? ', ' + item.region : '')) + '</div>' +
              '</div>' +
              '<button class="choose-btn btn-primary px-4 py-2 rounded-lg font-semibold text-[13px]">Choose</button>';
            var btn = row.querySelector('.choose-btn');
            btn.addEventListener('click', async function () {
              if (!confirm('Assign ' + (item.friendlyName || item.phoneNumber) + ' to your account?')) return;
              var allBtns = document.querySelectorAll('.choose-btn');
              allBtns.forEach(function (b) { b.disabled = true; b.style.opacity = '0.5'; });
              status.textContent = 'Setting up your number…';
              try {
                var resp = await window.bridgeFetch('/api/numbers/buy', {
                  method: 'POST',
                  body: { phoneNumber: item.phoneNumber }
                });
                var j = await resp.json();
                if (!resp.ok) throw new Error(j.error || ('Purchase failed (' + resp.status + ')'));
                status.textContent = 'Number assigned!';
              } catch (err) {
                status.textContent = err.message || String(err);
                allBtns.forEach(function (b) { b.disabled = false; b.style.opacity = ''; });
              }
            });
            results.appendChild(row);
          });
        } catch (err) {
          status.textContent = err.message || String(err);
        } finally {
          searchBtn.disabled = false;
        }
      });
    });
  </script>
'''


# ---------------------------------------------------------------------------
# 4. Solana key save — masked text, real validation, Replace button
# ---------------------------------------------------------------------------

_SOLANA_KEY_FIX_JS = '''
  <script>
    /* SOLANA_KEY_FIX_MARKER */
    window.whenFirebase && window.whenFirebase(function (fb) {
      var $ = function (id) { return document.getElementById(id); };
      var keyInput = $('api-key');
      var saveBtn  = $('save-key');
      var savedBox = $('key-saved');
      var masked   = $('key-masked');
      var replaceBtn = $('key-replace');
      if (!keyInput || !saveBtn || !savedBox) return;

      var keyDocRef = null;
      fb.onAuthStateChanged(fb.auth, function (user) {
        if (!user) return;
        keyDocRef = fb.doc(fb.db, 'users', user.uid, 'private', 'ai');
        // Load existing
        fb.getDoc(keyDocRef).then(function (snap) {
          if (snap.exists()) {
            var d = snap.data();
            var k = d.apiKey || '';
            masked.textContent = k.slice(0, 4) + '\\u2026' + k.slice(-4);
            savedBox.classList.remove('hidden');
            keyInput.style.display = 'none';
            saveBtn.style.display = 'none';
          }
        });
      });

      replaceBtn.addEventListener('click', function () {
        savedBox.classList.add('hidden');
        keyInput.value = '';
        keyInput.style.display = '';
        saveBtn.style.display = '';
        keyInput.focus();
      });

      // NOTE: the original save-key listener still fires too, but our new
      // listener (added later) will handle the same click. To avoid double
      // handling, capture the click in a capture-phase listener and stop
      // propagation before the old one runs.
      saveBtn.addEventListener('click', async function (e) {
        e.stopImmediatePropagation();
        e.preventDefault();
        var errBox = $('api-error'), errTitle = $('api-error-title'), errMsg = $('api-error-msg');
        function showErr(t, m) { errTitle.textContent = t; errMsg.textContent = m; errBox.classList.remove('hidden'); }
        function hideErr() { errBox.classList.add('hidden'); }
        hideErr();

        var user = fb.auth.currentUser;
        if (!user) { showErr('Not signed in', 'Please sign in again.'); return; }

        // Provider detection: whichever .provider-card has the black ring
        var active = document.querySelector('.provider-card.border-black, .provider-card.selected');
        var provider = active ? active.dataset.provider : null;
        if (!provider) { showErr('No provider selected', 'Pick a provider above.'); return; }

        var key = keyInput.value.trim();
        if (!key) { showErr('API key required', 'Paste a key from your ' + provider + ' account.'); return; }

        var orig = saveBtn.textContent;
        saveBtn.disabled = true;
        saveBtn.textContent = 'Checking key\\u2026';
        try {
          if (provider === 'gemini') {
            var r = await fetch('https://generativelanguage.googleapis.com/v1beta/models?key=' + encodeURIComponent(key));
            if (!r.ok) throw new Error("That key didn't work. Check it and try again.");
          } else if (provider === 'openai') {
            if (key.indexOf('sk-') !== 0) throw new Error('OpenAI keys start with "sk-".');
          } else if (provider === 'claude') {
            if (key.indexOf('sk-ant-') !== 0) throw new Error('Claude keys start with "sk-ant-".');
          }
          var model = provider === 'gemini' ? 'gemini-2.5-flash'
                    : provider === 'openai' ? 'gpt-4o-mini'
                    : 'claude-3-5-haiku-20241022';
          await fb.setDoc(fb.doc(fb.db, 'users', user.uid, 'private', 'ai'), {
            provider: provider, apiKey: key, model: model
          });
          masked.textContent = key.slice(0, 4) + '\\u2026' + key.slice(-4);
          savedBox.classList.remove('hidden');
          keyInput.value = '';
          keyInput.style.display = 'none';
          saveBtn.style.display = 'none';
        } catch (err) {
          showErr('Key check failed', err.message || String(err));
        } finally {
          saveBtn.disabled = false;
          saveBtn.textContent = orig;
        }
      }, true);  // capture phase: runs before the old listener
    });
  </script>
'''


# Rebind PAGES to the latest builders
PAGES = [
    ("index.html",               page_index),
    ("Pages/products.html",      page_products),
    ("Pages/solutions.html",     page_solutions),
    ("Pages/pricing.html",       page_pricing),
    ("Pages/resources.html",     page_resources),
    ("Pages/login.html",         page_login),
    ("Pages/signup.html",        page_signup),
    ("Pages/talk-to-sales.html", page_talk_to_sales),
    ("Pages/dashboard.html",     page_dashboard),
    ("Pages/solana.html",        page_solana),
    ("Pages/history.html",       page_history),
    ("Pages/calendar.html",      page_calendar),
]

# --- end edit.py: bug fixes for calendar/panel/buy/key ---




# --- edit.py: smooth header auth swap ---

# Strip any previous header-swap script, then inject a new one that:
#   • fades "Sign in" out over ~220ms
#   • fades the primary button out, swaps its text + href, fades it back in
#   • uses "Go to Dashboard" with an arrow instead of just "Dashboard"
#   • does nothing for signed-out visitors (default buttons stay)
#   • honors prefers-reduced-motion (instant swap, no fade)

_HEADER_SWAP_RE = re.compile(
    r'\s*<script>\s*window\.whenFirebase && window\.whenFirebase.*?</script>',
    re.DOTALL,
)

_NEW_HEADER_SWAP = '''
  <script>
    /* header-auth-swap */
    (function () {
      function run() {
        var fb = window.__fb;
        if (!fb) return;
        var header = document.querySelector('header');
        if (!header) return;

        var login   = header.querySelector('a[href$="login.html"]');
        var primary = header.querySelector(
          'a[href$="signup.html"].btn-primary, ' +
          'a[href$="signup.html"][class*="btn-primary"]'
        );
        if (!primary) return;

        var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        if (!reduce) {
          [login, primary].forEach(function (el) {
            if (el) el.style.transition = 'opacity .22s ease';
          });
        }

        fb.onAuthStateChanged(fb.auth, function (user) {
          if (!user) return; // signed out: leave defaults alone

          // Hide "Sign in"
          if (login && !login.dataset.authSwapped) {
            login.dataset.authSwapped = '1';
            if (reduce) {
              login.style.display = 'none';
            } else {
              login.style.opacity = '0';
              setTimeout(function () { login.style.display = 'none'; }, 220);
            }
          }

          // Swap primary button
          if (!primary.dataset.authSwapped) {
            primary.dataset.authSwapped = '1';

            var swap = function () {
              primary.setAttribute('href', 'Pages/dashboard.html');
              primary.innerHTML =
                'Go to Dashboard' +
                '<svg class="w-4 h-4 ml-2" viewBox="0 0 24 24" fill="none" ' +
                'stroke="currentColor" stroke-width="2.4" stroke-linecap="round" ' +
                'stroke-linejoin="round">' +
                '<path d="M5 12h14"></path><path d="M12 5l7 7-7 7"></path>' +
                '</svg>';
            };

            if (reduce) {
              swap();
            } else {
              primary.style.opacity = '0';
              setTimeout(function () {
                swap();
                primary.style.opacity = '1';
              }, 180);
            }
          }
        });
      }

      if (window.__fb) run();
      else window.addEventListener('firebase-ready', run, { once: true });
    })();
  </script>
'''

_prev_render_header_1__u3 = render_header

def render_header(ctx, current_page=""):
    html = _prev_render_header_1__u3(ctx, current_page)
    html = _HEADER_SWAP_RE.sub('', html)
    if "</header>" in html:
        html = html.replace("</header>", _NEW_HEADER_SWAP + "\n</header>", 1)
    return html

# --- end edit.py: smooth header auth swap ---




# --- edit.py: header auth swap (Talk to Sales / Dashboard) ---

# Strip any earlier header-swap scripts so only ours runs.
_HEADER_SWAP_RE = re.compile(
    r'\s*<script>\s*(?:/\* header-auth-swap \*/|\s*window\.whenFirebase && window\.whenFirebase).*?</script>',
    re.DOTALL,
)

_NEW_HEADER_SWAP = '''
  <script>
    /* header-auth-swap */
    (function () {
      function run() {
        var fb = window.__fb;
        if (!fb) return;
        var header = document.querySelector('header');
        if (!header) return;

        // The bordered "Talk to Sales" — same one on every marketing page.
        var secondary = header.querySelector(
          'a[href$="talk-to-sales.html"]:not(.btn-primary)'
        );
        // The primary "Try for free" button.
        var primary = header.querySelector(
          'a[href$="signup.html"].btn-primary, ' +
          'a[href$="signup.html"][class*="btn-primary"]'
        );
        var login = header.querySelector('a[href$="login.html"]');
        if (!primary) return;

        var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        if (!reduce) {
          [login, primary, secondary].forEach(function (el) {
            if (el) el.style.transition = 'opacity .2s ease';
          });
        }

        function hide(el, ms) {
          if (!el || el.dataset.authHidden) return;
          el.dataset.authHidden = '1';
          if (reduce) { el.style.display = 'none'; return; }
          el.style.opacity = '0';
          setTimeout(function () { el.style.display = 'none'; }, ms || 200);
        }

        function swapPrimary(text, href) {
          if (!primary || primary.dataset.authSwapped) return;
          primary.dataset.authSwapped = '1';
          var apply = function () {
            primary.textContent = text;
            primary.setAttribute('href', href);
            // Keep it looking like the current primary button.
            primary.classList.add('btn-primary');
            primary.classList.remove('border', 'border-neutral-200', 'text-neutral-800');
          };
          if (reduce) { apply(); return; }
          primary.style.opacity = '0';
          setTimeout(function () { apply(); primary.style.opacity = '1'; }, 180);
        }

        // -------- Default (signed out): relabel primary to Talk to Sales ----
        // Do this immediately, before auth resolves, so the button is never
        // "Try for free" for signed-out visitors.
        swapPrimary('Talk to Sales', 'Pages/talk-to-sales.html');
        // Now there are two Talk to Sales; keep the bordered one visible.

        fb.onAuthStateChanged(fb.auth, function (user) {
          if (!user) return;

          // Signed in: hide Sign in, hide the bordered duplicate, and
          // relabel the primary to Dashboard.
          hide(login, 200);
          hide(secondary, 200);

          // Undo the swap flag so we can change the label again.
          if (primary) primary.dataset.authSwapped = '';
          swapPrimary('Dashboard', 'Pages/dashboard.html');
        });
      }

      if (window.__fb) run();
      else window.addEventListener('firebase-ready', run, { once: true });
    })();
  </script>
'''

_prev_render_header_swap__u2 = render_header

def render_header(ctx, current_page=""):
    html = _prev_render_header_swap__u2(ctx, current_page)
    html = _HEADER_SWAP_RE.sub('', html)
    if "</header>" in html:
        html = html.replace("</header>", _NEW_HEADER_SWAP + "\n</header>", 1)
    return html

# --- end edit.py: header auth swap (Talk to Sales / Dashboard) ---




# --- edit.py: hero Talk to Sales + auth swap ---

# 1. Hero: "See the dashboard" -> "Talk to Sales", pointing at talk-to-sales.html

_HERO_BTN_OLD = (
    '                <a href="{ctx.u(\'Pages/dashboard.html\')}" '
    'class="inline-flex items-center justify-center px-7 py-3.5 rounded-xl '
    'font-bold text-[16px] tracking-[-0.01em] border border-neutral-200 '
    'text-neutral-800 hover:bg-neutral-50 transition">\n'
    "                  See the dashboard\n"
    "                </a>\n"
)
_HERO_BTN_NEW = (
    '                <a href="{ctx.u(\'Pages/talk-to-sales.html\')}" '
    'class="inline-flex items-center justify-center px-7 py-3.5 rounded-xl '
    'font-bold text-[16px] tracking-[-0.01em] border border-neutral-200 '
    'text-neutral-800 hover:bg-neutral-50 transition">\n'
    "                  Talk to Sales\n"
    "                </a>\n"
)

# Also catch the alternative hero form (in case a prior edit changed it)
_HERO_BTN_ALT = (
    'href="{ctx.u(\'Pages/dashboard.html\')}" class="inline-flex items-center '
    'justify-center px-7 py-3.5 rounded-xl font-bold text-[16px] '
    'tracking-[-0.01em] border border-neutral-200 text-neutral-800 '
    'hover:bg-neutral-50 transition">\n'
    "                  See the dashboard\n"
)

_prev_page_index = page_index

def page_index(ctx):
    title, desc, content, main = _prev_page_index(ctx)
    if "See the dashboard" in content:
        if _HERO_BTN_OLD in content:
            content = content.replace(_HERO_BTN_OLD, _HERO_BTN_NEW, 1)
        else:
            # Fallback: swap just the label + target string if exact markup drifted
            content = content.replace(
                "Pages/dashboard.html')}\" class=\"inline-flex items-center justify-center px-7 py-3.5 rounded-xl font-bold text-[16px] tracking-[-0.01em] border border-neutral-200 text-neutral-800 hover:bg-neutral-50 transition\">\n                  See the dashboard",
                "Pages/talk-to-sales.html')}\" class=\"inline-flex items-center justify-center px-7 py-3.5 rounded-xl font-bold text-[16px] tracking-[-0.01em] border border-neutral-200 text-neutral-800 hover:bg-neutral-50 transition\">\n                  Talk to Sales",
                1,
            )
            # Last-resort: just relabel
            content = content.replace("See the dashboard", "Talk to Sales")
    return title, desc, content, main


# 2. Header: remove any previous swap script that relabeled the primary button

_HEADER_SWAP_RE = re.compile(
    r'\s*<script>\s*(?:/\* header-auth-swap \*/|\s*window\.whenFirebase && window\.whenFirebase).*?</script>',
    re.DOTALL,
)

# 3. New script: leaves "Try for free" alone; swaps every "Talk to Sales"
#    link to "Dashboard" when the user is signed in.

_NEW_SWAP_SCRIPT = '''
  <script>
    /* talk-to-sales-auth-swap */
    (function () {
      function run() {
        var fb = window.__fb;
        if (!fb) return;
        var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

        // Every "Talk to Sales" link on the page (header + hero).
        function talkButtons() {
          return Array.prototype.slice.call(
            document.querySelectorAll('a[href$="talk-to-sales.html"]')
          );
        }

        // Also the small bordered header button is an <a>; both get swapped.
        var targets = talkButtons();
        if (!targets.length) return;

        if (!reduce) {
          targets.forEach(function (el) { el.style.transition = 'opacity .2s ease'; });
        }

        function applySwap() {
          targets.forEach(function (el) {
            if (el.dataset.authSwapped) return;
            el.dataset.authSwapped = '1';
            var doIt = function () {
              el.textContent = 'Dashboard';
              el.setAttribute('href', 'Pages/dashboard.html');
            };
            if (reduce) { doIt(); return; }
            el.style.opacity = '0';
            setTimeout(function () { doIt(); el.style.opacity = '1'; }, 180);
          });
        }

        // Also hide the small "Sign in" link when signed in (unchanged behavior).
        var login = document.querySelector('header a[href$="login.html"]');
        function hideLogin() {
          if (!login || login.dataset.authHidden) return;
          login.dataset.authHidden = '1';
          if (reduce) { login.style.display = 'none'; return; }
          login.style.opacity = '0';
          setTimeout(function () { login.style.display = 'none'; }, 200);
        }

        fb.onAuthStateChanged(fb.auth, function (user) {
          if (!user) return;
          applySwap();
          hideLogin();
        });
      }

      if (window.__fb) run();
      else window.addEventListener('firebase-ready', run, { once: true });
    })();
  </script>
'''

_prev_render_header_swap__u1 = render_header

def render_header(ctx, current_page=""):
    html = _prev_render_header_swap__u1(ctx, current_page)
    html = _HEADER_SWAP_RE.sub('', html)
    if "</header>" in html:
        html = html.replace("</header>", _NEW_SWAP_SCRIPT + "\n</header>", 1)
    # Also handle Talk to Sales buttons in the body (the hero one). Inject
    # the same script near the end of <body> so it can find them after render.
    return html


# Body-level copy of the same swap (for the hero button)
_BODY_SWAP_SCRIPT = '''
  <script>
    /* talk-to-sales-auth-swap-body */
    window.whenFirebase && window.whenFirebase(function (fb) {
      var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      fb.onAuthStateChanged(fb.auth, function (user) {
        if (!user) return;
        var btns = document.querySelectorAll('main a[href$="talk-to-sales.html"]');
        btns.forEach(function (el) {
          if (el.dataset.authSwapped) return;
          el.dataset.authSwapped = '1';
          var doIt = function () {
            el.textContent = 'Dashboard';
            el.setAttribute('href', 'Pages/dashboard.html');
          };
          if (reduce) { doIt(); return; }
          el.style.transition = 'opacity .2s ease';
          el.style.opacity = '0';
          setTimeout(function () { doIt(); el.style.opacity = '1'; }, 180);
        });
      });
    });
  </script>
'''

_prev_rp_hero = render_page

def render_page(path, builder):
    html = _prev_rp_hero(path, builder)
    name = Path(path).name
    # Only marketing pages that contain a hero "Talk to Sales" need this.
    if name in ("index.html",) and "talk-to-sales-auth-swap-body" not in html:
        if "</body>" in html:
            html = html.replace("</body>", _BODY_SWAP_SCRIPT + "\n</body>", 1)
    return html

# --- end edit.py: hero Talk to Sales + auth swap ---























# --- vocallus_update_v2 ---

import re as _re_v2

BRIDGE = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run"
STRIPE_PUBLISHABLE_KEY = "pk_live_51UMzQBBlomEBThpkMWidPnPgr0j25tV3TpUb15xe3IqzicOUhqiNiGycJqaO3VBzBYSVna4QBmRI5GlS7e8Qx8nZ00yQhomtn9"


# ===========================================================================
# PRICING — 2 plans, checkout redirect, current-plan disabled
# ===========================================================================

PRICING_INNER = """
        <div class="text-center max-w-[720px] mx-auto">
          <span class="inline-flex items-center rounded-full bg-[#111111] border border-[#111111] px-3.5 py-1.5 text-[13px] font-semibold text-white">Pricing</span>
          <h2 class="mt-5 text-3xl sm:text-4xl lg:text-[44px] font-bold leading-[1.12] tracking-[-0.03em] text-[#111111]">Simple pricing that scales</h2>
          <p class="mt-5 text-[17px] leading-[1.6] text-[#55565B]">Two plans. Cancel anytime.</p>
        </div>
        <div class="mt-20 grid grid-cols-1 lg:grid-cols-2 gap-6 items-start max-w-[900px] mx-auto">
          <div class="rounded-3xl border border-gray-300 ring-2 ring-black/5 bg-white p-8 shadow-xs flex flex-col">
            <div class="flex items-center justify-between gap-3">
              <h3 class="text-[19px] font-bold tracking-tight text-[#111111]">Pro</h3>
              <span class="inline-flex items-center rounded-full bg-[#111111] border border-[#111111] px-3 py-1 text-[12px] font-semibold text-white">Most popular</span>
            </div>
            <p class="mt-2.5 text-[15.5px] leading-[1.6] text-[#55565B]">Bring your own Gemini API key.</p>
            <div class="mt-6 flex items-end gap-1.5">
              <span class="text-[40px] font-extrabold leading-none tracking-[-0.04em] text-[#111111]">$14.99</span>
              <span class="pb-1 text-[14px] font-medium text-neutral-500">/ month</span>
            </div>
            <ul class="mt-7 space-y-3 flex-1">
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Bring your own Gemini API key</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>1 phone number</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Calendar booking</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Call history</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Up to 300 minutes / month</li>
            </ul>
            <div class="mt-8">
              <a href="#" data-plan-btn="pro" class="plan-btn btn-primary inline-flex w-full items-center justify-center px-6 py-3 rounded-xl font-bold text-[15.5px] tracking-[-0.01em] shadow-xs">Choose Pro</a>
            </div>
          </div>
          <div class="rounded-3xl border border-neutral-100 bg-white p-8 shadow-xs flex flex-col">
            <h3 class="text-[19px] font-bold tracking-tight text-[#111111]">Max</h3>
            <p class="mt-2.5 text-[15.5px] leading-[1.6] text-[#55565B]">AI included — no API key needed.</p>
            <div class="mt-6 flex items-end gap-1.5">
              <span class="text-[40px] font-extrabold leading-none tracking-[-0.04em] text-[#111111]">$99.99</span>
              <span class="pb-1 text-[14px] font-medium text-neutral-500">/ month</span>
            </div>
            <ul class="mt-7 space-y-3 flex-1">
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>AI included (no API key)</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>1 phone number</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Calendar booking</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Call history</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Up to 1,500 minutes / month</li>
              <li class="flex items-start gap-2.5 text-[15px] text-[#55565B]"><span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>Priority support</li>
            </ul>
            <div class="mt-8">
              <a href="#" data-plan-btn="max" class="plan-btn inline-flex w-full items-center justify-center px-6 py-3 rounded-xl font-bold text-[15.5px] border border-neutral-200 text-neutral-800 hover:bg-neutral-50 transition shadow-xs">Choose Max</a>
            </div>
          </div>
        </div>
"""

PRICING_JS = """
  <script>
    window.whenFirebase && window.whenFirebase(function (fb) {
      var plan = 'none', user = fb.auth.currentUser;
      function paint() {
        document.querySelectorAll('.plan-btn').forEach(function (b) {
          var p = b.dataset.planBtn;
          var lbl = p === 'pro' ? 'Choose Pro' : 'Choose Max';
          if (user && plan === p) {
            b.textContent = 'Current plan';
            b.classList.add('opacity-60','pointer-events-none');
            b.setAttribute('href','#');
          } else {
            b.textContent = lbl;
            b.classList.remove('opacity-60','pointer-events-none');
            b.setAttribute('href', user ? ('checkout.html?plan=' + p) : ('signup.html?plan=' + p));
          }
        });
      }
      fb.onAuthStateChanged(fb.auth, function (u) {
        user = u;
        if (!u) { plan = 'none'; paint(); return; }
        fb.onSnapshot(fb.doc(fb.db, 'users', u.uid), function (s) {
          plan = s.exists() ? (s.data().plan || 'none') : 'none';
          paint();
        });
      });
    });
  </script>
"""

def page_pricing(_ctx):
    return ("Pricing", "Simple pricing for Vocallus.",
            section_wrap("pricing", PRICING_INNER) + PRICING_JS, "")


# ===========================================================================
# CHECKOUT PAGE (new)
# ===========================================================================

CHECKOUT_BODY = """
      <div class="max-w-[1200px] mx-auto px-6 lg:px-12 py-16 w-full">
        <div class="mb-10">
          <a href="pricing.html" class="inline-flex items-center gap-1.5 text-[14px] font-medium text-neutral-500 hover:text-black transition">
            <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 18l-6-6 6-6"/></svg>
            Back to pricing
          </a>
        </div>
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
          <div class="lg:col-span-5">
            <div class="rounded-3xl border border-neutral-100 bg-white p-8 shadow-xs">
              <div class="text-[12px] font-semibold uppercase tracking-[0.08em] text-neutral-400 mb-3">Order summary</div>
              <div id="summary-title" class="text-[24px] font-bold tracking-tight text-[#111111]">Vocallus</div>
              <div id="summary-price" class="mt-1.5 text-[16px] font-medium text-neutral-500">—</div>
              <ul id="summary-features" class="mt-6 space-y-2.5"></ul>
              <div class="mt-6 pt-6 border-t border-neutral-100 text-[13px] text-neutral-500">
                Billed monthly. Cancel anytime.
              </div>
            </div>
          </div>
          <div class="lg:col-span-7">
            <div id="pay-wrap" class="rounded-3xl border border-neutral-100 bg-white p-8 shadow-xs">
              <div id="payment-element" class="min-h-[240px]"></div>
              <button id="pay-btn" class="btn-primary w-full mt-6 inline-flex items-center justify-center px-6 py-4 rounded-xl font-bold text-[16px] tracking-[-0.01em] shadow-sm">Subscribe</button>
              <div class="mt-4 flex items-center justify-center gap-2 text-[12.5px] text-neutral-400">
                <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                Payments secured by Stripe
              </div>
            </div>
            <div id="pay-status" class="hidden mt-6 rounded-2xl border p-5"></div>
          </div>
        </div>
      </div>
"""

CHECKOUT_JS = """
  <script src="https://js.stripe.com/v3/"></script>
  <script>
    window.requireAuth && window.requireAuth();
    (function () {
      var plan = (new URLSearchParams(location.search).get('plan') || '').toLowerCase();
      if (plan !== 'pro' && plan !== 'max') { location.replace('pricing.html'); return; }
      var PRICE = plan === 'pro' ? '$14.99/month' : '$99.99/month';
      var LABEL = plan === 'pro' ? 'Vocallus Pro' : 'Vocallus Max';
      var FEATS = plan === 'pro'
        ? ['Bring your own Gemini API key','1 phone number','Calendar booking','Call history','Up to 300 minutes / month']
        : ['AI included (no API key)','1 phone number','Calendar booking','Call history','Up to 1,500 minutes / month','Priority support'];
      var st = document.getElementById('summary-title');
      var sp = document.getElementById('summary-price');
      var su = document.getElementById('summary-features');
      if (st) st.textContent = LABEL;
      if (sp) sp.textContent = PRICE;
      if (su) {
        su.innerHTML = '';
        FEATS.forEach(function (f) {
          var li = document.createElement('li');
          li.className = 'flex items-start gap-2.5 text-[15px] text-[#55565B]';
          li.innerHTML = '<span class="mt-[7px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>' + f;
          su.appendChild(li);
        });
      }
      var pb = document.getElementById('pay-btn');
      if (pb) pb.textContent = 'Subscribe — ' + PRICE;

      function setStatus(kind, html) {
        var el = document.getElementById('pay-status');
        if (!el) return;
        el.classList.remove('hidden','border-green-200','bg-green-50','text-green-800','border-red-200','bg-red-50','text-red-800');
        if (kind === 'ok') el.classList.add('border-green-200','bg-green-50','text-green-800');
        if (kind === 'err') el.classList.add('border-red-200','bg-red-50','text-red-800');
        el.innerHTML = html;
      }

      window.whenFirebase && window.whenFirebase(async function (fb) {
        var user = fb.auth.currentUser;
        if (!user) return;
        var token = await user.getIdToken();
        var stripe = Stripe('%STRIPE_PK%');
        var r = await fetch('%BRIDGE%/api/billing/subscribe', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
          body: JSON.stringify({ plan: plan })
        });
        var data = await r.json().catch(function () { return {}; });
        if (!r.ok) { setStatus('err', 'Error: ' + (data.error || r.status)); return; }
        if (data.updated) {
          var pw = document.getElementById('pay-wrap');
          if (pw) pw.classList.add('hidden');
          setStatus('ok', '<div class="font-semibold">Your plan was changed to ' + (plan === 'pro' ? 'Pro' : 'Max') + '.</div><a href="dashboard.html" class="inline-block mt-3 font-semibold underline">Go to dashboard</a>');
          return;
        }
        if (!data.clientSecret) { setStatus('err', 'Error: ' + (data.error || 'Missing client secret')); return; }
        var elements = stripe.elements({
          clientSecret: data.clientSecret,
          appearance: {
            theme: 'stripe',
            variables: { colorPrimary: '#111111', colorText: '#111111', fontFamily: 'Plus Jakarta Sans, sans-serif', borderRadius: '12px' }
          },
          fonts: [{ cssSrc: 'https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600' }]
        });
        var payment = elements.create('payment', { layout: 'tabs' });
        payment.mount('#payment-element');
        var btn = document.getElementById('pay-btn');
        btn.addEventListener('click', async function () {
          btn.disabled = true;
          var orig = btn.textContent;
          btn.textContent = 'Processing…';
          var res = await stripe.confirmPayment({
            elements: elements,
            redirect: 'if_required',
            confirmParams: { return_url: 'https://vocallus.netlify.app/Pages/dashboard.html?paid=1' }
          });
          if (res.error) {
            setStatus('err', res.error.message || 'Payment failed');
            btn.disabled = false;
            btn.textContent = orig;
          } else {
            location.href = 'dashboard.html?paid=1';
          }
        });
      });
    })();
  </script>
""".replace("%STRIPE_PK%", STRIPE_PUBLISHABLE_KEY).replace("%BRIDGE%", BRIDGE)


def page_checkout(_ctx):
    return "Checkout", "Complete your Vocallus subscription.", CHECKOUT_BODY, ""


# ===========================================================================
# SIGNUP PLAN REDIRECT — replaces the signup JS so ?plan= goes to checkout
# ===========================================================================

SIGNUP_JS = """
  <script>
    window.redirectIfAuthed && window.redirectIfAuthed('dashboard.html');
    window.whenFirebase && window.whenFirebase(function (fb) {
      var errEl = document.getElementById('signup-error');
      function showErr(m) { errEl.textContent = m; errEl.classList.remove('hidden'); }
      function hideErr() { errEl.classList.add('hidden'); }
      var plan = (new URLSearchParams(location.search).get('plan') || '').toLowerCase();
      var DEST = (plan === 'pro' || plan === 'max') ? ('checkout.html?plan=' + plan) : 'dashboard.html';

      function ensureUserDoc(user, extra) {
        var ref = fb.doc(fb.db, 'users', user.uid);
        return fb.getDoc(ref).then(function (snap) {
          if (!snap.exists()) {
            return fb.setDoc(ref, {
              name: (extra && extra.name) || user.displayName || '',
              email: user.email || '',
              company: (extra && extra.company) || '',
              plan: 'none',
              agentName: 'Solana',
              systemPrompt: 'You are Solana, the friendly receptionist for our business. Greet callers warmly, ask how you can help, and keep every reply short and natural, like a real person on the phone. If they want an appointment, find a day and time that works, get their name, and confirm the day and time back to them. If you can\\'t help with something, offer to take a message and say someone will call them back.',
              createdAt: fb.serverTimestamp()
            });
          }
          return snap.data().name ? Promise.resolve() : fb.updateDoc(ref, { name: user.displayName || '' });
        });
      }

      document.getElementById('google-signup').addEventListener('click', function () {
        hideErr();
        fb.signInWithPopup(fb.auth, new fb.GoogleAuthProvider())
          .then(function (res) { return ensureUserDoc(res.user); })
          .then(function () { window.location.href = DEST; })
          .catch(function (e) { showErr(e.message || String(e)); });
      });

      document.getElementById('signup-form').addEventListener('submit', function (e) {
        e.preventDefault();
        hideErr();
        var name = this.name.value.trim();
        var email = this.email.value.trim();
        var company = this.company.value.trim();
        var pw = this.password.value;
        if (pw.length < 6) { showErr('Password must be at least 6 characters.'); return; }
        fb.createUserWithEmailAndPassword(fb.auth, email, pw)
          .then(function (cred) {
            return fb.updateProfile(cred.user, { displayName: name })
              .then(function () { return ensureUserDoc(cred.user, { name: name, company: company }); });
          })
          .then(function () { window.location.href = DEST; })
          .catch(function (e) { showErr(e.message || String(e)); });
      });
    });
  </script>
"""


# ===========================================================================
# DEMO / PAID BANNER on app pages
# ===========================================================================

BANNER_SNIPPET = """
  <div id="demo-banner" class="hidden w-full bg-black text-white text-[13.5px] py-2.5 px-4 items-center justify-center gap-3 z-50">
    <span>Demo mode — Upgrade for phone calls</span>
    <a href="pricing.html" class="font-semibold underline decoration-white/60 underline-offset-2 hover:decoration-white">Upgrade</a>
  </div>
  <div id="paid-banner" class="hidden w-full bg-green-600 text-white text-[13.5px] py-2.5 px-4 text-center z-50"></div>
  <script>
    window.whenFirebase && window.whenFirebase(function (fb) {
      fb.onAuthStateChanged(fb.auth, function (u) {
        if (!u) return;
        fb.onSnapshot(fb.doc(fb.db, 'users', u.uid), function (snap) {
          var plan = snap.exists() ? (snap.data().plan || 'none') : 'none';
          var active = (plan === 'pro' || plan === 'max');
          var d = document.getElementById('demo-banner');
          if (d) {
            d.classList.toggle('hidden', active);
            d.classList.toggle('flex', !active);
          }
          var params = new URLSearchParams(location.search);
          if (params.get('paid') === '1') {
            var p = document.getElementById('paid-banner');
            if (p) {
              p.classList.remove('hidden');
              if (active) {
                p.textContent = "You're on " + (plan === 'pro' ? 'Pro' : 'Max') + '!';
                setTimeout(function () { p.classList.add('hidden'); }, 4000);
                if (history.replaceState) {
                  history.replaceState(null, '', location.pathname + location.hash);
                }
              } else {
                p.textContent = 'Payment received — activating your plan…';
              }
            }
          }
        });
      });
    });
  </script>
"""

_APP_PAGES_V2 = {"dashboard.html", "solana.html", "calendar.html", "history.html"}

_prev_render_page_v2 = render_page

def render_page(path, builder):
    html = _prev_render_page_v2(path, builder)
    name = Path(path).name

    # Demo banner on every app page
    if name in _APP_PAGES_V2 and 'id="demo-banner"' not in html:
        m = _re_v2.search(r'<body[^>]*>', html)
        if m:
            html = html[:m.end()] + BANNER_SNIPPET + html[m.end():]

    # Checkout JS
    if name == "checkout.html" and 'js.stripe.com/v3' not in html:
        html = html.replace("</body>", CHECKOUT_JS + "\n</body>", 1)

    return html


# Rebind PAGES to include checkout + the new pricing
PAGES = [
    ("index.html",               page_index),
    ("Pages/products.html",      page_products),
    ("Pages/solutions.html",     page_solutions),
    ("Pages/pricing.html",       page_pricing),
    ("Pages/resources.html",     page_resources),
    ("Pages/login.html",         page_login),
    ("Pages/signup.html",        page_signup),
    ("Pages/talk-to-sales.html", page_talk_to_sales),
    ("Pages/dashboard.html",     page_dashboard),
    ("Pages/solana.html",        page_solana),
    ("Pages/history.html",       page_history),
    ("Pages/calendar.html",      page_calendar),
    ("Pages/checkout.html",      page_checkout),
]

# --- end vocallus_update_v2 ---























































































































# --- deepseek_python.py: header/hero auth buttons ---
import re as _re_auth

_DP_FB = """
      const { initializeApp, getApps } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js");
      const app = getApps().length ? getApps()[0] : initializeApp({
        apiKey: "AIzaSyBqMft1lyqV3C1iD8V_X941fnQhHJXOOfU",
        authDomain: "vocallus.com",
        projectId: "vocallus-aa81e",
        storageBucket: "vocallus-aa81e.firebasestorage.app",
        messagingSenderId: "997486177218",
        appId: "1:997486177218:web:7c4741dbd450549140845b"
      });
"""

# ======================= header / hero buttons =======================

_AUTH_BTN_CSS = """
  <style>
    /* AUTH_BTN_CSS_MARKER */
    [data-auth-swap], [data-auth-hide], [data-auth-logout] { opacity: 0; transition: opacity .12s ease; }
    html.auth-ready [data-auth-swap], html.auth-ready [data-auth-hide], html.auth-ready [data-auth-logout] { opacity: 1; }
    .auth-gone { display: none !important; }
    @media (prefers-reduced-motion: reduce) {
      [data-auth-swap], [data-auth-hide], [data-auth-logout] { transition: none; }
    }
  </style>
"""

_AUTH_BTN_JS = """
  <script type="module">
    /* AUTH_BTN_MARKER */
    const root = document.documentElement;
    const fallback = setTimeout(() => root.classList.add('auth-ready'), 1200);

    document.querySelectorAll('[data-auth-swap], [data-auth-logout]').forEach(a => {
      a.dataset.label = a.textContent.trim();
      a.dataset.href0 = a.getAttribute('href');
      a.dataset.cls0 = a.className;
    });

    let doSignOut = null;
    document.querySelectorAll('[data-auth-logout]').forEach(a => {
      a.addEventListener('click', async (e) => {
        if (a.dataset.mode !== 'logout' || !doSignOut) return;
        e.preventDefault();
        e.stopImmediatePropagation();
        document.body.classList.add('is-leaving');
        try { await doSignOut(); } catch (err) {}
        window.location.reload();
      }, true);
    });

    function apply(user) {
      document.querySelectorAll('[data-auth-logout]').forEach(a => {
        if (user) { a.textContent = 'Log out'; a.setAttribute('href', '#'); a.dataset.mode = 'logout'; }
        else { a.textContent = a.dataset.label; a.setAttribute('href', a.dataset.href0); a.dataset.mode = ''; }
      });
      document.querySelectorAll('[data-auth-swap]').forEach(a => {
        if (user) { a.textContent = 'Dashboard'; a.setAttribute('href', a.dataset.dash); a.className = a.dataset.dashCls; }
        else { a.textContent = a.dataset.label; a.setAttribute('href', a.dataset.href0); a.className = a.dataset.cls0; }
      });
      document.querySelectorAll('[data-auth-hide]').forEach(el => el.classList.toggle('auth-gone', !!user));
      clearTimeout(fallback);
      requestAnimationFrame(() => root.classList.add('auth-ready'));
    }

    try {
""" + _DP_FB + """
      const { getAuth, onAuthStateChanged, signOut } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
      const auth = getAuth(app);
      doSignOut = () => signOut(auth);
      onAuthStateChanged(auth, apply);
    } catch (e) {
      apply(null);
    }
  </script>
"""

# ======================= login / signup fade =======================

_DP_LOGIN_JS = """
  <script type="module">
    /* SF_LOGIN_MARKER */
    try {
""" + _DP_FB + """
      const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
      onAuthStateChanged(getAuth(app), (user) => { if (user) document.body.classList.add('is-leaving'); });
    } catch (e) {}
  </script>
"""

# ======================= app pages: scrolling =======================

_DP_SCROLL_CSS = """
  <style>
    /* DP_SCROLL_CSS */
    body > * { min-height: 0; }
    main { min-height: 0 !important; overflow-y: auto !important; }
    #panel-home, #panel-number, #panel-finances { padding-bottom: 6rem; }
    /* Demo / paid banners: small floating pill instead of a giant black column */
    #demo-banner, #paid-banner {
      position: fixed !important; left: 50%; bottom: 20px; top: auto !important;
      transform: translateX(-50%); width: auto !important; max-width: calc(100vw - 32px);
      border-radius: 9999px; padding: 10px 18px !important; z-index: 60;
      box-shadow: 0 8px 24px rgba(0,0,0,.18); white-space: nowrap;
      animation: vcPillIn .2s ease-out both;
    }
    .vc-spin { animation: vcSpin .8s linear infinite; }
    @keyframes vcSpin { to { transform: rotate(360deg); } }
    .vd-dot { display: inline-block; margin-right: 2px; animation: vdBlink 1.2s infinite both; }
    .vd-dot:nth-child(2) { animation-delay: .2s; } .vd-dot:nth-child(3) { animation-delay: .4s; }
    @keyframes vdBlink { 0%, 80%, 100% { opacity: .25; } 40% { opacity: 1; } }
    @keyframes vcPillIn { from { opacity: 0; transform: translate(-50%, 8px); } to { opacity: 1; transform: translate(-50%, 0); } }
    @media (prefers-reduced-motion: reduce) { #demo-banner, #paid-banner { animation: none; } }
  </style>
"""

# ======================= dashboard: greeting fade =======================

_DP_DASH_HEAD = """
  <script>document.documentElement.classList.add('dash-loading');</script>
  <style>
    /* SF_DASH_CSS */
    main > * { transition: opacity .15s ease; }
    html.dash-loading main > * { opacity: 0; }
    #panel-home h1, #banner-line { opacity: 0 !important; transition: opacity .2s ease !important; }
    html.greet-ready #panel-home h1, html.greet-ready #banner-line { opacity: 1 !important; }
    @media (prefers-reduced-motion: reduce) {
      main > *, #panel-home h1, #banner-line { transition: none !important; }
    }
  </style>
"""

_DP_DASH_JS = """
  <script type="module">
    /* SF_DASH_MARKER */
    const root = document.documentElement;
    const reveal = () => root.classList.remove('dash-loading');
    const showGreeting = () => root.classList.add('greet-ready');
    const fallback = setTimeout(() => { reveal(); showGreeting(); }, 2000);
    const greet = () => { const h = new Date().getHours(); return h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening'; };

    try {
""" + _DP_FB + """
      const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
      const { getFirestore, doc, getDoc } =
        await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
      const auth = getAuth(app), db = getFirestore(app);

      onAuthStateChanged(auth, async (user) => {
        if (!user) return;
        const h1 = document.querySelector('#panel-home h1');

        const [userRes] = await Promise.allSettled([getDoc(doc(db, 'users', user.uid))]);

        let name = '';
        if (userRes.status === 'fulfilled' && userRes.value.exists()) name = userRes.value.data().name || '';
        name = (name || user.displayName || (user.email || '').split('@')[0] || 'there').trim().split(' ')[0];
        if (h1) {
          h1.innerHTML = greet() + ', <span id="greeting-name"></span>';
          h1.querySelector('#greeting-name').textContent = name;
        }

        clearTimeout(fallback);
        requestAnimationFrame(() => { reveal(); requestAnimationFrame(showGreeting); });
      });
    } catch (e) {
      console.error('Vocallus dashboard:', e);
      reveal(); showGreeting();
    }
  </script>
"""

# ======================= dashboard: Number tab =======================

_DP_FORWARD_JS = r"""
        /* ---------- Keep your business number: call forwarding steps (VN_FORWARD_CARD) ---------- */
        const digits10 = (v) => { let x = String(v || '').replace(/\D/g, ''); if (x.length === 11 && x[0] === '1') x = x.slice(1); return /^[2-9]\d{9}$/.test(x) ? x : ''; };
        const CARRIERS = {
          verizon: ['Verizon, Visible, Xfinity Mobile or Spectrum Mobile', {
            missed: { on: '*71N', off: '*73' }, all: { on: '*72N', off: '*73' } }],
          tmobile: ['T-Mobile', {
            missed: { on: '**61*1N#', off: '##61#', more: [['When you are on another call', '**67*1N#', '##67#'], ['When your phone is off or has no signal', '**62*1N#', '##62#']] },
            all: { on: '**21*1N#', off: '##21#' } }],
          mint: ['Mint Mobile', {
            missed: { on: '**61*N#', off: '##61#', more: [['When you are on another call', '**67*N#', '##67#'], ['When your phone is off or has no signal', '**62*N#', '##62#']] },
            all: { on: '**21*N#', off: '##21#' } }],
          att: ['AT&T or Cricket cell phone', {
            missed: { steps: ['<b>Android:</b> open the Phone app, then Settings, then Call forwarding (it can be under Calling accounts or Supplementary services). Set <b>When unanswered</b>, <b>When busy</b> and <b>When unreachable</b> to NUM.',
              '<b>iPhone:</b> its settings can only forward every call. Pick <b>Every call</b> above, or call 611 and ask them to forward your unanswered calls to NUM.'] },
            all: { on: '*21*N#', off: '#21#' } }],
          attland: ['AT&T Phone (office or home line)', {
            missed: { on: '*92', then: 1, off: '*93#', more: [['When your line is busy', '*90', '*91#', 1]] },
            all: { on: '*72', then: 1, off: '*73#' } }],
          land: ['Other office or home line', {
            missed: { on: '*92', then: 2, off: '*93', check: 1 }, all: { on: '*72', then: 2, off: '*73', check: 1 } }],
          voip: ['Internet phone (RingCentral, Google Voice, Vonage...)', {
            missed: { steps: ['Sign in to your phone service on a computer.', 'Open <b>Call forwarding</b> or <b>Call handling</b>.', 'Send <b>unanswered</b> and <b>busy</b> calls to NUM instead of voicemail.', 'Turn off any "press 1 to accept the call" option. Solana can’t press buttons.'] },
            all: { steps: ['Sign in to your phone service on a computer.', 'Open <b>Call forwarding</b> or <b>Call handling</b>.', 'Send <b>all calls</b> to NUM.', 'Turn off any "press 1 to accept the call" option. Solana can’t press buttons.'] } }],
          other: ['Something else, or not sure', {
            missed: { steps: ['Call your phone company, or message them in their app.', 'Say: <b>"Please forward my unanswered and busy calls to NUM."</b>', 'Ask how to turn it off, and if forwarded calls cost extra.'] },
            all: { steps: ['Call your phone company, or message them in their app.', 'Say: <b>"Please forward all my calls to NUM."</b>', 'Ask how to turn it off, and if forwarded calls cost extra.'] } }]
        };
        let fwStop = null;
        function forwardCard(host, uid, d) {
          if (fwStop) { fwStop(); fwStop = null; }
          const sol = digits10(d.phoneNumber), pretty = fmt(d.phoneNumber);
          let mode = 'missed', carrier = '', saved = digits10(d.forwardingFrom);
          const step = (n, t) => '<div class="flex items-center gap-2.5 mb-3"><span class="w-6 h-6 rounded-full bg-gray-900 text-white text-[12px] font-semibold flex items-center justify-center shrink-0">' + n + '</span><h3 class="text-[15px] font-semibold text-gray-900">' + t + '</h3></div>';
          host.innerHTML =
            '<h2 class="text-[18px] font-semibold text-gray-900 mb-1">Keep your business number</h2>' +
            '<p class="text-[14px] text-gray-600 mb-7">Customers keep calling the number they know. Your phone company passes the calls to Solana. It takes about 2 minutes, and you can turn it off any time.</p>' +
            '<div class="mb-7">' + step(1, 'Your business number') +
              '<div class="flex items-center gap-3 flex-wrap">' +
                '<input id="vn-forward" type="tel" autocomplete="tel" aria-label="Your business number" placeholder="(555) 123-4567" class="flex-1 min-w-[150px] rounded-xl border border-gray-200 px-4 py-3 text-[15px] focus:outline-none focus:border-gray-400 bg-white">' +
                '<button id="vn-save-forward" class="btn-primary px-5 py-3 rounded-xl font-semibold text-[14px]">Save</button>' +
              '</div><p id="vn-forward-msg" class="text-[13px] font-semibold mt-2" role="status"></p>' +
              '<div id="vn-loop" class="hidden mt-3 rounded-xl border border-amber-200 bg-amber-50 text-amber-900 text-[13.5px] leading-[1.55] px-4 py-3"></div></div>' +
            '<div class="mb-7">' + step(2, 'Which calls should Solana get?') +
              '<div class="grid sm:grid-cols-2 gap-3" role="radiogroup" aria-label="Which calls should Solana get?">' +
                [['missed', 'Only calls I miss', 'Your phone rings first. Solana answers if you don’t pick up. Uses fewer minutes.'], ['all', 'Every call', 'Solana answers everything. Your phone doesn’t ring.']].map(o =>
                  '<button type="button" role="radio" data-fm="' + o[0] + '" class="text-left rounded-2xl border bg-white p-4 transition-colors"><span class="block text-[14.5px] font-semibold text-gray-900">' + o[1] + '</span><span class="block text-[13px] text-gray-500 mt-1 leading-[1.5]">' + o[2] + '</span></button>').join('') +
              '</div></div>' +
            '<div class="mb-7">' + step(3, 'Who is your phone company?') +
              '<select id="vn-carrier" aria-label="Your phone company" class="w-full rounded-xl border border-gray-200 px-4 py-3 text-[15px] bg-white focus:outline-none focus:border-gray-400"><option value="">Choose one</option>' +
                Object.keys(CARRIERS).map(k => '<option value="' + k + '">' + CARRIERS[k][0].replace('&', '&amp;') + '</option>').join('') + '</select></div>' +
            '<div id="vn-how" class="hidden">' + '<div class="mb-7">' + step(4, 'Turn it on') + '<div id="vn-steps"></div></div>' +
              step(5, 'Check that it works') + '<div id="vn-test"></div></div>';
          const $f = (id) => document.getElementById(id);
          const input = $f('vn-forward'), msg = $f('vn-forward-msg');
          input.value = saved ? fmt(saved) : (d.forwardingFrom || '');

          function loopNote() {
            const hit = [];
            if (saved && digits10(d.afterHoursForward) === saved && d.afterHours === 'forward') hit.push('after-hours number');
            if (saved && digits10(d.backupNumber) === saved) hit.push('backup number');
            $f('vn-loop').classList.toggle('hidden', !hit.length);
            $f('vn-loop').innerHTML = hit.length ? 'Your ' + hit.join(' and ') + ' is this same phone, so calls would go around in a circle. Solana won’t use it. <a href="calendar.html" class="font-semibold underline">Pick a different phone in Business hours</a>.' : '';
          }
          function codeRow(label, code, then) {
            const full = code.replace('N', sol);
            const say = then ? ', then ' + pretty + (then === 1 ? ', then #' : '') : '';
            return '<div class="rounded-2xl bg-white border border-gray-200 p-4 mb-3"><div class="text-[13px] text-gray-500 mb-1.5">' + label + '</div>' +
              '<div class="flex items-center justify-between gap-3 flex-wrap"><div class="text-[18px] sm:text-[20px] font-semibold text-gray-900 break-all"><span class="font-mono">' + full + '</span>' + (say ? '<span class="text-[15px]">' + say + '</span>' : '') + '</div>' +
              (then ? '' : '<button type="button" data-copy="' + full + '" class="px-3.5 py-2 rounded-lg border border-gray-200 text-[13px] font-semibold hover:bg-gray-50">Copy</button>') + '</div></div>';
          }
          function testIdle() {
            if (fwStop) { fwStop(); fwStop = null; }
            $f('vn-test').innerHTML = '<p class="text-[14px] text-gray-600 mb-3">Turn forwarding on first, then press the button.</p><button type="button" id="vn-try" class="btn-primary px-5 py-3 rounded-xl font-semibold text-[14px]">Test it now</button>';
            $f('vn-try').onclick = testRun;
          }
          function testRun() {
            const box = $f('vn-test'), mine = saved ? fmt(saved) : 'your business number';
            box.innerHTML = '<div role="status" class="rounded-2xl bg-white border border-gray-200 p-5"><div class="flex items-center gap-2.5 text-[15px] font-semibold text-gray-900"><svg class="w-4 h-4 shrink-0" style="animation:vcSpin .8s linear infinite" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>Waiting for your call</div>' +
              '<p class="text-[14px] text-gray-600 mt-2 leading-[1.6]">Use a <b>different phone</b> to call <b>' + mine + '</b>' + (mode === 'missed' ? ' and <b>don’t pick up</b>. Let it ring.' : '.') + '</p><button type="button" id="vn-cancel" class="mt-3 text-[13px] font-semibold text-gray-500 hover:text-gray-900">Cancel</button></div>';
            let known = null, done = false, un = () => {};
            const finish = (html) => { if (done) return; done = true; clearTimeout(t); un(); fwStop = null; box.innerHTML = html + '<button type="button" id="vn-again" class="mt-3 text-[13px] font-semibold text-gray-600 hover:text-gray-900">Test again</button>'; $f('vn-again').onclick = testRun; };
            const t = setTimeout(() => finish('<div role="status" class="rounded-2xl border border-amber-200 bg-amber-50 p-5 text-amber-900"><div class="text-[15px] font-semibold">No call reached Solana yet</div><ul class="text-[14px] leading-[1.6] mt-2 list-disc pl-5"><li>Call ' + pretty + ' directly. If Solana doesn’t answer there either, finish setting her up first.</li><li>Dial the code again and wait for the beep or message.</li><li>On a cell phone, turn Wi-Fi Calling off, dial the code, then turn it back on.</li><li>Still nothing? Ask your phone company to turn on call forwarding.</li></ul></div>'), 180000);
            fwStop = () => { done = true; clearTimeout(t); un(); };
            un = onSnapshot(collection(db, 'users', uid, 'calls'), (s) => {
              if (s.metadata && s.metadata.fromCache && known === null) return;
              const ids = s.docs.map(x => x.id);
              if (known === null) { known = new Set(ids); return; }
              if (ids.some(i => !known.has(i))) finish('<div role="status" class="rounded-2xl border border-green-200 bg-green-50 p-5 text-green-900"><div class="text-[15px] font-semibold">It works! Solana got your call.</div><p class="text-[14px] mt-1">Customers can keep calling ' + mine + '.</p></div>');
            }, () => finish('<p class="text-[14px] text-red-600">Could not check your calls. Refresh and try again.</p>'));
            $f('vn-cancel').onclick = testIdle;
          }
          function draw() {
            host.querySelectorAll('[data-fm]').forEach(b => {
              const on = b.dataset.fm === mode;
              b.setAttribute('aria-checked', on); b.style.borderColor = on ? '#111827' : '#e5e7eb'; b.style.boxShadow = on ? '0 0 0 1px #111827' : 'none';
            });
            $f('vn-how').classList.toggle('hidden', !carrier);
            if (!carrier) return;
            const c = CARRIERS[carrier][1][mode], num = '<b class="text-gray-900 whitespace-nowrap">' + pretty + '</b>';
            let h = '';
            if (c.steps) {
              h = '<ol class="rounded-2xl bg-white border border-gray-200 p-5 pl-9 list-decimal space-y-2 text-[14px] leading-[1.6] text-gray-600">' + c.steps.map(x => '<li>' + x.replace('NUM', num) + '</li>').join('') + '</ol>';
            } else {
              h = '<p class="text-[14px] text-gray-600 mb-3 leading-[1.6]">Pick up <b>your business phone</b>, dial this like a normal call' + (c.then ? '' : ' and press call') + '. Wait for a beep or message, then hang up.</p>' +
                codeRow(c.more ? 'When you don’t answer' : 'Turn it on', c.on, c.then) +
                (c.more || []).map(m => codeRow(m[0], m[1], m[3])).join('') +
                '<p class="text-[13.5px] text-gray-500 leading-[1.6]">To turn it off, dial ' + (c.more ? 'these one at a time: ' : '') + [c.off].concat((c.more || []).map(m => m[2])).map(x => '<span class="font-mono font-semibold text-gray-900">' + x + '</span>').join(', ') + '.' +
                (c.check ? ' Codes can differ on office lines. If this one doesn’t work, ask your phone company for theirs.' : '') + '</p>';
            }
            h += '<p class="text-[13.5px] text-gray-500 leading-[1.6] mt-2">Your phone company may charge or use plan minutes for forwarded calls.</p>';
            $f('vn-steps').innerHTML = h;
            $f('vn-steps').querySelectorAll('[data-copy]').forEach(b => { b.onclick = async () => {
              let ok = true; try { await navigator.clipboard.writeText(b.dataset.copy); } catch (e) { ok = false; }
              b.textContent = ok ? 'Copied' : 'Could not copy'; setTimeout(() => { b.textContent = 'Copy'; }, 1200);
            }; });
            testIdle();
          }
          host.querySelectorAll('[data-fm]').forEach(b => { b.onclick = () => { mode = b.dataset.fm; draw(); }; });
          $f('vn-carrier').onchange = (e) => { carrier = e.target.value; draw(); };
          $f('vn-save-forward').onclick = async () => {
            const say = (t, bad) => { msg.className = 'text-[13px] font-semibold mt-2 ' + (bad ? 'text-red-600' : 'text-green-700'); msg.textContent = t; };
            const raw = input.value.trim(), v = digits10(raw);
            if (raw && !v) return say('Enter a 10-digit US phone number.', true);
            if (v && v === sol) return say('That is your Solana number. Enter the number your customers call.', true);
            try {
              await updateDoc(doc(db, 'users', uid), { forwardingFrom: v ? '+1' + v : '' });
              saved = v; if (v) input.value = fmt(v);
              say(v ? 'Saved.' : 'Removed.'); setTimeout(() => { msg.textContent = ''; }, 2000);
              loopNote(); if (carrier) testIdle();
            } catch (err) { say('Could not save: ' + err.message, true); }
          };
          input.addEventListener('keydown', (e) => { if (e.key === 'Enter') $f('vn-save-forward').click(); });
          loopNote(); draw();
        }
"""

_DP_NUMBER_JS = """
  <script type="module">
    /* VN_NUMBER_MARKER */
    const BRIDGE = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run";
    const panel = document.getElementById('panel-number');

    const fmt = (n) => {
      let d = String(n || '').replace(/\\D/g, '');
      if (d.length === 11 && d[0] === '1') d = d.slice(1);
      return d.length === 10 ? '(' + d.slice(0, 3) + ') ' + d.slice(3, 6) + '-' + d.slice(6) : (n || '');
    };
    const card = 'bg-white rounded-3xl border border-gray-100 p-8 shadow-[0_2px_10px_rgba(0,0,0,0.04)]';
    if (panel) {
      // Old element ids kept (hidden) so the page's older scripts don't crash.
      const legacy = ['number-has','number-none','plan-required','plan-active','number-value','forward-from',
        'copy-number','save-forward','forward-saved','search-numbers','area-code','search-status',
        'search-results','switch-to-buy'].map(id => '<span id="' + id + '"></span>').join('');
      panel.innerHTML =
        '<div class="mb-8"><h1 class="text-[32px] font-semibold text-gray-900">Number</h1>' +
        '<p class="text-gray-500 text-[15px] mt-1">The phone number Solana answers.</p></div>' +
        '<div id="vn-body" style="opacity:0;transition:opacity .15s ease"></div>' +
        '<div hidden>' + legacy + '</div>';
      const body = document.getElementById('vn-body');
      const show = () => requestAnimationFrame(() => { body.style.opacity = '1'; });

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        const { getFirestore, doc, collection, onSnapshot, updateDoc } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        const auth = getAuth(app), db = getFirestore(app);

        async function api(path, opts = {}) {
          const token = await auth.currentUser.getIdToken();
          let res;
          try {
            res = await fetch(BRIDGE + path, {
              ...opts,
              headers: { 'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', ...(opts.headers || {}) }
            });
          } catch (e) { throw new Error("Couldn't reach the server. Try again in a moment."); }
          const j = await res.json().catch(() => ({}));
          if (!res.ok) { const er = new Error(j.error || ('Request failed (' + res.status + ')')); er.data = j; er.status = res.status; throw er; }
          return j;
        }

""" + _DP_FORWARD_JS + """
        let lastKey = '';

        // ---------- Delete number: confirm popup (VN_DELETE_MARKER) ----------
        const dv = document.createElement('div');
        dv.className = 'fixed inset-0 z-[95] bg-black/40 flex items-center justify-center p-4';
        dv.style.cssText += ';opacity:0;pointer-events:none;transition:opacity .2s ease';
        dv.innerHTML =
          '<div id="vn-dc" class="bg-white rounded-3xl w-full max-w-[440px] p-7" style="transform:translateY(10px) scale(.98);transition:transform .26s cubic-bezier(.16,1,.3,1);box-shadow:0 24px 60px rgba(0,0,0,.22)">' +
            '<div class="w-11 h-11 rounded-full bg-red-50 text-red-600 flex items-center justify-center mb-4">' +
              '<svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/><line x1="2" y1="2" x2="22" y2="22"/></svg></div>' +
            '<h3 class="text-[20px] font-semibold text-gray-900">Delete this number?</h3>' +
            '<p id="vn-dtext" class="text-[14px] text-gray-500 mt-2 leading-[1.6]"></p>' +
            '<div id="vn-derr" class="hidden mt-3 text-[13px] text-red-600"></div>' +
            '<div class="flex items-center justify-end gap-2 mt-6">' +
              '<button id="vn-dcancel" class="px-4 py-2.5 rounded-xl border border-gray-200 text-[14px] font-semibold text-gray-800 hover:bg-gray-50 transition-colors">Cancel</button>' +
              '<button id="vn-dgo" class="min-w-[150px] px-5 py-2.5 rounded-xl text-[14px] font-semibold text-white transition-colors" style="background:#dc2626">Delete number</button>' +
            '</div>' +
          '</div>';
        document.body.appendChild(dv);
        const dcard = document.getElementById('vn-dc');
        let dBusy = false;
        function closeDelete() {
          if (dBusy) return;
          dv.style.opacity = '0'; dv.style.pointerEvents = 'none';
          dcard.style.transform = 'translateY(10px) scale(.98)';
        }
        function askDelete(d) {
          const n = '<b class="text-gray-900">' + fmt(d.phoneNumber) + '</b>';
          document.getElementById('vn-dtext').innerHTML = d.numberSource === 'purchased'
            ? 'Solana stops answering ' + n + ' right away and the number is released. You can’t get the same number back, and a new number is a one-time $5. Your calls and calendar stay.'
            : n + ' will be disconnected from your account and Solana stops answering it. Your calls and calendar stay.';
          document.getElementById('vn-derr').classList.add('hidden');
          const go = document.getElementById('vn-dgo');
          go.disabled = false; go.textContent = 'Delete number';
          dv.style.opacity = '1'; dv.style.pointerEvents = 'auto';
          requestAnimationFrame(() => { dcard.style.transform = 'none'; });
          setTimeout(() => document.getElementById('vn-dcancel').focus(), 60);
        }
        document.getElementById('vn-dcancel').onclick = closeDelete;
        dv.addEventListener('mousedown', (e) => { if (e.target === dv) closeDelete(); });
        document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && dv.style.pointerEvents === 'auto') closeDelete(); });
        document.getElementById('vn-dgo').onclick = async () => {
          const go = document.getElementById('vn-dgo'), err = document.getElementById('vn-derr');
          if (dBusy) return;
          dBusy = true; go.disabled = true; err.classList.add('hidden');
          go.innerHTML = '<span class="inline-flex items-center gap-2"><svg class="w-4 h-4" style="animation:vcSpin .8s linear infinite" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>Deleting…</span>';
          try {
            await api('/api/numbers/release', { method: 'POST', body: JSON.stringify({ confirm: 'DELETE' }) });
            dBusy = false; closeDelete();          // the page fades to "Get a new number" by itself
          } catch (e) {
            dBusy = false; go.disabled = false; go.textContent = 'Delete number';
            err.textContent = e.message; err.classList.remove('hidden');
          }
        };

        function renderHas(uid, d) {
          body.innerHTML =
            '<div class="' + card + ' mb-6">' +
              '<div class="text-[13px] text-gray-500 font-medium mb-2">Your Solana number</div>' +
              '<div class="flex items-center gap-3 flex-wrap">' +
                '<div id="vn-number" class="text-[32px] font-semibold text-gray-900 tracking-tight"></div>' +
                '<button id="vn-copy" class="px-3.5 py-2 rounded-lg border border-gray-200 text-[13px] font-semibold hover:bg-gray-50">Copy</button>' +
              '</div>' +
              '<p class="text-[14px] text-gray-500 mt-3">Solana answers this number 24/7.</p>' +
              '<div class="mt-6 pt-5 border-t border-gray-100 flex items-center justify-between gap-3 flex-wrap">' +
                '<span class="text-[13px] text-gray-500">No longer need this number?</span>' +
                '<button id="vn-del" class="px-3.5 py-2 rounded-lg text-[13px] font-semibold text-red-600 hover:bg-red-50 transition-colors">Delete number</button>' +
              '</div>' +
            '</div>' +
            '<div id="vn-fw" class="bg-[#f9fafb] rounded-3xl border border-gray-100 p-6 sm:p-8"></div>';
          document.getElementById('vn-number').textContent = fmt(d.phoneNumber);
          document.getElementById('vn-del').onclick = () => askDelete(d);
          forwardCard(document.getElementById('vn-fw'), uid, d);
          document.getElementById('vn-copy').onclick = async (e) => {
            try { await navigator.clipboard.writeText(fmt(d.phoneNumber)); } catch (err) {}
            e.target.textContent = 'Copied';
            setTimeout(() => { e.target.textContent = 'Copy'; }, 1200);
          };
        }

        function renderUpgrade() {
          body.innerHTML =
            '<div class="' + card + ' text-center p-10">' +
              '<h2 class="text-[22px] font-semibold text-gray-900 mb-2">Upgrade to get your Solana phone number</h2>' +
              '<p class="text-[15px] text-gray-500 mb-6">Pick a plan and you can choose a local number right here.</p>' +
              '<a href="pricing.html" class="btn-primary inline-flex items-center justify-center px-6 py-3 rounded-xl font-semibold text-[15px]">Upgrade</a>' +
            '</div>';
        }

        function renderBuy() {
          body.innerHTML =
            '<div class="grid grid-cols-1 lg:grid-cols-2 gap-6">' +
              '<div class="' + card + '">' +
                '<h2 class="text-[18px] font-semibold text-gray-900 mb-2">Get a new number</h2>' +
                '<p class="text-[14px] text-gray-500 mb-5">Pick an area code and choose a number.</p>' +
                '<div class="flex items-center gap-3 mb-4">' +
                  '<input id="vn-area" type="text" inputmode="numeric" maxlength="3" placeholder="832" class="w-[120px] rounded-xl border border-gray-200 px-4 py-3 text-[15px] text-center tracking-widest focus:outline-none focus:border-gray-400">' +
                  '<button id="vn-search" class="btn-primary px-5 py-3 rounded-xl font-semibold text-[14px]">Search</button>' +
                '</div>' +
                '<div id="vn-status" class="text-[13px] text-gray-500 min-h-[20px]"></div>' +
                '<div id="vn-results" class="mt-3 space-y-2 max-h-[340px] overflow-y-auto custom-scrollbar"></div>' +
              '</div>' +
              '<div class="bg-[#f9fafb] rounded-3xl border border-gray-100 p-8">' +
                '<h2 class="text-[18px] font-semibold text-gray-900 mb-2">Keep your business number</h2>' +
                '<p class="text-[14px] text-gray-600 leading-[1.6]">You don\u2019t have to change your number. Get a Solana number first, then this page shows you how to forward your business line to it. You choose if Solana gets every call or only the ones you miss.</p>' +
              '</div>' +
            '</div>';

          const area = document.getElementById('vn-area');
          const btn = document.getElementById('vn-search');
          const status = document.getElementById('vn-status');
          const results = document.getElementById('vn-results');
          area.addEventListener('keydown', (e) => { if (e.key === 'Enter') btn.click(); });

          btn.onclick = async () => {
            const ac = area.value.trim();
            results.innerHTML = '';
            status.className = 'text-[13px] text-gray-500 min-h-[20px]';
            if (!/^\\d{3}$/.test(ac)) { status.textContent = 'Enter a 3-digit area code.'; return; }
            status.textContent = 'Searching…';
            btn.disabled = true;
            try {
              const j = await api('/api/numbers/search?areaCode=' + ac);
              const list = j.numbers || [];
              if (!list.length) { status.textContent = 'Twilio has no numbers left in ' + ac + ' right now. Try a nearby area code' + (['832', '281', '346', '713'].includes(ac) ? ' (Houston: 281, 346, 713 or 832).' : '.'); return; }
              status.textContent = list.length + ' number' + (list.length === 1 ? '' : 's') + ' available';
              list.forEach((n) => {
                const row = document.createElement('div');
                row.className = 'flex items-center justify-between rounded-xl border border-gray-200 bg-white px-4 py-3';
                const left = document.createElement('div');
                const t = document.createElement('div');
                t.className = 'font-semibold text-[15px] text-gray-900';
                t.textContent = fmt(n.phoneNumber);
                const s = document.createElement('div');
                s.className = 'text-[12px] text-gray-500';
                s.textContent = [n.locality, n.region].filter(Boolean).join(', ');
                left.append(t, s);
                const choose = document.createElement('button');
                choose.className = 'vn-choose btn-primary px-4 py-2 rounded-lg font-semibold text-[13px]';
                choose.textContent = 'Choose';
                choose.onclick = async () => {
                  if (window.vcBusiness) { await window.vcBusiness.ensure('number'); }   // VO_ENSURE_NUMBER
                  if (!confirm('Get ' + fmt(n.phoneNumber) + ' as your Solana number?')) return;
                  document.querySelectorAll('.vn-choose').forEach(b => { b.disabled = true; b.style.opacity = '0.5'; });
                  btn.disabled = true;
                  status.textContent = 'Setting up your number…';
                  try {
                    /* VN_NUMBER_FEE */
                    let r, fee = '';
                    try {
                      r = await api('/api/numbers/buy', { method: 'POST', body: JSON.stringify({ phoneNumber: n.phoneNumber }) });
                    } catch (e1) {
                      if (!(e1.data && e1.data.needsFee)) throw e1;
                      fee = '$' + (e1.data.fee / 100).toFixed(2);
                      if (!confirm(e1.data.error + '\\n\\nCharge ' + fee + ' to your card on file and get ' + fmt(n.phoneNumber) + '?')) {
                        status.textContent = '';
                        document.querySelectorAll('.vn-choose').forEach(b => { b.disabled = false; b.style.opacity = ''; });
                        btn.disabled = false;
                        return;
                      }
                      status.textContent = 'Charging ' + fee + ' and setting up your number…';
                      r = await api('/api/numbers/buy', { method: 'POST', body: JSON.stringify({ phoneNumber: n.phoneNumber, confirmFee: true }) });
                    }
                    status.textContent = (r && r.charged) ? 'Done! Your number is ready. ' + fee + ' was charged to your card.' : 'Done! Your number is ready.';
                  } catch (err) {
                    status.className = 'text-[13px] text-red-600 min-h-[20px]';
                    status.textContent = err.message;
                    document.querySelectorAll('.vn-choose').forEach(b => { b.disabled = false; b.style.opacity = ''; });
                    btn.disabled = false;
                  }
                };
                row.append(left, choose);
                results.appendChild(row);
              });
            } catch (err) {
              status.className = 'text-[13px] text-red-600 min-h-[20px]';
              status.textContent = err.message;
            } finally {
              btn.disabled = false;
            }
          };
        }

        onAuthStateChanged(auth, (user) => {
          if (!user) return;
          onSnapshot(doc(db, 'users', user.uid), (snap) => {
            const d = snap.exists() ? snap.data() : {};
            const plan = d.plan || 'none';
            const key = d.phoneNumber ? 'has:' + d.phoneNumber : (plan === 'none' ? 'upgrade' : 'buy');
            if (key === lastKey) return;   // don't wipe what the user is typing
            lastKey = key;
            body.style.opacity = '0';
            setTimeout(() => {
              if (d.phoneNumber) renderHas(user.uid, d);
              else if (plan === 'none') renderUpgrade();
              else renderBuy();
              show();
            }, lastKey ? 120 : 0);
          }, (err) => {
            body.innerHTML = '<div class="' + card + ' text-red-600 text-[14px]">Could not load your number: ' + err.message + '</div>';
            show();
          });
        });
      } catch (e) {
        body.innerHTML = '<div class="' + card + ' text-[14px] text-gray-500">Could not load this page. Refresh to try again.</div>';
        show();
      }
    }
  </script>
"""

# ======================= shared call helpers =======================

_DP_CALL_HELPERS = """
    const fmtPhone = (n) => {
      let d = String(n || '').replace(/\\D/g, '');
      if (d.length === 11 && d[0] === '1') d = d.slice(1);
      return d.length === 10 ? '(' + d.slice(0, 3) + ') ' + d.slice(3, 6) + '-' + d.slice(6) : (n || 'Unknown caller');
    };
    const fmtDur = (s) => { s = Math.round(s || 0); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
    const tsOf = (c) => (c.startedAt && c.startedAt.toMillis) ? c.startedAt.toMillis() : 0;
    const ago = (ms) => {
      const s = Math.floor((Date.now() - ms) / 1000);
      if (s < 60) return 'just now';
      if (s < 3600) return Math.floor(s / 60) + ' min ago';
      if (s < 86400) return Math.floor(s / 3600) + ' hr ago';
      return Math.floor(s / 86400) + ' d ago';
    };
    const statusPill = (st) => {
      st = st || 'completed';
      if (st === 'completed') return ['Completed', 'bg-green-50 text-green-700'];
      if (st === 'in-progress' || st === 'in_progress') return ['In progress', 'bg-blue-50 text-blue-700'];
      if (st === 'forwarded') return ['Forwarded', 'bg-purple-50 text-purple-700'];
      if (st === 'answered-by-you') return ['You answered', 'bg-blue-50 text-blue-700'];
      if (st === 'missed') return ['Missed', 'bg-red-50 text-red-700'];
      if (st === 'after-hours') return ['After hours', 'bg-amber-50 text-amber-700'];
      return [st.replace(/[-_]/g, ' '), 'bg-gray-100 text-gray-600'];
    };
    const ICON = '<div class="w-14 h-14 mx-auto rounded-2xl bg-gray-100 flex items-center justify-center mb-4">' +
      '<svg class="w-6 h-6 text-gray-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">' +
      '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg></div>';
    const emptyBox = (title, sub, pad) =>
      '<div class="' + (pad || 'py-16') + ' text-center">' + ICON +
      '<p class="text-[16px] font-medium text-gray-700">' + title + '</p>' +
      '<p class="text-[13.5px] text-gray-400 mt-1">' + sub + '</p></div>';
"""

# ======================= dashboard: recent calls =======================

_DP_RECENT_JS = """
  <script type="module">
    /* VC_RECENT_MARKER */
""" + _DP_CALL_HELPERS + """
    const old = document.getElementById('call-list');
    if (old) {
      old.style.display = 'none';                      // older script can keep writing here, unseen
      const list = document.createElement('div');
      list.id = 'vc-list';
      list.className = 'flex flex-col';
      old.after(list);
      const search = document.getElementById('call-search');
      let calls = [], loaded = false;

      function render() {
        if (!loaded) return;
        const q = ((search && search.value) || '').replace(/\\D/g, '');
        let rows = q ? calls.filter(c => String(c.from || '').replace(/\\D/g, '').includes(q)) : calls;
        rows = rows.slice(0, q ? 20 : 6);
        if (!rows.length) {
          list.innerHTML = q
            ? '<div class="py-12 text-center text-[14px] text-gray-400">No calls match that number.</div>'
            : emptyBox('Recent call history will show here', 'Call your Solana number to see it in action.');
          return;
        }
        list.innerHTML = '';
        rows.forEach(c => {
          const row = document.createElement('div');
          row.className = 'va-row';
          row.tabIndex = 0; row.setAttribute('role', 'link');
          const go = () => { location.href = 'history.html#call=' + c.id; };
          row.addEventListener('click', go);
          row.addEventListener('keydown', (e) => { if (e.key === 'Enter') go(); });
          const did = (t) => (c.actions || []).some(a => a.type === t && (t !== 'book_appointment' || a.ok));
          const [label, cls] = did('book_appointment') ? ['Booked', 'bg-green-50 text-green-700']
            : (did('take_message') || c.message) ? ['Message', 'bg-amber-50 text-amber-700']
            : c.status && c.status !== 'completed' ? statusPill(c.status) : ['Answered', 'bg-gray-100 text-gray-600'];
          row.innerHTML = '<div class="va-ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg></div>' +
            '<div class="va-grow"><div class="va-t1"></div><div class="va-t2"></div></div>' +
            '<div class="va-end"><span class="va-pill ' + cls + '"></span><div class="va-t2"></div></div>';
          row.querySelector('.va-t1').textContent = fmtPhone(c.from);
          row.querySelector('.va-grow .va-t2').textContent = c.summary || 'No summary for this call';
          row.querySelector('.va-pill').textContent = label;
          row.querySelector('.va-end .va-t2').textContent = (tsOf(c) ? ago(tsOf(c)) : '') + (c.durationSec ? ' · ' + fmtDur(c.durationSec) : '');
          list.appendChild(row);
        });
      }
      if (search) search.addEventListener('input', render);
      setTimeout(() => { if (!loaded) { loaded = true; render(); } }, 1500);

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        const { getFirestore, collection, onSnapshot } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        const auth = getAuth(app), db = getFirestore(app);
        onAuthStateChanged(auth, (user) => {
          if (!user) return;
          onSnapshot(collection(db, 'users', user.uid, 'calls'), (s) => {
            calls = s.docs.map(d => ({ id: d.id, ...d.data() })).sort((a, b) => tsOf(b) - tsOf(a));
            loaded = true; render();
          }, (err) => {
            loaded = true;
            list.innerHTML = '<div class="py-12 text-center text-[14px] text-red-600">Could not load calls: ' + err.message + '</div>';
          });
        });
      } catch (e) { loaded = true; render(); }
    }
  </script>
"""

# ======================= history page =======================

_DP_HISTORY_JS = """
  <script type="module">
    /* VH_HISTORY_MARKER */
""" + _DP_CALL_HELPERS + """
    const old = document.getElementById('history-list');
    if (old) {
      old.style.display = 'none';
      const list = document.createElement('div');
      list.id = 'vh-list';
      list.className = 'space-y-3';
      old.after(list);

      // ---- sliding filter (All / Today / This week) ----
      const RANGES = [['all', 'All'], ['today', 'Today'], ['week', 'This week']];
      const toggle = document.createElement('div');
      toggle.className = 'relative inline-flex bg-gray-100 rounded-full p-1';
      toggle.innerHTML =
        '<span id="vh-pill" class="absolute top-1 bottom-1 left-0 rounded-full bg-white shadow-sm" ' +
        'style="width:0;transition:transform .28s cubic-bezier(.16,1,.3,1),width .28s cubic-bezier(.16,1,.3,1)"></span>' +
        RANGES.map(([r, l]) =>
          '<button type="button" data-r="' + r + '" class="vh-btn relative z-10 px-5 py-2 rounded-full text-[14px] font-medium text-gray-500 transition-colors outline-none focus:outline-none focus-visible:ring-2 focus-visible:ring-gray-300">' + l + '</button>'
        ).join('');
      const oldBtn = document.querySelector('.hist-filter');
      if (oldBtn && oldBtn.parentElement) oldBtn.parentElement.replaceWith(toggle);
      else list.before(toggle);

      const pill = toggle.querySelector('#vh-pill');
      let range = 'all', calls = [], loaded = false;
      // ---- call detail drawer (click a call) ----
      const veil = document.createElement('div');
      veil.className = 'fixed inset-0 z-[80] bg-black/30';
      veil.style.cssText += ';opacity:0;pointer-events:none;transition:opacity .2s ease';
      const drawer = document.createElement('aside');
      drawer.className = 'fixed top-0 right-0 bottom-0 z-[81] w-[460px] max-w-[100vw] bg-white flex flex-col';
      drawer.style.cssText += ';transform:translateX(100%);transition:transform .28s cubic-bezier(.16,1,.3,1);box-shadow:-12px 0 40px rgba(0,0,0,.12)';
      document.body.append(veil, drawer);
      let openId = null;
      const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
      const niceDate = (d) => { const m = String(d || '').match(/^(\\d{4})-(\\d{2})-(\\d{2})$/); if (!m) return d || '';
        return new Date(+m[1], +m[2] - 1, +m[3]).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }); };
      const ICONS = {
        check_availability: '<path d="M8 2v4M16 2v4M3 10h18"/><rect x="3" y="4" width="18" height="18" rx="2"/>',
        book_appointment: '<polyline points="20 6 9 17 4 12"/>',
        take_message: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>'
      };
      function actionText(a) {
        if (a.type === 'check_availability') return 'Checked open times for ' + niceDate(a.date) + (a.open ? (a.times ? ' · ' + a.times + ' free' : ' · none free') : ' · closed');
        if (a.type === 'book_appointment') return a.ok
          ? 'Booked ' + (a.reason || 'an appointment') + (a.name ? ' for ' + a.name : '') + ' on ' + niceDate(a.date) + ' at ' + a.time
          : 'Tried to book ' + niceDate(a.date) + ' at ' + (a.time || '?') + ' (not available)';
        if (a.type === 'take_message') return 'Took a message' + (a.name ? ' from ' + a.name : '');
        if (a.type === 'connect_to_person') return a.ok ? 'Put the caller through to your phone' : 'Rang your phone. Nobody picked up.';
        return a.type;
      }
      function closeDetail() {
        openId = null;
        veil.style.opacity = '0'; veil.style.pointerEvents = 'none';
        drawer.style.transform = 'translateX(100%)';
        if (location.hash.indexOf('#call=') === 0 && history.replaceState) history.replaceState(null, '', location.pathname);
      }
      function openDetail(c) {
        openId = c.id;
        const [label, cls] = statusPill(c.status);
        const when = tsOf(c) ? new Date(tsOf(c)).toLocaleString('en-US', { weekday: 'long', month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '';
        const acts = (c.actions || []).slice().sort((x, y) => ((x.at && x.at.toMillis) ? x.at.toMillis() : 0) - ((y.at && y.at.toMillis) ? y.at.toMillis() : 0));
        const lines = Array.isArray(c.transcript) ? c.transcript : [];
        let h =
          '<div class="flex items-start justify-between gap-3 px-6 pt-6 pb-4 border-b border-gray-100">' +
            '<div><div class="text-[20px] font-semibold text-gray-900">' + esc(fmtPhone(c.from)) + '</div>' +
            '<div class="text-[13px] text-gray-500 mt-0.5">' + esc(when) + (c.durationSec ? ' · ' + fmtDur(c.durationSec) : '') + '</div>' +
            '<span class="inline-block mt-2 text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full ' + cls + '">' + esc(label) + '</span></div>' +
            '<button data-x aria-label="Close" class="w-9 h-9 rounded-lg flex items-center justify-center text-gray-400 hover:text-gray-800 hover:bg-gray-100">' +
              '<svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>' +
          '</div><div class="flex-1 overflow-y-auto px-6 py-5 space-y-6">';
        if (c.summary) h += '<div><div class="text-[12px] font-semibold uppercase tracking-wide text-gray-400 mb-1.5">Summary</div>' +
          '<p class="text-[14.5px] leading-[1.55] text-gray-800">' + esc(c.summary) + '</p></div>';
        if (acts.length || (c.message && (c.message.reason || c.message.name))) {
          h += '<div><div class="text-[12px] font-semibold uppercase tracking-wide text-gray-400 mb-2">What ' + esc(agent) + ' did</div><div class="space-y-2">';
          acts.forEach(a => {
            const good = a.type !== 'book_appointment' || a.ok;
            h += '<div class="flex items-start gap-3 rounded-xl border border-gray-100 px-3.5 py-3">' +
              '<div class="w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0 ' + (a.type === 'book_appointment' && a.ok ? 'bg-black text-white' : 'bg-gray-100 text-gray-700') + '">' +
              '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">' + (ICONS[a.type] || ICONS.check_availability) + '</svg></div>' +
              '<div class="flex-1 text-[13.5px] leading-[1.45] ' + (good ? 'text-gray-800' : 'text-gray-500') + '">' + esc(actionText(a)) +
              (a.type === 'book_appointment' && a.ok && a.date ? '<a href="calendar.html#date=' + esc(a.date) + '" class="block mt-1 text-[12.5px] font-semibold text-gray-900 underline underline-offset-2">Open in Calendar</a>' : '') +
              '</div></div>';
          });
          if (c.message && (c.message.reason || c.message.name)) {
            h += '<div class="rounded-xl bg-[#f9fafb] border border-gray-100 px-3.5 py-3 text-[13.5px] text-gray-700"><div class="font-semibold text-gray-900 mb-0.5">Message from ' +
              esc(c.message.name || 'caller') + (c.message.phone ? ' · ' + esc(fmtPhone(c.message.phone)) : '') + '</div>' + esc(c.message.reason || '') + '</div>';
          }
          h += '</div></div>';
        }
        h += '<div><div class="text-[12px] font-semibold uppercase tracking-wide text-gray-400 mb-2">Conversation</div>';
        if (!lines.length) {
          h += '<p class="text-[13.5px] text-gray-500">' + (c.status === 'in-progress' ? 'This call is still going. The conversation shows here when it ends.' : c.status === 'answered-by-you' ? 'You took this call, so there is nothing to show here.' : c.status === 'missed' ? 'They hung up while your phone was ringing.' : 'No transcript for this call.') + '</p>';
        } else {
          h += '<div class="space-y-3">';
          lines.forEach(l => {
            const me = l.who !== 'Caller';
            h += '<div class="flex ' + (me ? 'justify-end' : 'justify-start') + '"><div class="max-w-[82%]">' +
              '<div class="text-[11px] font-semibold text-gray-400 mb-0.5 ' + (me ? 'text-right' : '') + '">' + esc(me ? l.who : 'Caller') + '</div>' +
              '<div class="rounded-2xl px-3.5 py-2.5 text-[14px] leading-[1.5] ' + (me ? 'bg-black text-white rounded-tr-sm' : 'bg-gray-100 text-gray-900 rounded-tl-sm') + '">' + esc(l.text) + '</div></div></div>';
          });
          h += '</div>';
        }
        h += '</div></div>';
        drawer.innerHTML = h;
        drawer.querySelector('[data-x]').addEventListener('click', closeDetail);
        veil.style.opacity = '1'; veil.style.pointerEvents = 'auto';
        requestAnimationFrame(() => { drawer.style.transform = 'none'; });
        if (history.replaceState) history.replaceState(null, '', '#call=' + c.id);
      }
      veil.addEventListener('click', closeDetail);
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && openId) closeDetail(); });
      let agent = 'Solana';

      function movePill(animate) {
        const b = toggle.querySelector('.vh-btn[data-r="' + range + '"]');
        if (!b) return;
        if (!animate) pill.style.transition = 'none';
        pill.style.width = b.offsetWidth + 'px';
        pill.style.transform = 'translateX(' + b.offsetLeft + 'px)';
        if (!animate) requestAnimationFrame(() => { pill.style.transition = 'transform .28s cubic-bezier(.16,1,.3,1),width .28s cubic-bezier(.16,1,.3,1)'; });
        toggle.querySelectorAll('.vh-btn').forEach(x => {
          const on = x === b;
          x.classList.toggle('text-gray-900', on);
          x.classList.toggle('font-semibold', on);
          x.classList.toggle('text-gray-500', !on);
          x.classList.toggle('font-medium', !on);
        });
      }

      function render() {
        if (!loaded) return;
        const now = new Date();
        const day = new Date(now); day.setHours(0, 0, 0, 0);
        const week = new Date(day); week.setDate(week.getDate() - ((week.getDay() + 6) % 7));
        const from = range === 'today' ? day.getTime() : range === 'week' ? week.getTime() : 0;
        const rows = calls.filter(c => tsOf(c) >= from);
        list.style.opacity = '0';
        setTimeout(() => {
          if (!rows.length) {
            const sub = range === 'today' ? 'No calls today yet.'
                      : range === 'week' ? 'No calls this week yet.'
                      : 'Every call Solana answers shows up here with the caller, time, and length.';
            list.innerHTML = emptyBox('Call history appears here', sub, 'py-20');
          } else {
            list.innerHTML = '';
            rows.forEach(c => {
              const row = document.createElement('div');
              row.className = 'rounded-2xl border border-gray-100 bg-white p-5 hover:shadow-sm hover:border-gray-200 transition cursor-pointer';
              row.setAttribute('role', 'button');
              row.tabIndex = 0;
              row.addEventListener('click', () => openDetail(c));
              row.addEventListener('keydown', (e) => { if (e.key === 'Enter') openDetail(c); });
              row.innerHTML =
                '<div class="flex items-start gap-4">' +
                  '<div class="w-10 h-10 rounded-xl bg-black flex items-center justify-center flex-shrink-0">' +
                    '<svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>' +
                  '</div>' +
                  '<div class="flex-1 min-w-0">' +
                    '<div class="flex items-center gap-2 flex-wrap">' +
                      '<div class="vh-num font-semibold text-[15px] text-gray-900"></div>' +
                      '<span class="vh-st text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full"></span>' +
                      '<div class="vh-when text-[12px] text-gray-400 ml-auto"></div>' +
                    '</div>' +
                    '<div class="vh-dur text-[13px] text-gray-500 mt-1"></div>' +
                    '<div class="vh-sum hidden text-[13.5px] text-gray-700 mt-2 leading-[1.5]"></div>' +
                    '<div class="vh-msg hidden mt-3 rounded-xl bg-[#f9fafb] border border-gray-100 p-3 text-[13.5px] text-gray-700"></div>' +
                  '</div>' +
                '</div>';
              const [label, cls] = statusPill(c.status);
              row.querySelector('.vh-num').textContent = fmtPhone(c.from);
              row.querySelector('.vh-st').textContent = label;
              row.querySelector('.vh-st').className += ' ' + cls;
              row.querySelector('.vh-when').textContent = tsOf(c)
                ? new Date(tsOf(c)).toLocaleString('en-US', { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })
                : '';
              row.querySelector('.vh-dur').textContent = 'Duration ' + (c.durationSec ? fmtDur(c.durationSec) : '—');
              if (c.summary) { const sm = row.querySelector('.vh-sum'); sm.textContent = c.summary; sm.classList.remove('hidden'); }
              if (c.message && (c.message.reason || c.message.name)) {
                const m = row.querySelector('.vh-msg');
                m.classList.remove('hidden');
                const b = document.createElement('div');
                b.className = 'font-semibold text-gray-900 mb-0.5';
                b.textContent = 'Message from ' + (c.message.name || 'caller') + (c.message.phone ? ' · ' + fmtPhone(c.message.phone) : '');
                const t = document.createElement('div');
                t.textContent = c.message.reason || '';
                m.append(b, t);
              }
              list.appendChild(row);
            });
          }
          list.style.transition = 'opacity .1s ease';
          list.style.opacity = '1';
        }, 60);
      }

      toggle.querySelectorAll('.vh-btn').forEach(b => b.addEventListener('click', () => {
        range = b.dataset.r; movePill(true); render();
      }));
      requestAnimationFrame(() => movePill(false));
      window.addEventListener('resize', () => movePill(false));
      setTimeout(() => { if (!loaded) { loaded = true; render(); } }, 1500);

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        const { getFirestore, collection, onSnapshot } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        const auth = getAuth(app), db = getFirestore(app);
        onAuthStateChanged(auth, (user) => {
          if (!user) return;
          import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js").then(m => {
            m.onSnapshot(m.doc(db, 'users', user.uid), (s) => { if (s.exists() && s.data().agentName) agent = s.data().agentName; }, () => {});
          });
          let first = true;
          onSnapshot(collection(db, 'users', user.uid, 'calls'), (s) => {
            calls = s.docs.map(d => ({ id: d.id, ...d.data() })).sort((a, b) => tsOf(b) - tsOf(a));
            loaded = true; render();
            const want = openId || (first && location.hash.indexOf('#call=') === 0 ? location.hash.slice(6) : null);
            if (want) { const c = calls.find(x => x.id === want); if (c) openDetail(c); }
            first = false;
          }, (err) => {
            loaded = true;
            list.innerHTML = '<div class="py-12 text-center text-[14px] text-red-600">Could not load calls: ' + err.message + '</div>';
          });
        });
      } catch (e) { loaded = true; render(); }
    }
  </script>
"""

# ======================= dashboard: Billing tab =======================

_DP_BILLING_JS = """
  <script type="module">
    /* VB_BILLING_MARKER */
    const panel = document.getElementById('panel-finances');
    const PLANS = {
      none: { name: 'Demo', price: 'Free', limit: 0 },
      pro:  { name: 'Pro',  price: '$14.99 / month', limit: 300 },
      max:  { name: 'Max',  price: '$99.99 / month', limit: 1000 }
    };
    if (panel) {
      const legacy = ['fin-plan', 'fin-minutes', 'fin-limit'].map(id => '<span id="' + id + '"></span>').join('');
      const box = 'bg-white rounded-3xl border border-gray-100 p-7 shadow-[0_2px_10px_rgba(0,0,0,0.04)]';
      const next = new Date(); next.setMonth(next.getMonth() + 1, 1);
      panel.innerHTML =
        '<div class="mb-8"><h1 class="text-[32px] font-semibold text-gray-900">Billing</h1>' +
        '<p class="text-gray-500 text-[15px] mt-1">Your plan, usage, payment method, and invoices.</p></div>' +
        '<div class="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">' +
          // plan
          '<div class="' + box + '">' +
            '<div class="flex items-center justify-between mb-4">' +
              '<div class="text-[13px] text-gray-500 font-medium">Current plan</div>' +
              '<span id="vb-status" class="text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full bg-gray-100 text-gray-600">Demo</span>' +
            '</div>' +
            '<div id="vb-plan" class="text-[28px] font-semibold text-gray-900">Demo</div>' +
            '<div id="vb-price" class="text-[15px] text-gray-500 mt-1">Free</div>' +
            '<a id="vb-cta" href="pricing.html" class="btn-primary mt-6 inline-flex items-center justify-center px-5 py-3 rounded-xl font-semibold text-[14px]">Upgrade</a>' +
          '</div>' +
          // usage
          '<div class="' + box + '">' +
            '<div class="text-[13px] text-gray-500 font-medium mb-4">Minutes used this month</div>' +
            '<div class="text-[28px] font-semibold text-gray-900"><span id="vb-min">0</span>' +
            '<span class="text-[18px] text-gray-400 font-medium"> / <span id="vb-limit">0</span></span></div>' +
            '<div class="mt-4 h-2 bg-gray-200 rounded-full overflow-hidden"><div id="vb-bar" class="h-full bg-black rounded-full" style="width:0%;transition:width .2s ease"></div></div>' +
            '<p class="text-[13px] text-gray-500 mt-3">Resets on ' + next.toLocaleDateString('en-US', { month: 'long', day: 'numeric' }) + '</p>' +
          '</div>' +
        '</div>' +
        '<div class="grid grid-cols-1 lg:grid-cols-2 gap-6">' +
          // payment method (placeholder until Stripe is wired up)
          '<div class="' + box + '">' +
            '<div class="flex items-center justify-between mb-5">' +
              '<div class="text-[13px] text-gray-500 font-medium">Payment method</div>' +
              '<button disabled class="text-[13px] font-semibold text-gray-400 cursor-not-allowed">Update card · soon</button>' +
            '</div>' +
            '<div class="rounded-2xl p-5 text-white" style="background:linear-gradient(135deg,#111 0%,#3a3a3a 100%);max-width:340px">' +
              '<div class="flex items-center justify-between mb-8"><span class="text-[12px] font-semibold tracking-[0.15em] opacity-80">VOCALLUS</span>' +
              '<span class="w-9 h-6 rounded-md" style="background:linear-gradient(135deg,#d9d9d9,#9a9a9a)"></span></div>' +
              '<div class="font-mono text-[18px] tracking-[0.18em]">•••• •••• •••• ••••</div>' +
              '<div class="flex justify-between mt-4 text-[12px] opacity-70"><span id="vb-card-name">Cardholder</span><span>MM / YY</span></div>' +
            '</div>' +
            '<p id="vb-card-note" class="text-[13px] text-gray-500 mt-4">No card on file yet.</p>' +
          '</div>' +
          // invoices (placeholder)
          '<div class="' + box + '">' +
            '<div class="text-[13px] text-gray-500 font-medium mb-4">Invoices</div>' +
            '<div class="grid grid-cols-3 text-[12px] font-semibold uppercase tracking-wide text-gray-400 border-b border-gray-100 pb-2">' +
              '<span>Date</span><span>Amount</span><span class="text-right">Status</span></div>' +
            '<div class="py-10 text-center text-[14px] text-gray-400">Invoices will appear here after your first payment.</div>' +
          '</div>' +
        '</div>' +
        '<div hidden>' + legacy + '</div>';

      const $ = (id) => document.getElementById(id);
      let plan = 'none', minutes = 0;

      function paint() {
        const p = PLANS[plan] || PLANS.none;
        $('vb-plan').textContent = p.name;
        $('vb-price').textContent = p.price;
        const st = $('vb-status');
        st.textContent = plan === 'none' ? 'Demo' : 'Active';
        st.className = 'text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full ' +
          (plan === 'none' ? 'bg-gray-100 text-gray-600' : 'bg-green-50 text-green-700');
        $('vb-cta').textContent = plan === 'none' ? 'Upgrade' : 'Change plan';
        $('vb-min').textContent = minutes;
        $('vb-limit').textContent = p.limit;
        $('vb-bar').style.width = (p.limit ? Math.min(100, minutes / p.limit * 100) : 0) + '%';
        $('vb-card-note').textContent = plan === 'none'
          ? 'No card on file yet.'
          : 'Your card is saved securely with Stripe. Card details will show here soon.';
      }
      paint();

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        const { getFirestore, doc, collection, onSnapshot } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        const auth = getAuth(app), db = getFirestore(app);
        onAuthStateChanged(auth, (user) => {
          if (!user) return;
          if (user.displayName) $('vb-card-name').textContent = user.displayName;
          onSnapshot(doc(db, 'users', user.uid), (snap) => {
            plan = (snap.exists() && snap.data().plan) || 'none';
            paint();
          });
          onSnapshot(collection(db, 'users', user.uid, 'calls'), (s) => {
            const start = new Date(); start.setDate(1); start.setHours(0, 0, 0, 0);
            let sec = 0;
            s.forEach(d => {
              const c = d.data();
              const t = (c.startedAt && c.startedAt.toMillis) ? c.startedAt.toMillis() : 0;
              if (t >= start.getTime()) sec += Math.ceil((c.durationSec || 0) / 60) * 60;
            });
            minutes = Math.round(sec / 60);
            paint();
          });
        });
      } catch (e) {}
    }
  </script>
"""

# ======================= dashboard: tab router (works with Netlify pretty URLs) =======================

_DP_ROUTER_JS = """
  <script>
    /* VR_ROUTER_MARKER */
    (function () {
      if (!document.getElementById('panel-home')) return;
      function has(name) { return !!document.getElementById('panel-' + name); }
      var current = null;
      function activate(name) {
        if (!has(name)) name = 'home';
        var changed = current !== null && current !== name;
        current = name;
        document.querySelectorAll('.panel').forEach(function (p) {
          var on = p.id === 'panel-' + name;
          p.classList.toggle('hidden', !on);
          if (on && changed) {                       // fade + rise the new tab in
            p.style.transition = 'none'; p.style.opacity = '0'; p.style.transform = 'translateY(8px)';
            requestAnimationFrame(function () { requestAnimationFrame(function () {
              p.style.transition = 'opacity .22s ease, transform .22s cubic-bezier(.16,1,.3,1)';
              p.style.opacity = '1'; p.style.transform = 'none';
            }); });
          }
        });
        document.querySelectorAll('.app-tab[data-nav], .dash-tab[data-panel]').forEach(function (t) {
          var on = (t.dataset.nav || t.dataset.panel) === name;
          t.classList.toggle('bg-gray-200/80', on);
          t.classList.toggle('text-gray-900', on);
          t.classList.toggle('text-gray-500', !on);
          var bar = t.querySelector('.app-bar, .dash-bar');
          if (bar) { bar.classList.toggle('opacity-100', on); bar.classList.toggle('opacity-0', !on); }
        });
        var main = document.querySelector('main');
        if (main) main.scrollTop = 0;
      }
      function panelFromHref(href) {
        var m = String(href || '').match(/^(?:\\.\\/)?(?:dashboard(?:\\.html)?)?(?:#([\\w-]*))?$/);
        if (!m || href === '') return null;
        return m[1] || 'home';
      }
      // Capture phase: runs before every other click handler on the page,
      // so the old scripts can't send you to the home panel.
      document.addEventListener('click', function (e) {
        if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        var a = e.target.closest('a[href]');
        if (!a) return;
        var href = a.getAttribute('href');
        if (href === '#') return;
        var name = panelFromHref(href);
        if (!name || !has(name)) return;
        e.preventDefault();
        e.stopImmediatePropagation();
        activate(name);
        if (history.replaceState) history.replaceState(null, '', name === 'home' ? location.pathname : '#' + name);
      }, true);
      window.addEventListener('hashchange', function () {
        activate((location.hash || '').replace('#', '') || 'home');
      });
      function initial() { activate((location.hash || '').replace('#', '') || 'home'); }
      initial();
      window.addEventListener('load', initial);
      window.addEventListener('pageshow', initial);
    })();
  </script>
"""

# ======================= Solana page: prefilled agent name + system prompt =======================

_DP_SOLANA_JS = """
  <script type="module">
    /* VS_SOLANA_MARKER */
    const $ = (id) => document.getElementById(id);
    const nameIn = $('agent-name'), promptIn = $('system-prompt'), display = $('agent-name-display');

    const makePrompt = (agent, company) =>
      'You are ' + agent + ', the friendly AI receptionist for ' + (company || 'our business') + '. ' +
      'You answer the phone like a real person: warm, calm and to the point. Keep every reply to one or two short sentences.\\n\\n' +
      'What you do:\\n' +
      '- Greet the caller and find out their name and why they are calling.\\n' +
      '- Answer simple questions about the business. If you do not know something, say so honestly and never make things up.\\n' +
      '- Book appointments when someone asks, using the calendar.\\n' +
      '- If someone needs a person, take a message: their name, the best number to call back, and a short reason.\\n\\n' +
      'Always be polite and patient. Before the call ends, repeat back any booking or message so the caller knows it is handled.';

    if (nameIn && promptIn) {
      promptIn.classList.remove('resize-none');
      promptIn.style.resize = 'vertical';
      promptIn.style.minHeight = '260px';

      // Helper row under the prompt: status + "Reset to default"
      const row = document.createElement('div');
      row.className = 'flex items-center justify-start mt-2 text-[12px]';
      row.innerHTML = '<span id="vs-state" hidden></span>' +
        '<button type="button" id="vs-reset" class="font-semibold text-gray-600 hover:text-black underline underline-offset-2">Reset to default</button>';
      promptIn.insertAdjacentElement('afterend', row);
      const state = $('vs-state');

      let company = '';
      const currentDefault = () => makePrompt(nameIn.value.trim() || 'Solana', company);
      let lastDefault = '';
      const refreshState = () => {
        const n = promptIn.value.length;
        state.textContent = '';
      };

      function fill(d) {
        company = (d && d.company) || '';
        if (!nameIn.value.trim()) nameIn.value = (d && d.agentName) || 'Solana';
        if (display) display.textContent = nameIn.value.trim() || 'Solana';
        lastDefault = currentDefault();
        if (!promptIn.value.trim()) promptIn.value = (d && d.systemPrompt) || lastDefault;
        refreshState();
      }

      // Rename the agent -> if the prompt is still the default, update the name inside it too.
      nameIn.addEventListener('input', () => {
        const wasDefault = promptIn.value.trim() === lastDefault.trim();
        lastDefault = currentDefault();
        if (wasDefault) promptIn.value = lastDefault;
        if (display) display.textContent = nameIn.value.trim() || 'Solana';
        refreshState();
      });
      promptIn.addEventListener('input', refreshState);
      $('vs-reset').addEventListener('click', () => {
        lastDefault = currentDefault();
        promptIn.value = lastDefault;
        refreshState();
        promptIn.focus();
      });

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        const { getFirestore, doc, onSnapshot } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        const firstSnap = (ref) => new Promise((res) => { let un = null; un = onSnapshot(ref, (x) => { res(x.exists() ? x.data() : {}); setTimeout(() => un && un(), 0); }, () => res({})); });

        const auth = getAuth(app), db = getFirestore(app);
        onAuthStateChanged(auth, async (user) => {
          if (!user) return;
          let d = {};
          try { d = await firstSnap(doc(db, 'users', user.uid)); } catch (e) {}
          fill(d);
        });
      } catch (e) {
        fill({});
      }
    }
  </script>
"""

# ======================= Calendar: business hours + after-hours at the top =======================

_DP_HOURS_JS = """
  <script type="module">
    /* VK_HOURS_MARKER */
    const $ = (id) => document.getElementById(id);
    const DAYS = [['mon','Monday'],['tue','Tuesday'],['wed','Wednesday'],['thu','Thursday'],['fri','Friday'],['sat','Saturday'],['sun','Sunday']];
    const ZONES = [['America/New_York','Eastern'],['America/Chicago','Central'],['America/Denver','Mountain'],
      ['America/Phoenix','Arizona'],['America/Los_Angeles','Pacific'],['America/Anchorage','Alaska'],['Pacific/Honolulu','Hawaii']];
    const MODES = [
      ['message', 'Take a message', 'Solana answers, says you are closed, and takes their name, number and reason.'],
      ['book', 'Book for later', 'Solana answers and books them into your next open time.'],
      ['forward', 'Forward to my phone', 'The call rings your phone instead. Solana does not answer.'],
      ['closed', 'Play a message and hang up', 'Callers hear your closed message, then the call ends.']
    ];
    const to12 = (t) => { let [h, m] = t.split(':').map(Number); const ap = h >= 12 ? 'PM' : 'AM'; h = h % 12 || 12; return h + ':' + String(m).padStart(2, '0') + ' ' + ap; };
    const toMin = (t) => { const [h, m] = String(t).split(':').map(Number); return h * 60 + m; };
    const e164 = (v) => { let d = String(v || '').replace(/\\D/g, ''); if (d.length === 11 && d[0] === '1') d = d.slice(1); return d.length === 10 ? '+1' + d : ''; };
    const fmtPhone = (v) => { const e = e164(v); if (!e) return v || ''; const d = e.slice(2); return '(' + d.slice(0,3) + ') ' + d.slice(3,6) + '-' + d.slice(6); };

    const oldGrid = $('hours-grid');
    const oldCard = oldGrid ? oldGrid.closest('.mt-8') || oldGrid.parentElement : null;
    if (oldCard) oldCard.style.display = 'none';           // old editor hidden (kept so older scripts don't crash)

    const wrap = document.querySelector('main > div');
    const header = wrap ? wrap.firstElementChild : null;
    if (wrap && header) {
      const card = document.createElement('section');
      card.id = 'vk-card';
      card.className = 'mb-8 rounded-3xl border border-gray-100 bg-white p-6 shadow-[0_2px_10px_rgba(0,0,0,0.04)]';
      card.style.opacity = '0';
      card.style.transition = 'opacity .15s ease';
      const sel = 'rounded-lg border border-gray-200 bg-white px-2.5 py-1.5 text-[13px] focus:outline-none focus:border-gray-400';
      card.innerHTML =
        '<div class="flex items-start justify-between gap-4 flex-wrap mb-5">' +
          '<div><div class="flex items-center gap-2"><h2 class="text-[18px] font-semibold text-gray-900">Business hours</h2>' +
          '<span id="vk-now" class="text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full"></span></div>' +
          '<p class="text-[13.5px] text-gray-500 mt-0.5">Solana books inside these hours and follows your after-hours choice outside them.</p></div>' +
          '<div class="flex items-center gap-2 flex-wrap">' +
            '<label class="text-[12.5px] text-gray-500">Time zone <select id="vk-tz" class="' + sel + ' ml-1"></select></label>' +
            '<label class="text-[12.5px] text-gray-500">Slot <select id="vk-len" class="' + sel + ' ml-1">' +
              [15, 30, 45, 60, 90].map(n => '<option value="' + n + '">' + n + ' min</option>').join('') + '</select></label>' +
          '</div>' +
        '</div>' +
        '<div class="grid xl:grid-cols-2 gap-6">' +
          '<div>' +
            '<div id="vk-days" class="divide-y divide-gray-100 rounded-2xl border border-gray-100"></div>' +
          '</div>' +
          '<div>' +
            '<div class="text-[13px] font-semibold text-gray-900 mb-2">When you are closed</div>' +
            '<div id="vk-modes" class="space-y-2"></div>' +
            '<div id="vk-fwd-box" class="hidden mt-3">' +
              '<label class="block text-[12.5px] text-gray-500 mb-1">Forward calls to</label>' +
              '<input id="vk-fwd" type="tel" placeholder="(555) 123-4567" class="w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-gray-400">' +
            '</div>' +
            '<div id="vk-msg-box" class="mt-3">' +
              '<label class="block text-[12.5px] text-gray-500 mb-1">What Solana says when you are closed <span class="text-gray-400">(optional)</span></label>' +
              '<textarea id="vk-msg" rows="3" maxlength="400" class="w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[13.5px] leading-[1.5] focus:outline-none focus:border-gray-400"></textarea>' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<div class="mt-6 pt-5 border-t border-gray-100">' +
          '<div class="text-[13px] font-semibold text-gray-900">Backup number <span class="text-gray-400 font-normal">(optional)</span></div>' +
          '<p class="text-[12.5px] text-gray-500 mt-0.5 mb-2">When you have used all your plan minutes for the month, new calls ring this number instead, so you never miss a customer.</p>' +
          '<input id="vk-bk" type="tel" placeholder="(555) 123-4567" class="w-full sm:w-72 rounded-xl border border-gray-200 px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-gray-400">' +
        '</div>' +
        '<div class="flex items-center gap-3 mt-5">' +
          '<button id="vk-save" type="button" class="btn-primary min-w-[124px] inline-flex items-center justify-center px-5 py-2.5 rounded-xl font-semibold text-[13.5px]">Save hours</button>' +
          '<span id="vk-status" class="text-[13px]"></span>' +
        '</div>';
      header.insertAdjacentElement('afterend', card);

      let hours = {}, mode = 'message', tz = 'America/Chicago';
      const def = () => ({ open: '09:00', close: '17:00', closed: false });

      // ---- render ----
      const tzSel = $('vk-tz');
      function renderTz() {
        const list = ZONES.slice();
        if (!list.some(z => z[0] === tz)) list.push([tz, tz]);
        tzSel.innerHTML = list.map(z => '<option value="' + z[0] + '"' + (z[0] === tz ? ' selected' : '') + '>' + z[1] + '</option>').join('');
      }
      function renderDays() {
        const box = $('vk-days');
        box.innerHTML = '';
        DAYS.forEach(([k, label]) => {
          const h = hours[k];
          const row = document.createElement('div');
          row.className = 'flex items-center gap-3 px-4 py-2.5';
          row.innerHTML =
            '<div class="w-24 text-[13.5px] font-medium text-gray-900">' + label + '</div>' +
            '<button type="button" role="switch" class="vk-tog relative w-10 h-6 rounded-full flex-shrink-0" aria-label="Open on ' + label + '" ' +
              'style="transition:background-color .2s ease">' +
              '<span class="vk-knob absolute top-0.5 left-0.5 w-5 h-5 rounded-full bg-white shadow" ' +
              'style="transition:transform .2s cubic-bezier(.4,0,.2,1)"></span></button>' +
            '<div class="vk-times relative flex-1 h-8">' +
              '<div class="vk-open absolute inset-0 flex items-center gap-2" style="transition:opacity .15s ease">' +
                '<input type="time" data-f="open" value="' + h.open + '" class="vk-t ' + sel + '">' +
                '<span class="text-[12px] text-gray-400">to</span>' +
                '<input type="time" data-f="close" value="' + h.close + '" class="vk-t ' + sel + '">' +
              '</div>' +
              '<div class="vk-closed absolute inset-0 flex items-center text-[13px] text-gray-400" style="transition:opacity .15s ease">Closed</div>' +
            '</div>';
          box.appendChild(row);

          const tog = row.querySelector('.vk-tog'), knob = row.querySelector('.vk-knob');
          const openBox = row.querySelector('.vk-open'), closedBox = row.querySelector('.vk-closed');
          const paint = () => {
            const open = !hours[k].closed;
            tog.setAttribute('aria-checked', String(open));
            tog.style.backgroundColor = open ? '#000' : '#e5e7eb';
            knob.style.transform = 'translateX(' + (open ? '16px' : '0') + ')';
            openBox.style.opacity = open ? '1' : '0';
            openBox.style.pointerEvents = open ? 'auto' : 'none';
            closedBox.style.opacity = open ? '0' : '1';
          };
          paint();
          tog.addEventListener('click', () => { hours[k].closed = !hours[k].closed; paint(); dirty(); });
          row.querySelectorAll('.vk-t').forEach(i => i.addEventListener('change', () => { hours[k][i.dataset.f] = i.value; dirty(); }));
        });
      }
      function renderModes() {
        $('vk-modes').innerHTML = MODES.map(([k, t, d]) =>
          '<button type="button" data-m="' + k + '" class="vk-mode w-full text-left rounded-2xl border px-4 py-3 transition ' +
            (mode === k ? 'border-black ring-2 ring-black/10 bg-white' : 'border-gray-200 bg-white hover:border-gray-300') + '">' +
            '<div class="flex items-center gap-2"><span class="w-4 h-4 rounded-full border-2 flex items-center justify-center ' + (mode === k ? 'border-black' : 'border-gray-300') + '">' +
            (mode === k ? '<span class="w-2 h-2 rounded-full bg-black"></span>' : '') + '</span>' +
            '<span class="text-[14px] font-semibold text-gray-900">' + t + '</span></div>' +
            '<div class="text-[12.5px] text-gray-500 mt-0.5 ml-6">' + d + '</div></button>').join('');
        $('vk-modes').querySelectorAll('.vk-mode').forEach(b => b.addEventListener('click', () => { mode = b.dataset.m; renderModes(); dirty(); }));
        $('vk-fwd-box').classList.toggle('hidden', mode !== 'forward');
        $('vk-msg-box').classList.toggle('hidden', mode === 'forward');
        $('vk-msg').placeholder = sampleMsg();
      }
      function nextOpen() {
        // Find the next opening time in the business's time zone.
        const now = new Date();
        const parts = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: tz, hour12: false, weekday: 'short', hour: '2-digit', minute: '2-digit' })
          .formatToParts(now).map(p => [p.type, p.value]));
        const dayIdx = ['sun','mon','tue','wed','thu','fri','sat'].indexOf(parts.weekday.slice(0, 3).toLowerCase());
        const nowMin = (Number(parts.hour) % 24) * 60 + Number(parts.minute);
        const names = { sun:'Sunday', mon:'Monday', tue:'Tuesday', wed:'Wednesday', thu:'Thursday', fri:'Friday', sat:'Saturday' };
        let openNow = false, next = '';
        for (let i = 0; i < 8; i++) {
          const k = ['sun','mon','tue','wed','thu','fri','sat'][(dayIdx + i) % 7];
          const h = hours[k];
          if (!h || h.closed || toMin(h.close) <= toMin(h.open)) continue;
          if (i === 0 && nowMin >= toMin(h.open) && nowMin < toMin(h.close)) { openNow = true; break; }
          if (i === 0 && nowMin >= toMin(h.open)) continue;
          next = (i === 0 ? 'today' : i === 1 ? 'tomorrow' : names[k]) + ' at ' + to12(h.open);
          break;
        }
        return { openNow, next };
      }
      function sampleMsg() {
        const n = nextOpen().next;
        return "Thanks for calling! We're closed right now" + (n ? ' and open again ' + n : '') + '.';
      }
      function renderNow() {
        const pill = $('vk-now');
        const { openNow } = nextOpen();
        pill.textContent = openNow ? 'Open now' : 'Closed now';
        pill.className = 'text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full ' + (openNow ? 'bg-green-50 text-green-700' : 'bg-gray-100 text-gray-600');
      }
      const status = $('vk-status');
      function dirty() { status.textContent = ''; renderNow(); $('vk-msg').placeholder = sampleMsg(); }

      tzSel.addEventListener('change', () => { tz = tzSel.value; dirty(); });
      $('vk-len').addEventListener('change', dirty);

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        const { getFirestore, doc, onSnapshot, updateDoc, getDoc, setDoc, serverTimestamp } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        const firstSnap = (ref) => new Promise((res) => { let un = null; un = onSnapshot(ref, (x) => { res(x.exists() ? x.data() : {}); setTimeout(() => un && un(), 0); }, () => res({})); });

        const auth = getAuth(app), db = getFirestore(app);
        let uid = null, myNumber = '', bizLine = '';

        onAuthStateChanged(auth, async (user) => {
          if (!user) return;
          uid = user.uid;
          let d = {};
          try { d = await firstSnap(doc(db, 'users', uid)); } catch (e) {}
          const saved = d.hours || {};
          DAYS.forEach(([k]) => {
            const h = saved[k];
            hours[k] = h ? { open: h.open || '09:00', close: h.close || '17:00', closed: !!h.closed }
                         : Object.assign(def(), { closed: k === 'sat' || k === 'sun' });
          });
          tz = d.timezone || Intl.DateTimeFormat().resolvedOptions().timeZone || 'America/Chicago';
          mode = ['message', 'book', 'forward', 'closed'].includes(d.afterHours) ? d.afterHours : 'message';
          myNumber = d.phoneNumber || '';
          bizLine = e164(d.forwardingFrom || '');
          $('vk-len').value = String(d.appointmentLength || 30);
          if (![...$('vk-len').options].some(o => o.selected)) $('vk-len').value = '30';
          $('vk-fwd').value = d.afterHoursForward ? fmtPhone(d.afterHoursForward) : '';
          $('vk-msg').value = d.afterHoursMessage || '';
          $('vk-bk').value = d.backupNumber ? fmtPhone(d.backupNumber) : '';
          renderTz(); renderDays(); renderModes(); renderNow();
          requestAnimationFrame(() => { card.style.opacity = '1'; });
        });

        $('vk-save').addEventListener('click', async () => {
          if (!uid) return;
          const bad = DAYS.find(([k]) => !hours[k].closed && toMin(hours[k].close) <= toMin(hours[k].open));
          if (bad) { status.className = 'text-[13px] text-red-600'; status.textContent = bad[1] + ': closing time must be after opening time.'; return; }
          let fwd = '';
          if (mode === 'forward') {
            fwd = e164($('vk-fwd').value);
            if (!fwd) { status.className = 'text-[13px] text-red-600'; status.textContent = 'Enter a 10-digit US phone number to forward to.'; return; }
            if (fwd === myNumber) { status.className = 'text-[13px] text-red-600'; status.textContent = "That's your Solana number. Use your own cell or office number."; return; }
            if (bizLine && fwd === bizLine) { status.className = 'text-[13px] text-red-600'; status.textContent = 'That line is forwarded to Solana, so the call would go in a circle. Use a different phone.'; return; }
          }
          let bk = '';
          if ($('vk-bk').value.trim()) {
            bk = e164($('vk-bk').value);
            if (!bk) { status.className = 'text-[13px] text-red-600'; status.textContent = 'Backup number: enter a 10-digit US phone number.'; return; }
            if (bk === myNumber) { status.className = 'text-[13px] text-red-600'; status.textContent = "Backup number can't be your Solana number. Use your own cell or office number."; return; }
            if (bizLine && bk === bizLine) { status.className = 'text-[13px] text-red-600'; status.textContent = 'Backup number: that line is forwarded to Solana, so calls would go in a circle. Use a different phone.'; return; }
          }
          const btn = $('vk-save');
          status.textContent = '';
          btn.disabled = true;
          btn.innerHTML = '<span class="inline-flex items-center gap-2"><svg class="vc-spin w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>Saving</span>';
          let ok = false;
          try {
            const ref = doc(db, 'users', uid);
            const data = {
              hours, timezone: tz,
              appointmentLength: Number($('vk-len').value) || 30,
              afterHours: mode,
              afterHoursForward: fwd,
              backupNumber: bk,
              afterHoursMessage: $('vk-msg').value.trim().slice(0, 400)
            };
            try {
              await updateDoc(ref, data);
            } catch (e1) {
              // Your account record may not exist yet (rules can only "update" an existing one).
              let exists = null;
              try { exists = (await getDoc(ref)).exists(); } catch (e2) { exists = null; }
              if (exists === false) {
                const u = auth.currentUser || {};
                await setDoc(ref, Object.assign({
                  plan: 'none',
                  name: u.displayName || '',
                  email: u.email || '',
                  createdAt: serverTimestamp()
                }, data));
              } else {
                e1.vcRead = exists;   // true = record exists, null = couldn't even read it
                throw e1;
              }
            }
            ok = true;
            const sl = $('slot-length'); if (sl) sl.textContent = $('vk-len').value;
          } catch (e) {
            console.error('Save hours:', e);
            status.className = 'text-[13px] text-red-600';
            if (e.code === 'permission-denied' && e.vcRead === null) {
              status.textContent = "Could not save: Firestore rules aren't published yet (even reading is blocked). Publish the rules, then refresh.";
            } else if (e.code === 'permission-denied') {
              status.textContent = 'Could not save: the Firestore rules on your project are older ones. Paste the new rules and click Publish, then refresh.';
            } else {
              status.textContent = 'Could not save: ' + e.message;
            }
          }
          if (ok) {
            btn.innerHTML = '<span class="inline-flex items-center gap-2"><svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>Saved</span>';
            setTimeout(() => { btn.disabled = false; btn.textContent = 'Save hours'; }, 1500);
          } else {
            btn.disabled = false; btn.textContent = 'Save hours';
          }
        });
      } catch (e) {
        card.style.opacity = '1';
        status.className = 'text-[13px] text-red-600';
        status.textContent = 'Could not load your settings. Refresh the page.';
      }
    }
  </script>
"""

# ======================= call alerts (bell) on every app page =======================


_DP_ALERTS_JS = """
  <script type="module">
    /* VA_ALERTS_MARKER */
    const BRIDGE = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run";
    const SW_URL = '/firebase-messaging-sw.js';
    const MSG_SDK = "https://www.gstatic.com/firebasejs/10.12.2/firebase-messaging.js";
    const onDashboard = !!document.getElementById('panel-home');

    const bell = [...document.querySelectorAll('nav a, nav button')].find(a => (a.innerHTML || '').indexOf('M18 8A6 6 0 0 0 6 8') !== -1);
    const supported = () => ('Notification' in window) && ('serviceWorker' in navigator) && ('PushManager' in window);

    if (bell) {
      bell.setAttribute('href', '#');
      bell.setAttribute('title', 'Call alerts');
      bell.classList.add('relative');
      const dot = document.createElement('span');
      dot.className = 'absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-green-500';
      dot.style.display = 'none';
      bell.appendChild(dot);

      const pop = document.createElement('div');
      pop.className = 'fixed z-[70] w-[330px] max-w-[calc(100vw-32px)] rounded-2xl bg-white border border-gray-200 p-5';
      pop.style.cssText += ';left:100px;bottom:24px;opacity:0;transform:translateY(6px);pointer-events:none;' +
        'transition:opacity .15s ease, transform .15s ease;box-shadow:0 12px 40px rgba(0,0,0,.16)';
      pop.id = 'va-pop'; document.body.appendChild(pop);

      const toast = document.createElement('div');
      toast.className = 'fixed z-[70] left-[100px] bottom-6 w-[330px] max-w-[calc(100vw-32px)] rounded-2xl bg-black text-white p-4 cursor-pointer';
      toast.style.cssText += ';opacity:0;transform:translateY(6px);pointer-events:none;transition:opacity .15s ease, transform .15s ease';
      toast.id = 'va-toast';
      document.body.appendChild(toast);

      let isOpen = false, state = 'ask', note = '', busy = false;
      let uid = null, db = null, auth = null, fbApp = null, fs = null, pushDoc = {}, userDoc = null, msgReady = false;
      const token0 = () => { try { return localStorage.getItem('va_token') || ''; } catch (e) { return ''; } };
      const isOn = () => supported() && Notification.permission === 'granted' && !!pushDoc.enabled &&
        Array.isArray(pushDoc.tokens) && pushDoc.tokens.indexOf(token0()) !== -1;

      const BELL_ICON = '<div class="w-10 h-10 rounded-xl bg-black flex items-center justify-center flex-shrink-0">' +
        '<svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
        '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path><path d="M13.73 21a2 2 0 0 1-3.46 0"></path></svg></div>';
      const SPIN = '<svg class="vc-spin w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>';
      const btnBlack = 'btn-primary inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl font-semibold text-[13.5px]';
      const btnPlain = 'inline-flex items-center justify-center px-4 py-2.5 rounded-xl font-semibold text-[13.5px] text-gray-600 hover:bg-gray-100';

      function render() {
        dot.style.display = isOn() ? 'block' : 'none';
        let title, body, actions;
        if (!supported()) {
          title = "Alerts aren't available here";
          body = "This browser can't show alerts. Use Chrome or Edge on a computer, or on iPhone add Vocallus to your Home Screen first.";
          actions = '';
        } else if (state === 'blocked' || (Notification.permission === 'denied' && !isOn())) {
          title = 'Alerts are blocked';
          body = 'Your browser is blocking alerts for this site. Click the lock icon next to the address bar, set Notifications to Allow, then try again.';
          actions = '<button data-a="enable" class="' + btnBlack + '">Try again</button>';
        } else if (isOn()) {
          title = 'Alerts are on';
          body = "You'll get a short summary on this device after every call Solana answers.";
          actions = '<button data-a="test" class="' + btnBlack + '">Send test alert</button>' +
                    '<button data-a="off" class="' + btnPlain + '">Turn off</button>';
        } else {
          title = 'Allow alerts on Solana calls';
          body = 'Get a short summary of every call Solana answers, right on this device.';
          actions = '<button data-a="enable" class="' + btnBlack + '">Allow alerts</button>' +
                    '<button data-a="later" class="' + btnPlain + '">Not now</button>';
        }
        pop.innerHTML =
          '<button data-a="close" aria-label="Close" class="absolute top-3 right-3 w-8 h-8 rounded-lg flex items-center justify-center text-gray-400 hover:text-gray-700 hover:bg-gray-100">' +
            '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>' +
          '<div class="flex items-start gap-3 pr-6">' + BELL_ICON +
            '<div><div class="text-[15px] font-semibold text-gray-900"></div><p class="text-[13.5px] text-gray-500 mt-1 leading-[1.5]"></p></div></div>' +
          '<div class="va-note text-[12.5px] mt-3"></div>' +
          (actions ? '<div class="flex items-center gap-2 mt-4">' + actions + '</div>' : '');
        pop.querySelector('.flex.items-start > div:last-child > div').textContent = title;
        pop.querySelector('.flex.items-start > div:last-child > p').textContent = body;
        const n = pop.querySelector('.va-note');
        n.textContent = note;
        n.className = 'va-note text-[12.5px] mt-3 ' + (note ? '' : 'hidden ') + (/^Could|^Alerts aren|failed/i.test(note) ? 'text-red-600' : 'text-gray-500');
        if (busy) {
          const b = pop.querySelector('[data-a="enable"], [data-a="test"]');
          if (b) { b.disabled = true; b.innerHTML = SPIN + (b.dataset.a === 'test' ? 'Sending' : 'Turning on'); }
        }
      }

      function place() {
        const r = bell.getBoundingClientRect();
        pop.style.left = Math.round(r.right + 12) + 'px';
        pop.style.bottom = Math.max(16, Math.round(window.innerHeight - r.bottom - 4)) + 'px';
        toast.style.left = pop.style.left;
      }
      function open() { note = ''; render(); place(); isOpen = true; pop.style.opacity = '1'; pop.style.transform = 'none'; pop.style.pointerEvents = 'auto'; }
      function close() { isOpen = false; pop.style.opacity = '0'; pop.style.transform = 'translateY(6px)'; pop.style.pointerEvents = 'none'; }
      function showToast(title, body) {
        place();
        toast.innerHTML = '<div class="text-[13.5px] font-semibold"></div><div class="text-[13px] text-white/75 mt-1 leading-[1.45]"></div>';
        toast.firstChild.textContent = title || 'Solana';
        toast.lastChild.textContent = body || '';
        toast.style.opacity = '1'; toast.style.transform = 'none'; toast.style.pointerEvents = 'auto';
        clearTimeout(toast._t);
        toast._t = setTimeout(() => { toast.style.opacity = '0'; toast.style.transform = 'translateY(6px)'; toast.style.pointerEvents = 'none'; }, 6000);
      }
      toast.addEventListener('click', () => { location.href = 'history.html'; });

      bell.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); isOpen ? close() : open(); }, true);
      document.addEventListener('click', (e) => { const path = e.composedPath(); if (isOpen && path.indexOf(pop) === -1 && path.indexOf(bell) === -1) close(); });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(); });
      window.addEventListener('resize', () => { if (isOpen) place(); });

      async function markPrompted() {
        if (!uid || !fs || (userDoc && userDoc.alertsPrompted)) return;
        try { await fs.updateDoc(fs.doc(db, 'users', uid), { alertsPrompted: true }); } catch (e) {}
      }

      async function api(path, opts) {
        const tok = await auth.currentUser.getIdToken();
        const r = await fetch(BRIDGE + path, Object.assign({}, opts || {}, { headers: { 'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json' } }));
        const j = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(j.error || ('Request failed (' + r.status + ')'));
        return j;
      }

      async function startMessaging(vapidKey) {
        const m = await import(MSG_SDK);
        if (!(await m.isSupported())) throw new Error("This browser can't show alerts.");
        const reg = await navigator.serviceWorker.register(SW_URL);
        await navigator.serviceWorker.ready;
        const messaging = m.getMessaging(fbApp);
        const token = await m.getToken(messaging, { vapidKey, serviceWorkerRegistration: reg });
        if (!msgReady) {
          msgReady = true;
          m.onMessage(messaging, (p) => { const n = p.notification || {}; showToast(n.title, n.body); });
        }
        return token;
      }

      // Already on -> keep this device registered (runs once per page, after the alert settings load).
      let freshDone = false;
      async function keepFresh() {
        if (freshDone || !supported() || Notification.permission !== 'granted' || !pushDoc.enabled) return;
        freshDone = true;
        try {
          const cfg = await fetch(BRIDGE + '/api/config').then(r => r.json());
          if (!cfg.vapidKey) return;
          const token = await startMessaging(cfg.vapidKey);
          if (!token) return;
          const old = token0();
          try { localStorage.setItem('va_token', token); } catch (e) {}
          const ref = fs.doc(db, 'users', uid, 'private', 'push');
          if ((pushDoc.tokens || []).indexOf(token) === -1) await fs.setDoc(ref, { tokens: fs.arrayUnion(token) }, { merge: true });
          if (old && old !== token) await fs.setDoc(ref, { tokens: fs.arrayRemove(old) }, { merge: true });
          render();
        } catch (e) { console.error('Alerts refresh:', e); }
      }

      async function enable() {
        if (!supported() || !uid) return;
        busy = true; note = ''; render();
        try {
          let perm = Notification.permission;
          if (perm === 'default') perm = await Notification.requestPermission();
          if (perm !== 'granted') { state = 'blocked'; busy = false; markPrompted(); render(); return; }
          const cfg = await fetch(BRIDGE + '/api/config').then(r => r.json()).catch(() => ({}));
          if (!cfg.vapidKey) throw new Error("Alerts aren't switched on for Vocallus yet. Try again later.");
          const token = await startMessaging(cfg.vapidKey);
          await fs.setDoc(fs.doc(db, 'users', uid, 'private', 'push'),
            { enabled: true, tokens: fs.arrayUnion(token), updatedAt: fs.serverTimestamp() }, { merge: true });
          try { localStorage.setItem('va_token', token); } catch (e) {}
          pushDoc = Object.assign({}, pushDoc, { enabled: true, tokens: (pushDoc.tokens || []).concat([token]) });
          markPrompted();
          state = 'on'; busy = false; note = 'Sending you a test alert…'; render();
          api('/api/alerts/test', { method: 'POST', body: '{}' })
            .then(() => { note = 'Test alert sent.'; render(); })
            .catch((e) => { note = 'Could not send a test alert: ' + e.message; render(); });
        } catch (e) {
          console.error('Alerts:', e);
          busy = false; note = (e.message && e.message.indexOf("Alerts aren") === 0) ? e.message : 'Could not turn on alerts: ' + (e.message || e); render();
        }
      }

      pop.addEventListener('click', async (e) => {
        const b = e.target.closest('[data-a]');
        if (!b || busy) return;
        const a = b.dataset.a;
        if (a === 'close' || a === 'later') { markPrompted(); close(); return; }
        if (a === 'enable') return enable();
        if (a === 'off') {
          try { await fs.setDoc(fs.doc(db, 'users', uid, 'private', 'push'), { enabled: false }, { merge: true }); pushDoc.enabled = false; } catch (err) {}
          note = ''; render(); return;
        }
        if (a === 'test') {
          busy = true; render();
          try { await api('/api/alerts/test', { method: 'POST', body: '{}' }); note = 'Test alert sent.'; }
          catch (err) { note = 'Could not send: ' + err.message; }
          busy = false; render();
        }
      });

      try {
""" + _DP_FB + """
        fbApp = app;
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        auth = getAuth(app); db = fs.getFirestore(app);
        onAuthStateChanged(auth, (user) => {
          if (!user) return;
          uid = user.uid;
          fs.onSnapshot(fs.doc(db, 'users', uid, 'private', 'push'), (s) => { pushDoc = s.exists() ? s.data() : {}; render(); if (!s.metadata.fromCache) keepFresh(); }, () => {});
          let first = true;
          fs.onSnapshot(fs.doc(db, 'users', uid), async (s) => {
            userDoc = s.exists() ? s.data() : null;
            // Account record missing (e.g. sign-up didn't finish) -> create it so Save buttons work.
            if (window.vcGone) return;
            if (first && !s.exists() && !s.metadata.fromCache) {
              try {
                await fs.setDoc(fs.doc(db, 'users', uid), {
                  plan: 'none', name: user.displayName || '', email: user.email || '', createdAt: fs.serverTimestamp()
                }, { merge: true });
              } catch (e) {}
            }
            if (first && !s.metadata.fromCache) {
              first = false;
              // Ask once, right after sign-up, on the dashboard.
              if (onDashboard && userDoc && !userDoc.alertsPrompted && supported() && !isOn() && Notification.permission !== 'denied') {
                const tryOpen = () => {
                  const r = document.documentElement.classList;
                  if (r.contains('vo-check') || r.contains('vo-open')) return setTimeout(tryOpen, 700);
                  if (!isOn()) open();
                };
                setTimeout(tryOpen, 900);
              }
            }
          }, () => {});
        });
      } catch (e) { console.error('Alerts setup:', e); }
    }
  </script>
"""

# ======================= Solana page: real test call + test chat =======================

_DP_DEMO_JS = """
  <script type="module">
    /* VD_DEMO_MARKER */
    const BRIDGE = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run";
    const WS_URL = BRIDGE.replace(/^http/, 'ws') + '/demo-call';
    const $ = (id) => document.getElementById(id);
    const box = $('chat-preview');
    const oldToggle = document.querySelector('.mode-btn') ? document.querySelector('.mode-btn').parentElement : null;

    if (box) {
      const agentName = () => (($('agent-name') && $('agent-name').value.trim()) || 'Solana');
      const SPIN = '<svg class="vc-spin w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>';
      const PHONE = '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>';

      // Old element ids stay (hidden) so the page's older scripts don't crash.
      box.innerHTML =
        '<div hidden><div id="call-view"></div><button id="start-call"></button><div id="text-view"></div>' +
        '<div id="chat-log"></div><input id="chat-input"><button id="chat-send"></button></div>' +
        '<div id="vd-call">' +
          '<div class="flex flex-col items-center text-center py-6">' +
            '<div class="relative w-40 h-40 flex items-center justify-center mb-5">' +
              '<div id="vd-ring1" class="absolute inset-0 rounded-full bg-black" style="opacity:.05;transition:transform .1s linear"></div>' +
              '<div id="vd-ring2" class="absolute inset-4 rounded-full bg-black" style="opacity:.06;transition:transform .1s linear"></div>' +
              '<img src="../Images/logo.png" alt="" class="relative w-20 h-20 rounded-3xl shadow-sm">' +
            '</div>' +
            '<div id="vd-name" class="text-[22px] font-semibold text-gray-900"></div>' +
            '<div id="vd-status" class="text-[14px] text-gray-500 mt-1.5"></div>' +
            '<div id="vd-cap" class="mt-5 min-h-[52px] max-w-[560px] text-[15px] leading-[1.55] text-gray-700"></div>' +
            '<div class="mt-6 flex items-center gap-3">' +
              '<button id="vd-start" class="btn-primary inline-flex items-center gap-2 px-7 py-3.5 rounded-full font-semibold text-[14px]">' + PHONE + 'Start test call</button>' +
              '<button id="vd-mute" class="hidden inline-flex items-center px-6 py-3.5 rounded-full font-semibold text-[14px] border border-gray-200 bg-white hover:bg-gray-50">Mute</button>' +
              '<button id="vd-end" class="hidden inline-flex items-center px-7 py-3.5 rounded-full font-semibold text-[14px] text-white" style="background:#dc2626">End call</button>' +
            '</div>' +
            '<div id="vd-err" class="hidden mt-4 text-[13.5px] text-red-600 max-w-[480px]"></div>' +
            '<div class="mt-5 text-[12.5px] text-gray-400">Uses your saved prompt, business hours and calendar. Bookings made here are real.</div>' +
          '</div>' +
        '</div>' +
        '<div id="vd-text" class="hidden">' +
          '<div id="vd-log" class="space-y-3 mb-5 max-h-[440px] min-h-[200px] overflow-y-auto pr-1"></div>' +
          '<form id="vd-form" class="flex items-center gap-3">' +
            '<input id="vd-in" type="text" autocomplete="off" maxlength="1000" placeholder="Message Solana like a customer would" class="flex-1 rounded-xl border border-gray-200 px-4 py-3 text-[14px] focus:outline-none focus:border-gray-400 bg-white">' +
            '<button id="vd-send" class="btn-primary px-5 py-3 rounded-xl font-semibold text-[14px]">Send</button>' +
          '</form>' +
          '<div class="flex items-center justify-between mt-2 text-[12px] text-gray-400">' +
            '<span>Uses your saved prompt, business hours and calendar.</span>' +
            '<button type="button" id="vd-clear" class="font-semibold text-gray-500 hover:text-black underline underline-offset-2">Clear chat</button>' +
          '</div>' +
        '</div>';

      // ---- Call / Text toggle with a sliding pill ----
      const tg = document.createElement('div');
      tg.className = 'relative flex bg-gray-100 rounded-full p-1';
      tg.innerHTML = '<span id="vd-pill" class="absolute top-1 bottom-1 rounded-full bg-white shadow-sm" style="transition:transform .2s cubic-bezier(.4,0,.2,1), width .2s cubic-bezier(.4,0,.2,1)"></span>' +
        '<button data-m="call" class="vd-m relative px-5 py-2 rounded-full text-[14px] font-semibold" style="transition:color .2s">Call</button>' +
        '<button data-m="text" class="vd-m relative px-5 py-2 rounded-full text-[14px] font-semibold" style="transition:color .2s">Text</button>';
      if (oldToggle) { oldToggle.style.display = 'none'; oldToggle.after(tg); } else { box.before(tg); }
      let mode = 'call';
      function movePill(anim) {
        const b = tg.querySelector('[data-m="' + mode + '"]'), pill = $('vd-pill');
        if (!anim) pill.style.transition = 'none';
        pill.style.width = b.offsetWidth + 'px';
        pill.style.transform = 'translateX(' + (b.offsetLeft - 4) + 'px)';
        if (!anim) { pill.offsetWidth; pill.style.transition = 'transform .2s cubic-bezier(.4,0,.2,1), width .2s cubic-bezier(.4,0,.2,1)'; }
        tg.querySelectorAll('.vd-m').forEach(x => { x.style.color = x.dataset.m === mode ? '#111827' : '#6b7280'; });
      }
      function setMode(m) {
        mode = m; movePill(true);
        const show = $(m === 'call' ? 'vd-call' : 'vd-text'), hide = $(m === 'call' ? 'vd-text' : 'vd-call');
        hide.classList.add('hidden');
        show.style.opacity = '0'; show.classList.remove('hidden');
        requestAnimationFrame(() => { show.style.transition = 'opacity .15s ease'; show.style.opacity = '1'; });
        if (m === 'text') setTimeout(() => $('vd-in').focus(), 50);
      }
      tg.querySelectorAll('.vd-m').forEach(b => b.addEventListener('click', () => setMode(b.dataset.m)));
      requestAnimationFrame(() => movePill(false));
      window.addEventListener('resize', () => movePill(false));

      const refreshName = () => { $('vd-name').textContent = agentName(); };
      refreshName();
      if ($('agent-name')) $('agent-name').addEventListener('input', refreshName);

      let auth = null, db = null, fs = null, uid = null, saved = { agentName: null, systemPrompt: null };

      // Test with what's typed: save the name + prompt first if they changed.
      async function saveIfDirty() {
        if (!uid || !fs) return;
        const name = agentName(), prompt = ($('system-prompt') && $('system-prompt').value.trim()) || '';
        if (name === saved.agentName && prompt === saved.systemPrompt) return;
        try {
          await fs.updateDoc(fs.doc(db, 'users', uid), { agentName: name, systemPrompt: prompt });
          saved = { agentName: name, systemPrompt: prompt };
        } catch (e) { console.warn('Could not save prompt before test:', e); }
      }
      async function idToken() { if (!auth || !auth.currentUser) throw new Error('Please sign in again.'); return auth.currentUser.getIdToken(); }

      // ================= Test call =================
      const WORKLET = [
        'class VcMic extends AudioWorkletProcessor {',
        '  constructor() { super(); this.ratio = sampleRate / 16000; this.pos = 0; this.acc = 0; this.n = 0; this.out = new Int16Array(800); this.len = 0; }',
        '  process(inputs) {',
        '    const ch = inputs[0] && inputs[0][0];',
        '    if (ch) for (let i = 0; i < ch.length; i++) {',
        '      this.acc += ch[i]; this.n++; this.pos += 1;',
        '      if (this.pos >= this.ratio) {',
        '        this.pos -= this.ratio;',
        '        let v = this.acc / this.n; this.acc = 0; this.n = 0;',
        '        v = Math.max(-1, Math.min(1, v));',
        '        this.out[this.len++] = v < 0 ? v * 32768 : v * 32767;',
        '        if (this.len === this.out.length) { this.port.postMessage(this.out.slice(0).buffer); this.len = 0; }',
        '      }',
        '    }',
        '    return true;',
        '  }',
        '}',
        "registerProcessor('vc-mic', VcMic);"
      ].join(String.fromCharCode(10));

      const toB64 = (buf) => { const b = new Uint8Array(buf); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode.apply(null, b.subarray(i, i + 32768)); return btoa(s); };
      const fromB64 = (str) => { const s = atob(str); const b = new Uint8Array(s.length - (s.length % 2)); for (let i = 0; i < b.length; i++) b[i] = s.charCodeAt(i); return b.buffer; };
      const mmss = (s) => Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');

      let ws = null, ctx = null, mic = null, micNode = null, srcNode = null, sink = null, outGain = null, anIn = null, anOut = null;
      let sources = [], nextTime = 0, muted = false, live = false, callState = 'idle', startedAt = 0, ticker = null, raf = null, connectTimer = null;
      let capWho = '', capYou = '', capAgent = '', endReason = '', switchingV = false;
      // Voice picked during a live test call -> switch it live, smoothly
      window.addEventListener('vc-voice', (e) => {
        if (callState !== 'live' || !ws || ws.readyState !== 1 || !ctx || !outGain) return;
        const d = e.detail || {};
        if (d.agentName) { try { $('vd-name') && ($('vd-name').textContent = d.agentName); } catch (x) {} }
        switchingV = true;
        setStatus('Switching voice…');
        outGain.gain.cancelScheduledValues(ctx.currentTime);
        outGain.gain.setTargetAtTime(0, ctx.currentTime, 0.07);
        ws.send(JSON.stringify({ type: 'voice', voice: d.voice, agentName: d.agentName }));
      });

      function setStatus(t) { $('vd-status').textContent = t; }
      function showErr(t) { const e = $('vd-err'); e.textContent = t; e.classList.toggle('hidden', !t); }
      function renderCaps() {
        const c = $('vd-cap');
        c.innerHTML = '';
        if (capYou) { const d = document.createElement('div'); d.className = 'text-gray-400 text-[14px]'; d.textContent = 'You: ' + capYou.trim(); c.appendChild(d); }
        if (capAgent) { const d = document.createElement('div'); d.className = 'text-gray-900 mt-1'; d.textContent = agentName() + ': ' + capAgent.trim(); c.appendChild(d); }
      }
      function setCallState(s) {
        callState = s;
        const start = $('vd-start'), mute = $('vd-mute'), end = $('vd-end');
        start.classList.toggle('hidden', s === 'live');
        mute.classList.toggle('hidden', s !== 'live');
        end.classList.toggle('hidden', s !== 'live');
        start.disabled = s === 'connecting';
        start.innerHTML = s === 'connecting' ? SPIN + 'Connecting' : PHONE + (s === 'ended' ? 'Call again' : 'Start test call');
        if (s === 'idle') setStatus('Talk to ' + agentName() + ' right here in your browser.');
        if (s === 'connecting') setStatus('Connecting…');
      }
      setCallState('idle');

      function playChunk(b64) {
        if (!ctx) return;
        const pcm = new Int16Array(fromB64(b64));
        if (!pcm.length) return;
        const buf = ctx.createBuffer(1, pcm.length, 24000);
        const ch = buf.getChannelData(0);
        for (let i = 0; i < pcm.length; i++) ch[i] = pcm[i] / 32768;
        const src = ctx.createBufferSource();
        src.buffer = buf; src.connect(outGain);
        const t = Math.max(nextTime, ctx.currentTime + 0.05);
        src.start(t); nextTime = t + buf.duration;
        sources.push(src);
        src.onended = () => { sources = sources.filter(x => x !== src); };
      }
      function clearAudio() { sources.forEach(s => { try { s.stop(); } catch (e) {} }); sources = []; nextTime = 0; }

      function level(an) {
        if (!an) return 0;
        const a = new Uint8Array(an.fftSize); an.getByteTimeDomainData(a);
        let sum = 0; for (let i = 0; i < a.length; i++) { const v = (a[i] - 128) / 128; sum += v * v; }
        return Math.min(1, Math.sqrt(sum / a.length) * 4);
      }
      function animate() {
        const out = level(anOut), inp = muted ? 0 : level(anIn) * 0.6;
        $('vd-ring1').style.transform = 'scale(' + (1 + Math.max(out, inp) * 0.18).toFixed(3) + ')';
        $('vd-ring2').style.transform = 'scale(' + (1 + out * 0.3).toFixed(3) + ')';
        raf = requestAnimationFrame(animate);
      }

      function cleanup() {
        live = false;
        clearTimeout(connectTimer); clearInterval(ticker); cancelAnimationFrame(raf);
        $('vd-ring1').style.transform = ''; $('vd-ring2').style.transform = '';
        try { mic && mic.getTracks().forEach(t => t.stop()); } catch (e) {}
        try { srcNode && srcNode.disconnect(); micNode && micNode.disconnect(); } catch (e) {}
        const c = ctx; ctx = null; mic = null; micNode = null; srcNode = null;
        setTimeout(() => { try { c && c.close(); } catch (e) {} }, 300);
        clearAudio();
      }
      function finish(msg) {
        if (callState === 'idle' || callState === 'ended') return;
        const secs = startedAt ? Math.round((Date.now() - startedAt) / 1000) : 0;
        try { ws && ws.readyState === 1 && ws.send(JSON.stringify({ type: 'stop' })); } catch (e) {}
        try { ws && ws.close(); } catch (e) {}
        ws = null;
        cleanup();
        setCallState(startedAt ? 'ended' : 'idle');
        if (startedAt) setStatus(msg || ('Call ended · ' + mmss(secs)));
        startedAt = 0;
      }

      async function startCall() {
        if (callState === 'connecting' || callState === 'live') return;
        if (window.vcBusiness && !(await window.vcBusiness.ensure('test'))) return;   // VO_ENSURE_TEST
        showErr(''); capYou = ''; capAgent = ''; renderCaps(); endReason = '';
        setCallState('connecting');
        try {
          ctx = new (window.AudioContext || window.webkitAudioContext)();
          await ctx.resume();
          mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
        } catch (e) {
          cleanup(); setCallState('idle');
          return showErr(e && e.name === 'NotAllowedError'
            ? 'Allow microphone access to test a call. Click the mic icon in the address bar, choose Allow, then try again.'
            : "Couldn't start your microphone. Check that one is plugged in.");
        }
        try {
          const url = URL.createObjectURL(new Blob([WORKLET], { type: 'application/javascript' }));
          await ctx.audioWorklet.addModule(url);
          srcNode = ctx.createMediaStreamSource(mic);
          micNode = new AudioWorkletNode(ctx, 'vc-mic');
          sink = ctx.createGain(); sink.gain.value = 0;
          srcNode.connect(micNode); micNode.connect(sink); sink.connect(ctx.destination);
          anIn = ctx.createAnalyser(); anIn.fftSize = 512; srcNode.connect(anIn);
          outGain = ctx.createGain(); anOut = ctx.createAnalyser(); anOut.fftSize = 512;
          outGain.connect(anOut); anOut.connect(ctx.destination);
          micNode.port.onmessage = (e) => {
            if (live && !muted && ws && ws.readyState === 1) ws.send(JSON.stringify({ type: 'audio', data: toB64(e.data) }));
          };
          await saveIfDirty();
          const token = await idToken();
          ws = new WebSocket(WS_URL);
          connectTimer = setTimeout(() => { if (callState === 'connecting') { finish(); showErr("Couldn't reach " + agentName() + '. Try again in a moment.'); } }, 15000);
          ws.onopen = () => ws.send(JSON.stringify({ type: 'start', token }));
          ws.onmessage = (ev) => {
            let m; try { m = JSON.parse(ev.data); } catch (e) { return; }
            if (m.type === 'live') {
              clearTimeout(connectTimer);
              live = true; startedAt = Date.now(); muted = false; $('vd-mute').textContent = 'Mute';
              setCallState('live'); setStatus('Live · 0:00');
              ticker = setInterval(() => setStatus(switchingV ? 'Switching voice…' : (muted ? 'Muted · ' : 'Live · ') + mmss(Math.round((Date.now() - startedAt) / 1000))), 1000);
              animate();
            } else if (m.type === 'audio') {
              playChunk(m.data);
            } else if (m.type === 'clear') {
              clearAudio();
            } else if (m.type === 'switched') {
              switchingV = false;
              clearAudio(); capAgent = ''; renderCaps();
              if (ctx && outGain) {
                outGain.gain.cancelScheduledValues(ctx.currentTime);
                outGain.gain.setValueAtTime(0, ctx.currentTime);
                outGain.gain.linearRampToValueAtTime(1, ctx.currentTime + 0.35);
              }
              if (m.failed) showErr("Couldn't switch the voice mid-call. It will be used on your next call.");
            } else if (m.type === 'caption') {
              if (m.who === 'you') { if (capWho !== 'you') capYou = ''; capYou += m.text; }
              else { if (capWho !== 'agent') capAgent = ''; capAgent += m.text; }
              capWho = m.who; renderCaps();
            } else if (m.type === 'tool') {
              if (m.name === 'book_appointment') setStatus('Booking on your calendar…');
            } else if (m.type === 'error') {
              showErr(m.error || 'Something went wrong.');
            } else if (m.type === 'ended') {
              endReason = m.reason;
              // let the last words finish playing
              const wait = ctx ? Math.max(0, (nextTime - ctx.currentTime) * 1000) : 0;
              setTimeout(() => finish(m.reason === 'limit' ? 'Test calls are limited to 5 minutes.' : ''), Math.min(wait, 4000));
            }
          };
          ws.onclose = () => { if (callState === 'connecting') { finish(); if ($('vd-err').classList.contains('hidden')) showErr("Couldn't reach " + agentName() + '. Try again in a moment.'); } };
        } catch (e) {
          finish(); setCallState('idle');
          showErr(e.message || "Couldn't start the test call.");
        }
      }
      $('vd-start').addEventListener('click', startCall);
      $('vd-end').addEventListener('click', () => finish());
      $('vd-mute').addEventListener('click', () => {
        muted = !muted;
        $('vd-mute').textContent = muted ? 'Unmute' : 'Mute';
        $('vd-mute').style.background = muted ? '#111827' : '';
        $('vd-mute').style.color = muted ? '#fff' : '';
      });
      window.addEventListener('beforeunload', () => finish());

      // ================= Test chat =================
      const log = $('vd-log');
      let msgs = [];
      function empty() {
        log.innerHTML = '<div class="vd-empty h-[200px] flex flex-col items-center justify-center text-center">' +
          '<img src="../Images/logo.png" alt="" class="w-12 h-12 rounded-2xl mb-3">' +
          '<div class="text-[15px] font-medium text-gray-700">Say hi to ' + agentName().replace(/[<>&]/g, '') + '</div>' +
          '<div class="text-[13px] text-gray-400 mt-1">Try asking for an appointment or your hours.</div></div>';
      }
      empty();
      function bubble(role, text) {
        const e = log.querySelector('.vd-empty'); if (e) e.remove();
        const row = document.createElement('div');
        row.className = role === 'user' ? 'flex justify-end' : 'flex items-start gap-3';
        row.style.opacity = '0'; row.style.transform = 'translateY(4px)'; row.style.transition = 'opacity .15s ease, transform .15s ease';
        row.innerHTML = role === 'user'
          ? '<div class="bg-black text-white rounded-2xl rounded-tr-sm px-4 py-3 max-w-[75%]"><p class="text-[14px] leading-[1.5] whitespace-pre-wrap"></p></div>'
          : '<img src="../Images/logo.png" alt="" class="w-8 h-8 rounded-xl flex-shrink-0"><div class="bg-white rounded-2xl rounded-tl-sm border border-gray-100 px-4 py-3 max-w-[75%]"><p class="text-[14px] text-gray-800 leading-[1.5] whitespace-pre-wrap"></p></div>';
        const p = row.querySelector('p');
        if (text === null) p.innerHTML = '<span class="vd-dot">•</span><span class="vd-dot">•</span><span class="vd-dot">•</span>';
        else p.textContent = text;
        log.appendChild(row);
        requestAnimationFrame(() => { row.style.opacity = '1'; row.style.transform = 'none'; });
        log.scrollTop = log.scrollHeight;
        return p;
      }
      let sending = false;
      $('vd-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const input = $('vd-in'), text = input.value.trim();
        if (!text || sending) return;
        sending = true; input.value = '';
        bubble('user', text);
        msgs.push({ role: 'user', text });
        const p = bubble('agent', null);
        try {
          await saveIfDirty();
          const tok = await idToken();
          const r = await fetch(BRIDGE + '/api/demo/chat', {
            method: 'POST',
            headers: { 'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json' },
            body: JSON.stringify({ messages: msgs })
          });
          const j = await r.json().catch(() => ({}));
          if (!r.ok) throw new Error(j.error || ('Request failed (' + r.status + ')'));
          p.textContent = j.reply;
          msgs.push({ role: 'model', text: j.reply });
        } catch (err) {
          msgs.pop();
          p.textContent = err.message === 'Failed to fetch' ? "Couldn't reach " + agentName() + '. Try again in a moment.' : err.message;
          p.classList.add('text-red-600');
        }
        log.scrollTop = log.scrollHeight;
        sending = false; input.focus();
      });
      $('vd-clear').addEventListener('click', () => { msgs = []; empty(); });

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        auth = getAuth(app); db = fs.getFirestore(app);
        onAuthStateChanged(auth, (user) => {
          if (!user) return;
          uid = user.uid;
          fs.onSnapshot(fs.doc(db, 'users', uid), (s) => {
            const d = s.exists() ? s.data() : {};
            saved = { agentName: d.agentName || 'Solana', systemPrompt: d.systemPrompt || '' };
          }, () => {});
        });
      } catch (e) { console.error('Test panel:', e); }
    }
  </script>
"""

# ======================= dashboard: real scroll container =======================

_DP_DASH_MAIN_JS = """
  <script>
    /* VM_MAIN_MARKER */
    (function () {
      if (document.querySelector('body > main')) return;
      var panels = [].slice.call(document.querySelectorAll('body > .panel'));
      if (!panels.length) return;
      var main = document.createElement('main');
      main.className = 'flex-1 min-w-0 h-screen overflow-y-auto';
      panels[0].parentNode.insertBefore(main, panels[0]);
      panels.forEach(function (p) { main.appendChild(p); });
    })();
  </script>
"""

# ======================= Solana page: AI provider (Gemini or ChatGPT) =======================

_DP_PROVIDER_JS = """
  <script type="module">
    /* VP_PROVIDER_MARKER */
    const $ = (id) => document.getElementById(id);
    const card = $('api-setup');
    if (card) {
      const P = {
        gemini: { label: 'Gemini', sub: 'Google', img: '../Images/gem.png', prefixes: ['AIza', 'AQ.'],
                  link: 'https://aistudio.google.com/api-keys', linkText: 'Get a Google API key', hint: 'Google keys start with "AIza".' },
        openai: { label: 'ChatGPT', sub: 'OpenAI', img: '../Images/cha.png', prefixes: ['sk-'],
                  link: 'https://platform.openai.com/api-keys', linkText: 'Get an OpenAI API key', hint: 'OpenAI keys start with "sk-".' }
      };
      const SPIN = '<svg class="vc-spin w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>';
      const CHECK = '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>';

      // Old element ids stay (hidden) so the page's older scripts don't crash.
      card.innerHTML =
        '<div hidden><div id="provider-grid"></div><input id="api-key"><p id="key-hint"></p><div id="key-saved"></div>' +
        '<div id="key-masked"></div><button id="key-replace"></button><div id="api-error"></div><div id="api-error-title"></div>' +
        '<div id="api-error-msg"></div><button id="save-key"></button></div>' +
        '<div class="flex items-start justify-between gap-4 flex-wrap mb-5">' +
          '<div><h2 class="text-[18px] font-semibold text-gray-900">AI provider</h2>' +
          '<p class="text-[14px] text-gray-500 mt-1">Pick the AI behind your agent. Your key is only used for your calls.</p></div>' +
          '<span id="vp-pill" class="text-[11px] font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full bg-gray-100 text-gray-600">Not connected</span>' +
        '</div>' +
        '<div id="vp-grid" class="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-5"></div>' +
        '<div id="vp-note" class="hidden mb-4 rounded-xl bg-white border border-gray-200 px-4 py-3 text-[13px] text-gray-600"></div>' +
        '<div id="vp-saved" class="hidden mb-5 flex items-center justify-between rounded-xl bg-white border border-gray-200 px-4 py-3">' +
          '<div><div class="text-[12px] font-semibold text-gray-500 uppercase tracking-wide">Saved key</div>' +
          '<div id="vp-masked" class="text-[14px] font-mono text-gray-900 mt-0.5"></div></div>' +
          '<button id="vp-replace" class="text-[13px] font-semibold text-gray-700 underline underline-offset-2 hover:text-black">Replace key</button>' +
        '</div>' +
        '<div id="vp-entry" class="mb-5">' +
          '<label class="block text-[13px] font-semibold text-gray-700 mb-2">API key</label>' +
          '<input id="vp-key" type="password" autocomplete="off" placeholder="Paste your API key" class="w-full rounded-xl border border-gray-200 px-3.5 py-3 text-[14px] focus:outline-none focus:border-gray-400 bg-white">' +
          '<p class="text-[12.5px] text-gray-500 mt-2"><span id="vp-hint"></span> ' +
          '<a id="vp-link" target="_blank" rel="noopener" class="font-semibold text-gray-800 underline underline-offset-2 hover:text-black"></a></p>' +
        '</div>' +
        '<div id="vp-err" class="hidden mb-4 rounded-xl bg-red-50 border border-red-200 px-4 py-3 text-[13px] text-red-700"></div>' +
        '<button id="vp-save" class="btn-primary min-w-[130px] inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl font-semibold text-[14px]">Save key</button>';

      let selected = 'gemini', saved = null, plan = 'none', uid = null, fs = null, db = null, replacing = false;
      const mask = (k) => k.slice(0, 4) + '••••••' + k.slice(-4);

      function render() {
        $('vp-grid').innerHTML = Object.keys(P).map(id => {
          const p = P[id], on = id === selected;
          return '<button data-p="' + id + '" class="vp-card rounded-2xl border-2 bg-white p-4 text-left transition ' +
            (on ? 'border-black ring-2 ring-black/10' : 'border-gray-200 hover:border-gray-300') + '">' +
            '<div class="flex items-center justify-between"><img src="' + p.img + '" alt="" class="w-8 h-8 rounded-lg">' +
            (saved && saved.provider === id ? '<span class="text-[11px] font-semibold text-green-700">Connected</span>' : '') + '</div>' +
            '<div class="text-[14px] font-semibold text-gray-900 mt-3">' + p.label + '</div>' +
            '<div class="text-[12px] text-gray-500 mt-0.5">' + p.sub + '</div></button>';
        }).join('');
        $('vp-grid').querySelectorAll('.vp-card').forEach(b => b.addEventListener('click', () => {
          selected = b.dataset.p; replacing = false; $('vp-err').classList.add('hidden'); render();
        }));
        const p = P[selected];
        const hasSaved = !!(saved && saved.apiKey && saved.provider === selected);
        $('vp-saved').classList.toggle('hidden', !hasSaved || replacing);
        $('vp-entry').classList.toggle('hidden', hasSaved && !replacing);
        $('vp-save').classList.toggle('hidden', hasSaved && !replacing);
        if (hasSaved) $('vp-masked').textContent = mask(saved.apiKey);
        $('vp-hint').textContent = p.hint;
        $('vp-link').textContent = p.linkText;
        $('vp-link').href = p.link;
        const pill = $('vp-pill');
        const connected = !!(saved && saved.apiKey);
        pill.textContent = connected ? 'Connected' : 'Not connected';
        pill.className = 'text-[11px] font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full ' + (connected ? 'bg-green-50 text-green-700' : 'bg-gray-100 text-gray-600');
        const note = $('vp-note');
        const msg = plan === 'max' ? 'Your Max plan includes AI, so no key is needed.'
                  : hasSaved ? (plan === 'pro' ? '' : 'Your tests now use this key. Phone calls start when you are on Pro.')
                  : selected === 'openai' ? 'Save an OpenAI key to use ChatGPT. Until then, tests use Google Gemini for free.'
                  : plan === 'pro' ? 'Save a key so Solana can answer your calls.' : 'Test for free now, no key needed. Tests use Google Gemini.';
        note.textContent = msg; note.classList.toggle('hidden', !msg);
      }
      render();
      $('vp-replace').addEventListener('click', () => { replacing = true; render(); $('vp-key').focus(); });

      $('vp-save').addEventListener('click', async () => {
        const err = $('vp-err'), btn = $('vp-save'), key = $('vp-key').value.trim(), p = P[selected];
        err.classList.add('hidden');
        if (!uid || !fs) { err.textContent = 'Please sign in again.'; err.classList.remove('hidden'); return; }
        if (key.length < 20 || !p.prefixes.some(x => key.indexOf(x) === 0)) {
          err.textContent = "That doesn't look like a " + p.sub + ' key. ' + p.hint;
          err.classList.remove('hidden'); return;
        }
        btn.disabled = true; btn.innerHTML = SPIN + 'Saving';
        try {
          await fs.setDoc(fs.doc(db, 'users', uid, 'private', 'ai'), {
            provider: selected, apiKey: key,
            model: selected === 'openai' ? 'gpt-realtime' : 'gemini-live',
            updatedAt: fs.serverTimestamp()
          });
          saved = { provider: selected, apiKey: key }; replacing = false;
          $('vp-key').value = '';
          btn.innerHTML = CHECK + 'Saved';
          setTimeout(() => { btn.disabled = false; btn.textContent = 'Save key'; render(); }, 1200);
        } catch (e) {
          btn.disabled = false; btn.textContent = 'Save key';
          err.textContent = 'Could not save: ' + e.message; err.classList.remove('hidden');
        }
      });

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        db = fs.getFirestore(app);
        onAuthStateChanged(getAuth(app), (user) => {
          if (!user) return;
          uid = user.uid;
          fs.onSnapshot(fs.doc(db, 'users', uid, 'private', 'ai'), (s) => {
            const d = s.exists() ? s.data() : null;
            saved = d && d.apiKey && (d.provider === 'openai' || d.provider === 'gemini' || !d.provider)
              ? { provider: d.provider === 'openai' ? 'openai' : 'gemini', apiKey: d.apiKey } : null;
            if (saved && !replacing) selected = saved.provider;
            render();
          }, () => {});
          fs.onSnapshot(fs.doc(db, 'users', uid), (s) => { plan = (s.exists() && s.data().plan) || 'none'; render(); }, () => {});
        });
      } catch (e) { console.error('AI provider card:', e); }
    }
  </script>
"""

# ======================= Solana page: voice (male / female) =======================

_DP_VOICE_JS = """
  <script type="module">
    /* VV_VOICE_MARKER */
    const $ = (id) => document.getElementById(id);
    const saveBtn = $('save-prompt');
    if (saveBtn) {
      // tier: 'free' | 'pro' (Max voices can be added later with tier 'max')
      const V = [
        { id: 'default', label: 'Solana', sub: 'Female voice', tier: 'free', imgs: ['voices/solana.webp', 'logo.png'], audio: 'solana' },
        { id: 'male', label: 'Solan', sub: 'Male voice', tier: 'pro', imgs: ['voices/solan.webp', 'logo.png'], audio: 'pmale' },
        { id: 'mfmale', label: 'Sofia', sub: 'Warm female voice', tier: 'max', imgs: ['voices/sofia.webp', 'logo.png'], audio: 'sofia' },
        { id: 'mmale', label: 'Marcus', sub: 'Smooth male voice', tier: 'max', imgs: ['voices/marcus.webp', 'logo.png'], audio: 'marcus' },
        { id: 'rmale', label: 'James', sub: 'Firm male voice', tier: 'max', imgs: ['voices/james.webp', 'logo.png'], audio: 'james' }
      ];
      const RANK = { free: 0, pro: 1, max: 2 };
      const planRank = (p) => p === 'max' ? 2 : p === 'pro' ? 1 : 0;
      const PLAY = '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>';
      const STOP = '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12" rx="1.5"/></svg>';
      const wrap = document.createElement('div');
      wrap.innerHTML =
        '<label class="block text-[13px] font-semibold text-gray-700 mb-1.5">Voice</label>' +
        '<div id="vv-list" class="space-y-2"></div>' +
        '<div id="vv-up" aria-hidden="true" style="overflow:hidden;max-height:0;opacity:0;margin-top:0;transform:translateY(-6px);' +
            'transition:max-height .3s cubic-bezier(.4,0,.2,1), opacity .25s ease, transform .3s cubic-bezier(.4,0,.2,1), margin-top .3s cubic-bezier(.4,0,.2,1)">' +
          '<div class="rounded-xl bg-black text-white p-3.5">' +
            '<div id="vv-up-title" class="text-[13px] font-semibold">Pro voices come with Pro and Max</div>' +
            '<div class="text-[12px] text-white/70 mt-0.5">Upgrade to use this voice on your calls.</div>' +
            '<a href="pricing.html?back=solana" tabindex="-1" class="mt-2.5 inline-flex items-center justify-center px-3.5 py-1.5 rounded-lg bg-white text-black text-[12.5px] font-semibold hover:bg-gray-100">Upgrade</a>' +
          '</div>' +
        '</div>' +
        '<p id="vv-note" class="text-[12px] text-gray-400 mt-1">Press play to hear a voice.</p>' +
        '<div id="vv-live" class="hidden mt-3 rounded-xl border px-3 py-2.5 text-[12.5px] leading-[1.45]"></div>';
      saveBtn.parentNode.insertBefore(wrap, saveBtn);

      let voice = 'default', plan = 'none', uid = null, fs = null, db = null, audio = null, playing = null, authUser = null;
      const BRIDGE = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run";
      const fmtNum = (n) => { let d = String(n || '').replace(/[^0-9]/g, ''); if (d.length === 11 && d[0] === '1') d = d.slice(1);
        return d.length === 10 ? '(' + d.slice(0, 3) + ') ' + d.slice(3, 6) + '-' + d.slice(6) : n; };
      // What the server will really use on calls (number, AI, voice) + any problem.
      let statusTimer = null;
      function refreshStatus(delay) {
        clearTimeout(statusTimer);
        statusTimer = setTimeout(async () => {
          const box = $('vv-live');
          if (!authUser) return;
          try {
            const tok = await authUser.getIdToken();
            const r = await fetch(BRIDGE + '/api/agent/status', { headers: { 'Authorization': 'Bearer ' + tok } });
            if (!r.ok) throw new Error('status ' + r.status);
            const st = await r.json();
            const v = V.find(x => x.id === st.voice) || V[0];
            const lines = [];
            let bad = false;
            if (st.phoneNumber) lines.push('Calls to <b>' + fmtNum(st.phoneNumber) + '</b> use the <b>' + v.label + '</b> voice.');
            else lines.push('No phone number on this account yet, so you can only test here.');
            if (!st.aiReady) { bad = true; lines.push('Add an API key in the AI provider card so calls can be answered.'); }
            if (st.savedVoice !== st.voice) lines.push('Your plan uses the default voice.');
            const P = {
              'eleven-key': 'ElevenLabs rejected the server key (ELEVENLABS_API_KEY). Calls fall back to the default voice.',
              'eleven-voice': "ElevenLabs can't find this voice in your account. Add it to My Voices in ElevenLabs or fix the voice ID on the server.",
              'eleven-unreachable': "Couldn't reach ElevenLabs right now."
            };
            if (st.problem && P[st.problem]) { bad = true; lines.push(P[st.problem]); }
            box.innerHTML = lines.join('<br>');
            box.className = 'mt-3 rounded-xl border px-3 py-2.5 text-[12.5px] leading-[1.45] ' +
              (bad ? 'border-red-200 bg-red-50 text-red-700' : 'border-gray-200 bg-white text-gray-600');
          } catch (e) { box.classList.add('hidden'); }
        }, delay || 0);
      }
      const allowed = (v) => planRank(plan) >= RANK[v.tier];

      function render() {
        $('vv-list').innerHTML = V.map(v => {
          const on = v.id === voice;
          const tag = v.tier === 'free' ? '' :
            '<span class="ml-1.5 inline-flex items-center rounded-full bg-black text-white px-1.5 py-[1px] text-[10px] font-bold uppercase tracking-wide">' + v.tier + '</span>';
          return '<div role="button" tabindex="0" data-v="' + v.id + '" class="vv-row flex items-center gap-3 rounded-xl border-2 bg-white px-3 py-2.5 cursor-pointer transition ' +
              (on ? 'border-black ring-2 ring-black/10' : 'border-gray-200 hover:border-gray-300') + '">' +
            '<img data-i="0" alt="" class="w-10 h-10 rounded-full object-cover flex-shrink-0">' +
            '<div class="flex-1 min-w-0"><div class="flex items-center text-[13.5px] font-semibold text-gray-900">' + v.label + tag + '</div>' +
              '<div class="text-[12px] text-gray-500">' + v.sub + '</div></div>' +
            '<button type="button" data-play="' + v.id + '" aria-label="Play ' + v.label + '" ' +
              'class="w-8 h-8 rounded-full border border-gray-200 flex items-center justify-center text-gray-800 hover:bg-gray-50 flex-shrink-0">' +
              (playing === v.id ? STOP : PLAY) + '</button>' +
          '</div>';
        }).join('');
        // pictures: try each file name in order (pfmale.png, then pfemale.png, ...)
        $('vv-list').querySelectorAll('.vv-row').forEach(row => {
          const v = V.find(x => x.id === row.dataset.v), img = row.querySelector('img');
          let i = 0;
          img.addEventListener('error', () => { i++; if (i < v.imgs.length) img.src = '../Images/' + v.imgs[i]; else img.style.visibility = 'hidden'; });
          img.src = '../Images/' + v.imgs[0];
        });
      }
      render();

      const up = $('vv-up');
      let upOpen = false;
      // Slide + fade open/closed
      function showUpgrade(show) {
        if (show === upOpen) return;
        upOpen = show;
        up.setAttribute('aria-hidden', show ? 'false' : 'true');
        up.querySelector('a').tabIndex = show ? 0 : -1;
        up.style.maxHeight = show ? up.scrollHeight + 'px' : '0';
        up.style.opacity = show ? '1' : '0';
        up.style.transform = show ? 'none' : 'translateY(-6px)';
        up.style.marginTop = show ? '8px' : '0';
      }

      function stop() { if (audio) { audio.pause(); audio = null; } playing = null; render(); }
      function play(id) {
        if (playing === id) return stop();
        stop();
        const v = V.find(x => x.id === id);
        const tryPlay = (ext, next) => {
          const a = new Audio('../Audio/' + v.audio + '.' + ext);
          a.addEventListener('ended', stop);
          a.addEventListener('error', () => { if (next) next(); else { stop(); $('vv-note').textContent = 'That voice sample is not uploaded yet.'; } }, { once: true });
          audio = a; playing = id; render();
          a.play().catch(() => {});
        };
        tryPlay('mp3', () => tryPlay('wav', null));
      }

      async function choose(id) {
        const v = V.find(x => x.id === id);
        if (!allowed(v)) {
          const t = v.tier === 'max' ? 'Max voices come with the Max plan' : 'Pro voices come with Pro and Max';
          if (upOpen && $('vv-up-title').textContent !== t) {   // switch message with a quick fade
            up.style.opacity = '0';
            setTimeout(() => { $('vv-up-title').textContent = t; up.style.opacity = '1'; }, 150);
          } else { $('vv-up-title').textContent = t; }
          showUpgrade(true); $('vv-note').textContent = ''; return;
        }
        showUpgrade(false);
        if (id === voice) return;
        voice = id; render();
        // Male voice -> "Solan", back to "Solana" for female/default (only if the name is still one of those two)
        const MALE = ['male', 'mmale', 'rmale'];
        const nameIn = $('agent-name');
        const upd = { voice: id };
        if (nameIn) {
          const cur = nameIn.value.trim();
          const want = MALE.includes(id) ? (cur === 'Solana' || cur === '' ? 'Solan' : null)
                                         : (cur === 'Solan' ? 'Solana' : null);
          if (want) {
            nameIn.value = want;
            nameIn.dispatchEvent(new Event('input', { bubbles: true }));   // updates the name shown + the default prompt
            upd.agentName = want;
            const pr = $('system-prompt');
            if (pr && pr.value.trim()) upd.systemPrompt = pr.value.trim();
          }
        }
        // live test call? switch the voice right away (VV_LIVE_SWITCH)
        window.dispatchEvent(new CustomEvent('vc-voice', { detail: { voice: id, agentName: upd.agentName || (nameIn ? nameIn.value.trim() : '') } }));
        if (uid && fs) {
          try { await fs.updateDoc(fs.doc(db, 'users', uid), upd); $('vv-note').textContent = upd.agentName ? 'Saved. Your agent is now called ' + upd.agentName + '.' : 'Saved. Used on your next call.'; refreshStatus(300); }
          catch (err) { $('vv-note').textContent = 'Could not save: ' + err.message; }
        }
      }

      $('vv-list').addEventListener('click', (e) => {
        const p = e.target.closest('[data-play]');
        if (p) { e.stopPropagation(); return play(p.dataset.play); }
        const r = e.target.closest('[data-v]');
        if (r) choose(r.dataset.v);
      });
      $('vv-list').addEventListener('keydown', (e) => {
        if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset && e.target.dataset.v) { e.preventDefault(); choose(e.target.dataset.v); }
      });

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        db = fs.getFirestore(app);
        onAuthStateChanged(getAuth(app), (user) => {
          if (!user) return;
          uid = user.uid; authUser = user;
          refreshStatus(0);
          fs.onSnapshot(fs.doc(db, 'users', uid), (s) => {
            const d = s.exists() ? s.data() : {};
            if (!s.metadata.fromCache) refreshStatus(400);
            plan = d.plan || 'none';
            const want = V.find(x => x.id === d.voice) || V[0];
            voice = allowed(want) ? want.id : 'default';
            if (allowed(want)) showUpgrade(false);
            render();
          }, () => {});
        });
      } catch (e) { console.error('Voice picker:', e); }
    }
  </script>
"""

# ======================= Pricing page: Back button when coming from the app =======================

_DP_PRICING_BACK_JS = """
  <script>
    /* VB_BACK_MARKER */
    (function () {
      var from = new URLSearchParams(location.search).get('back');
      if (!from) return;
      var h2 = [].slice.call(document.querySelectorAll('h2')).find(function (h) { return /Simple pricing/.test(h.textContent); });
      var box = h2 ? h2.parentElement : null;
      if (!box || !box.parentElement) return;
      var row = document.createElement('div');
      row.className = 'max-w-[900px] mx-auto mb-8';
      row.innerHTML = '<a href="' + (/^[a-z-]+$/.test(from) ? from : 'solana') + '.html" class="inline-flex items-center gap-1.5 text-[14px] font-medium text-neutral-500 hover:text-black transition">' +
        '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 18l-6-6 6-6"/></svg>Back</a>';
      row.querySelector('a').addEventListener('click', function (e) {
        if (document.referrer && document.referrer.indexOf(location.host) !== -1 && history.length > 1) { e.preventDefault(); history.back(); }
      });
      box.parentElement.insertBefore(row, box);
    })();
  </script>
"""

# ======================= Dashboard: "What does your business do?" (asked once after sign-up) =======================

_DP_SETUP_MASK = """
  <style>html.vo-mask body > *:not(#vo-veil) { visibility: hidden !important; } html.vo-mask, html.vo-mask body { background: #fff !important; }</style>
  <script>/* VO_MASK_MARKER */ try { if (!localStorage.getItem('vc_setup_ok') && !localStorage.getItem('vc_setup_seen')) { document.documentElement.classList.add('vo-mask'); setTimeout(function () { if (!document.documentElement.classList.contains('vo-open')) document.documentElement.classList.remove('vo-mask'); }, 7000); } } catch (e) {}</script>
"""

# Spinning logo while a page gets ready. Drawn with CSS on <html>, so it shows before anything else has loaded.
_LOADER_CSS = """
  <style>
    /* VC_LOADER */
    html.vo-mask::before, html:has(body.is-leaving)::before, html.vo-mask::after, html:has(body.is-leaving)::after {
      content: ''; position: fixed; left: 50%; top: 50%; z-index: 2147483000; pointer-events: none; opacity: 0; }
    html.vo-mask::before, html:has(body.is-leaving)::before { width: 64px; height: 64px; margin: -32px 0 0 -32px;
      background: url(data:image/webp;base64,UklGRvgeAABXRUJQVlA4WAoAAAAQAAAAnwAAmgAAQUxQSHoeAAAB8Ib/v2o7zbb9xhhrJ0Cx4Bb0xN2KVKCG1HDqAueJ1N3dgZO60nKepcZ5US8u9RZ3D+4ElwjJHv//7/97McecaycbrtcRMQFYylPJANLs3Q448t3vfd9RB+y81ggASkkYP5cEAKtutc9b3vX+D77vbfvvtBoAlIxn8VQArPHa4//64CKqGwvuvvDkY7efAaDkYalkALMPOuH8W5+oatr820///CuWA1J51irAMgf8/AF16e7mVHfxlSe+dCZQcl8qADZ+15mPqRvuZmZU94bjdgFSflZKGcscdaUkr+bOtrtVC0lXfmJDIOdOKgBe/svHJXmt5s62e60uLf7DPkBJzz4FeM0Vklfn+G4W0sPf3A4oCRkoh/xFUq3OiOCYVkP63XZAfrbJWPtkqRoZETEOI8KqNO/7mwIj4NX/kFidZHTHIL26nvjMMhg9q6SE19whN7IvIgZEBEmv0mOffh52+KNklWT0Dgo2q/SPrZHTs0cCPkNVNiOCjJ7oZder9O/jnpQbyRg4JCIawapHXo+cni0SykmicUx3M3MOI71KMpIxlG5dd5IRQUa3Sp9ATs8OGTP/T9U50KuF2uHmHEKaMXrJCDdz9Vq1GEhzfRE5PRskjP6fJp39ViXx0VuuuvzyWx5xSTLnwBhKs5Ck+fdcc9W1tz5cJdFINoJu+gpKmn4ppx9rkv1u0hN/et8L119p5sTEShvs/rYfXvGMFNVbMdRd0u2nvn+fLVafOWOZlWbv8vaT50isESQjgm76MMr0K/iMKvurdPNHN8HwGdt/6O9VGk/SnK/tPQvDV3zVb6qczYhw46Eo063gAJr3uOn+968EpJJz6uZcCoC0+7fn0geQETF53ptWBpBLyambcykA9j5Psh5aPLwF8vTKWP8+GdseOnV9oGQMT7kUzLoyrENGsBsLDwBGOWF4KhnpmCdVW8GqC0Y5Ta/8G1V2IzzsA8AoYfyCHW6Ssxk9jGeORE4YvyTser0qo0HTR5CnU8GbZCQZEYzFb0bOmMKCF90r41gufRgpjYc0wtp/VW1EkPO2Q54+Ka12R3Qigm5vwShhCgte/bgqe90ZDbrra0hpPKBg1QtlEWREmP6Up1HB52TsBk3vwwhTWfDq+apsOyVZi276Vk5pClCw/u1yNuh6Dcp0SWmDh+kNVp2EkqaiYL+nZGxX6fsfWajaold9BzlNAQpestidZESY/jFK06XgOFV2w3TDSiljCgte8aSM7arH3g7seZ1qi171RZQ0BRjhq6rsBsl9UaZHSus8GNaJcN8fBVNYsOdjMrar5uyEPMLaf1T1Bt30LpSpSHmFq1UbYfot0vQo+KiMZESYfoGcpiBjk7tU2a7622wUoGDG9+TeoPvkYShTgIL9zFuMhdsgT4eEZa+VR5fx5GYpY/yEVS9TZdOrTl0BBQAy8HnRG/SY93KUKUgZv1FthOnLKNOhYF96RJCsOhEF46cy+r0m2XTTD0fIaKaMD0Z4g6YHN0ceDwU7L2Q3wnXDspiOGSepNjye3izlKSj4iiqbbvoGUkZvKvhPozVYdckKOY2HhN+pshn+QpSlL2HFW2Xsmn6JjPELDnTzlukE5IShBUcGrcFJfR8ljVfSAfJW1SenQ8aLnL16dSpASikPTAUb3h/GZtW3kBMGp4IjJumdcNNRGKU8NKWEhJVvlzVM5yEtfSN8QrVhum1WGeWEcSfOUWWz6ic5J4w7wn/KvRPOBbti3JTLRDpJteF6YA2kpS1l/KGn6mR0Ryuu+R/b7rjrHnvsttM2m64/67Oq7IbpNzNzwthphI+oxaorNlprsx123W333XfdcdtN15k1E91XhbfCX4yy1GHF22QN02d3P/orp5x58c33Pblo0iNYFz750N2VTjLCdU5CKiWnISmXkoDjwth0PfzAU4s8grZ4wZMP3n7Z2T/96tF7v/IJeYdVRy19OW39THiDfFoDI0iGJLEbEdS39pydAKCU1MmloLv2Cz61KLxBlxTsRqh/YQ12o+q7KS9laQZeI2evwq1WM3d3knR3t050Kc39x3ffstUIQC4lASibHvrtv91LsRtBBge6u1mt1VzBlukcjPLSlAqAE2R9Hk2OG23SKUnzLvnmfqsCwNqv+cbFT0gSrae/MdTZ45qzMlDyUlOAld52weIgGQ22ohHRwz7SrZok3fnLNx51xv2SZLU62wM4dkREI4LXfmJDoKSlIic879g5kqLZYJAM9sQUNK26mlbNOW4EuQS60iPf3AQoSy4V4JArpVpjfNLNaq3mrYigRy8jImjVrDojohFBujv7vdZazdw70WU7aFV67KtrA3kJZWD7P0jVyGF0M6f6B0jhZoxeNqPboJmH5K0I9dNqdUawL0iv0r3/lVCWSEH56Hy5kTGU5mouevjWK/9+7hm//nOLoQWPmCRNSXRC0uQjD6pFXfrLP5x+3uV3Pb5YTa/WQ0aQrNLpm6KkqSvY4EypkmNImnf9Gd88ep/t11t5JgAcI2vQD1tvz9ce/T+PBxscFsGYd/KRr9x19n/MCeuY/ggAM1Zdf5u93/z5U696StKgrpnmvgEpTdUIL75T1SOC3QgygnHv1w/bfDn057zijS3X/wHAS3+7kDGMPcHFFxwyAeD18g4ZL8sj9M/c5MAvXRY+RoRJXwDS1BS88WlNkn3NMB0HAKmUknNKaYS3y0jStWBzzDriYknR59WtOtkT0h2fXh/4q2rH9H/IKaWccykZAF4la8VAc52yHPJUFPwnVdkI0lqs+miZkRP608S/VDtVX3veh26U3NhirWpWYwQZQTNp7tc33mORkwzG/C2R0ZvyjNHLSG+RZCO86vfLIY1XcARpJKNrVPS9AwUDC17u9I4W/PAGyYzskCbpkZ8ffPS58ySak4yIcJMeO/E6GSNY9WWUPqDgBTVaVBjZoE/q98ulNE7BwZM09ph0yTOKjunIYRmnqrJpUjV2I9yk+rd3zAaALT92KaVqjQhOSpXsmG5bGWlAxq6TPXHnItVWBCf101TSsIIXPBnGFl13HbTFfDEabx2Usem88BbN2DZKD3x3NwC5lASM9j7pYcmsRbdo0fQWlEE7LWpVfXCvq+Tew6qvoKQhGevcpsq2hU5dHxs/NTUFn1HlmF5DuuLd6wAoGUDKBcDsD14r0Ti0U3VuSoN2eEY978QKJ0oeJBnhpjehDEhl4gxVkgzStOiDQJn9iJyNI4YkLH+DbJjXEM987Uyg5ITeVDKw3CEXSDLv63os3A5lat5SEg5/VJWMiKDxyR2R+wo+okoyIsL02GuQC1Z/oFV17JCS9wsyGBHR8SpNnrYXgJIwZioA9judiuqNCJKs+mQaULD7ZDRcB2FUsPv9smiy6t/L5NTK2G6eOxkR4Xr4BRghYaU7+z46IE3ge6rRJllDi36xG5BKwhSmAuCFv1osVh/0d+Q0YH85STrjJSgYYbs7ZS1WvRe5kXI5W5UNxvyXYwQkzLxa1vpaX07Y6d7wPnPFqTsBqWCqU0nALqdWsXqPx/xXAaXv9TJG0PXMDsjACDs9JO9EeDy0AXKn4DAZG3S+ASN00p9VWz9BboyADz8pJxtu0jl7ATljieYM7Pn7kDvbHpPHPQ8ltd6lyohwzV0XCcAIr1jobITplEZKy16h2mGYvoKCbsav+v7USBkb/lZydugmXXwgkDOWeM7AK/4sVScjIpy65AVAbnxBNRo3L9vACO+XtcjFOyMDBW+Qs2n618ySGyOc0HdhRkIGDrlX1dl06eajlkEqWCpLQjr0SslIRoRXLfx0RgEyTm6Z/oF2Kvl0WSOqTkJGSvkC1Ybzmd2Q0Sx4p6xjun0WUsGy35Iq266Fn18FKFhqC7DCp5+Qk4wgLXT6bIwScH6r6mfIDWRs/nh4hx6PbohcsEdlu+rHKGhn7OXsejyzLSaw+T/kxrbH3D2BkrA0F2Dza8I6QXrVLXsgp2VvkLHxMZQWCr6kymbVB1AKjldteDy9ZcoDZj8mJ0nTAQn73KtJ9ledglHCUp4m8HHVRpCsevooYMOH5R3XQQNyWmdueMPigpQwcZmsUfVzZPQmzLxa1qn6BD6ySJUDTW/IBUt9yS9xeh9N+t/RHk4nSS3YCrkHGd9Sbbie2ATY9pnwBrl/Kn3I+KVqx3TWiQrjQNfcdZGXvoSVbpcNoJt+e6KMJF03LIM0IO26iN6h6Y3Asarsmm5dEWlAwTGyDoNy59Cq3yFjGmacrDqEdIndMP0UGf0J5SJZo+o7wMk9VT9FxsCMnWt4hzQ2ve+dKNNhhLfLWt4I9wZNx6AMQMFxqiQjTH/D6CJZzxEoQxJWuk3Wapui4/HM9sjTIWPLBXIySLlzqMeinZCHHSojyTDdtvxqd8g7zrob8hBk/DLqEDfd8LRImq6eiTQdEiYulZEMnyP6ENM1yyANydhqvpwkXU+s/x+P9GjuumMUvFVGMiJIuusnB02SZNW3UDAtC76hStLivZ9QeDQiWPUNZAxNWH6OrGXb7zCvZbppeaRBGRs9IWc0nPomPqZK0nXw9DlITrLqVzhqsTwiGuS+KGOkf/ZQe73gmb4ryhjI+INqT/h7kM/puB7fEHl6JGzwuJw03bA8Dl0gBhkRrptmpjQICaerdmjad69F0XMJxshY9/rw6DrtaKRV7pKRpgsz0nQZXSIjXfO2ynjN0+ENcu5uKOP8XjVa++21uO/SNCxj1r/l0aXpY5iBXRaHk1UnImOaZvxIlaTpMMzAAYtIMoKu+7ZGHuN0WcP1sj0Xia3rZg5KedkzVdkhTe/HTBwlI2k6DGW6jHCkjGTV8ZhRXj7pzoggTdevhTwgIf1L3nFqz22f6rtvzSGp4MeqJCPYuXqZjB+qkh7zt0KeLhk7T0bjXGT8RpXRYNU5M3MasvxtPTG5zZr3isGgx6LtkftG+IAqB3ociJmXykjTtTOQpkvCynfKSNOts7DVvPBGkKz6Fkrqydj0qR49vHa5SB4RpOkQlJ6CfRa5DzH9DRs+ISerTkHGtE04Q5X0WLgDfqjKAW76L5SegtfIPYKsuqrgf2UREaw6vi9jg7tl7LqTjCB33T3IzntRps8IX+7Q9Mp1ng7vkB26P70Hct+XVBkRrDoVeLe8E65LJlLqpDI6S5XNUMN0ylEykvS9p1PBIXKSVR/+rCoZEQo2TXNWS6mRyoWyng8Czzc1Iib3SKVT8BFVthfPJyMiNO9aOWl6cG2k6ZOx7SI56bryvnCSjAWLW1H1A5ROTjstCkZEeCzeDVjuRnnD9D1kABk7zndrVL3/k7JOhMjOvzOmccKsu2RkhBRBsuoL71clGRHur0Lp4ATV6JqumYmMb8sajAfXThkpL/cvVXarzsbq94d36J2qk5GnU0rnqzIiyIgI4yOzcZaM0dGNK6eEnNa8P7znBJSMF1mwE1WfRUHBR1TZtXhg44SPq5IRbFZ9BGUaoeAHrbbpC0gb3k/rhOnLKCj4pCy6jMW7Iqc0+ous4XxyC4yw8cP0jpsOxyitcmsY+02HTrf3ywZ43LNGmsBb1XJf+HyMsO4D4Q3TWTkBBa8VG2E6M03gFFV2q05FQcFbNcCj7oY8vfaXD9E7UVLOf5R1WHV+mcBPZeyQsT8KkNLor6rshOu9eJm5dyzuXx8ZKU38W9anR2cjTaeMrReFkw3X5cumhIzNHiODJC0OwH+GsWH6yygBQMZek+5sxvw9/6DKho5BAZCx16R7y3TjMtMrYY371SKN+6IAyPiUjN2qs1/0RA9ZX4zcQcbJqi3q0YVsmi6ZmRMAZPxAtVV1LhKm1zJXy9is+ikyAKS84g2yDrn4KTkbpu8ho5XWfzC85YoW4zXI6Ka01j1hPSelPM3SeaoNj/vWSw0UHCZvSYyG6841Umqh4EjVFp3NqrNSRrvgLWpE1XEo0woZ/9djehsKmimP/ilrBKNDGg9AQX/BT1RbbXd/GUoPMk6TkREet66DPJ0ytnwgvGM6LRX0FhwY3omIYLfqeBQMTGnmWaqDTH/JKQ1Z97ZwRtD061SmUcoz/y4jSY9b10HuS2nm5TIyIoLdqjMnchqCjNWvVG0FSdfrUDCw4AgZIyJM70SZPgUnqLJreicKBhYcK2NEBLtVV6yOhOEZm96h2gqabpvIeVA6qIec9wKU6TLCG8LYrHpnGpZWfVgeEexW3bgRMsbN2OFeeQ/j6SOAMgRvVW2E6451kadHwS6P0/s+iSEF+PAiMtg03bwpCsYv2HZOWCtC+sHKKGnAUX1hOn+ZnKZDxvq3yNj3+QGpYOWTFM62xXWboWAqR9jL6T10XfEyoPS9b0BUfQclLX0prfAvVQ74Sl8BXnqFjL0e87fDCFNa8pvCSDK6XsXvrI6cWx9VJdkhqz6I0VKXSv6lKod8tZUzVvmmq3KovzTnqcn4ueoA0qibDgZy6ny8j6S7vQ5lKUsFX1DleKkAB10rGodWHYcyJQkrzZF12IkIVum0HYCSCj7Zw67HglditHQVvFPmnej5CkouwC5/kqpzsOnCCaSpyNjD6A2yRXMt+NaGwIz8qU5EuJOk67GdUZamgsOqO8dIM4DZJyyUG9seESRd8zdFnoqCY1TZDHmLrNKDn1kL+HiHEZKTZNWcdVGWnhH2eTqMXanny8CGX7tfUUlGBGmhYNd1EMrU/LAnFi6Ss0Wv0t1fWO/DDddZ98lJsurCNZCXlhFe+LiMZJiuOUPW+PS6X5srVSej6yafVKPq01OSkP8h65j++uKLpdoivUoPzwmSnNQnX7qITpJVf18VeekYYZeHVEnS9cAWP1AlSd38gFSdjC6rdP6rb5VHRFT9HHlKVr2jNamT8bxPPylai3STGlU/wn/JnSQnde4KyEtDwfb3qZKkx7yX4uwWJXMymhZ6+D0FF6oyIkz/SkjjZWw+T976XM7Y+vdStU5EBL3nd8CnxWbVb2cgL7mC7e9WJUkPvQm4vMedjKa7/ORNkfOvGzTdtPzUPN/YNB2FUQEOulIyY/R2XHcduiE+b95h1S9nIC+pgu3vUWVz8lis/5anwhvdjpv0t5cAZYRvqZKk66G1p6LgZeEN12tQkBNW+MDNknmDvdIj5x9/rxhd02+XxSjnNEUp5TLCzveqsuua89nzHpY4ONyla982gZxR8Km+Z7ZEnoqDZR2n9kYBUICV3nGr5MYh7pIYvaY/LA8AKZdSSu4v3YTurvershlBSc6hXind8I4VgAyg4L09UXeZmrcO2KuBVIBV33m1JLM+0qtFP6vOfd2LNlkeUzuxxlb7vP8+VQ606iQZESSthnTxUSsCJaHxjj7bbUnt0wJSAZZ7/blVMu8jYwhN4hM3nfe/X3rv4S/dbdvNNt5oo0222vWlrz3q0z86/fJ75klyjh1Nd2nynAMmgJLQLHjvgOdPzeGtoA7tA1IBsNu37pbG4EAzqrcueOqJx594cn5Vv1dnOyIa0Svd+c3dAJSE3oLP9mjx9lPzannD9O4hQCoAVj/yvvAhHNet1mrOUDPcaq3VzDmwJ9qMW968GoCSMLDge31Pbzw1Lww2J/WtYQByAX6i2mPVfJxe7+eUBr1Wa5BVXwZKxvCE0/vuXRVpvIwt5ss7VecnpGHAqHyuLySJVqu5jzP17larq8sIkjQdUUYYM2H5m2Ud02UTU5Ew63ZZx/XA6uMVvFnWcR139Cn/vp/qhvmSiIiGW6hr9/75W2/4qzzYfQHKOBm7TIZ3qk5DwhQk/FW1Q8Z+qYy3ew0nWfUVIK+557t+eP5Nj1aFkxE94dZ1BslokiZNPnLlb77yll3XAHB9w/XgOsjjFLxPla0voEwBCr7bU/Vt5HES1nxAHdO/Jwqay6+/w8ddNqSq1wZE1V2H77juTHRL2aOSEay6KCONk9LZPa5XT9Xh8obpzlkpjZX/LSPD9eR/oORcSgKAN81TjQhG0HXhYQe+/vDXv2HfN90t7zHdtB0A5FJyGuGDqq3voWDMnLaaFx4RQT02G3kqMtZ5SNah6SiUMZDxPVVG0HQECgCklPMIe82VRZf0yZ/PAoBNz3Zng6aLN8Ao54Ruwukt0+vGKzheNboef8kpTQUyfhs1IoKmq5dJaYyCI2Sdql8hd5oF298iY4Oh+4+ZWOWLC0UyIoKu36yKgt6E2Y/KSXrM2xJ5jJTWnRveMH0UBVNa8AZ5J2g6GmWMjK0WhJM03bMaUh8K1j9f7sFulf5yhVTJiAiTvpKQ0V9wpIwkTZfPQBqj4Muq0WU8vSny1CSsdGt4K+5dD3kYMHGZjCRdB6cyAAXLflOqDZpJ1ckIetVjb0DKGJjwB9VO1QkoGF6w85POhumXSJjigk/LIoKk6XeppGEZ31DtVP0MeQgy8JZH5Q3SjGzp0u2REwZmbPxEeMf58nFSft7lsmjS9kKZqpw2fjw8IoJueh9Gw0Y4VO4kXQ+ujTQEKWP7C+WtdkToRyuhYHDBh2QkabpzFtKgVPBdVTZM55WEKc84QdYJui86AKNBGes9og5NR6EMKyPgD/IY4vQPARM5DUlp4nJVMqLq58gYmgo+JvMGvb4EZepSWvue8AY9nj4AOQ1Awmmqnaq/lpT6cgGw0zceiG4fySs+sCaQSuoreKWTjAjXIShDcsZ75c7omn6OjCWY8XYZo2la9F9AGVBwuIwRdC7eBaWRSgbKPqc9IzUiok+667gdAJSSGglnqDIiXHesjNSXRsDnRWfDY+6GaYmkXE6TtWih762IVFIrYfX75RFk1UnISLlkAOu95yJJ1RuMiB6r0sKzj1gTQCk5Zey+mN6p+gYK2qkA650qczK6pjejYIkmrHqjLIIRpJuufBWAkhMAZPxUNSLonL9NngCAdQ77+UMSq5Mtd7MWaSbp3u/vsyIATOAXqiTptBcid1IuQHnLnapORrfqJyhYwgV7PBVOMkiySmfskwGUUvJEfpXICLLqf4GZm7/9tAclVWO34y5JtSeC1STd8pPD1kvYZSG9U3X5MjnnUgqAGYf+S6pkq+ofy6e0pFBwKGnsNZf++YHtJtBMF8sYQY/5n//hlfMkWXW2I9ykK974qYek6q0IWnVJD/3jxAtl7FociXbZ6n2XSGYkGRFhmrMuMpZ8wTsV1kNWSgsv/fF79t95i802+GYjSHWtekT0uEm3vWc5YP3vzJeqt4KkVZMkZ9f1xKs33XSrXfc9+rsXzZPc2I2IqLpjW2QsjQVHTqo2IkhaVXfxU088tTAY7VrNyWiSXk265X2rAKUA25zyjFStj6TXauy1xU8/Mb+qW41kNDmp67dEwdKZ8epHNOmNIEm3Wj0kiRFBMtjbcKN0wwdWBUoCcgF2/J+nJDf2jRmSwq2ak2Q0nTpvXRQsrQU7XKmwAQyS7u6MCI7r5pL+/tYVgJLQzBnY/HO3SDInI2Ic77I3uqyKE2YiY+ktWOmbkzKPYDc4MDjca5V0z/f3ykBJGJgzMOuI8yalMOdYvRE9NOnmA4CMpTkDe/9dcmNEBKde0mO/fePqAErCmLkA2PX46yVpSqLbcJOe/OrKyAlLdyqYOOI6SWZcAjH3T+/cCEApCVOYSgKW2/u/L3+GU0W6mUtPn7QlULD0Z2C5t/55sSTWWq231uo9ph+vAiCXhCnPBcCMFz8i76m1Vmu6WXVJuvv4rYCSMB1TAbDTZ/76uMb2lsetm2FGxpJNowl8h862a9wFV/7gkNWAnDFdUwGADV79iZP+eNF1t9xx+5wbLj/vd9+9Xdagac5slCWV8SU5e3XqD357/iXX3njTTddcdM5PP3HgljMBlIzpnHJBszxvpVmzVlx+BoBXVPMGq67aCKMlkoEvqfaYTgeAieWWX2H5ZQuapSRM+5TLqCT05wl8U9Zi1ZwdUdLUFSzzA5mzaZq7YZpI6E15VHLCs2fqR8orXiIjI0hWPXwoUNLU5Iz1zpU5m25+CAqQ+vHsnbH1o7KICJImfXctoKTxcgEOvk2VvZP6EgqeIwv2W0CPiCDprtuOXAbIJafUSqkUAFucIlX2Vv1mVNJzBQreKmdEBEmv0uXHrotuLqWUhO4eP3pcbuyd1L9mpYznzoL3ix6MIEkzae7P3rzV8miP1n3pJ/46KVWS0eWkrlwbGc+lGR+SjP1WJS24+eyffP2/T/z2aZc+LInVSUaz6trZyHhuzThygWorIujVNJS1OklGl6bL1kPBc23BfnNVvSeCdDerXXO2o+uhP6yOjOfegi3+rqjsNhgR7I3o8ar6iYKM5+KCZb/8jMw4hdEkgzV0w8uBhOfmDDz/PInmrQhGDPIqLf72aigJz9WpIL/xYknVnIzeFs2kRb/YGSh4Ls/AxGtOe1KSVXN23c3MXNKDJ+0MlITn+AJg04/8c56aQVLNR/709nWAnPHcn0oG0lZv+uYFc56kJC1+6Orff/mADQDkjP9PzAXd522w/Z4vfOFuW641AwBSSXhWBFZQOCBYAAAAcAgAnQEqoACbAD5tNplJpCMioSBoAIANiWlu4XXwADuh1VJsmIdVSbJiHVUmyYh1VJsmIdVSbJiHVUmyYh1VJsmIdVSbJiHVUmyCAAD+/8GwAAAAAAAAAA==) center / contain no-repeat;
      animation: vcLoadIn .25s ease .25s forwards, vcLogo 1.8s cubic-bezier(.65,0,.35,1) infinite; }
    html.vo-mask::after, html:has(body.is-leaving)::after { width: 116px; height: 116px; margin: -58px 0 0 -58px; border-radius: 50%;
      background: conic-gradient(from 0deg, transparent 0 25%, #8a8b90 55%, #111111 100%);
      -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 4px), #000 calc(100% - 3px)); mask: radial-gradient(farthest-side, transparent calc(100% - 4px), #000 calc(100% - 3px));
      animation: vcLoadIn .25s ease .25s forwards, vcRing 1.1s linear infinite; }
    @keyframes vcLoadIn { to { opacity: 1; } }
    @keyframes vcLogo { 0% { transform: rotate(0) scale(1); } 50% { transform: rotate(180deg) scale(.78); } 100% { transform: rotate(360deg) scale(1); } }
    @keyframes vcRing { to { transform: rotate(360deg); } }
    @media (prefers-reduced-motion: reduce) { html.vo-mask::before, html:has(body.is-leaving)::before, html.vo-mask::after, html:has(body.is-leaving)::after { animation: vcLoadIn .25s ease .25s forwards; } }
  </style>
"""

_DP_ONBOARD_JS = """
  <style>
    /* VO_ONBOARD_CSS */
    .vo-row { display: grid; grid-template-columns: minmax(0,1fr) 128px 36px; gap: 8px; align-items: center;
      max-height: 64px; opacity: 1; overflow: hidden; transition: max-height .24s ease, opacity .2s ease, margin .24s ease; margin-bottom: 8px; }
    .vo-row.vo-in { max-height: 0; opacity: 0; margin-bottom: 0; }
    #vo-top, #vo-prog { display: none; }
    #vo-veil.vo-full { background: #fff; overflow-y: auto; align-items: flex-start; padding: 0 20px 48px; transition: opacity .25s ease; }
    #vo-veil.vo-full #vo-top { display: flex; position: absolute; top: 0; left: 0; right: 0; padding: 20px clamp(20px, 4vw, 44px); justify-content: space-between; align-items: center; }
    #vo-veil.vo-full #vo-card { box-shadow: none !important; max-height: none; overflow: visible; padding: 0; margin: clamp(96px, 17vh, 170px) auto 0; max-width: 540px; border-radius: 0; }
    #vo-veil.vo-full #vo-title { font-size: clamp(26px, 4vw, 34px); line-height: 1.15; letter-spacing: -.03em; margin-top: 18px; text-wrap: balance; }
    #vo-veil.vo-full #vo-sub { font-size: 16px; margin-top: 10px; }
    #vo-veil.vo-full #vo-prog { display: flex; align-items: center; gap: 12px; font-size: 13px; font-weight: 600; color: #5a5b61; }
    #vo-veil.vo-full .vo-day { min-width: 48px; }
    .vo-pt { flex: 1; height: 4px; border-radius: 4px; background: #e8e8ea; overflow: hidden; }
    .vo-pt i { display: block; height: 100%; width: 0; background: #111; border-radius: 4px; transition: width .35s cubic-bezier(.16,1,.3,1); }
    #vo-veil.vo-full #vo-prog { align-items: flex-start; gap: 0; }
    .vo-n { flex: 1; position: relative; display: flex; flex-direction: column; align-items: center; gap: 7px; font-size: 12.5px; font-weight: 600; color: #77787e; text-align: center; }
    .vo-n b { position: relative; z-index: 1; width: 30px; height: 30px; border-radius: 50%; display: grid; place-items: center; font-size: 14px; background: #fff; border: 2px solid #dcdcdf; color: #77787e; transition: background .25s, border-color .25s, color .25s; }
    .vo-n + .vo-n::before { content: ''; position: absolute; top: 14px; right: 50%; width: 100%; height: 2px; background: #dcdcdf; transition: background .25s; }
    .vo-n.at, .vo-n.ok { color: #111; } .vo-n.ok b { background: #111; border-color: #111; color: #fff; } .vo-n.at b { border-color: #111; color: #111; }
    .vo-n.ok + .vo-n::before { background: #111; }
    .vt-row { display: flex; align-items: center; gap: 16px; width: 100%; text-align: left; border: 1px solid #dcdcdf; border-radius: 16px; padding: 16px 18px; background: #fff; }
    .vt-row > span:first-child { flex: 1; } .vt-row strong { display: block; font-size: 16px; color: #111; } .vt-row small { display: block; font-size: 13.5px; line-height: 1.5; color: #5a5b61; margin-top: 2px; }
    .vt-sw { position: relative; width: 52px; height: 31px; border-radius: 99px; background: #d4d4d8; flex-shrink: 0; transition: background .2s; } .vt-sw::after { content: ''; position: absolute; top: 3px; left: 3px; width: 25px; height: 25px; border-radius: 50%; background: #fff; box-shadow: 0 1px 3px rgba(0,0,0,.25); transition: transform .2s cubic-bezier(.4,0,.2,1); }
    [aria-checked="true"] .vt-sw, .vt-sw[aria-checked="true"] { background: #138a43; } [aria-checked="true"] .vt-sw::after, .vt-sw[aria-checked="true"]::after { transform: translateX(21px); }
    .vo-day { padding: 8px 10px; border-radius: 10px; border: 1px solid #d8d8db; font-size: 13.5px; font-weight: 600; color: #5a5b61; background: #fff; transition: background .15s, color .15s; }
    .vo-day[aria-pressed="true"] { background: #111; border-color: #111; color: #fff; }
    .vo-chip { animation: voChip .25s ease both; }
    @keyframes voChip { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
  </style>
  <script type="module">
    /* VO_ONBOARD_MARKER */
    const root = document.documentElement;
    const $ = (id) => document.getElementById(id);
    const AUTO = !!$('panel-home');                      // dashboard: ask once by itself after sign-up
    if (AUTO) root.classList.add('vo-check');           // the alerts prompt waits until this is answered
    const done = () => root.classList.remove('vo-check', 'vo-open', 'vo-mask');
    let skipped = false;
    try { skipped = sessionStorage.getItem('vo_skip') === '1'; } catch (e) {}
    const LENS = [10, 15, 20, 30, 45, 60, 75, 90, 120, 180, 240];
    const lenLabel = (m) => m < 60 ? m + ' min' : (m % 60 ? Math.floor(m / 60) + ' hr ' + (m % 60) + ' min' : (m / 60) + ' hr' + (m > 60 ? 's' : ''));
    const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
    const complete = (d) => !!(d && String(d.businessDescription || '').trim() && Array.isArray(d.services) && d.services.length);
    const blank = (d) => !String((d && d.businessDescription) || '').trim() && !(d && Array.isArray(d.services) && d.services.length);
    let mustFill = false;
    const REASONS = {
      test: 'Before your test call: tell Solana about your business so she answers like it’s yours.',
      testRequired: 'Add your business info to start a test call. Solana needs to know what you do to answer like it’s yours.',
      number: 'Before you get a number: tell Solana about your business so she’s ready for real callers.'
    };
    const fld = 'w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-gray-900 bg-white transition-colors';

    // ---------- the popup ----------
    const veil = document.createElement('div');
    veil.id = 'vo-veil';
    veil.className = 'fixed inset-0 z-[90] bg-black/40 flex items-center justify-center p-4';
    veil.style.cssText += ';opacity:0;pointer-events:none;transition:opacity .22s ease';
    veil.innerHTML =
      '<div id="vo-top"><span class="inline-flex items-center gap-2 text-[19px] font-bold tracking-tight"><img src="/Images/icon-192.png" alt="" class="w-7 h-7">Vocallus</span>' +
        '<button id="vo-logout" type="button" class="text-[14px] font-semibold text-gray-600 hover:text-black">Log out</button></div>' +
      '<div id="vo-card" class="bg-white rounded-3xl w-full max-w-[560px] max-h-[92vh] overflow-y-auto p-7" style="transform:translateY(12px) scale(.98);transition:transform .28s cubic-bezier(.16,1,.3,1);box-shadow:0 24px 60px rgba(0,0,0,.2)">' +
        '<div id="vo-prog" role="progressbar" aria-valuemin="1" aria-label="Setup progress"></div>' +
        '<h2 id="vo-title" class="text-[22px] font-semibold text-gray-900 mt-1"></h2>' +
        '<p id="vo-sub" class="text-[14px] text-gray-500 mt-1.5"></p>' +
        '<div id="vo-reason" class="text-[13px] font-semibold text-gray-900 bg-gray-50 border border-gray-200 rounded-xl px-3.5 py-2.5" style="max-height:0;opacity:0;overflow:hidden;margin-top:0;padding-top:0;padding-bottom:0;transition:all .25s ease"></div>' +
        '<form id="vo-site" class="mt-5" style="display:none">' +
          '<label for="vo-url" class="block text-[13px] font-semibold text-gray-700 mb-1.5">Your website</label>' +
          '<input id="vo-url" type="text" inputmode="url" autocomplete="url" autocapitalize="off" spellcheck="false" class="' + fld + '" placeholder="acmedental.com">' +
          '<div id="vo-step" role="status" class="flex items-center gap-2 text-[13px] text-gray-600 mt-3" style="min-height:20px"></div>' +
          '<div class="flex items-center justify-between gap-2 mt-4 flex-wrap">' +
            '<button id="vo-manual" type="button" class="px-3 py-2.5 -ml-3 rounded-xl text-[13.5px] font-semibold text-gray-600 hover:bg-gray-100 transition-colors">I don\\'t have a website</button>' +
            '<button id="vo-build" type="submit" class="btn-primary min-w-[190px] px-5 py-2.5 rounded-xl text-[14px] font-semibold">Create my receptionist</button>' +
          '</div>' +
        '</form>' +
        '<div id="vo-form">' +
        '<div id="vo-biz">' +
        '<div id="vo-found" class="mt-5 rounded-xl border border-gray-200 bg-gray-50 px-3.5 py-3 text-[13px] text-gray-700" style="display:none"></div>' +
        '<label class="block text-[13px] font-semibold text-gray-700 mt-5 mb-1.5">Business name</label>' +
        '<input id="vo-name" class="' + fld + '" placeholder="Acme Dental">' +
        '<label class="block text-[13px] font-semibold text-gray-700 mt-4 mb-1.5">What you do</label>' +
        '<textarea id="vo-about" rows="3" maxlength="1500" class="' + fld + ' leading-[1.5]" style="resize:vertical" ' +
          'placeholder="Family dental clinic in Houston. Most insurance accepted."></textarea>' +
        '</div>' +
        '<div id="vo-book">' +
        '<div class="flex items-end justify-between mt-5 mb-2">' +
          '<div><div class="text-[13px] font-semibold text-gray-700">Appointment types</div>' +
          '<div class="text-[12.5px] text-gray-500">What can people book, and how long does each take?</div></div>' +
        '</div>' +
        '<div id="vo-svcs"></div>' +
        '<button id="vo-add" type="button" class="inline-flex items-center gap-1.5 text-[13.5px] font-semibold text-gray-900 px-3 py-2 rounded-lg hover:bg-gray-100 transition-colors">' +
          '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>Add appointment type</button>' +
        '<div id="vo-hred" style="display:none" class="mt-6">' +
          '<div class="text-[13px] font-semibold text-gray-700">Open days</div>' +
          '<div id="vo-days" class="flex flex-wrap gap-1.5 mt-2"></div>' +
          '<div class="flex items-center gap-2 mt-3"><select id="vo-op" aria-label="Opens" class="' + fld + '"></select><span class="text-[13.5px] text-gray-500">to</span><select id="vo-cl" aria-label="Closes" class="' + fld + '"></select></div>' +
          '<p class="text-[12.5px] text-gray-500 mt-2">Different hours on some days? Set them later on the Calendar page.</p>' +
        '</div>' +
        '<div id="vo-hbox" style="display:none" class="mt-5">' +
          '<label id="vo-hrow" class="flex items-start gap-2.5 text-[13.5px] text-gray-800 cursor-pointer"><input id="vo-usehrs" type="checkbox" checked class="mt-0.5 w-4 h-4 accent-black">' +
            '<span><span class="font-semibold">Use these hours</span><br><span id="vo-hrs" class="text-gray-500"></span></span></label>' +
        '</div>' +
        '</div>' +
        '<div id="vo-team" style="display:none" class="mt-6">' +
          '<button id="vo-ton" type="button" role="switch" aria-checked="false" class="vt-row"><span><strong>I’m available</strong><small>Ring my phone first. If I don’t pick up in about 4 rings, Solana answers.</small></span><span class="vt-sw"></span></button>' +
          '<div id="vo-tset" style="display:none">' +
            '<label for="vo-tph" class="block text-[13px] font-semibold text-gray-700 mt-5 mb-1.5">Phone to ring</label>' +
            '<input id="vo-tph" type="tel" autocomplete="tel" class="' + fld + '" placeholder="(555) 123-4567">' +
            '<label for="vo-twh" class="block text-[13px] font-semibold text-gray-700 mt-4 mb-1.5">When</label>' +
            '<select id="vo-twh" class="' + fld + '"><option value="open">During my business hours</option><option value="always">Any time, day or night</option></select>' +
          '</div>' +
          '<p class="text-[13px] text-gray-500 mt-4 leading-[1.55]">You can turn this on or off any time from your dashboard. Calls you take use your plan minutes too.</p>' +
        '</div>' +
        '<div id="vo-extra" style="display:none" class="mt-5 space-y-3">' +
          '<label id="vo-prow" class="flex items-start gap-2.5 text-[13.5px] text-gray-800 cursor-pointer"><input id="vo-usepr" type="checkbox" checked class="mt-0.5 w-4 h-4 accent-black">' +
            '<span><span class="font-semibold">Update what Solana knows and says</span><br><span class="text-gray-500">Replaces her current instructions with the ones below.</span></span></label>' +
          '<textarea id="vo-prompt" rows="7" aria-label="Instructions for Solana" class="' + fld + ' text-[13px] leading-[1.55]" style="resize:vertical"></textarea>' +
        '</div>' +
        '<div id="vo-err" class="hidden text-[13px] text-red-600 mt-2"></div>' +
        '<div id="vo-wrow" style="display:none" class="flex items-center justify-between gap-2 mt-7">' +
          '<button id="vo-back" type="button" class="px-4 py-2.5 -ml-4 rounded-xl text-[14px] font-semibold text-gray-600 hover:bg-gray-100 transition-colors">Back</button>' +
          '<button id="vo-next" type="button" class="btn-primary min-w-[130px] px-5 py-2.5 rounded-xl text-[14px] font-semibold">Continue</button>' +
        '</div>' +
        '<div id="vo-prow2" class="flex items-center justify-end gap-2 mt-6">' +
          '<button id="vo-skip" class="px-4 py-2.5 rounded-xl text-[14px] font-semibold text-gray-600 hover:bg-gray-100 transition-colors">Skip for now</button>' +
          '<button id="vo-save" class="btn-primary min-w-[110px] px-5 py-2.5 rounded-xl text-[14px] font-semibold">Save</button>' +
        '</div>' +
        '</div>' +
        '<div id="vo-wskipb" style="display:none" class="text-center mt-8"><button id="vo-wskip" type="button" class="px-4 py-2 rounded-xl text-[14px] font-semibold text-red-600 hover:bg-red-50 transition-colors">Skip</button></div>' +
      '</div>';
    document.body.appendChild(veil);
    const card = $('vo-card'), list = $('vo-svcs');
    let data = {}, uid = null, fs = null, db = null, resolver = null, gotData = false;
    const readyWaiters = [];

    function addRow(name, minutes, animate) {
      const row = document.createElement('div');
      row.className = 'vo-row' + (animate ? ' vo-in' : '');
      const sel = '<select class="vo-len ' + fld + '">' + LENS.map(m => '<option value="' + m + '"' + (m === minutes ? ' selected' : '') + '>' + lenLabel(m) + '</option>').join('') + '</select>';
      row.innerHTML = '<input class="vo-sname ' + fld + '" maxlength="60" placeholder="e.g. Cleaning" value="' + esc(name) + '">' + sel +
        '<button type="button" aria-label="Remove" class="vo-rm w-9 h-9 rounded-lg flex items-center justify-center text-gray-400 hover:text-gray-900 hover:bg-gray-100 transition-colors">' +
          '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>';
      if (!LENS.includes(minutes) && minutes) {
        row.querySelector('select').insertAdjacentHTML('beforeend', '<option value="' + minutes + '" selected>' + lenLabel(minutes) + '</option>');
      }
      row.querySelector('.vo-rm').onclick = () => {
        row.classList.add('vo-in');
        setTimeout(() => { row.remove(); if (!list.children.length) addRow('', 30, true); }, 240);
      };
      list.appendChild(row);
      if (animate) requestAnimationFrame(() => requestAnimationFrame(() => row.classList.remove('vo-in')));
      return row;
    }
    $('vo-add').onclick = () => { const r = addRow('', Number(data.appointmentLength) || 30, true); setTimeout(() => r.querySelector('input').focus(), 60); };

    // ---------- website -> filled in by AI, the owner checks it ----------
    let gen = null, building = 0, auth = null;
    const TEXT = {
      site: ['Set Solana up from your website', 'Paste your website. She reads it and fills in your services, hours and answers. You check everything before it is saved.'],
      form: ['Tell Solana about your business', 'She uses this to answer questions and book the right amount of time. You can change it any time on the Solana page.'],
      check: ['Check what Solana learned', 'Fix anything that is wrong, then save.']
    };
    const pending = () => { try { return localStorage.getItem('vc_site') || ''; } catch (e) { return ''; } };
    function stage(name) {
      $('vo-title').textContent = TEXT[name][0]; $('vo-sub').textContent = TEXT[name][1];
      $('vo-site').style.display = name === 'site' ? '' : 'none';
      $('vo-form').style.display = name === 'site' ? 'none' : '';
      $('vo-found').style.display = $('vo-extra').style.display = $('vo-hbox').style.display = name === 'check' ? '' : 'none';
      $('vo-biz').style.display = $('vo-book').style.display = $('vo-prow').style.display = $('vo-prow2').style.display = '';
      $('vo-team').style.display = $('vo-hred').style.display = $('vo-wrow').style.display = $('vo-wskipb').style.display = 'none';
      card.scrollTop = 0;
    }

    // ---------- first time: full-screen steps (website, business, bookings, instructions) ----------
    let wiz = null, days = ['mon', 'tue', 'wed', 'thu', 'fri'];
    const WT = {
      site: ['What is your website?', 'Solana reads it and sets herself up: your services, your hours and what to say on calls.'],
      biz: ['Tell Solana about your business', 'She needs these two to answer your phone.'],
      book: ['When are you open?', 'Solana only books inside these hours. Add what people can book, too.'],
      say: ['What Solana will say', 'Written from your website. Change anything you like.'],
      team: ['Want to take calls yourself?', 'This is off unless you turn it on. When it is off, Solana answers every call.']
    };
    const WN = { site: 'Website', biz: 'Business', book: 'Hours', say: 'Script', team: 'Your phone' };
    const wsteps = () => gen ? ['site', 'biz', 'book', 'say', 'team'] : ['site', 'biz', 'book', 'team'];
    const manualHrs = () => !(gen && gen.hours && $('vo-usehrs').checked);
    const teamOn = () => $('vo-ton').getAttribute('aria-checked') === 'true';
    $('vo-ton').onclick = () => { const on = !teamOn(); $('vo-ton').setAttribute('aria-checked', on); $('vo-tset').style.display = on ? '' : 'none'; if (on && !$('vo-tph').value) $('vo-tph').focus(); };
    $('vo-usehrs').addEventListener('change', () => { if (wiz) $('vo-hred').style.display = manualHrs() ? '' : 'none'; });
    function wgo(name) {
      wiz = name;
      const all = wsteps(), i = all.indexOf(name), on = (id, yes) => { $(id).style.display = yes ? '' : 'none'; };
      $('vo-title').textContent = WT[name][0];
      $('vo-sub').textContent = name === 'biz' && gen ? 'Here is what she found. Fix anything that is wrong.' : WT[name][1];
      on('vo-site', name === 'site'); on('vo-form', name !== 'site'); on('vo-biz', name === 'biz'); on('vo-book', name === 'book'); on('vo-extra', name === 'say'); on('vo-team', name === 'team');
      on('vo-found', name === 'biz' && gen); on('vo-hbox', !!(gen && gen.hours)); on('vo-hred', manualHrs()); on('vo-prow', false);
      on('vo-prow2', false); on('vo-wrow', true); on('vo-wskipb', name !== 'biz' && name !== 'book');           // business and hours can't be skipped
      $('vo-err').classList.add('hidden');
      const bar = $('vo-prog');
      bar.innerHTML = all.map((k, n) => '<div class="vo-n ' + (n < i ? 'ok' : n === i ? 'at' : '') + '"><b>' + (n + 1) + '</b><span>' + WN[k] + '</span></div>').join('');
      bar.setAttribute('aria-valuetext', 'Step ' + (i + 1) + ' of ' + all.length + ': ' + WN[name]);
      bar.setAttribute('aria-valuenow', i + 1); bar.setAttribute('aria-valuemax', all.length);
      const nx = $('vo-next'); nx.disabled = false; nx.textContent = i === all.length - 1 ? 'Finish' : 'Continue';
      veil.scrollTop = 0;
      const f = { site: 'vo-url', biz: 'vo-name' }[name];
      if (f && !$(f).value) setTimeout(() => $(f).focus(), 60);
    }
    function drawDays() {
      $('vo-days').innerHTML = [['mon', 'Mon'], ['tue', 'Tue'], ['wed', 'Wed'], ['thu', 'Thu'], ['fri', 'Fri'], ['sat', 'Sat'], ['sun', 'Sun']].map(d =>
        '<button type="button" class="vo-day" data-d="' + d[0] + '" aria-pressed="' + (days.indexOf(d[0]) !== -1) + '">' + d[1] + '</button>').join('');
    }
    $('vo-days').addEventListener('click', (e) => {
      const b = e.target.closest('.vo-day'); if (!b) return;
      const d = b.dataset.d, on = days.indexOf(d) === -1;
      days = on ? days.concat([d]) : days.filter(x => x !== d);
      b.setAttribute('aria-pressed', on);
    });
    (() => {
      let o = '';
      for (let m = 300; m <= 1410; m += 30) {
        const h = Math.floor(m / 60), v = String(h).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
        o += '<option value="' + v + '">' + (h % 12 || 12) + ':' + String(m % 60).padStart(2, '0') + (h < 12 ? ' AM' : ' PM') + '</option>';
      }
      $('vo-op').innerHTML = $('vo-cl').innerHTML = o; $('vo-op').value = '09:00'; $('vo-cl').value = '17:00'; drawDays();
    })();
    const rowsNow = () => [...list.querySelectorAll('.vo-row')].map(r => ({
      name: r.querySelector('.vo-sname').value.trim(), minutes: Number(r.querySelector('.vo-len').value) || 30 })).filter(x => x.name);
    function withZone(upd) {
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (!data.timezone && ['America/New_York', 'America/Chicago', 'America/Denver', 'America/Phoenix', 'America/Los_Angeles', 'America/Anchorage', 'Pacific/Honolulu'].indexOf(tz) !== -1) upd.timezone = tz;
      return upd;
    }
    function wfinish() {
      try { localStorage.setItem('vc_setup_ok', '1'); } catch (e) {}
      wiz = null; close(true);
      setTimeout(() => { veil.classList.remove('vo-full'); }, 260);
    }
    function wskip() {
      if (wiz === 'site') { building++; $('vo-build').disabled = false; $('vo-build').textContent = 'Create my receptionist'; step(''); try { localStorage.removeItem('vc_site'); } catch (e) {} return wgo('biz'); }
      const all = wsteps(), n = all[all.indexOf(wiz) + 1];
      n ? wgo(n) : wfinish();
    }
    async function wnext() {
      const err = $('vo-err'), fail = (m) => { err.textContent = m; err.classList.remove('hidden'); };
      err.classList.add('hidden');
      let upd = {};
      if (wiz === 'biz') {
        const name = $('vo-name').value.trim(), about = $('vo-about').value.trim();
        if (!name) { fail('Add your business name.'); return $('vo-name').focus(); }
        if (!about) { fail('Add a short line about what you do.'); return $('vo-about').focus(); }
        upd = { company: name, businessDescription: about };
        if (gen && gen.website) fs.setDoc(fs.doc(db, 'users', uid), { website: gen.website }, { merge: true }).catch(() => {});
      } else if (wiz === 'book') {
        upd = { services: rowsNow() };
        if (!manualHrs()) withZone(upd).hours = gen.hours;
        else {
          const op = $('vo-op').value, cl = $('vo-cl').value;
          if (!days.length) return fail('Pick at least one day you are open.');
          if (op >= cl) return fail('Closing time has to be after opening time.');
          if (days.length) {
            const h = {}; ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'].forEach(d => { h[d] = { open: op, close: cl, closed: days.indexOf(d) === -1 }; });
            withZone(upd).hours = h;
          }
        }
      } else if (wiz === 'say') { const pr = $('vo-prompt').value.trim(); if (pr) upd = { systemPrompt: pr }; }
      else if (wiz === 'team') {
        let d = $('vo-tph').value.replace(/[^0-9]/g, ''); if (d.length === 11 && d[0] === '1') d = d.slice(1);
        const good = /^[2-9][0-9]{9}$/.test(d);
        if (teamOn() && !good) { fail('Enter a 10-digit US phone number, or turn this off.'); return $('vo-tph').focus(); }
        upd = { teamOn: teamOn() };
        if (good) upd.teamPhone = '+1' + d;
        if (teamOn()) upd.teamWhen = $('vo-twh').value;
      }
      if (!uid || !fs) return fail('Please sign in again.');
      const b = $('vo-next'); b.disabled = true; b.textContent = 'Saving…';
      try { if (Object.keys(upd).length) { await fs.setDoc(fs.doc(db, 'users', uid), upd, { merge: true }); data = Object.assign({}, data, upd); } }
      catch (e) { b.disabled = false; b.textContent = 'Continue'; return fail('Could not save: ' + e.message); }
      wskipTo();
    }
    function wskipTo() { const all = wsteps(), n = all[all.indexOf(wiz) + 1]; n ? wgo(n) : wfinish(); }
    $('vo-next').onclick = wnext;
    $('vo-wskip').onclick = wskip;
    $('vo-back').onclick = () => { const all = wsteps(); wgo(all[Math.max(0, all.indexOf(wiz) - 1)]); };
    $('vo-logout').onclick = async () => { try { const A = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js"); await A.signOut(auth); } catch (e) {} location.href = '../index.html'; };
    function startSetup() {
      const site = pending();
      gen = null; building++; step('');
      $('vo-url').value = site || data.website || ''; $('vo-name').value = data.company || ''; $('vo-about').value = data.businessDescription || '';
      list.innerHTML = '';
      const sv = Array.isArray(data.services) ? data.services : [];
      if (sv.length) sv.forEach(x => addRow(x.name, Number(x.minutes) || 30, false)); else addRow('', 30, false);
      veil.classList.add('vo-full'); card.style.transition = 'none'; card.style.transform = 'none';
      root.classList.add('vo-open'); veil.style.opacity = '1'; veil.style.pointerEvents = 'auto';
      wgo('site');
      root.classList.remove('vo-mask');
      if (site) setTimeout(build, 400);
    }
    function hoursText(h) {
      const D = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'], N = { mon: 'Mon', tue: 'Tue', wed: 'Wed', thu: 'Thu', fri: 'Fri', sat: 'Sat', sun: 'Sun' };
      const t12 = (t) => { let [a, b] = t.split(':').map(Number); const ap = a >= 12 ? 'PM' : 'AM'; a = a % 12 || 12; return a + (b ? ':' + String(b).padStart(2, '0') : '') + ' ' + ap; };
      const val = (d) => h[d].closed ? 'Closed' : t12(h[d].open) + ' to ' + t12(h[d].close);
      const out = [];
      for (let i = 0; i < 7;) { let j = i; while (j < 6 && val(D[j + 1]) === val(D[i])) j++; out.push(N[D[i]] + (j > i ? '\u2013' + N[D[j]] : '') + ': ' + val(D[i])); i = j + 1; }
      return out.join(', ');
    }
    const SPIN2 = '<svg class="vc-spin w-4 h-4 flex-shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>';
    function step(msg, bad) {
      const el = $('vo-step');
      el.className = 'flex items-center gap-2 text-[13px] mt-3 ' + (bad ? 'text-red-600' : 'text-gray-600');
      el.innerHTML = (msg && !bad ? SPIN2 : '') + '<span></span>'; el.lastChild.textContent = msg || '';
    }
    async function build() {
      const url = $('vo-url').value.trim(), btn = $('vo-build');
      if (!url) { step('Paste your website first, for example acmedental.com.', true); $('vo-url').focus(); return; }
      if (!auth || !auth.currentUser) { step('Please sign in again.', true); return; }
      const run = ++building;
      btn.disabled = true; btn.textContent = 'Working…';
      const say = ['Reading your website', 'Finding your services and hours', 'Writing what Solana should say', 'Almost done'];
      let i = 0; step(say[0]);
      const t = setInterval(() => { if (i < say.length - 1) step(say[++i]); }, 3500);
      try {
        const tok = await auth.currentUser.getIdToken();
        const res = await fetch("https://site--vocallus-bridge--y2bwrgfqb8qs.code.run/api/setup/website", {
          method: 'POST', headers: { 'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json' }, body: JSON.stringify({ url }) });
        const j = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(j.error || 'Something went wrong. Try again, or fill it in yourself.');
        if (run !== building) return;
        gen = j;
        try { localStorage.removeItem('vc_site'); } catch (e) {}
        $('vo-name').value = j.company || data.company || '';
        $('vo-about').value = j.businessDescription || '';
        list.innerHTML = '';
        (j.services && j.services.length ? j.services : [{ name: '', minutes: 30 }]).forEach(s => addRow(s.name, s.minutes, false));
        let host = url; try { host = new URL(j.website).hostname.replace(/^www[.]/, ''); } catch (e) {}
        $('vo-found').textContent = 'Read ' + j.pages + (j.pages === 1 ? ' page' : ' pages') + ' on ' + host + '. The appointment lengths are guesses, so check those.' + (j.hours ? '' : wiz ? ' We could not find your hours, so set them in the next step.' : ' We could not find your hours. Set them on the Calendar page.');
        $('vo-hrow').style.display = j.hours ? '' : 'none';
        $('vo-hrs').textContent = j.hours ? hoursText(j.hours) : '';
        $('vo-usehrs').checked = !!j.hours; $('vo-usepr').checked = true;
        $('vo-prompt').value = j.systemPrompt || '';
        step(''); if (wiz) wgo('biz'); else stage('check');
      } catch (e) {
        if (run === building) step(e.message === 'Failed to fetch' ? 'Could not reach Vocallus. Check your internet and try again.' : e.message, true);
      } finally { clearInterval(t); if (run === building) { btn.disabled = false; btn.textContent = 'Create my receptionist'; } }
    }
    $('vo-site').addEventListener('submit', (e) => { e.preventDefault(); build(); });
    $('vo-manual').onclick = () => { building++; step(''); $('vo-build').disabled = false; $('vo-build').textContent = 'Create my receptionist'; try { localStorage.removeItem('vc_site'); } catch (e) {} if (wiz) wgo('biz'); else stage('form'); };

    function open(reason, required) {
      const site = pending();
      gen = null; building++; step('');
      $('vo-build').disabled = false; $('vo-build').textContent = 'Create my receptionist';
      $('vo-url').value = site || data.website || '';
      stage(reason === 'site' || site || blank(data) ? 'site' : 'form');
      if (site && auth && auth.currentUser) setTimeout(build, 500);
      mustFill = !!required;
      $('vo-skip').textContent = mustFill ? 'Not now' : 'Skip for now';
      if (mustFill) reason = 'testRequired';
      $('vo-name').value = data.company || '';
      $('vo-about').value = data.businessDescription || '';
      list.innerHTML = '';
      const svcs = Array.isArray(data.services) ? data.services : [];
      if (svcs.length) svcs.forEach(s => addRow(s.name, Number(s.minutes) || 30, false));
      else addRow('', Number(data.appointmentLength) || 30, false);
      const r = $('vo-reason');
      if (reason && REASONS[reason]) {
        r.textContent = REASONS[reason];
        Object.assign(r.style, { maxHeight: '80px', opacity: '1', marginTop: '14px', paddingTop: '10px', paddingBottom: '10px' });
      } else Object.assign(r.style, { maxHeight: '0', opacity: '0', marginTop: '0', paddingTop: '0', paddingBottom: '0' });
      $('vo-err').classList.add('hidden');
      const b = $('vo-save'); b.disabled = false; b.textContent = 'Save';
      root.classList.add('vo-open');
      veil.style.opacity = '1'; veil.style.pointerEvents = 'auto';
      requestAnimationFrame(() => { card.style.transform = 'none'; });
      return new Promise((res) => { resolver = res; });
    }
    function close(result) {
      building++;
      try { localStorage.removeItem('vc_site'); } catch (e) {}
      try { localStorage.setItem('vc_setup_seen', '1'); } catch (e) {}
      veil.style.opacity = '0'; veil.style.pointerEvents = 'none';
      card.style.transform = 'translateY(12px) scale(.98)';
      setTimeout(done, 220);
      const r = resolver; resolver = null;
      if (r) r(result);
    }
    $('vo-skip').onclick = () => { if (!mustFill) { try { sessionStorage.setItem('vo_skip', '1'); } catch (e) {} } close(false); };
    veil.addEventListener('mousedown', (e) => { if (!wiz && e.target === veil) $('vo-skip').click(); });
    document.addEventListener('keydown', (e) => { if (!wiz && e.key === 'Escape' && veil.style.pointerEvents === 'auto') $('vo-skip').click(); });
    $('vo-save').onclick = async () => {
      const err = $('vo-err');
      const about = $('vo-about').value.trim(), name = $('vo-name').value.trim();
      const services = [...list.querySelectorAll('.vo-row')].map(r => ({
        name: r.querySelector('.vo-sname').value.trim(), minutes: Number(r.querySelector('.vo-len').value) || 30
      })).filter(s => s.name);
      if (!about && !services.length) { err.textContent = 'Add what you do or at least one appointment type, or click Skip for now.'; err.classList.remove('hidden'); return; }
      if (!uid || !fs) { err.textContent = 'Please sign in again.'; err.classList.remove('hidden'); return; }
      const btn = $('vo-save'); btn.disabled = true; btn.textContent = 'Saving…';
      try {
        const upd = { businessDescription: about, services };
        if (name) upd.company = name;
        if (gen) {
          if (gen.website) fs.setDoc(fs.doc(db, 'users', uid), { website: gen.website }, { merge: true }).catch(() => {});
          if (gen.hours && $('vo-usehrs').checked) {
            withZone(upd).hours = gen.hours;
          }
          const pr = $('vo-prompt').value.trim();
          if (pr && $('vo-usepr').checked) upd.systemPrompt = pr;
        }
        await fs.setDoc(fs.doc(db, 'users', uid), upd, { merge: true });
        data = Object.assign({}, data, upd);
        const box = $('system-prompt');                    // Solana page: show the new instructions right away
        if (box && upd.systemPrompt) { box.value = upd.systemPrompt; box.dispatchEvent(new Event('input', { bubbles: true })); }
        close(true);
      } catch (e) { btn.disabled = false; btn.textContent = 'Save'; err.textContent = 'Could not save: ' + e.message; err.classList.remove('hidden'); }
    };

    const whenReady = () => gotData ? Promise.resolve() : new Promise((res) => { readyWaiters.push(res); setTimeout(res, 1200); });
    window.vcBusiness = {
      open: (reason) => open(reason),
      // Used before a test call / buying a number: pops up again until it's filled in (still skippable).
      // A test call with no business info at all can't start until it's added (closing just cancels the call).
      ensure: async (reason) => {
        await whenReady();
        if (complete(data)) return true;
        const required = reason === 'test' && blank(data);
        const saved = await open(reason, required);
        return required ? !!saved : true;
      },
      data: () => data
    };

    // ---------- Solana page: show the list under "What your business does" ----------
    function renderChips() {
      const about = $('vz-about');
      if (!about) return;
      let box = $('vo-chipbox');
      if (!box) {
        box = document.createElement('div');
        box.id = 'vo-chipbox';
        box.className = 'mt-4';
        box.innerHTML = '<div class="flex items-center justify-between mb-1.5"><label class="text-[13px] font-semibold text-gray-700">Appointment types</label>' +
          '<button id="vo-edit" type="button" class="text-[12.5px] font-semibold text-gray-600 hover:text-black underline underline-offset-2">Edit</button></div>' +
          '<div id="vo-chips" class="flex flex-wrap gap-1.5"></div>';
        (about.parentElement || about).appendChild(box);
        $('vo-edit').onclick = () => open();
        const im = document.createElement('button');
        im.type = 'button'; im.id = 'vo-import';
        im.className = 'mb-4 w-full inline-flex items-center justify-center gap-2 rounded-xl border border-gray-200 bg-white px-4 py-2.5 text-[13.5px] font-semibold text-gray-900 hover:border-gray-900 transition-colors';
        im.innerHTML = '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>Fill in from my website';
        im.onclick = () => open('site');
        about.parentElement.insertBefore(im, about.parentElement.firstChild);
      }
      const svcs = Array.isArray(data.services) ? data.services : [];
      $('vo-chips').innerHTML = svcs.length
        ? svcs.map((s, i) => '<span class="vo-chip inline-flex items-center gap-1.5 rounded-full border border-gray-200 bg-white px-3 py-1 text-[12.5px]" style="animation-delay:' + (i * 30) + 'ms">' +
            '<span class="font-semibold text-gray-900">' + esc(s.name) + '</span><span class="text-gray-400">' + lenLabel(Number(s.minutes) || 30) + '</span></span>').join('')
        : '<span class="text-[12.5px] text-gray-400">None yet. Add them so Solana books the right amount of time.</span>';
    }

    try {
""" + _DP_FB + """
      const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
      fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
      db = fs.getFirestore(app);
      auth = getAuth(app);
      onAuthStateChanged(auth, (user) => {
        if (!user || window.vcGone) return done();
        uid = user.uid;
        let asked = false;
        fs.onSnapshot(fs.doc(db, 'users', uid), (snap) => {
          if (window.vcGone) return;                      // account is being deleted
          data = snap.exists() ? snap.data() : {};
          renderChips();
          if (!gotData && (snap.exists() || !snap.metadata.fromCache)) { gotData = true; readyWaiters.splice(0).forEach(f => f()); }
          if (snap.metadata.fromCache) return;
          if (asked || !AUTO) return;
          asked = true;
          if (!blank(data)) {                             // already set up
            try { localStorage.setItem('vc_setup_ok', '1'); } catch (e) {}
            if (pending()) { root.classList.remove('vo-mask'); return open(); }
            return done();
          }
          startSetup();
        }, () => done());
      });
    } catch (e) { done(); }
    setTimeout(() => { if (!root.classList.contains('vo-open')) root.classList.remove('vo-check', 'vo-mask'); }, 6000);
  </script>
"""

# ======================= Solana page: "What your business does" field =======================

_DP_ABOUT_JS = """
  <script type="module">
    /* VZ_ABOUT_MARKER */
    const $ = (id) => document.getElementById(id);
    const prompt = $('system-prompt');
    const anchor = prompt ? prompt.parentElement : null;
    if (anchor && anchor.parentNode) {
      const box = document.createElement('div');
      box.innerHTML =
        '<label class="block text-[13px] font-semibold text-gray-700 mb-1.5">What your business does</label>' +
        '<textarea id="vz-about" rows="4" maxlength="1500" placeholder="e.g. Family dental clinic. Cleanings, fillings, whitening. Most insurance accepted." ' +
          'class="w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[13.5px] leading-[1.55] focus:outline-none focus:border-gray-400 bg-white" style="resize:vertical"></textarea>' +
        '<p id="vz-note" class="text-[12px] text-gray-400 mt-1.5">Solana only helps with things related to this.</p>';
      anchor.parentNode.insertBefore(box, anchor);
      const ta = $('vz-about'), note = $('vz-note');
      let uid = null, fs = null, db = null, saved = '';
      async function save() {
        const v = ta.value.trim();
        if (!uid || !fs || v === saved) return;
        note.textContent = 'Saving…';
        try { await fs.updateDoc(fs.doc(db, 'users', uid), { businessDescription: v }); saved = v; note.textContent = 'Saved. Used on your next call.'; }
        catch (e) { note.textContent = 'Could not save: ' + e.message; }
      }
      ta.addEventListener('blur', save);
      let t = null;
      ta.addEventListener('input', () => { clearTimeout(t); t = setTimeout(save, 1200); });
      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        db = fs.getFirestore(app);
        onAuthStateChanged(getAuth(app), (user) => {
          if (!user) return;
          uid = user.uid;
          fs.onSnapshot(fs.doc(db, 'users', uid), (s) => {
            const v = (s.exists() && s.data().businessDescription) || '';
            if (document.activeElement !== ta) { ta.value = v; saved = v.trim(); }
          }, () => {});
        });
      } catch (e) {}
    }
  </script>
"""

# ======================= Solana page: name + prompt save by themselves (no Save button) =======================

_DP_AUTOSAVE_JS = """
  <script type="module">
    /* VQ_AUTOSAVE_MARKER */
    const $ = (id) => document.getElementById(id);
    const btn = $('save-prompt'), nameIn = $('agent-name'), promptIn = $('system-prompt');
    if (btn && nameIn && promptIn) {
      btn.style.display = 'none';                          // kept in the page (other scripts use it as an anchor)
      const st = document.createElement('span');
      st.id = 'vq-state';
      st.className = 'ml-auto inline-flex items-center gap-1.5 text-[12px] text-gray-400';
      st.style.cssText = 'opacity:0;transition:opacity .2s ease';
      const row = $('vs-reset') ? $('vs-reset').parentElement : null;
      if (row) { row.classList.remove('justify-start'); row.classList.add('justify-between'); row.appendChild(st); }
      else promptIn.insertAdjacentElement('afterend', st);
      const CHECK = '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>';
      let hideT = null;
      const show = (html, color, stay) => {
        clearTimeout(hideT);
        st.innerHTML = html; st.style.color = color || ''; st.style.opacity = '1';
        if (!stay) hideT = setTimeout(() => { st.style.opacity = '0'; }, 1800);
      };

      let uid = null, fs = null, db = null, ready = false, last = null, timer = null, dirty = false;
      const current = () => ({ agentName: nameIn.value.trim() || 'Solana', systemPrompt: promptIn.value.trim() });
      async function save() {
        clearTimeout(timer);
        if (!ready || !uid || !fs || !dirty) return;
        const data = current();
        if (last && data.agentName === last.agentName && data.systemPrompt === last.systemPrompt) return;
        show('Saving…', '', true);
        try {
          await fs.setDoc(fs.doc(db, 'users', uid), data, { merge: true });
          last = data; dirty = false;
          show(CHECK + 'Saved', '#15803d');
        } catch (e) { show('Couldn’t save: ' + e.message, '#dc2626', true); }
      }
      const soon = () => { dirty = true; clearTimeout(timer); timer = setTimeout(save, 700); };
      nameIn.addEventListener('input', soon);
      promptIn.addEventListener('input', soon);
      nameIn.addEventListener('blur', save);
      promptIn.addEventListener('blur', save);
      document.addEventListener('click', (e) => { if (e.target.closest && e.target.closest('#vs-reset')) setTimeout(soon, 0); });
      window.addEventListener('beforeunload', () => { if (dirty) save(); });

      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        db = fs.getFirestore(app);
        onAuthStateChanged(getAuth(app), (user) => {
          if (!user) return;
          uid = user.uid;
          // wait until the page has filled in the saved name + prompt, then start saving changes
          setTimeout(() => { last = current(); ready = true; if (dirty) save(); }, 1500);
        });
      } catch (e) {}
    }
  </script>
"""

# ======================= Calendar: clean black & white week view (Google Calendar style) =======================

_DP_GCAL_JS = """
  <style>
    /* VG_CAL_CSS */
    #vg-grid .vg-col { background-image: linear-gradient(to bottom, #eeeeee 1px, transparent 1px); }
    #vg-grid .vg-ev { transition: transform .12s ease, box-shadow .12s ease; }
    #vg-grid .vg-ev:hover { transform: translateY(-1px); box-shadow: 0 4px 14px rgba(0,0,0,.12); }
    #vg-scroll::-webkit-scrollbar { width: 8px; } #vg-scroll::-webkit-scrollbar-thumb { background: #e5e5e5; border-radius: 8px; }
  </style>
  <script type="module">
    /* VG_CAL_MARKER */
    const $ = (id) => document.getElementById(id);
    const wrap = document.querySelector('main > div');
    if (wrap && $('week-view')) {
      // Old calendar UI stays in the page (hidden) so older scripts don't crash.
      ['week-view', 'list-view'].forEach(id => { const e = $(id); if (e) e.style.display = 'none'; });
      const vb = document.querySelector('.view-btn'); if (vb && vb.parentElement) vb.parentElement.style.display = 'none';
      const pv = $('prev-week'); if (pv && pv.parentElement) pv.parentElement.style.display = 'none';

      const H = 52;                                   // px per hour
      const DAYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
      const CHEV = (d) => '<svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="' + d + '"/></svg>';
      const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
      const pad = (n) => String(n).padStart(2, '0');
      const ymd = (d) => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
      const hm = (d) => pad(d.getHours()) + ':' + pad(d.getMinutes());
      const t12 = (d) => d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
      const startOfWeek = (d) => { const x = new Date(d); x.setHours(0, 0, 0, 0); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; };
      const toDate = (v) => v && v.toDate ? v.toDate() : (v ? new Date(v) : null);

      const sec = document.createElement('section');
      sec.id = 'vg-cal';
      sec.className = 'mb-8';
      sec.innerHTML =
        '<div class="flex items-center gap-1.5 flex-wrap mb-4">' +
          '<button id="vg-today" class="px-4 py-2 rounded-full border border-gray-300 text-[13.5px] font-semibold text-gray-800 hover:bg-gray-50 mr-1">Today</button>' +
          '<button id="vg-prev" aria-label="Previous week" class="w-9 h-9 rounded-full flex items-center justify-center text-gray-700 hover:bg-gray-100">' + CHEV('M15 18l-6-6 6-6') + '</button>' +
          '<button id="vg-next" aria-label="Next week" class="w-9 h-9 rounded-full flex items-center justify-center text-gray-700 hover:bg-gray-100">' + CHEV('M9 18l6-6-6-6') + '</button>' +
          '<h2 id="vg-title" class="text-[21px] font-semibold text-gray-900 ml-2 tracking-[-0.01em]"></h2>' +
          '<div class="ml-auto flex items-center gap-2">' +
            '<div id="vg-tg" class="relative flex bg-gray-100 rounded-full p-1">' +
              '<span id="vg-pill" class="absolute top-1 bottom-1 rounded-full bg-white shadow-sm" style="transition:transform .22s cubic-bezier(.4,0,.2,1), width .22s cubic-bezier(.4,0,.2,1)"></span>' +
              '<button data-v="week" class="vg-v relative px-4 py-1.5 rounded-full text-[13.5px] font-semibold">Week</button>' +
              '<button data-v="list" class="vg-v relative px-4 py-1.5 rounded-full text-[13.5px] font-semibold">Upcoming</button>' +
            '</div>' +
            '<button id="vg-ai" class="inline-flex items-center gap-1.5 px-4 py-2 rounded-full border border-gray-300 text-[13.5px] font-semibold text-gray-900 hover:bg-gray-50 transition-colors"><svg class="w-4 h-4" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2l1.9 5.6L19.5 9.5l-5.6 1.9L12 17l-1.9-5.6L4.5 9.5l5.6-1.9z"/><path d="M19 14l.9 2.6 2.6.9-2.6.9L19 21l-.9-2.6-2.6-.9 2.6-.9z" opacity=".7"/></svg>Organize</button>' +
            '<button id="vg-sel" style="display:none" class="inline-flex items-center gap-1.5 px-4 py-2 rounded-full border border-gray-300 text-[13.5px] font-semibold text-gray-900 hover:bg-gray-50 transition-colors">' +
              '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="5"/><path d="M8 12l3 3 5-6"/></svg><span id="vg-sel-t">Select</span></button>' +
            '<button id="vg-new" class="btn-primary inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[13.5px] font-semibold">' +
              '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>New</button>' +
          '</div>' +
        '</div>' +
        '<div id="vg-week" class="rounded-2xl border border-gray-200 bg-white overflow-hidden" style="transition:opacity .15s ease">' +
          '<div id="vg-head" class="grid border-b border-gray-200" style="grid-template-columns:60px repeat(7,minmax(0,1fr))"></div>' +
          '<div id="vg-scroll" class="overflow-y-auto" style="max-height:620px"><div id="vg-grid" class="relative grid" style="grid-template-columns:60px repeat(7,minmax(0,1fr))"></div></div>' +
        '</div>' +
        '<div id="vg-list" class="hidden" style="transition:opacity .15s ease"></div>';
      const after = $('vk-card') || wrap.firstElementChild;
      after.insertAdjacentElement('afterend', sec);

      // ---------- Import to Google Calendar (VG_IMPORT) ----------
      const imp = document.createElement('div');
      imp.id = 'vg-import';
      imp.className = 'mt-4 flex items-center gap-4 flex-wrap rounded-2xl border border-gray-200 bg-white px-5 py-4';
      imp.innerHTML =
        '<div class="w-10 h-10 rounded-xl bg-gray-100 flex items-center justify-center flex-shrink-0 text-gray-800">' +
          '<svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/><path d="M12 14v5M9.5 16.5L12 19l2.5-2.5"/></svg></div>' +
        '<div class="flex-1 min-w-[220px]"><div class="text-[14.5px] font-semibold text-gray-900">Import to Google Calendar</div>' +
          '<div class="text-[13px] text-gray-500">Copy your upcoming appointments into Google Calendar in a few clicks.</div></div>' +
        '<div class="flex items-center gap-3">' +
          '<button id="vg-imp" class="btn-primary inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-[13.5px] font-semibold">' +
            '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>Import</button>' +
        '</div>' +
        '';
      sec.appendChild(imp);

      // ---------- modal ----------
      const veil = document.createElement('div');
      veil.className = 'fixed inset-0 z-[90] bg-black/40 flex items-center justify-center p-4';
      veil.style.cssText += ';opacity:0;pointer-events:none;transition:opacity .18s ease';
      const fld = 'w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[14px] text-gray-900 focus:outline-none focus:border-gray-900 bg-white';
      const lab = 'block text-[12.5px] font-semibold text-gray-600 mb-1.5';
      veil.innerHTML =
        '<form id="vg-form" class="bg-white rounded-3xl w-full max-w-[460px] p-6" style="transform:translateY(8px) scale(.98);transition:transform .22s cubic-bezier(.16,1,.3,1);box-shadow:0 24px 60px rgba(0,0,0,.22)">' +
          '<div class="flex items-center justify-between mb-4">' +
            '<h3 id="vg-mt" class="text-[19px] font-semibold text-gray-900">New appointment</h3>' +
            '<button type="button" id="vg-x" aria-label="Close" class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-400 hover:text-gray-900 hover:bg-gray-100">' +
              '<svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>' +
          '</div>' +
          '<input id="vg-title-in" placeholder="Add title" class="w-full border-0 border-b-2 border-gray-200 focus:border-gray-900 px-0 py-2 text-[18px] font-semibold text-gray-900 placeholder-gray-400 focus:outline-none mb-4">' +
          '<div class="grid grid-cols-3 gap-2.5 mb-3">' +
            '<div class="col-span-3 sm:col-span-1"><label class="' + lab + '">Date</label><input id="vg-date" type="date" required class="' + fld + '"></div>' +
            '<div><label class="' + lab + '">Start</label><input id="vg-start" type="time" step="300" required class="' + fld + '"></div>' +
            '<div><label class="' + lab + '">Length</label><select id="vg-len" class="' + fld + '">' +
              [15, 30, 45, 60, 90, 120].map(n => '<option value="' + n + '">' + (n < 60 ? n + ' min' : (n / 60) + ' hr' + (n > 60 ? 's' : '')) + '</option>').join('') + '</select></div>' +
          '</div>' +
          '<div class="grid grid-cols-2 gap-2.5 mb-3">' +
            '<div><label class="' + lab + '">Customer</label><input id="vg-name" placeholder="Name" class="' + fld + '"></div>' +
            '<div><label class="' + lab + '">Phone</label><input id="vg-phone" type="tel" placeholder="(555) 123-4567" class="' + fld + '"></div>' +
          '</div>' +
          '<label class="' + lab + '">Notes</label><textarea id="vg-notes" rows="3" class="' + fld + '" style="resize:vertical"></textarea>' +
          '<div id="vg-src" class="hidden mt-3 text-[12.5px] text-gray-500"></div>' +
          '<div id="vg-err" class="hidden mt-3 text-[13px] text-red-600"></div>' +
          '<div class="flex items-center gap-2 mt-5">' +
            '<button type="button" id="vg-del" class="hidden text-[13.5px] font-semibold text-gray-500 hover:text-black underline underline-offset-2">Delete</button>' +
            '<div class="ml-auto flex items-center gap-2">' +
              '<button type="button" id="vg-cancel" class="px-4 py-2.5 rounded-xl border border-gray-200 text-[14px] font-semibold text-gray-800 hover:bg-gray-50">Cancel</button>' +
              '<button type="submit" id="vg-save" class="btn-primary min-w-[96px] px-5 py-2.5 rounded-xl text-[14px] font-semibold">Save</button>' +
            '</div>' +
          '</div>' +
        '</form>';
      document.body.appendChild(veil);
      const form = $('vg-form');

      let weekStart = startOfWeek(new Date()), view = window.innerWidth < 640 ? 'list' : 'week', appts = [], hours = null, slot = 30, plan = 'none';
      let selectMode = false; const sel = new Set();          // VG_SELECT
      const CHK = (on, dark) => '<span class="absolute top-1 right-1 w-[18px] h-[18px] rounded-full flex items-center justify-center" style="' +
        (on ? 'background:' + (dark ? '#fff' : '#111') + ';color:' + (dark ? '#111' : '#fff')
            : 'border:2px solid ' + (dark ? 'rgba(255,255,255,.75)' : '#9ca3af') + ';background:transparent') + ';transition:all .15s ease">' +
        (on ? '<svg class="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>' : '') + '</span>';
      let uid = null, fs = null, db = null, editing = null;

      // jump to a week from History ("Open in Calendar")
      const hd = (location.hash.match(/date=(\\d{4}-\\d{2}-\\d{2})/) || [])[1];
      if (hd) { const [y, m, d] = hd.split('-').map(Number); weekStart = startOfWeek(new Date(y, m - 1, d)); }

      function range() {
        let lo = 8, hi = 18;
        if (hours) DAYS.forEach(k => { const h = hours[k]; if (h && !h.closed) {
          lo = Math.min(lo, parseInt(h.open, 10)); hi = Math.max(hi, Math.ceil(parseInt(h.close, 10) + (+(h.close.split(':')[1] || 0) > 0 ? 1 : 0)));
        } });
        appts.forEach(a => { if (a._s >= weekStart && a._s < new Date(weekStart.getTime() + 7 * 864e5)) {
          lo = Math.min(lo, a._s.getHours()); hi = Math.max(hi, Math.min(24, a._e.getHours() + (a._e.getMinutes() ? 1 : 0)));
        } });
        return [Math.max(0, lo - 1), Math.min(24, hi + 1)];
      }

      function render() {
        const days = [...Array(7)].map((_, i) => { const d = new Date(weekStart); d.setDate(d.getDate() + i); return d; });
        const last = days[6];
        const m1 = days[0].toLocaleDateString('en-US', { month: 'long' }), m2 = last.toLocaleDateString('en-US', { month: 'long' });
        $('vg-title').textContent = m1 === m2 ? m1 + ' ' + last.getFullYear()
          : days[0].toLocaleDateString('en-US', { month: 'short' }) + ' – ' + last.toLocaleDateString('en-US', { month: 'short' }) + ' ' + last.getFullYear();
        if (view === 'list') return renderList();

        const today = ymd(new Date());
        $('vg-head').innerHTML = '<div></div>' + days.map(d => {
          const isT = ymd(d) === today;
          return '<div class="py-2.5 text-center border-l border-gray-100">' +
            '<div class="text-[11px] font-semibold tracking-[.08em] ' + (isT ? 'text-gray-900' : 'text-gray-500') + '">' + d.toLocaleDateString('en-US', { weekday: 'short' }).toUpperCase() + '</div>' +
            '<div class="mx-auto mt-1 w-9 h-9 rounded-full flex items-center justify-center text-[19px] ' +
              (isT ? 'bg-black text-white font-semibold' : 'text-gray-900') + '">' + d.getDate() + '</div></div>';
        }).join('');

        const [lo, hi] = range();
        const total = (hi - lo) * H;
        let g = '<div class="relative" style="height:' + total + 'px">';
        for (let h = lo + 1; h < hi; h++) {
          const lbl = new Date(2000, 0, 1, h).toLocaleTimeString('en-US', { hour: 'numeric' });
          g += '<div class="absolute right-2 text-[11px] text-gray-400 -translate-y-1/2" style="top:' + ((h - lo) * H) + 'px">' + lbl + '</div>';
        }
        g += '</div>';
        days.forEach((d, i) => {
          const key = DAYS[d.getDay()], hrs = hours ? hours[key] : null;
          let shade = '';
          const block = (fromMin, toMin) => {
            const a = Math.max(fromMin, lo * 60), b = Math.min(toMin, hi * 60);
            if (b > a) shade += '<div class="absolute left-0 right-0 bg-gray-50" style="top:' + ((a - lo * 60) / 60 * H) + 'px;height:' + ((b - a) / 60 * H) + 'px"></div>';
          };
          if (hours) {
            if (!hrs || hrs.closed) block(0, 1440);
            else {
              const [oh, om] = hrs.open.split(':').map(Number), [ch, cm] = hrs.close.split(':').map(Number);
              block(0, oh * 60 + om); block(ch * 60 + cm, 1440);
            }
          }
          g += '<div class="vg-col relative border-l border-gray-100 cursor-pointer" data-day="' + ymd(d) + '" style="height:' + total + 'px;background-size:100% ' + H + 'px">' + shade;
          // events, side by side when they overlap
          const evs = appts.filter(a => ymd(a._s) === ymd(d)).sort((a, b) => a._s - b._s);
          const lanes = [];
          evs.forEach(a => { let l = lanes.findIndex(end => end <= a._s); if (l === -1) { l = lanes.length; lanes.push(a._e); } else lanes[l] = a._e; a._lane = l; });
          evs.forEach(a => {
            const top = ((a._s.getHours() * 60 + a._s.getMinutes()) - lo * 60) / 60 * H;
            const ht = Math.max(22, (a._e - a._s) / 3600000 * H - 2);
            const n = lanes.length, w = 100 / n;
            const ai = a.source === 'ai';
            g += '<div class="vg-ev absolute rounded-lg px-2 py-1 overflow-hidden cursor-pointer ' +
                (ai ? 'bg-black text-white' : 'bg-white text-gray-900 border border-gray-900') + '" data-id="' + a.id + '" ' +
                'style="' + (sel.has(a.id) ? 'box-shadow:0 0 0 2px #fff,0 0 0 4px #111;z-index:5;' : '') + 'top:' + (top + 1) + 'px;height:' + ht + 'px;left:calc(' + (a._lane * w) + '% + 2px);width:calc(' + w + '% - 4px)">' +
              (selectMode ? CHK(sel.has(a.id), ai) : '') +
              '<div class="text-[12px] font-semibold leading-tight truncate' + (selectMode ? ' pr-5' : '') + '">' + esc(a.title || 'Appointment') + '</div>' +
              (ht > 30 ? '<div class="text-[11px] leading-tight truncate ' + (ai ? 'text-white/70' : 'text-gray-500') + '">' + t12(a._s) + ' – ' + t12(a._e) + '</div>' : '') +
              (ht > 46 && a.customerName ? '<div class="text-[11px] leading-tight truncate ' + (ai ? 'text-white/70' : 'text-gray-500') + '">' + esc(a.customerName) + '</div>' : '') +
            '</div>';
          });
          g += '</div>';
        });
        $('vg-grid').innerHTML = g;
        $('vg-grid').dataset.lo = lo;
      }

      function renderList() {
        const now = new Date();
        const up = appts.filter(a => a._e >= now).sort((a, b) => a._s - b._s);
        if (!up.length) {
          $('vg-list').innerHTML = '<div class="rounded-2xl border border-gray-200 bg-white py-16 text-center">' +
            '<div class="text-[15px] font-medium text-gray-800">No upcoming appointments</div>' +
            '<div class="text-[13px] text-gray-400 mt-1">Bookings from Solana and ones you add show up here.</div></div>';
          return;
        }
        let html = '<div class="rounded-2xl border border-gray-200 bg-white divide-y divide-gray-100">', lastDay = '';
        up.forEach(a => {
          const day = ymd(a._s);
          if (day !== lastDay) {
            lastDay = day;
            html += '<div class="px-5 pt-4 pb-2 text-[12px] font-semibold uppercase tracking-[.08em] text-gray-500 bg-[#fafafa]">' +
              a._s.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' }) + '</div>';
          }
          html += '<div class="vg-row flex items-center gap-4 px-5 py-3.5 cursor-pointer hover:bg-gray-50 transition-colors' + (sel.has(a.id) ? ' bg-gray-50' : '') + '" data-id="' + a.id + '">' +
            (selectMode ? '<span class="relative w-[18px] h-[18px] flex-shrink-0">' + CHK(sel.has(a.id), false).replace('absolute top-1 right-1', 'absolute inset-0') + '</span>' : '') +
            '<div class="w-[110px] flex-shrink-0 text-[13.5px] font-semibold text-gray-900">' + t12(a._s) + '<div class="text-[12px] font-normal text-gray-400">' + t12(a._e) + '</div></div>' +
            '<div class="w-1 self-stretch rounded-full ' + (a.source === 'ai' ? 'bg-black' : 'bg-gray-300') + '"></div>' +
            '<div class="flex-1 min-w-0"><div class="text-[14.5px] font-semibold text-gray-900 truncate">' + esc(a.title || 'Appointment') + '</div>' +
            '<div class="text-[13px] text-gray-500 truncate">' + esc([a.customerName, a.customerPhone].filter(Boolean).join(' · ')) + '</div></div>' +
            (a.source === 'ai' ? '<span class="text-[10.5px] font-bold uppercase tracking-wide bg-black text-white rounded-full px-2 py-0.5">Solana</span>' : '') +
          '</div>';
        });
        $('vg-list').innerHTML = html + '</div>';
      }

      // ---------- toggle ----------
      const tg = $('vg-tg');
      function movePill(anim) {
        const b = tg.querySelector('[data-v="' + view + '"]'), p = $('vg-pill');
        if (!anim) p.style.transition = 'none';
        p.style.width = b.offsetWidth + 'px'; p.style.transform = 'translateX(' + (b.offsetLeft - 4) + 'px)';
        if (!anim) { p.offsetWidth; p.style.transition = 'transform .22s cubic-bezier(.4,0,.2,1), width .22s cubic-bezier(.4,0,.2,1)'; }
        tg.querySelectorAll('.vg-v').forEach(x => { x.style.color = x.dataset.v === view ? '#111827' : '#6b7280'; });
      }
      function setView(v) {
        view = v; movePill(true);
        const show = $(v === 'week' ? 'vg-week' : 'vg-list'), hide = $(v === 'week' ? 'vg-list' : 'vg-week');
        hide.classList.add('hidden'); show.style.opacity = '0'; show.classList.remove('hidden');
        ['vg-prev', 'vg-next'].forEach(id => { $(id).style.visibility = v === 'week' ? 'visible' : 'hidden'; });
        render(); requestAnimationFrame(() => { show.style.opacity = '1'; });
      }
      tg.querySelectorAll('.vg-v').forEach(b => b.addEventListener('click', () => setView(b.dataset.v)));
      if (view === 'list') setTimeout(() => setView('list'), 0);
      requestAnimationFrame(() => movePill(false));
      window.addEventListener('resize', () => movePill(false));
      const fadeWeek = (fn) => { const w = $('vg-week'); w.style.opacity = '0'; setTimeout(() => { fn(); render(); w.style.opacity = '1'; }, 120); };
      $('vg-prev').addEventListener('click', () => fadeWeek(() => weekStart.setDate(weekStart.getDate() - 7)));
      $('vg-next').addEventListener('click', () => fadeWeek(() => weekStart.setDate(weekStart.getDate() + 7)));
      $('vg-today').addEventListener('click', () => fadeWeek(() => { weekStart = startOfWeek(new Date()); }));
      setInterval(() => { if (view === 'week') render(); }, 60000);   // keep the "now" line moving

      // ---------- open / save ----------
      function openModal(a, start) {
        editing = a || null;
        $('vg-mt').textContent = a ? 'Edit appointment' : 'New appointment';
        const s = a ? a._s : start, e = a ? a._e : new Date(start.getTime() + slot * 60000);
        $('vg-title-in').value = a ? (a.title || '') : '';
        $('vg-date').value = ymd(s); $('vg-start').value = hm(s);
        const len = Math.round((e - s) / 60000);
        const sel = $('vg-len');
        if (![...sel.options].some(o => +o.value === len)) sel.insertAdjacentHTML('beforeend', '<option value="' + len + '">' + len + ' min</option>');
        sel.value = String(len);
        $('vg-name').value = a ? (a.customerName || '') : ''; $('vg-phone').value = a ? (a.customerPhone || '') : '';
        $('vg-notes').value = a ? (a.notes || '') : '';
        $('vg-del').classList.toggle('hidden', !a);
        const src = $('vg-src');
        if (a && a.source === 'ai') {
          src.innerHTML = 'Booked by Solana on a call' + (a.callId ? ' · <a href="history.html#call=' + esc(a.callId) + '" class="font-semibold text-gray-900 underline underline-offset-2">View call</a>' : '');
          src.classList.remove('hidden');
        } else src.classList.add('hidden');
        $('vg-err').classList.add('hidden');
        veil.style.opacity = '1'; veil.style.pointerEvents = 'auto';
        requestAnimationFrame(() => { form.style.transform = 'none'; });
        setTimeout(() => $('vg-title-in').focus(), 60);
      }
      function closeModal() {
        veil.style.opacity = '0'; veil.style.pointerEvents = 'none';
        form.style.transform = 'translateY(8px) scale(.98)';
        editing = null;
      }
      $('vg-x').addEventListener('click', closeModal);
      $('vg-cancel').addEventListener('click', closeModal);
      veil.addEventListener('mousedown', (e) => { if (e.target === veil) closeModal(); });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && veil.style.pointerEvents === 'auto') closeModal(); });

      $('vg-new').addEventListener('click', () => {
        const s = new Date(); s.setMinutes(Math.ceil(s.getMinutes() / 30) * 30, 0, 0); s.setHours(s.getHours() + 1);
        openModal(null, s);
      });
      $('vg-grid').addEventListener('click', (e) => {
        const ev = e.target.closest('.vg-ev');
        if (ev && !selectMode && (e.shiftKey || e.ctrlKey || e.metaKey)) { selectMode = true; return toggleSel(ev.dataset.id); }
        if (selectMode) { if (ev) toggleSel(ev.dataset.id); return; }
        if (ev) { const a = appts.find(x => x.id === ev.dataset.id); if (a) openModal(a); return; }
        const col = e.target.closest('.vg-col');
        if (!col) return;
        const r = col.getBoundingClientRect();
        const lo = +($('vg-grid').dataset.lo || 0);
        let mins = lo * 60 + Math.floor(((e.clientY - r.top) / H * 60) / slot) * slot;
        const [y, m, d] = col.dataset.day.split('-').map(Number);
        openModal(null, new Date(y, m - 1, d, Math.floor(mins / 60), mins % 60));
      });
      $('vg-list').addEventListener('click', (e) => {
        const row = e.target.closest('.vg-row'); if (!row) return;
        if (selectMode) return toggleSel(row.dataset.id);
        const a = appts.find(x => x.id === row.dataset.id); if (a) openModal(a);
      });

      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const err = $('vg-err');
        if (!uid || !fs) { err.textContent = 'Please sign in again.'; err.classList.remove('hidden'); return; }
        const [y, m, d] = $('vg-date').value.split('-').map(Number), [hh, mm] = $('vg-start').value.split(':').map(Number);
        if (!y || isNaN(hh)) { err.textContent = 'Pick a date and start time.'; err.classList.remove('hidden'); return; }
        const s = new Date(y, m - 1, d, hh, mm), en = new Date(s.getTime() + (+$('vg-len').value || slot) * 60000);
        const data = {
          title: $('vg-title-in').value.trim() || 'Appointment',
          customerName: $('vg-name').value.trim(), customerPhone: $('vg-phone').value.trim(),
          notes: $('vg-notes').value.trim(),
          start: fs.Timestamp.fromDate(s), end: fs.Timestamp.fromDate(en)
        };
        const btn = $('vg-save'); btn.disabled = true; btn.textContent = 'Saving…';
        try {
          if (editing) await fs.updateDoc(fs.doc(db, 'users', uid, 'appointments', editing.id), data);
          else await fs.addDoc(fs.collection(db, 'users', uid, 'appointments'), Object.assign(data, { source: 'manual', createdAt: fs.serverTimestamp() }));
          closeModal();
        } catch (ex) { err.textContent = 'Could not save: ' + ex.message; err.classList.remove('hidden'); }
        btn.disabled = false; btn.textContent = 'Save';
      });
      // ---------- Google Calendar import file ----------
      const p2 = (n) => String(n).padStart(2, '0');
      const csvDate = (d) => p2(d.getMonth() + 1) + '/' + p2(d.getDate()) + '/' + d.getFullYear();
      const csvTime = (d) => { let h = d.getHours(); const ap = h >= 12 ? 'PM' : 'AM'; h = h % 12 || 12; return p2(h) + ':' + p2(d.getMinutes()) + ' ' + ap; };
      const CRLF = String.fromCharCode(13, 10), LF = String.fromCharCode(10), CR = String.fromCharCode(13);
      const cq = (v) => '"' + String(v == null ? '' : v).split(CR).join(' ').split(LF).join(' ').split('"').join('""') + '"';
      function buildCsv(list) {
        const rows = [['Subject', 'Start Date', 'Start Time', 'End Date', 'End Time', 'All Day Event', 'Description', 'Location', 'Private']];
        list.forEach(a => {
          const desc = [a.customerName && ('Customer: ' + a.customerName), a.customerPhone && ('Phone: ' + a.customerPhone),
            a.notes && ('Notes: ' + a.notes), a.source === 'ai' ? 'Booked by Solana (Vocallus)' : 'Added in Vocallus'].filter(Boolean).join(' | ');
          rows.push([(a.title || 'Appointment') + (a.customerName ? ' - ' + a.customerName : ''),
            csvDate(a._s), csvTime(a._s), csvDate(a._e), csvTime(a._e), 'False', desc, '', 'True']);
        });
        return rows.map(r => r.map(cq).join(',')).join(CRLF) + CRLF;
      }
      // In-page popup: download the CSV + step-by-step import instructions (VG_IMPORT_MODAL)
      const iv = document.createElement('div');
      iv.className = 'fixed inset-0 z-[92] bg-black/40 flex items-center justify-center p-4';
      iv.style.cssText += ';opacity:0;pointer-events:none;transition:opacity .2s ease';
      const STEP = (n, html) => '<li class="flex gap-3"><span class="w-6 h-6 rounded-full bg-gray-900 text-white text-[12px] font-bold flex items-center justify-center flex-shrink-0 mt-[1px]">' + n + '</span><span class="text-[14px] text-gray-700 leading-[1.55]">' + html + '</span></li>';
      iv.innerHTML =
        '<div id="vg-ic" class="bg-white rounded-3xl w-full max-w-[520px] max-h-[90vh] overflow-y-auto p-7" style="transform:translateY(10px) scale(.98);transition:transform .26s cubic-bezier(.16,1,.3,1);box-shadow:0 24px 60px rgba(0,0,0,.22)">' +
          '<div class="flex items-start justify-between gap-4">' +
            '<div><div class="text-[12px] font-semibold uppercase tracking-wide text-gray-400">Google Calendar</div>' +
            '<h3 class="text-[21px] font-semibold text-gray-900 mt-0.5">Import your appointments</h3>' +
            '<p id="vg-icount" class="text-[14px] text-gray-500 mt-1"></p></div>' +
            '<button id="vg-ix" aria-label="Close" class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-400 hover:text-gray-900 hover:bg-gray-100 transition-colors flex-shrink-0">' +
              '<svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>' +
          '</div>' +
          '<div id="vg-ipre" class="mt-4 rounded-2xl border border-gray-100 bg-gray-50 divide-y divide-gray-100 text-[13px]"></div>' +
          '<div class="flex flex-wrap gap-2 mt-5">' +
            '<button id="vg-icsv" class="btn-primary inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-[14px] font-semibold">' +
              '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>Download CSV</button>' +
            '<a id="vg-igo" href="https://calendar.google.com/calendar/r/settings/export" target="_blank" rel="noopener" class="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-gray-200 text-[14px] font-semibold text-gray-900 hover:bg-gray-50 transition-colors">' +
              'Open Google Calendar<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17L17 7M8 7h9v9"/></svg></a>' +
          '</div>' +
          '<div id="vg-idone" class="text-[13px] font-semibold text-green-700" style="max-height:0;opacity:0;overflow:hidden;transition:max-height .25s ease, opacity .25s ease, margin .25s ease"></div>' +
          '<div class="text-[13px] font-semibold text-gray-900 mt-6 mb-3">How to import</div>' +
          '<ol class="space-y-3">' +
            STEP(1, 'Click <b>Download CSV</b>. It saves <b>vocallus-appointments.csv</b> to your Downloads.') +
            STEP(2, 'Click <b>Open Google Calendar</b>. It opens the <b>Import &amp; export</b> settings in a new tab.') +
            STEP(3, 'Under <b>Import</b>, click <b>Select file from your computer</b> and pick <b>vocallus-appointments.csv</b>.') +
            STEP(4, 'Choose the calendar to add them to, then click <b>Import</b>. Done!') +
          '</ol>' +
          '<p class="text-[12.5px] text-gray-400 mt-5 leading-[1.5]">This adds a copy of these appointments. Importing the same file twice makes duplicates, so next time only import new bookings. Import works on a computer, not the Google Calendar phone app.</p>' +
        '</div>';
      document.body.appendChild(iv);
      const ic = $('vg-ic');
      let impList = [];
      const upcoming = () => { const t = new Date(); t.setHours(0, 0, 0, 0); return appts.filter(a => a._e && a._e >= t).sort((a, b) => a._s - b._s); };
      function openImport() {
        impList = upcoming();
        const n = impList.length;
        $('vg-icount').textContent = n ? n + ' upcoming appointment' + (n === 1 ? '' : 's') + ' ready to add.' : 'No upcoming appointments yet.';
        $('vg-ipre').innerHTML = n ? impList.slice(0, 4).map(a =>
            '<div class="flex items-center gap-3 px-4 py-2.5"><span class="w-[118px] flex-shrink-0 font-semibold text-gray-900">' +
              a._s.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }) + '</span>' +
            '<span class="text-gray-500 w-[64px] flex-shrink-0">' + t12(a._s) + '</span>' +
            '<span class="truncate text-gray-700">' + esc(a.title || 'Appointment') + (a.customerName ? ' · ' + esc(a.customerName) : '') + '</span></div>').join('') +
            (n > 4 ? '<div class="px-4 py-2 text-gray-400">+ ' + (n - 4) + ' more</div>' : '')
          : '<div class="px-4 py-6 text-center text-gray-400">Bookings from Solana and ones you add will show here.</div>';
        $('vg-icsv').disabled = !n; $('vg-icsv').style.opacity = n ? '1' : '.45';
        const d = $('vg-idone'); d.style.maxHeight = '0'; d.style.opacity = '0'; d.style.marginTop = '0';
        iv.style.opacity = '1'; iv.style.pointerEvents = 'auto';
        requestAnimationFrame(() => { ic.style.transform = 'none'; });
      }
      function closeImport() {
        iv.style.opacity = '0'; iv.style.pointerEvents = 'none';
        ic.style.transform = 'translateY(10px) scale(.98)';
      }
      $('vg-imp').addEventListener('click', openImport);
      $('vg-ix').addEventListener('click', closeImport);
      iv.addEventListener('mousedown', (e) => { if (e.target === iv) closeImport(); });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && iv.style.pointerEvents === 'auto') closeImport(); });
      $('vg-icsv').addEventListener('click', () => {
        if (!impList.length) return;
        const a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob([buildCsv(impList)], { type: 'text/csv' }));
        a.download = 'vocallus-appointments.csv';
        a.click();          // not added to the page, so the app's link router never sees it
        setTimeout(() => URL.revokeObjectURL(a.href), 5000);
        const d = $('vg-idone');
        d.innerHTML = '✓ Downloaded vocallus-appointments.csv. Now click <b>Open Google Calendar</b>.';
        d.style.maxHeight = '60px'; d.style.opacity = '1'; d.style.marginTop = '12px';
      });

      // ---------- "Solana just booked" toast ----------
      const toast = document.createElement('div');
      toast.className = 'fixed right-5 bottom-5 z-[80] w-[320px] rounded-2xl bg-black text-white p-4';
      toast.style.cssText += ';opacity:0;transform:translateY(12px);pointer-events:none;transition:opacity .25s ease, transform .3s cubic-bezier(.16,1,.3,1);box-shadow:0 18px 50px rgba(0,0,0,.3)';
      document.body.appendChild(toast);
      let toastT = null;
      function flash(id) {
        const el = document.querySelector('.vg-ev[data-id="' + id + '"], .vg-row[data-id="' + id + '"]');
        if (!el) return;
        el.scrollIntoView({ block: 'center', behavior: 'smooth' });
        try { el.animate([{ boxShadow: '0 0 0 0 rgba(0,0,0,.55)' }, { boxShadow: '0 0 0 12px rgba(0,0,0,0)' }], { duration: 900, iterations: 3 }); } catch (e) {}
      }
      function newBooking(a) {
        toast.innerHTML = '<div class="text-[11px] font-bold uppercase tracking-wider text-white/60">New booking from Solana</div>' +
          '<div class="text-[15px] font-semibold mt-1 truncate">' + esc(a.title || 'Appointment') + (a.customerName ? ' · ' + esc(a.customerName) : '') + '</div>' +
          '<div class="text-[13px] text-white/70 mt-0.5">' + a._s.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }) + ', ' + t12(a._s) + '</div>' +
          '<div class="flex gap-2 mt-3"><button data-t="show" class="px-3 py-1.5 rounded-lg bg-white text-black text-[12.5px] font-semibold">Show</button>' +
          '<button data-t="x" class="px-3 py-1.5 rounded-lg text-white/70 hover:text-white text-[12.5px] font-semibold">Dismiss</button></div>';
        toast.style.opacity = '1'; toast.style.transform = 'none'; toast.style.pointerEvents = 'auto';
        clearTimeout(toastT); toastT = setTimeout(hideToast, 9000);
        toast.onclick = (e) => {
          const t = e.target.closest('[data-t]'); if (!t) return;
          hideToast();
          if (t.dataset.t === 'show') {
            weekStart = startOfWeek(a._s);
            if (view !== 'week') setView('week'); else render();
            setTimeout(() => flash(a.id), 80);
          }
        };
      }
      function hideToast() { toast.style.opacity = '0'; toast.style.transform = 'translateY(12px)'; toast.style.pointerEvents = 'none'; }
      document.addEventListener('visibilitychange', () => { if (!document.hidden) render(); });

      // ---------- Select many: bar + bulk delete / edit ----------
      const bar = document.createElement('div');
      bar.className = 'fixed left-1/2 bottom-6 z-[85] flex items-center gap-1 rounded-2xl bg-black text-white pl-5 pr-2 py-2';
      bar.style.cssText += ';transform:translate(-50%,24px);opacity:0;pointer-events:none;transition:transform .28s cubic-bezier(.16,1,.3,1), opacity .2s ease;box-shadow:0 18px 50px rgba(0,0,0,.3)';
      const BB = 'px-3.5 py-2 rounded-xl text-[13.5px] font-semibold transition-colors';
      bar.innerHTML =
        '<span id="vg-scount" class="text-[13.5px] font-semibold mr-3 whitespace-nowrap">0 selected</span>' +
        '<button id="vg-sall" class="' + BB + ' text-white/80 hover:text-white hover:bg-white/10">Select all</button>' +
        '<button id="vg-sedit" class="' + BB + ' text-white/80 hover:text-white hover:bg-white/10">Edit</button>' +
        '<button id="vg-sdel" class="' + BB + ' text-red-300 hover:text-white hover:bg-red-600">Delete</button>' +
        '<button id="vg-sdone" aria-label="Done" class="ml-1 w-9 h-9 rounded-xl flex items-center justify-center text-white/70 hover:text-white hover:bg-white/10 transition-colors">' +
          '<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>';
      document.body.appendChild(bar);
      function syncBar() {
        $('vg-scount').textContent = sel.size + ' selected';
        ['vg-sedit', 'vg-sdel'].forEach(id => { $(id).disabled = !sel.size; $(id).style.opacity = sel.size ? '1' : '.4'; });
        bar.style.transform = selectMode ? 'translate(-50%,0)' : 'translate(-50%,24px)';
        bar.style.opacity = selectMode ? '1' : '0'; bar.style.pointerEvents = selectMode ? 'auto' : 'none';
        $('vg-sel-t').textContent = selectMode ? 'Done' : 'Select';
        $('vg-sel').style.background = selectMode ? '#111' : ''; $('vg-sel').style.color = selectMode ? '#fff' : '';
      }
      function setSelect(on) { selectMode = on; if (!on) sel.clear(); syncBar(); render(); }
      function toggleSel(id) { sel.has(id) ? sel.delete(id) : sel.add(id); syncBar(); render(); }
      const inView = () => {
        if (view === 'list') { const now = new Date(); return appts.filter(a => a._e >= now); }
        const end = new Date(weekStart.getTime() + 7 * 864e5);
        return appts.filter(a => a._s >= weekStart && a._s < end);
      };
      $('vg-sel').addEventListener('click', () => setSelect(!selectMode));
      $('vg-sdone').addEventListener('click', () => setSelect(false));
      $('vg-sall').addEventListener('click', () => {
        const ids = inView().map(a => a.id), all = ids.length && ids.every(id => sel.has(id));
        ids.forEach(id => all ? sel.delete(id) : sel.add(id)); syncBar(); render();
      });
      document.addEventListener('keydown', (e) => {
        if (!selectMode || veil.style.pointerEvents === 'auto' || bv.style.pointerEvents === 'auto') return;
        if (/INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '')) return;
        if (e.key === 'Escape') setSelect(false);
        if ((e.key === 'Delete' || e.key === 'Backspace') && sel.size) { e.preventDefault(); openBulk('delete'); }
      });

      // bulk popup (delete confirm / edit / AI organize)
      const bv = document.createElement('div');
      bv.className = 'fixed inset-0 z-[92] bg-black/40 flex items-center justify-center p-4';
      bv.style.cssText += ';opacity:0;pointer-events:none;transition:opacity .2s ease';
      bv.innerHTML = '<div id="vg-bc" class="bg-white rounded-3xl w-full max-w-[460px] p-7" style="transform:translateY(10px) scale(.98);transition:transform .26s cubic-bezier(.16,1,.3,1);box-shadow:0 24px 60px rgba(0,0,0,.22)"></div>';
      document.body.appendChild(bv);
      const bc = $('vg-bc');
      let bBusy = false;
      function showBulk() { bv.style.opacity = '1'; bv.style.pointerEvents = 'auto'; requestAnimationFrame(() => { bc.style.transform = 'none'; }); }
      function closeBulk() { if (bBusy) return; try { document.activeElement && document.activeElement.blur(); } catch (e) {} bv.style.opacity = '0'; bv.style.pointerEvents = 'none'; bc.style.transform = 'translateY(10px) scale(.98)'; }
      bv.addEventListener('mousedown', (e) => { if (e.target === bv) closeBulk(); });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && bv.style.pointerEvents === 'auto') { e.stopPropagation(); closeBulk(); } }, true);
      const SPIN2 = '<svg class="w-4 h-4" style="animation:vgSpin .8s linear infinite" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>';
      if (!document.getElementById('vg-spin-css')) { const st = document.createElement('style'); st.id = 'vg-spin-css'; st.textContent = '@keyframes vgSpin{to{transform:rotate(360deg)}} @keyframes voChip{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}'; document.head.appendChild(st); }
      const fld2 = 'w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[14px] text-gray-900 focus:outline-none focus:border-gray-900 bg-white';
      const lab2 = 'block text-[12.5px] font-semibold text-gray-600 mb-1.5';
      const BTN_ROW = (goLabel, red) =>
        '<div id="vg-berr" class="hidden mt-3 text-[13px] text-red-600"></div>' +
        '<div class="flex items-center justify-end gap-2 mt-6">' +
          '<button id="vg-bno" class="px-4 py-2.5 rounded-xl border border-gray-200 text-[14px] font-semibold text-gray-800 hover:bg-gray-50 transition-colors">Cancel</button>' +
          '<button id="vg-bgo" class="min-w-[130px] px-5 py-2.5 rounded-xl text-[14px] font-semibold text-white transition-colors" style="background:' + (red ? '#dc2626' : '#111') + '">' + goLabel + '</button></div>';
      async function runBulk(label, work) {
        const go = $('vg-bgo'), err = $('vg-berr');
        if (bBusy) return;
        bBusy = true; go.disabled = true; err.classList.add('hidden');
        go.innerHTML = '<span class="inline-flex items-center gap-2">' + SPIN2 + label + '</span>';
        try { await work(); bBusy = false; closeBulk(); setSelect(false); }
        catch (ex) { bBusy = false; go.disabled = false; go.textContent = 'Try again'; err.textContent = 'Could not save: ' + ex.message; err.classList.remove('hidden'); }
      }
      function openBulk(kind) {
        const ids = [...sel].filter(id => appts.some(a => a.id === id));
        if (!ids.length) return;
        const n = ids.length, word = n + ' appointment' + (n === 1 ? '' : 's');
        if (kind === 'delete') {
          bc.innerHTML = '<h3 class="text-[20px] font-semibold text-gray-900">Delete ' + word + '?</h3>' +
            '<p class="text-[14px] text-gray-500 mt-2 leading-[1.6]">They are removed from your calendar and Solana can book those times again. This can’t be undone.</p>' + BTN_ROW('Delete', true);
          $('vg-bgo').onclick = () => runBulk('Deleting…', () => Promise.all(ids.map(id => fs.deleteDoc(fs.doc(db, 'users', uid, 'appointments', id)))));
        } else {
          bc.innerHTML = '<h3 class="text-[20px] font-semibold text-gray-900">Edit ' + word + '</h3>' +
            '<p class="text-[13.5px] text-gray-500 mt-1 mb-5">Only the fields you change are updated.</p>' +
            '<label class="' + lab2 + '">Title</label><input id="vg-btitle" placeholder="Keep current titles" class="' + fld2 + ' mb-3">' +
            '<div class="grid grid-cols-2 gap-2.5">' +
              '<div><label class="' + lab2 + '">Length</label><select id="vg-blen" class="' + fld2 + '"><option value="">Keep</option>' +
                [15, 30, 45, 60, 90, 120].map(m => '<option value="' + m + '">' + (m < 60 ? m + ' min' : (m / 60) + ' hr' + (m > 60 ? 's' : '')) + '</option>').join('') + '</select></div>' +
              '<div><label class="' + lab2 + '">Move</label><select id="vg-bmove" class="' + fld2 + '"><option value="0">Keep</option>' +
                '<option value="-10080">1 week earlier</option><option value="-1440">1 day earlier</option><option value="-60">1 hour earlier</option>' +
                '<option value="60">1 hour later</option><option value="1440">1 day later</option><option value="10080">1 week later</option></select></div>' +
            '</div>' + BTN_ROW('Save changes', false);
          $('vg-bgo').onclick = () => runBulk('Saving…', () => Promise.all(ids.map(id => {
            const a = appts.find(x => x.id === id);
            const mv = (+$('vg-bmove').value || 0) * 60000, len = +$('vg-blen').value, title = $('vg-btitle').value.trim();
            const s0 = new Date(a._s.getTime() + mv), e0 = len ? new Date(s0.getTime() + len * 60000) : new Date(a._e.getTime() + mv);
            const upd = {};
            if (title) upd.title = title;
            if (mv || len) { upd.start = fs.Timestamp.fromDate(s0); upd.end = fs.Timestamp.fromDate(e0); }
            return Object.keys(upd).length ? fs.updateDoc(fs.doc(db, 'users', uid, 'appointments', id), upd) : null;
          })));
        }
        $('vg-bno').onclick = closeBulk;
        showBulk();
      }
      $('vg-sdel').addEventListener('click', () => openBulk('delete'));
      $('vg-sedit').addEventListener('click', () => openBulk('edit'));

      // ---------- Organize (Max): fix double bookings, out-of-hours and duplicates (VG_ORGANIZE) ----------
      const SPARK_ICON = '<svg class="w-5 h-5" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2l1.9 5.6L19.5 9.5l-5.6 1.9L12 17l-1.9-5.6L4.5 9.5l5.6-1.9z"/><path d="M19 14l.9 2.6 2.6.9-2.6.9L19 21l-.9-2.6-2.6-.9 2.6-.9z" opacity=".7"/></svg>';
      const dayHours = (d) => {
        const h = hours ? hours[DAYS[d.getDay()]] : { open: '09:00', close: '17:00' };
        if (!h || h.closed) return null;
        const [oh, om] = String(h.open).split(':').map(Number), [ch, cm] = String(h.close).split(':').map(Number);
        return [oh * 60 + om, ch * 60 + cm];
      };
      const minsOf = (d) => d.getHours() * 60 + d.getMinutes();
      const overlaps = (s, e, list) => list.some(b => s < b._e2 && e > b._s2);
      // Next open time: later the same day first, then earlier that day, then the following days.
      function findSlot(fromDay, dur, others, earliest) {
        const step = Math.min(slot || 30, 30);
        const tryDay = (d, from) => {
          const hr = dayHours(d); if (!hr) return null;
          for (let t = Math.max(hr[0], from); t + dur <= hr[1]; t += step) {
            const s = new Date(d); s.setHours(0, 0, 0, 0); s.setMinutes(t);
            if (s < earliest) continue;
            if (!overlaps(s, new Date(s.getTime() + dur * 60000), others)) return s;
          }
          return null;
        };
        const day0 = new Date(fromDay);
        const hr0 = dayHours(day0);
        const after = hr0 ? Math.ceil((minsOf(day0) - hr0[0]) / step) * step + hr0[0] : 0;
        let s = tryDay(day0, after) || tryDay(day0, 0);
        for (let k = 1; !s && k < 14; k++) { const d = new Date(fromDay); d.setDate(d.getDate() + k); s = tryDay(d, 0); }
        return s;
      }
      function planOrganize() {
        const now = new Date(), earliest = new Date(now.getTime() + 30 * 60000), horizon = new Date(now.getTime() + 21 * 864e5);
        const list = appts.filter(a => a._s >= now && a._s < horizon).sort((a, b) => a._s - b._s)
          .map(a => Object.assign({}, a, { _s2: a._s, _e2: a._e }));
        const kept = [], fixes = [];
        list.forEach((a, i) => {
          const dur = Math.max(5, Math.round((a._e - a._s) / 60000));
          const dup = kept.find(k => +k._s2 === +a._s && (k.title || '') === (a.title || '') && (k.customerName || '') === (a.customerName || ''));
          if (dup) { fixes.push({ kind: 'delete', a, why: 'Duplicate' }); return; }
          const hr = dayHours(a._s);
          const outside = !hr || minsOf(a._s) < hr[0] || minsOf(a._s) + dur > hr[1];
          const clash = overlaps(a._s, a._e, kept);
          if (!outside && !clash) { kept.push(a); return; }
          const others = kept.concat(list.slice(i + 1).filter(x => !fixes.some(f => f.a.id === x.id)));
          const s = findSlot(a._s, dur, others, earliest);
          if (!s) { fixes.push({ kind: 'none', a, why: outside ? 'Outside your hours' : 'Double-booked' }); kept.push(a); return; }
          const moved = Object.assign({}, a, { _s2: s, _e2: new Date(s.getTime() + dur * 60000) });
          fixes.push({ kind: 'move', a, to: moved._s2, end: moved._e2, why: outside ? (hr ? 'Outside your hours' : 'Closed that day') : 'Double-booked' });
          kept.push(moved);
        });
        return fixes;
      }
      const when = (d) => d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }) + ', ' + t12(d);
      $('vg-ai').addEventListener('click', () => {
        if (plan !== 'max') {
          bc.innerHTML =
            '<div class="w-11 h-11 rounded-2xl bg-black text-white flex items-center justify-center mb-4">' + SPARK_ICON + '</div>' +
            '<div class="inline-flex items-center rounded-full bg-black text-white px-2 py-[2px] text-[10.5px] font-bold uppercase tracking-wider mb-2">Max</div>' +
            '<h3 class="text-[20px] font-semibold text-gray-900">Organize is a Max feature</h3>' +
            '<p class="text-[14px] text-gray-500 mt-2 leading-[1.6]">Organize tidies your calendar in one click: it finds double bookings, appointments outside your hours and duplicates, and moves them to the next open time. Upgrade to Max to use it.</p>' +
            '<div class="flex items-center justify-end gap-2 mt-6">' +
              '<button id="vg-bno" class="px-4 py-2.5 rounded-xl border border-gray-200 text-[14px] font-semibold text-gray-800 hover:bg-gray-50 transition-colors">Not now</button>' +
              '<a href="pricing.html?back=calendar" class="btn-primary px-5 py-2.5 rounded-xl text-[14px] font-semibold">Upgrade to Max</a>' +
            '</div>';
          $('vg-bno').onclick = closeBulk;
          return showBulk();
        }
        const fixes = planOrganize(), doable = fixes.filter(f => f.kind !== 'none');
        const head = '<div class="w-11 h-11 rounded-2xl bg-black text-white flex items-center justify-center mb-4">' + SPARK_ICON + '</div>';
        if (!fixes.length) {
          bc.innerHTML = head + '<h3 class="text-[20px] font-semibold text-gray-900">All organized</h3>' +
            '<p class="text-[14px] text-gray-500 mt-2 leading-[1.6]">No double bookings, nothing outside your hours and no duplicates in the next 3 weeks.</p>' +
            '<div class="flex justify-end mt-6"><button id="vg-bno" class="btn-primary px-5 py-2.5 rounded-xl text-[14px] font-semibold">Done</button></div>';
          $('vg-bno').onclick = closeBulk;
          return showBulk();
        }
        bc.innerHTML = head +
          '<h3 class="text-[20px] font-semibold text-gray-900">Organize your calendar</h3>' +
          '<p class="text-[14px] text-gray-500 mt-1.5">' + fixes.length + ' thing' + (fixes.length === 1 ? '' : 's') + ' to tidy in the next 3 weeks. Untick anything you want to keep.</p>' +
          '<div class="mt-4 max-h-[46vh] overflow-y-auto rounded-2xl border border-gray-100 divide-y divide-gray-100">' +
          fixes.map((f, i) =>
            '<label class="flex items-start gap-3 px-4 py-3 ' + (f.kind === 'none' ? 'opacity-60' : 'cursor-pointer hover:bg-gray-50') + ' transition-colors" style="animation:voChip .25s ease both;animation-delay:' + (i * 35) + 'ms">' +
              '<input type="checkbox" data-i="' + i + '" class="vg-ofix mt-1 w-4 h-4 accent-black"' + (f.kind === 'none' ? ' disabled' : ' checked') + '>' +
              '<div class="min-w-0 flex-1"><div class="text-[14px] font-semibold text-gray-900 truncate">' + esc(f.a.title || 'Appointment') + (f.a.customerName ? ' · ' + esc(f.a.customerName) : '') + '</div>' +
              '<div class="text-[13px] text-gray-500 mt-0.5">' +
                (f.kind === 'move' ? when(f.a._s) + ' <span class="text-gray-400">→</span> <b class="text-gray-900">' + when(f.to) + '</b>'
                  : f.kind === 'delete' ? 'Remove duplicate at ' + when(f.a._s) : when(f.a._s) + ' · no open time found, move it yourself') + '</div></div>' +
              '<span class="text-[11px] font-semibold uppercase tracking-wide rounded-full px-2 py-0.5 flex-shrink-0 ' + (f.kind === 'delete' ? 'bg-gray-100 text-gray-600' : 'bg-black text-white') + '">' + f.why + '</span>' +
            '</label>').join('') +
          '</div>' +
          '<p class="text-[12.5px] text-gray-400 mt-3">Let customers know if their time changes.</p>' +
          BTN_ROW(doable.length ? 'Apply' : 'Done', false);
        $('vg-bno').onclick = closeBulk;
        $('vg-bgo').onclick = () => {
          const picked = [...bc.querySelectorAll('.vg-ofix:checked')].map(x => fixes[+x.dataset.i]);
          if (!picked.length) return closeBulk();
          runBulk('Organizing…', () => Promise.all(picked.map(f => f.kind === 'delete'
            ? fs.deleteDoc(fs.doc(db, 'users', uid, 'appointments', f.a.id))
            : fs.updateDoc(fs.doc(db, 'users', uid, 'appointments', f.a.id), { start: fs.Timestamp.fromDate(f.to), end: fs.Timestamp.fromDate(f.end) }))));
        };
        showBulk();
      });

      $('vg-del').addEventListener('click', async () => {
        if (!editing || !confirm('Delete this appointment?')) return;
        try { await fs.deleteDoc(fs.doc(db, 'users', uid, 'appointments', editing.id)); closeModal(); }
        catch (ex) { const err = $('vg-err'); err.textContent = 'Could not delete: ' + ex.message; err.classList.remove('hidden'); }
      });

      render();
      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        db = fs.getFirestore(app);
        onAuthStateChanged(getAuth(app), (user) => {
          if (!user) return;
          uid = user.uid;
          fs.onSnapshot(fs.doc(db, 'users', uid), (s) => {
            const d = s.exists() ? s.data() : {};
            hours = d.hours || null; slot = Number(d.appointmentLength) || 30; plan = d.plan || 'none'; render();
          }, () => {});
          let scrolled = false, firstLoad = true, unsub = null;
          const subscribe = () => {
            if (unsub) { try { unsub(); } catch (e) {} }
            unsub = fs.onSnapshot(fs.collection(db, 'users', uid, 'appointments'), (s) => {
              appts = s.docs.map(x => { const a = Object.assign({ id: x.id }, x.data()); a._s = toDate(a.start); a._e = toDate(a.end) || (a._s ? new Date(a._s.getTime() + slot * 60000) : null); return a; })
                .filter(a => a._s && !isNaN(a._s));
              const fresh = (firstLoad || s.metadata.fromCache) ? [] : s.docChanges()
                .filter(c => c.type === 'added' && !c.doc.metadata.hasPendingWrites)
                .map(c => appts.find(a => a.id === c.doc.id))
                .filter(a => a && a.source === 'ai' && (!a.createdAt || toDate(a.createdAt) > new Date(Date.now() - 180000)));
              if (!s.metadata.fromCache) firstLoad = false;
              render();
              if (!scrolled) {            // start the view near the first working hour
                scrolled = true;
                const lo = +($('vg-grid').dataset.lo || 0);
                $('vg-scroll').scrollTop = Math.max(0, (8 - lo) * H - 10);
              }
              if (fresh.length) newBooking(fresh[fresh.length - 1]);
            }, (err) => { console.error('Calendar sync:', err); setTimeout(subscribe, 3000); });   // reconnect if the live link drops
          };
          subscribe();
          window.addEventListener('online', subscribe);
        });
      } catch (e) { console.error('Calendar:', e); }
    }
  </script>
"""

# ======================= Checkout: reliable card form (waits for sign-in, shows errors) =======================

_DP_CHECKOUT_JS = """
  <style>
    /* VX_CHECKOUT_CSS */
    @keyframes vxPulse { 0%, 100% { opacity: .55; } 50% { opacity: 1; } }
    .vx-skel { background: #f1f1f1; border-radius: 12px; animation: vxPulse 1.4s ease-in-out infinite; }
    @keyframes vxSpin { to { transform: rotate(360deg); } }
    .vx-spin { animation: vxSpin .8s linear infinite; }
  </style>
  <script type="module">
    /* VX_CHECKOUT_MARKER */
    const BRIDGE = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run";
    const $ = (id) => document.getElementById(id);
    const plan = (new URLSearchParams(location.search).get('plan') || '').toLowerCase();
    const wrap = $('pay-wrap'), host = $('payment-element'), oldBtn = $('pay-btn');
    if ((plan === 'pro' || plan === 'max') && wrap && host && oldBtn) {
      const PRICE = plan === 'pro' ? '$14.99/month' : '$99.99/month';
      const NAME = plan === 'pro' ? 'Pro' : 'Max';
      const pkMatch = [...document.scripts].map(s => s.textContent || '').join(' ').match(/Stripe\\(['"](pk_[A-Za-z0-9_]+)['"]\\)/);
      const PK = pkMatch ? pkMatch[1] : '';
      const SPIN = '<svg class="vx-spin w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>';

      const btn = oldBtn.cloneNode(true);            // drop any old click handlers
      oldBtn.replaceWith(btn);
      btn.textContent = 'Subscribe — ' + PRICE;
      btn.disabled = true; btn.style.opacity = '.55'; btn.style.transition = 'opacity .2s ease';

      const status = document.createElement('div');
      status.className = 'hidden mb-5 rounded-xl border px-4 py-3 text-[14px] leading-[1.5]';
      status.style.transition = 'opacity .2s ease';
      wrap.insertBefore(status, wrap.firstChild);
      function say(kind, html) {
        status.className = 'mb-5 rounded-xl border px-4 py-3 text-[14px] leading-[1.5] ' +
          (kind === 'err' ? 'border-red-200 bg-red-50 text-red-800' : kind === 'ok' ? 'border-green-200 bg-green-50 text-green-800' : 'border-gray-200 bg-gray-50 text-gray-700');
        status.innerHTML = html;
      }
      function hideSay() { status.className = 'hidden'; }

      const skeleton = '<div id="vx-skel" style="transition:opacity .2s ease">' +
        '<div class="flex items-center gap-2 text-[13px] text-gray-500 mb-4">' + SPIN + 'Loading secure payment form…</div>' +
        '<div class="vx-skel h-11 mb-3"></div><div class="grid grid-cols-2 gap-3 mb-3"><div class="vx-skel h-11"></div><div class="vx-skel h-11"></div></div>' +
        '<div class="vx-skel h-11"></div></div>';

      let stripe = null, elements = null, starting = false;

      async function waitForStripe() {
        for (let i = 0; i < 100 && !window.Stripe; i++) await new Promise(r => setTimeout(r, 100));
        if (!window.Stripe) throw new Error("The payment form couldn't load. Turn off ad blockers for this page and refresh.");
        if (!PK) throw new Error('Payments are not set up on this page yet.');
        return window.Stripe(PK);
      }

      async function start(user) {
        if (starting) return;
        starting = true;
        hideSay();
        host.innerHTML = skeleton;
        btn.disabled = true; btn.style.opacity = '.55'; btn.textContent = 'Subscribe — ' + PRICE;
        try {
          stripe = stripe || await waitForStripe();
          const token = await user.getIdToken();
          let r;
          try {
            r = await fetch(BRIDGE + '/api/billing/subscribe', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
              body: JSON.stringify({ plan })
            });
          } catch (e) { throw new Error("Couldn't reach Vocallus. Check your connection and try again."); }
          const data = await r.json().catch(() => ({}));
          if (r.status === 409) {
            host.innerHTML = '';
            btn.style.display = 'none';
            say('ok', '<div class="font-semibold">' + (data.error || "You're already on " + NAME + '.') + '</div><a href="dashboard.html" class="inline-block mt-2 font-semibold underline">Go to dashboard</a>');
            return;
          }
          if (!r.ok) throw new Error(data.error || ('Checkout failed (' + r.status + ').'));
          if (data.updated) return done('Your plan was changed to ' + NAME + '.');
          if (!data.clientSecret) throw new Error('Checkout could not start. Please try again.');

          elements = stripe.elements({
            clientSecret: data.clientSecret,
            appearance: {
              theme: 'stripe',
              variables: { colorPrimary: '#111111', colorText: '#111111', colorDanger: '#b91c1c', fontFamily: 'Plus Jakarta Sans, Inter, sans-serif', borderRadius: '12px', spacingUnit: '4px' }
            },
            fonts: [{ cssSrc: 'https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600' }]
          });
          const pe = elements.create('payment', { layout: 'tabs' });
          const mount = document.createElement('div');
          mount.style.cssText = 'opacity:0;transition:opacity .25s ease;height:0;overflow:hidden';
          host.appendChild(mount);
          pe.on('ready', () => {
            const sk = $('vx-skel'); if (sk) sk.remove();
            mount.style.height = ''; mount.style.overflow = '';
            requestAnimationFrame(() => { mount.style.opacity = '1'; });
            btn.disabled = false; btn.style.opacity = '1';
          });
          pe.on('loaderror', (ev) => fail((ev && ev.error && ev.error.message) || "The payment form couldn't load.", user));
          pe.mount(mount);
        } catch (e) { fail(e.message, user); }
        finally { starting = false; }
      }

      function fail(msg, user) {
        host.innerHTML = '';
        btn.disabled = true; btn.style.opacity = '.55';
        say('err', '<div class="font-semibold">' + msg + '</div><button type="button" id="vx-retry" class="mt-2 font-semibold underline">Try again</button>');
        const rb = $('vx-retry'); if (rb) rb.addEventListener('click', () => start(user));
      }

      function done(title) {
        btn.style.display = 'none';
        host.style.transition = 'opacity .2s ease'; host.style.opacity = '0';
        setTimeout(() => {
          host.innerHTML =
            '<div class="text-center py-10">' +
              '<div class="w-14 h-14 mx-auto rounded-full bg-black text-white flex items-center justify-center mb-4">' +
                '<svg class="w-7 h-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></div>' +
              '<div class="text-[20px] font-semibold text-gray-900">' + title + '</div>' +
              '<div class="text-[14px] text-gray-500 mt-1">Taking you to your dashboard…</div></div>';
          host.style.opacity = '1';
          hideSay();
        }, 200);
        setTimeout(() => { location.href = 'dashboard.html?paid=1'; }, 1600);
      }

      btn.addEventListener('click', async () => {
        if (!stripe || !elements || btn.disabled) return;
        hideSay();
        btn.disabled = true;
        btn.innerHTML = '<span class="inline-flex items-center gap-2">' + SPIN + 'Processing…</span>';
        const res = await stripe.confirmPayment({
          elements, redirect: 'if_required',
          confirmParams: { return_url: location.origin + '/Pages/dashboard.html?paid=1' }
        });
        if (res.error) {
          say('err', res.error.message || 'Payment failed. Please try another card.');
          btn.disabled = false; btn.textContent = 'Subscribe — ' + PRICE;
        } else {
          done("You're on " + NAME + '!');
        }
      });

      host.innerHTML = skeleton;
      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        let seen = false;
        onAuthStateChanged(getAuth(app), (user) => {
          if (seen) return;
          seen = true;
          if (!user) {
            host.innerHTML = '';
            say('info', '<div class="font-semibold">Sign in to subscribe.</div><a href="login.html" class="inline-block mt-2 font-semibold underline">Sign in</a>');
            return;
          }
          start(user);
        });
      } catch (e) { fail("Couldn't start checkout. Refresh the page.", null); }
    }
  </script>
"""

# ======================= Billing tab: Delete account =======================

_DP_DELETE_JS = """
  <script type="module">
    /* VA_DELETE_MARKER */
    const BRIDGE = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run";
    const $ = (id) => document.getElementById(id);
    const panel = $('panel-finances');
    if (panel) {
      const card = document.createElement('div');
      card.className = 'mt-8 rounded-3xl border border-gray-200 bg-white p-7';
      card.innerHTML =
        '<h2 class="text-[17px] font-semibold text-gray-900">Delete account</h2>' +
        '<p class="text-[14px] text-gray-500 mt-1.5 max-w-[620px]">Cancels your subscription, releases your Solana number, and permanently deletes your calls, calendar and settings. This can\\'t be undone.</p>' +
        '<button id="vdl-open" class="mt-4 px-4 py-2.5 rounded-xl border border-gray-300 text-[14px] font-semibold text-gray-900 hover:bg-gray-50">Delete account…</button>';
      panel.appendChild(card);

      const veil = document.createElement('div');
      veil.className = 'fixed inset-0 z-[95] bg-black/40 flex items-center justify-center p-4';
      veil.style.cssText += ';opacity:0;pointer-events:none;transition:opacity .18s ease';
      veil.innerHTML =
        '<div id="vdl-card" class="bg-white rounded-3xl w-full max-w-[460px] p-7" style="transform:translateY(8px) scale(.98);transition:transform .22s cubic-bezier(.16,1,.3,1);box-shadow:0 24px 60px rgba(0,0,0,.22)">' +
          '<h3 class="text-[20px] font-semibold text-gray-900">Delete your account?</h3>' +
          '<ul class="mt-3 space-y-1.5 text-[14px] text-gray-600 list-disc pl-5">' +
            '<li>Your subscription is cancelled right away</li>' +
            '<li>Your Solana phone number stops working</li>' +
            '<li>All calls, appointments and settings are erased</li>' +
          '</ul>' +
          '<label class="block text-[13px] font-semibold text-gray-700 mt-5 mb-1.5">Type <span class="font-mono">DELETE</span> to confirm</label>' +
          '<input id="vdl-in" autocomplete="off" class="w-full rounded-xl border border-gray-200 px-3.5 py-3 text-[14px] focus:outline-none focus:border-gray-900">' +
          '<div id="vdl-err" class="hidden mt-3 text-[13px] text-red-600"></div>' +
          '<div class="flex items-center justify-end gap-2 mt-6">' +
            '<button id="vdl-cancel" class="px-4 py-2.5 rounded-xl border border-gray-200 text-[14px] font-semibold text-gray-800 hover:bg-gray-50">Cancel</button>' +
            '<button id="vdl-go" disabled class="btn-primary min-w-[140px] px-5 py-2.5 rounded-xl text-[14px] font-semibold" style="opacity:.45;transition:opacity .15s ease">Delete forever</button>' +
          '</div>' +
        '</div>';
      document.body.appendChild(veil);
      const box = $('vdl-card'), input = $('vdl-in'), go = $('vdl-go'), err = $('vdl-err');
      let busy = false, auth = null, signOutFn = null;

      const open = () => {
        input.value = ''; go.disabled = true; go.style.opacity = '.45'; err.classList.add('hidden');
        veil.style.opacity = '1'; veil.style.pointerEvents = 'auto';
        requestAnimationFrame(() => { box.style.transform = 'none'; });
        setTimeout(() => input.focus(), 80);
      };
      const close = () => {
        if (busy) return;
        veil.style.opacity = '0'; veil.style.pointerEvents = 'none';
        box.style.transform = 'translateY(8px) scale(.98)';
      };
      $('vdl-open').addEventListener('click', open);
      $('vdl-cancel').addEventListener('click', close);
      veil.addEventListener('mousedown', (e) => { if (e.target === veil) close(); });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && veil.style.pointerEvents === 'auto') close(); });
      input.addEventListener('input', () => {
        const ok = input.value.trim() === 'DELETE';
        go.disabled = !ok; go.style.opacity = ok ? '1' : '.45';
      });

      go.addEventListener('click', async () => {
        if (go.disabled || !auth || !auth.currentUser) return;
        busy = true; go.disabled = true;
        go.innerHTML = '<span class="inline-flex items-center gap-2"><svg class="vc-spin w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>Deleting…</span>';
        err.classList.add('hidden');
        try {
          const tok = await auth.currentUser.getIdToken();
          window.vcGone = true;                     // setup + alerts ignore the disappearing account
          const r = await fetch(BRIDGE + '/api/account/delete', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + tok },
            body: JSON.stringify({ confirm: 'DELETE' })
          });
          const j = await r.json().catch(() => ({}));
          if (!r.ok) throw new Error(j.error || ('Something went wrong (' + r.status + ').'));
          try { await signOutFn(); } catch (e) {}
          try { ['vocallus_user', 'vocallus_agent', 'va_token', 'vc_setup_ok'].forEach(k => localStorage.removeItem(k)); } catch (e) {}
          document.body.style.transition = 'opacity .25s ease'; document.body.style.opacity = '0';
          setTimeout(() => { location.href = '../index.html'; }, 260);
        } catch (e) {
          busy = false;
          window.vcGone = false;
          err.textContent = e.message === 'Failed to fetch' ? "Couldn't reach Vocallus. Try again in a moment." : e.message;
          err.classList.remove('hidden');
          go.textContent = 'Delete forever'; go.disabled = false; go.style.opacity = '1';
        }
      });

      try {
""" + _DP_FB + """
        const A = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        auth = A.getAuth(app);
        signOutFn = () => A.signOut(auth);
      } catch (e) {}
    }
  </script>
"""

# ======================= Account menu (person icon -> Log out / Delete account) =======================

_ACCT_BTN_HTML = (
    '<button id="vu-acct" type="button" title="Account" aria-haspopup="menu" aria-expanded="false" '
    'class="w-9 h-9 rounded-full bg-gray-100 text-gray-500 hover:bg-gray-200 hover:text-gray-900 flex items-center justify-center transition-colors">'
    '<svg class="w-[18px] h-[18px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>'
    '</button><span id="signout-btn" hidden></span>'
)

_DP_ACCOUNT_JS = """
  <style>
    /* VU_ACCOUNT_MARKER */
    #vu-menu { position: fixed; z-index: 96; width: 240px; background: #fff; border: 1px solid #ececec; border-radius: 16px;
      box-shadow: 0 18px 50px rgba(0,0,0,.16); padding: 6px; opacity: 0; pointer-events: none;
      transform: translateY(6px) scale(.97); transform-origin: bottom left;
      transition: opacity .16s ease, transform .2s cubic-bezier(.16,1,.3,1); }
    #vu-menu.vu-open { opacity: 1; pointer-events: auto; transform: none; }
    #vu-menu .vu-item { width: 100%; display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 10px;
      font-size: 14px; font-weight: 600; text-align: left; transition: background-color .12s ease; }
    #vu-menu .vu-grey { color: #4b5563; } #vu-menu .vu-grey:hover { background: #f3f4f6; color: #111827; }
    #vu-menu .vu-red { color: #dc2626; } #vu-menu .vu-red:hover { background: #fef2f2; }
    #vu-veil { position: fixed; inset: 0; z-index: 97; background: rgba(0,0,0,.4); display: flex; align-items: center; justify-content: center;
      padding: 16px; opacity: 0; pointer-events: none; transition: opacity .18s ease; }
    #vu-veil.vu-open { opacity: 1; pointer-events: auto; }
    #vu-box { background: #fff; border-radius: 24px; width: 100%; max-width: 420px; padding: 28px; box-shadow: 0 24px 60px rgba(0,0,0,.22);
      transform: translateY(8px) scale(.98); transition: transform .22s cubic-bezier(.16,1,.3,1); }
    #vu-veil.vu-open #vu-box { transform: none; }
    #vu-menu .vu-item { background: none; border: 0; cursor: pointer; font-family: inherit; }
    #vu-menu svg, #vu-box .vu-warn svg { width: 18px; height: 18px; flex-shrink: 0; }
    #vu-who { padding: 8px 12px 10px; font-size: 12px; color: #9ca3af; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    #vu-menu .vu-line { height: 1px; background: #f3f4f6; margin: 0 4px 4px; }
    #vu-box .vu-warn { width: 44px; height: 44px; border-radius: 999px; background: #fef2f2; color: #dc2626; display: flex; align-items: center; justify-content: center; margin-bottom: 16px; }
    #vu-box h3 { font-size: 20px; font-weight: 600; color: #111827; margin: 0; }
    #vu-box p { font-size: 14px; color: #6b7280; line-height: 1.6; margin: 8px 0 0; }
    #vu-box .vu-row { display: flex; justify-content: flex-end; gap: 8px; margin-top: 24px; }
    #vu-box .vu-btn { padding: 10px 16px; border-radius: 12px; font-size: 14px; font-weight: 600; font-family: inherit; cursor: pointer; transition: background-color .15s ease, opacity .15s ease; }
    #vu-cancel { background: #fff; border: 1px solid #e5e7eb; color: #1f2937; } #vu-cancel:hover { background: #f9fafb; }
    #vu-go { background: #dc2626; border: 1px solid #dc2626; color: #fff; min-width: 150px; } #vu-go:hover { background: #b91c1c; } #vu-go:disabled { opacity: .7; cursor: default; }
    #vu-err { font-size: 13px; color: #dc2626; margin-top: 12px; } #vu-err.hidden { display: none; }
    .vu-spin { animation: vuSpin .8s linear infinite; } @keyframes vuSpin { to { transform: rotate(360deg); } }
    @media (prefers-reduced-motion: reduce) { #vu-menu, #vu-veil, #vu-box { transition: none; } }
  </style>
  <script type="module">
    const BRIDGE = "https://site--vocallus-bridge--y2bwrgfqb8qs.code.run";
    const btn = document.getElementById('vu-acct');
    if (btn) {
      const I = (d) => '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + d + '</svg>';
      const menu = document.createElement('div');
      menu.id = 'vu-menu'; menu.setAttribute('role', 'menu');
      menu.innerHTML =
        '<div id="vu-who">Signed in</div>' +
        '<div class="vu-line"></div>' +
        '<button id="vu-out" class="vu-item vu-grey" role="menuitem">' + I('<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line>') + 'Log out</button>' +
        '<button id="vu-del" class="vu-item vu-red" role="menuitem">' + I('<polyline points="3 6 5 6 21 6"></polyline><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"></path><path d="M10 11v6"></path><path d="M14 11v6"></path><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"></path>') + 'Delete account</button>';
      document.body.appendChild(menu);

      const veil = document.createElement('div');
      veil.id = 'vu-veil';
      veil.innerHTML =
        '<div id="vu-box" role="dialog" aria-modal="true">' +
          '<div class="vu-warn">' + I('<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line>') + '</div>' +
          '<h3>Are you sure?</h3>' +
          '<p>This cancels your subscription, turns off your Solana phone number, and permanently erases your calls, calendar and settings. This can’t be undone.</p>' +
          '<div id="vu-err" class="hidden"></div>' +
          '<div class="vu-row">' +
            '<button id="vu-cancel" class="vu-btn">Cancel</button>' +
            '<button id="vu-go" class="vu-btn">Delete account</button>' +
          '</div>' +
        '</div>';
      document.body.appendChild(veil);

      const $ = (id) => document.getElementById(id);
      let auth = null, A = null, busy = false;

      const place = () => {
        const r = btn.getBoundingClientRect();
        if (r.right + 252 <= window.innerWidth) {          // beside the sidebar icon
          menu.style.left = (r.right + 12) + 'px';
          menu.style.top = ''; menu.style.bottom = Math.max(8, window.innerHeight - r.bottom) + 'px';
          menu.style.transformOrigin = 'bottom left';
        } else {                                            // small screens: under the icon
          menu.style.left = Math.max(8, Math.min(r.left, window.innerWidth - 248)) + 'px';
          menu.style.bottom = ''; menu.style.top = (r.bottom + 8) + 'px';
          menu.style.transformOrigin = 'top left';
        }
      };
      const isOpen = () => menu.classList.contains('vu-open');
      const openMenu = () => { place(); menu.classList.add('vu-open'); btn.setAttribute('aria-expanded', 'true'); };
      const closeMenu = () => { menu.classList.remove('vu-open'); btn.setAttribute('aria-expanded', 'false'); };
      btn.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); isOpen() ? closeMenu() : openMenu(); });
      document.addEventListener('mousedown', (e) => { if (isOpen() && !menu.contains(e.target) && !btn.contains(e.target)) closeMenu(); });
      window.addEventListener('resize', () => { if (isOpen()) place(); });

      const leave = (to) => {
        try { ['vocallus_user', 'vocallus_agent', 'va_token', 'vc_setup_ok'].forEach(k => localStorage.removeItem(k)); } catch (e) {}
        document.body.style.transition = 'opacity .25s ease'; document.body.style.opacity = '0';
        setTimeout(() => { location.href = to; }, 260);
      };

      $('vu-out').addEventListener('click', async () => {
        closeMenu();
        try { if (A && auth) await A.signOut(auth); } catch (e) {}
        leave('login.html');
      });

      const openConfirm = () => { $('vu-err').classList.add('hidden'); veil.classList.add('vu-open'); setTimeout(() => $('vu-cancel').focus(), 60); };
      const closeConfirm = () => { if (!busy) veil.classList.remove('vu-open'); };
      $('vu-del').addEventListener('click', () => { closeMenu(); setTimeout(openConfirm, 90); });
      $('vu-cancel').addEventListener('click', closeConfirm);
      veil.addEventListener('mousedown', (e) => { if (e.target === veil) closeConfirm(); });
      document.addEventListener('keydown', (e) => {
        if (e.key !== 'Escape') return;
        if (veil.classList.contains('vu-open')) closeConfirm(); else if (isOpen()) closeMenu();
      });

      $('vu-go').addEventListener('click', async () => {
        const go = $('vu-go'), err = $('vu-err');
        if (busy) return;
        if (!auth || !auth.currentUser) { err.textContent = 'Still loading your account - try again in a second.'; err.classList.remove('hidden'); return; }
        busy = true; go.disabled = true; err.classList.add('hidden');
        go.innerHTML = '<span style="display:inline-flex;align-items:center;gap:8px"><svg class="vu-spin" style="width:16px;height:16px" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M21 12a9 9 0 1 1-9-9" stroke-linecap="round"/></svg>Deleting…</span>';
        try {
          const tok = await auth.currentUser.getIdToken();
          window.vcGone = true;                     // setup + alerts ignore the disappearing account
          const r = await fetch(BRIDGE + '/api/account/delete', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + tok },
            body: JSON.stringify({ confirm: 'DELETE' })
          });
          const j = await r.json().catch(() => ({}));
          if (!r.ok) throw new Error(j.error || ('Something went wrong (' + r.status + ').'));
          try { ['vocallus_user', 'vocallus_agent', 'va_token', 'vc_setup_ok'].forEach(k => localStorage.removeItem(k)); } catch (e) {}
          try { await A.signOut(auth); } catch (e) {}
          leave('../index.html');
        } catch (e) {
          window.vcGone = false;
          busy = false; go.disabled = false; go.textContent = 'Delete account';
          err.textContent = e.message === 'Failed to fetch' ? 'Couldn’t reach Vocallus. Try again in a moment.' : e.message;
          err.classList.remove('hidden');
        }
      });

      try {
""" + _DP_FB + """
        A = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        auth = A.getAuth(app);
        A.onAuthStateChanged(auth, (u) => { if (u && u.email) $('vu-who').textContent = u.email; });
      } catch (e) {}
    }
  </script>
"""

_DP_PAGEFX_CSS = """
  <style>
    /* VF_PAGEFX */
    /* Chrome/Edge: keep the old page on screen until the new one is ready (no white flash), sidebar never blinks */
    @view-transition { navigation: auto; }
    ::view-transition-old(root), ::view-transition-new(root) { animation: none; }
    nav:has(.app-tab) { view-transition-name: vc-sidebar; }
    ::view-transition-group(vc-sidebar) { animation: none; }
    /* page content eases in */
    @keyframes vcPageIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
    body > main, main.flex-1 { animation: vcPageIn .38s cubic-bezier(.16,1,.3,1) both; }
    html.vc-leaving main { opacity: 0; transform: translateY(-4px); transition: opacity .14s ease, transform .14s ease; }
    @media (prefers-reduced-motion: reduce) { body > main, main.flex-1 { animation: none; } }
  </style>
  <script>
    /* fade the content out before going to another app page (browsers without view transitions) */
    (function () {
      if ('onpagereveal' in window) return;
      var pages = /(^|\\/)(dashboard|solana|calendar|history)(\\.html)?(\\?|#|$)/;
      document.addEventListener('click', function (e) {
        var a = e.target.closest && e.target.closest('a[href]');
        if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || a.target === '_blank') return;
        var href = a.getAttribute('href');
        if (!pages.test(href) || href.charAt(0) === '#') return;
        var here = location.pathname.split('/').pop().replace('.html', '');
        var there = href.split(/[?#]/)[0].split('/').pop().replace('.html', '');
        if (!there || there === here) return;
        e.preventDefault();
        document.documentElement.classList.add('vc-leaving');
        setTimeout(function () { location.href = href; }, 130);
      });
      window.addEventListener('pageshow', function () { document.documentElement.classList.remove('vc-leaving'); });
    })();
  </script>
"""

_APP_NAMES_AUTH = {"dashboard.html", "solana.html", "calendar.html", "history.html"}
_prev_rp_authbtn = render_page


def _dp_add(html, marker, where, snippet):
    if marker in html or where not in html:
        return html
    return html.replace(where, snippet + "\n" + where, 1)


# Wrapped in one <span> so the bullet's flex layout keeps it on one line of text.
_GOOGLE_KEY_LINK = ('<span>Bring your own <a href="https://aistudio.google.com/api-keys" target="_blank" rel="noopener" '
                    'class="underline underline-offset-2 hover:text-black">Google API key</a> or '
                    '<a href="https://platform.openai.com/api-keys" target="_blank" rel="noopener" '
                    'class="underline underline-offset-2 hover:text-black">OpenAI API key</a></span>')


def render_page(path, builder):
    html = _prev_rp_authbtn(path, builder)
    name = Path(path).name

    # ---------- every page ----------
    # Footer: drop the Contact column (placeholder email + phone)
    html = _re_auth.sub(r'\s*<div class="md:col-span-2">\s*<p[^>]*>Contact</p>\s*<ul[^>]*>.*?</ul>\s*</div>', '', html, flags=_re_auth.S)
    html = html.replace('Payments secured by Stripe', 'Secure payment')
    # Google sign-in popup says "continue to vocallus.com" (Netlify proxies /__/auth to Firebase)
    html = html.replace('"vocallus-aa81e.firebaseapp.com"', '"vocallus.com"').replace("'vocallus-aa81e.firebaseapp.com'", "'vocallus.com'")
    # Plan minutes: Pro 300 / Max 1,000 (each call counts in whole minutes, like the phone bill)
    html = html.replace('Up to 1,500 minutes / month', 'Up to 1,000 minutes / month')
    html = html.replace('Up to 3,000 minutes / month', 'Up to 300 minutes / month')
    html = html.replace('Up to 10,000 minutes / month', 'Up to 1,000 minutes / month')
    html = html.replace('{ none: 0, pro: 300, max: 1500 }', '{ none: 0, pro: 300, max: 1000 }')
    html = html.replace('{ none: 0, pro: 3000, max: 10000 }', '{ none: 0, pro: 300, max: 1000 }')
    html = html.replace('var monthSec = monthCalls.reduce(function (s, c) { return s + (c.durationSec || 0); }, 0);',
                        'var monthSec = monthCalls.reduce(function (s, c) { return s + Math.ceil((c.durationSec || 0) / 60) * 60; }, 0);')
    html = html.replace('Bring your own Gemini API key', _GOOGLE_KEY_LINK)

    # ---------- app pages ----------
    if name in _APP_NAMES_AUTH:
        # Sidebar: "Finances" -> "Billing" on every app page
        html = _re_auth.sub(r'>\s*Finances\s*<', '>Billing<', html)
        html = _dp_add(html, "DP_SCROLL_CSS", "</head>", _DP_SCROLL_CSS)
        # The builder's Firebase helper (window.whenFirebase) was missing on the app pages,
        # so its Save buttons, calendar and demo banner never ran. Put it back.
        _fbs = globals().get("FIREBASE_SCRIPT", "")
        if _fbs and "<!-- Firebase v10 modular SDK" not in html:
            _fbs = _fbs.replace("10.12.0", "10.12.2")
            _fbs = _fbs.replace('"vocallus-aa81e.firebaseapp.com"', '"vocallus.com"')
            _fbs = _fbs.replace("getFirestore, doc,",
                                "getFirestore, initializeFirestore, persistentLocalCache, persistentMultipleTabManager, doc,", 1)
            _fbs = _fbs.replace("const db   = getFirestore(app);",
                                "let db; try { db = initializeFirestore(app, { localCache: persistentLocalCache({ tabManager: persistentMultipleTabManager() }) }); }"
                                " catch (e) { db = getFirestore(app); }", 1)
            html = html.replace("</head>", _fbs + "\n</head>", 1)
        # Netlify serves /Pages/dashboard (no .html) - make the old checks accept both.
        html = html.replace('/dashboard\\.html$/', '/dashboard(\\.html)?$/')
        if name == "dashboard.html":
            html = _dp_add(html, "VM_MAIN_MARKER", "</body>", _DP_DASH_MAIN_JS)
            html = _dp_add(html, "SF_DASH_CSS", "</head>", _DP_DASH_HEAD)
            html = _dp_add(html, "VO_MASK_MARKER", "</head>", _DP_SETUP_MASK)
            html = _dp_add(html, "SF_DASH_MARKER", "</body>", _DP_DASH_JS)
            html = _dp_add(html, "VN_NUMBER_MARKER", "</body>", _DP_NUMBER_JS)
            html = _dp_add(html, "VC_RECENT_MARKER", "</body>", _DP_RECENT_JS)
            html = _dp_add(html, "VB_BILLING_MARKER", "</body>", _DP_BILLING_JS)
            html = _dp_add(html, "VA_DELETE_MARKER", "</body>", _DP_DELETE_JS)
            html = _dp_add(html, "VR_ROUTER_MARKER", "</body>", _DP_ROUTER_JS)
            html = _dp_add(html, "VO_ONBOARD_MARKER", "</body>", _DP_ONBOARD_JS)
        if name == "solana.html":
            html = _dp_add(html, "VS_SOLANA_MARKER", "</body>", _DP_SOLANA_JS)
            html = _dp_add(html, "VD_DEMO_MARKER", "</body>", _DP_DEMO_JS)
            html = _dp_add(html, "VP_PROVIDER_MARKER", "</body>", _DP_PROVIDER_JS)
            html = _dp_add(html, "VV_VOICE_MARKER", "</body>", _DP_VOICE_JS)
            html = _dp_add(html, "VZ_ABOUT_MARKER", "</body>", _DP_ABOUT_JS)
            html = _dp_add(html, "VQ_AUTOSAVE_MARKER", "</body>", _DP_AUTOSAVE_JS)
            html = _dp_add(html, "VO_ONBOARD_MARKER", "</body>", _DP_ONBOARD_JS)
            # "AGENT NAME" / "SYSTEM PROMPT" -> "Agent name" / "System prompt"
            html = html.replace('block text-[12px] font-semibold uppercase tracking-wide text-gray-500 mb-2',
                                'block text-[13px] font-semibold text-gray-700 mb-1.5')
            # Claude isn't offered any more (its icon is deleted)
            html = _re_auth.sub(r'\s*<button data-provider="claude".*?</button>', '', html, flags=_re_auth.S)
            html = html.replace('Gemini is required for phone calls.', 'Pick the AI behind your agent.')
        html = _dp_add(html, "VA_ALERTS_MARKER", "</body>", _DP_ALERTS_JS)
        html = _dp_add(html, "VF_PAGEFX", "</head>", _DP_PAGEFX_CSS)
        # Person icon menu replaces the old Sign out button (old id kept hidden for the old scripts)
        if 'id="vu-acct"' not in html:
            html = _re_auth.sub(r'<button id="signout-btn"[^>]*>.*?</button>', lambda m: _ACCT_BTN_HTML, html, count=1, flags=_re_auth.S)
        if 'id="vu-acct"' in html:
            html = _dp_add(html, "VU_ACCOUNT_MARKER", "</body>", _DP_ACCOUNT_JS)
        if name == "calendar.html":
            html = _dp_add(html, "VK_HOURS_MARKER", "</body>", _DP_HOURS_JS)
            html = _dp_add(html, "VG_CAL_MARKER", "</body>", _DP_GCAL_JS)
        if name == "history.html":
            html = _dp_add(html, "VH_HISTORY_MARKER", "</body>", _DP_HISTORY_JS)
        return html

    # ---------- marketing pages ----------
    html = _re_auth.sub(
        r'<a href="([^"]*)Pages/dashboard\.html" class="([^"]*px-7[^"]*)">\s*See the dashboard\s*</a>',
        r'<a href="\1Pages/talk-to-sales.html" data-auth-swap data-dash="\1Pages/dashboard.html" data-dash-cls="inline-flex items-center justify-center px-7 py-3.5 rounded-xl font-bold text-[16px] tracking-[-0.01em] border border-neutral-200 text-neutral-800 hover:bg-neutral-50 transition" class="\2">Talk to Sales</a>',
        html)
    html = html.replace('Get started today', 'Try for free')
    html = _re_auth.sub(
        r'<a href="([^"]*)Pages/login\.html" class="px-2 py-1\.5',
        r'<a href="\1Pages/login.html" data-auth-logout class="px-2 py-1.5',
        html)
    html = _re_auth.sub(
        r'<a href="([^"]*)Pages/talk-to-sales\.html" class="hidden sm:inline-flex',
        r'<a href="\1Pages/talk-to-sales.html" data-auth-swap data-dash="\1Pages/dashboard.html" data-dash-cls="btn-primary inline-flex items-center justify-center px-5 py-2 rounded-xl font-semibold shadow-sm" class="hidden sm:inline-flex',
        html)
    html = _re_auth.sub(
        r'<a href="([^"]*)Pages/signup\.html" class="btn-primary inline-flex items-center justify-center px-5 py-2',
        r'<a href="\1Pages/signup.html" data-auth-hide class="btn-primary inline-flex items-center justify-center px-5 py-2',
        html)
    html = _dp_add(html, "AUTH_BTN_CSS_MARKER", "</head>", _AUTH_BTN_CSS)
    html = _dp_add(html, "AUTH_BTN_MARKER", "</body>", _AUTH_BTN_JS)
    if name in ("login.html", "signup.html"):
        html = _dp_add(html, "SF_LOGIN_MARKER", "</body>", _DP_LOGIN_JS)
    if name == "pricing.html":
        html = _dp_add(html, "VB_BACK_MARKER", "</body>", _DP_PRICING_BACK_JS)
    if name == "checkout.html":
        # The old checkout script gave up if sign-in wasn't ready yet (nothing showed). Switch it off;
        # VX_CHECKOUT takes over and waits for sign-in properly.
        html = _re_auth.sub(r'window\.whenFirebase && window\.whenFirebase\(async function \(fb\) \{(\s*)var user = fb\.auth\.currentUser;',
                            r'false && window.whenFirebase(async function (fb) {\1var user = fb.auth.currentUser;', html)
        html = _dp_add(html, "VX_CHECKOUT_MARKER", "</body>", _DP_CHECKOUT_JS)
    return html

# ======================= SEO: titles, descriptions, share previews, Google data, industry pages (VS_SEO_MARKER) =======================
import json as _seo_json
import html as _seo_html

SEO_SITE = "https://vocallus.com"

INDUSTRIES = [
    # slug, name (for titles), plural (in sentences), what customers book, example call, extra bullet, FAQ answer about it
    ("dentists", "Dental Offices", "dental offices", ["Cleanings", "Check-ups", "Whitening", "Emergency visits"],
     [("Caller", "Hi, can I get a cleaning on Friday?"), ("Solana", "Friday has 2:00 or 4:30 open. Which works?"),
      ("Caller", "4:30, please."), ("Booked", "Fri 4:30 PM \u00b7 Cleaning")],
     "Answers questions about hours, location and insurance you list",
     "Yes. Solana answers new-patient calls, asks what they need, and books them into an open time on your calendar."),
    ("salons", "Salons & Barbershops", "salons and barbershops", ["Haircuts", "Color", "Beard trims", "Blowouts"],
     [("Caller", "Do you have anything for a haircut tomorrow?"), ("Solana", "Tomorrow at 11:00 or 3:30 is open."),
      ("Caller", "11 works."), ("Booked", "Tomorrow 11:00 AM \u00b7 Haircut")],
     "Knows how long each service takes, so color never gets a haircut-sized slot",
     "Yes. Add your services and how long each takes, and Solana only offers times that fit."),
    ("hvac-plumbing", "HVAC & Plumbing Companies", "HVAC and plumbing companies", ["Service calls", "Estimates", "Maintenance", "Urgent repairs"],
     [("Caller", "My AC stopped working. Can someone come out?"), ("Solana", "I can book a service call for 9:00 tomorrow."),
      ("Caller", "Yes, please."), ("Booked", "Tomorrow 9:00 AM \u00b7 Service call")],
     "Takes detailed messages for urgent jobs after hours",
     "Yes. After hours Solana can book the next open time, take a message, or forward the call to your phone - you choose."),
    ("med-spas", "Med Spas & Clinics", "med spas and clinics", ["Consultations", "Facials", "Injectables", "Follow-ups"],
     [("Caller", "I'd like to book a consultation."), ("Solana", "Sure! Thursday at 1:00 or 5:30?"),
      ("Caller", "Thursday at 1."), ("Booked", "Thu 1:00 PM \u00b7 Consultation")],
     "Sounds warm and professional on every call",
     "Yes. You write what Solana should say about your treatments, and she politely turns down anything unrelated."),
    ("chiropractors", "Chiropractors", "chiropractic offices", ["Adjustments", "New-patient exams", "Massage", "Follow-ups"],
     [("Caller", "My back is killing me. Anything today?"), ("Solana", "Today at 4:15 is open. Want it?"),
      ("Caller", "Yes, please."), ("Booked", "Today 4:15 PM \u00b7 Adjustment")],
     "Books new and returning patients into the right visit length",
     "Yes. Solana asks if they are a new or returning patient, books the right kind of visit, and takes their name and number."),
    ("law-firms", "Law Firms", "law firms", ["Consultations", "Case reviews", "Call-backs", "Document drop-offs"],
     [("Caller", "I was in a car accident and need to talk to a lawyer."), ("Solana", "I'm sorry to hear that. I can book a consultation Tuesday at 10:00."),
      ("Caller", "That works."), ("Booked", "Tue 10:00 AM \u00b7 Consultation")],
     "Takes careful intake notes and never gives legal advice",
     "Yes. Solana gets the caller's name, number and what the matter is about, then books a consultation or takes a message. She does not give legal advice."),
    ("auto-repair", "Auto Repair Shops", "auto repair shops", ["Diagnostics", "Oil changes", "Brake jobs", "Tire service"],
     [("Caller", "My check engine light is on. When can you look at it?"), ("Solana", "We can do a diagnostic tomorrow at 8:30."),
      ("Caller", "Perfect."), ("Booked", "Tomorrow 8:30 AM \u00b7 Diagnostic")],
     "Answers while your techs are under a car, so the phone never pulls them off a job",
     "Yes. Solana books the drop-off time, notes the car and the problem, and sends you a summary."),
    ("cleaning-services", "Cleaning Services", "cleaning companies", ["Home cleanings", "Deep cleans", "Move-out cleans", "Office cleanings"],
     [("Caller", "How soon can I get a deep clean?"), ("Solana", "Saturday at 9:00 or Monday at 1:00."),
      ("Caller", "Saturday, please."), ("Booked", "Sat 9:00 AM \u00b7 Deep clean")],
     "Gets the address and job details so you can quote fast",
     "Yes. Solana books the visit, gets the address and what needs cleaning, and you get the details right away."),
    ("real-estate", "Real Estate Agents", "real estate agents", ["Showings", "Listing appointments", "Buyer consultations", "Home valuations"],
     [("Caller", "I saw the house on Maple Street. Can I see it this weekend?"), ("Solana", "Saturday at 11:00 or 2:00 is open."),
      ("Caller", "2:00, please."), ("Booked", "Sat 2:00 PM \u00b7 Showing")],
     "Catches every lead from sign calls and listings, even while you are at a showing",
     "Yes. Solana gets the caller's name, number and what they are looking for, and books a showing or a call-back."),
    ("veterinarians", "Veterinary Clinics", "veterinary clinics", ["Check-ups", "Vaccines", "Sick visits", "Dental cleanings"],
     [("Caller", "My dog needs his shots. Anything this week?"), ("Solana", "Wednesday at 3:00 is open."),
      ("Caller", "Great, book it."), ("Booked", "Wed 3:00 PM \u00b7 Vaccines")],
     "Notes the pet's name and the reason for the visit, and says what you choose about emergencies",
     "Yes. Solana books the visit, notes the pet's name and what is wrong, and you decide what she tells callers about emergencies."),
    ("roofers", "Roofing Companies", "roofing companies", ["Inspections", "Estimates", "Repairs", "Storm damage checks"],
     [("Caller", "A storm took some shingles off. Can someone take a look?"), ("Solana", "I can book an inspection Thursday at 10:00."),
      ("Caller", "Yes, please."), ("Booked", "Thu 10:00 AM \u00b7 Inspection")],
     "Picks up every call during storm season, when the phone rings nonstop",
     "Yes. Solana books the inspection or estimate, gets the address and what happened, and sends you a summary."),
]

_SEO = {
    "index.html": ("Vocallus \u2013 AI Receptionist That Answers Every Call 24/7",
                   "Vocallus gives your business Solana, an AI receptionist that answers every call 24/7, books appointments "
                   "into your calendar and sends you a summary of each call. Plans from $14.99/month."),
    "Pages/products.html": ("AI Phone Receptionist for Small Businesses | Vocallus",
                            "Solana answers your business calls in a natural voice, books appointments, takes messages and "
                            "sends you transcripts. Keep your existing number."),
    "Pages/solutions.html": ("AI Answering Service for Every Business | Vocallus",
                             "See how dental offices, salons, HVAC and plumbing companies and med spas use Vocallus to never miss a call."),
    "Pages/pricing.html": ("Pricing \u2013 AI Receptionist from $14.99/month | Vocallus",
                           "Simple plans for an AI receptionist: Pro $14.99/month and Max $99.99/month. Try a free test call first."),
    "Pages/resources.html": ("Guides for Small Businesses | Vocallus",
                             "Guides and playbooks on missed calls, greetings and after-hours phone coverage."),
    "Pages/talk-to-sales.html": ("Talk to Sales | Vocallus", "Tell us about your calls and we'll help you pick the right plan."),
    "Pages/signup.html": ("Try Vocallus Free \u2013 AI Receptionist", "Create your account and test your AI receptionist in minutes."),
    "Pages/login.html": ("Sign in | Vocallus", "Sign in to your Vocallus account."),
}
for _slug, _name, _plural, _svc, _call, _extra, _faq in INDUSTRIES:
    _SEO["Pages/ai-receptionist-for-" + _slug + ".html"] = (
        "AI Receptionist for " + _name + " | Vocallus",
        "Vocallus is the AI receptionist for " + _plural + ": it answers every call 24/7, books " + _svc[0].lower() + " and more into your "
        "calendar, and sends you a summary of each call. From $14.99/month.")

_NOINDEX = {"dashboard.html", "solana.html", "calendar.html", "history.html", "checkout.html"}


def _seo_url(path):
    if path == "index.html":
        return SEO_SITE + "/"
    return SEO_SITE + "/" + (path[:-5] if path.endswith(".html") else path)


def _industry_page(ind):
    slug, name, plural, svc, call, extra, faq = ind

    def build(ctx):
        title = "AI Receptionist for " + name
        desc = _SEO["Pages/ai-receptionist-for-" + slug + ".html"][1]
        body = page_hero(
            "The AI receptionist for " + plural,
            "Solana answers every call to your business 24/7, books " + ", ".join(s.lower() for s in svc[:-1]) +
            " and " + svc[-1].lower() + " into your calendar, and sends you a summary of each call. "
            "No more voicemail. No more missed customers.")
        body += section_split(
            "how", "How it works", "Every caller gets answered and booked",
            "Forward your existing number to Solana, or get a new local number. She picks up around the second ring, day or night.",
            [("Books appointments.", svc[0] + ", " + ", ".join(s.lower() for s in svc[1:]) + " go straight into open times."),
             ("Knows your business.", extra + "."),
             ("Keeps you in the loop.", "You get a summary and transcript of every call."),
             ("Keeps your number.", "Forward your existing line, and callers dial the number they already know.")],
            card_visual("Example call", call))
        body += section_centered(
            "faq", "Questions", "Common questions from " + plural, "",
            [("Can it book new customers?", faq),
             ("Do I keep my phone number?", "Yes. Forward your current number to your Solana number, and callers keep dialing the number they know."),
             ("How much does it cost?", "Pro is $14.99/month and Max is $99.99/month. You can try a free test call first.")])
        cta = (
            '<div class="max-w-[760px] mx-auto text-center">'
            '<h2 class="text-3xl sm:text-4xl lg:text-[44px] font-bold leading-[1.12] tracking-[-0.03em] text-[#111111]">Never miss another call</h2>'
            '<p class="mt-5 text-[17px] leading-[1.6] text-[#55565B]">Set up Solana for your business in minutes. Try a free test call first.</p>'
            '<div class="mt-8 flex items-center justify-center gap-3 flex-wrap">'
            '<a href="' + ctx.u("Pages/signup.html") + '" class="btn-primary inline-flex items-center justify-center px-6 py-3.5 rounded-xl font-semibold text-[15px]">Try it free</a>'
            '<a href="' + ctx.u("Pages/pricing.html") + '" class="inline-flex items-center justify-center px-6 py-3.5 rounded-xl border border-neutral-300 font-semibold text-[15px] text-[#111111] hover:bg-neutral-50 transition">See pricing</a>'
            '</div></div>')
        body += section_wrap("start", cta, "bg-neutral-50")
        return title, desc, body, ""
    return build


for _ind in INDUSTRIES:
    _p = "Pages/ai-receptionist-for-" + _ind[0] + ".html"
    if not any(p == _p for p, _ in PAGES):
        PAGES.append((_p, _industry_page(_ind)))


def _industry_links(prefix):
    links = "".join(
        '<a href="' + prefix + 'Pages/ai-receptionist-for-' + i[0] + '" class="px-4 py-2 rounded-full border border-neutral-200 '
        'text-[14px] font-semibold text-[#111111] hover:bg-neutral-50 transition">' + i[1] + '</a>' for i in INDUSTRIES)
    return ('\n<section id="vs-industries" class="bg-white"><div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-12 text-center">'
            '<p class="text-[13px] font-semibold uppercase tracking-[0.08em] text-[#55565B]">AI receptionist for</p>'
            '<div class="mt-4 flex flex-wrap justify-center gap-2">' + links + '</div></div></section>\n')


_prev_rp_seo = render_page


def render_page(path, builder):
    html = _prev_rp_seo(path, builder)
    name = Path(path).name
    if "VS_SEO_MARKER" in html:
        return html
    url = _seo_url(path)
    title, desc = _SEO.get(path, (None, None))
    esc = lambda s: _seo_html.escape(s, quote=True)
    if title:
        html = _re_auth.sub(r"<title>.*?</title>", lambda m: "<title>" + esc(title) + "</title>", html, count=1, flags=_re_auth.S)
    if desc:
        if _re_auth.search(r'<meta name="description"[^>]*>', html):
            html = _re_auth.sub(r'<meta name="description"[^>]*>', lambda m: '<meta name="description" content="' + esc(desc) + '">', html, count=1)
        else:
            html = html.replace("</title>", '</title>\n  <meta name="description" content="' + esc(desc) + '">', 1)
    t = title or "Vocallus"
    d = desc or "Vocallus \u2013 the AI receptionist that answers every call."
    og_img = SEO_SITE + "/Images/" + ("og-image.png?v=2" if (ROOT / "Images" / "og-image.png").exists() else "logo.png")
    head = ['<!-- VS_SEO_MARKER -->']
    if name in _NOINDEX:
        head.append('<meta name="robots" content="noindex, nofollow">')
    else:
        head += [
            '<link rel="canonical" href="' + url + '">',
            '<meta property="og:type" content="website">',
            '<meta property="og:site_name" content="Vocallus">',
            '<meta property="og:title" content="' + esc(t) + '">',
            '<meta property="og:description" content="' + esc(d) + '">',
            '<meta property="og:url" content="' + url + '">',
            '<meta property="og:image" content="' + og_img + '">',
            '<meta name="twitter:card" content="summary_large_image">',
            '<meta name="twitter:title" content="' + esc(t) + '">',
            '<meta name="twitter:description" content="' + esc(d) + '">',
            '<meta name="twitter:image" content="' + og_img + '">',
        ]
    data = None
    if path == "index.html":
        data = [{
            "@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Vocallus",
            "applicationCategory": "BusinessApplication", "operatingSystem": "Web", "url": SEO_SITE + "/",
            "description": _SEO["index.html"][1],
            "offers": [{"@type": "Offer", "name": "Pro", "price": "14.99", "priceCurrency": "USD"},
                       {"@type": "Offer", "name": "Max", "price": "99.99", "priceCurrency": "USD"}]},
            {"@context": "https://schema.org", "@type": "Organization", "name": "Vocallus", "url": SEO_SITE + "/",
             "logo": SEO_SITE + "/Images/logo.png"}]
    elif name.startswith("ai-receptionist-for-"):
        ind = next(i for i in INDUSTRIES if name == "ai-receptionist-for-" + i[0] + ".html")
        data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": "Can it book new customers?", "acceptedAnswer": {"@type": "Answer", "text": ind[6]}},
            {"@type": "Question", "name": "Do I keep my phone number?", "acceptedAnswer": {"@type": "Answer",
             "text": "Yes. Forward your current number to your Solana number, and callers keep dialing the number they know."}},
            {"@type": "Question", "name": "How much does it cost?", "acceptedAnswer": {"@type": "Answer",
             "text": "Pro is $14.99/month and Max is $99.99/month. You can try a free test call first."}}]}
    if data is not None:
        head.append('<script type="application/ld+json">' + _seo_json.dumps(data).replace("</", "<\\/") + "</script>")
    # favicon set (Google search shows /favicon.ico or the 48px+ icon from the homepage)
    if (ROOT / "favicon.ico").exists():
        html = _re_auth.sub(r'<link rel="(?:shortcut )?icon"[^>]*>\s*', "", html)
        html = _re_auth.sub(r'<link rel="apple-touch-icon"[^>]*>\s*', "", html)
        head = ['<link rel="icon" href="/favicon.ico" sizes="48x48">',
                '<link rel="icon" type="image/png" sizes="192x192" href="/Images/icon-192.png">',
                '<link rel="apple-touch-icon" sizes="180x180" href="/Images/apple-touch-icon.png">'] + head
    html = html.replace("</head>", "  " + "\n  ".join(head) + "\n</head>", 1)
    # links to the industry pages (helps Google find them)
    if (name in ("index.html", "solutions.html") or name.startswith("ai-receptionist-for-")) and "<footer" in html:
        prefix = "" if path == "index.html" else "../"
        i = html.rfind("<footer")
        html = html[:i] + _industry_links(prefix) + html[i:]
    return html



# ======================= SEO pages: comparisons, guides, FAQ (VS_PAGES_MARKER) =======================

_SEO["Pages/solutions.html"] = (
    "AI Answering Service for Every Business | Vocallus",
    "See how dental offices, salons, law firms, contractors, clinics and more use Vocallus to answer every call and book more appointments.")

_ART_DATE = "2026-10-11"
_PRICE_NOTE = ("Competitor prices are the starting prices listed publicly in October 2026 and can change. "
               "Check each company's website for current pricing.")

# Each article: path, kind, SEO title, SEO description, H1, lead, blocks, FAQ list
# Blocks: ("h2", text) ("p", html) ("ul", [html, ...]) ("table", [header...], [[cell...], ...]) ("note", html)
ARTICLES = [
    # ---------------------------------------------------------------- comparisons
    ("Pages/vocallus-vs-smith-ai.html", "compare",
     "Vocallus vs Smith.ai: AI Receptionist Comparison (2026) | Vocallus",
     "Comparing Vocallus and Smith.ai for small businesses: pricing, how each is billed, who answers your calls, and which one fits your business.",
     "Vocallus vs Smith.ai",
     "Both answer your business calls. Smith.ai offers AI and live human receptionists billed per call. "
     "Vocallus is an AI receptionist with flat monthly plans from $14.99. Here is how they compare.",
     [("h2", "The short answer"),
      ("p", "Choose <strong>Smith.ai</strong> if you want the option of live human receptionists, or you need them to work inside a CRM. "
            "Choose <strong>Vocallus</strong> if you run an appointment-based small business and want every call answered and booked "
            "for a flat monthly price."),
      ("h2", "Side by side"),
      ("table", ["", "Vocallus", "Smith.ai"],
       [["Starting price", "$14.99/month (Pro)", "About $95/month (AI receptionist)"],
        ["How you are billed", "Flat monthly plan with a minute allowance", "Per call, with overage per extra call"],
        ["Who answers", "Solana, an AI receptionist", "AI, or live human receptionists on their human plans"],
        ["Human receptionist plans", "No", "Yes, from about $292.50/month for 30 calls"],
        ["Books appointments", "Yes, into your Vocallus calendar", "Yes"],
        ["Call summaries and transcripts", "Yes, for every call", "Yes"],
        ["Try before you pay", "Free test call on the website", "See their website"]]),
      ("note", _PRICE_NOTE),
      ("h2", "Pricing: per call vs flat monthly"),
      ("p", "Smith.ai bills by the call, so your bill grows with every caller, including short ones. "
            "Vocallus charges one flat monthly price that includes up to 300 minutes on Pro and 1,000 on Max. "
            "Most small businesses use far less than that, so the price stays the same month to month."),
      ("p", "On Pro ($14.99/month) you connect your own Google AI key, and Google bills you a few cents a minute for the AI. "
            "On Max ($99.99/month) the AI is included."),
      ("h2", "Where Smith.ai is stronger"),
      ("ul", ["Live human receptionists are available if you want a person on every call.",
              "A long track record and a wide list of integrations with other business software.",
              "Good fit for firms that need detailed, scripted intake handled by people."]),
      ("h2", "Where Vocallus is stronger"),
      ("ul", ["Much lower starting price, with no per-call charges.",
              "Built for booking: Solana knows your services, how long each takes, and only offers times that fit.",
              "Your hours, after-hours rules and a backup number are set up in minutes from your dashboard.",
              "You can hear Solana on a free test call before you pay anything."]),
      ("h2", "Which should you pick?"),
      ("p", "If most of your calls are people booking, rescheduling or asking simple questions, Vocallus covers that for a fraction of the cost. "
            "If you need live people, or complex intake inside your CRM, Smith.ai is worth a look.")],
     [("Is Vocallus cheaper than Smith.ai?", "For most small businesses, yes. Vocallus starts at $14.99/month with a flat price, while Smith.ai's AI receptionist starts at about $95/month and bills per call."),
      ("Does Vocallus have human receptionists?", "No. Vocallus is an AI receptionist. If you want live people answering, Smith.ai or Ruby offer that."),
      ("Can I keep my phone number?", "Yes. Forward your existing number to your Vocallus number, and callers keep dialing the number they know.")]),

    ("Pages/vocallus-vs-ruby.html", "compare",
     "Vocallus vs Ruby Receptionists: Cost and Features (2026) | Vocallus",
     "Ruby uses live human receptionists billed by the minute. Vocallus is an AI receptionist from $14.99/month. Compare price, coverage and fit.",
     "Vocallus vs Ruby",
     "Ruby is a well-known live receptionist service: real people answer your calls, billed by the receptionist minute. "
     "Vocallus is an AI receptionist with flat monthly plans. Here is how to choose.",
     [("h2", "The short answer"),
      ("p", "Choose <strong>Ruby</strong> if you want a real person on every call and the budget fits. "
            "Choose <strong>Vocallus</strong> if you want every call answered and booked around the clock for a small, flat monthly price."),
      ("h2", "Side by side"),
      ("table", ["", "Vocallus", "Ruby"],
       [["Starting price", "$14.99/month (Pro)", "About $250/month for 50 receptionist minutes"],
        ["How you are billed", "Flat monthly plan with a minute allowance", "Per receptionist minute, with overage per extra minute"],
        ["Who answers", "Solana, an AI receptionist", "Live human receptionists"],
        ["Minutes included", "Up to 300 (Pro) or 1,000 (Max)", "50 to 500, depending on plan"],
        ["Books appointments", "Yes, into your Vocallus calendar", "Yes"],
        ["Try before you pay", "Free test call on the website", "See their website"]]),
      ("note", _PRICE_NOTE),
      ("h2", "Cost for a typical small business"),
      ("p", "Say you get 100 calls a month that average 2 minutes. That is about 200 minutes. "
            "On Ruby that is above the 100-minute plan (about $395/month), so you would need the 200-minute plan at about $720/month. "
            "On Vocallus it fits inside Pro ($14.99/month, plus a few dollars of Google AI usage) or Max ($99.99/month, AI included)."),
      ("h2", "Where Ruby is stronger"),
      ("ul", ["A real person answers, which some callers and industries prefer.",
              "Humans handle unusual or emotional calls with judgment.",
              "A long-established, trusted brand."]),
      ("h2", "Where Vocallus is stronger"),
      ("ul", ["A fraction of the price, with no per-minute billing.",
              "Answers every call at the same time, so callers never wait in a queue.",
              "Books straight into your calendar using your services and how long each one takes.",
              "Same price whether calls come at 2 PM or 2 AM."]),
      ("h2", "Which should you pick?"),
      ("p", "If a human voice is essential to your business, Ruby is a strong choice. If you mostly need calls answered, "
            "appointments booked and messages taken, Vocallus does that for much less.")],
     [("Is Vocallus a Ruby alternative?", "Yes, for businesses that want calls answered and booked without paying for live receptionist minutes."),
      ("Does Ruby use AI?", "Ruby is known for live human receptionists. Check their website for their current services."),
      ("How do I switch from Ruby to Vocallus?", "Sign up, set your hours and services, then forward your business number to your Vocallus number. You can test Solana with a free test call first.")]),

    ("Pages/vocallus-vs-goodcall.html", "compare",
     "Vocallus vs Goodcall: AI Receptionist Comparison (2026) | Vocallus",
     "Goodcall and Vocallus are both AI receptionists. Compare starting price, how each is billed, and which fits a small appointment-based business.",
     "Vocallus vs Goodcall",
     "Goodcall and Vocallus are both AI receptionists for small businesses. The biggest differences are price and how you are billed.",
     [("h2", "The short answer"),
      ("p", "Choose <strong>Goodcall</strong> if you want unlimited minutes and more custom call flows, and your caller count fits their plans. "
            "Choose <strong>Vocallus</strong> if you want the lowest monthly price and simple setup focused on booking appointments."),
      ("h2", "Side by side"),
      ("table", ["", "Vocallus", "Goodcall"],
       [["Starting price", "$14.99/month (Pro)", "About $79/month (Starter)"],
        ["How you are billed", "Flat monthly plan with a minute allowance", "By unique callers per month, with a fee per extra caller"],
        ["Minutes", "Up to 300 (Pro) or 1,000 (Max)", "Unlimited"],
        ["Who answers", "Solana, an AI receptionist", "An AI agent"],
        ["Books appointments", "Yes, into your Vocallus calendar", "Yes"],
        ["Try before you pay", "Free test call on the website", "Free trial (see their website)"]]),
      ("note", _PRICE_NOTE),
      ("h2", "Billing: minutes vs unique callers"),
      ("p", "Goodcall's plans are sized by how many different people call you each month. Vocallus plans are sized by minutes. "
            "If you get many short calls from different people, a minute-based plan usually costs less."),
      ("h2", "Where Goodcall is stronger"),
      ("ul", ["Unlimited minutes on every plan.",
              "More custom call flows on higher plans.",
              "Built-in options for teams with several staff."]),
      ("h2", "Where Vocallus is stronger"),
      ("ul", ["Starts at $14.99/month, about a fifth of Goodcall's starting price.",
              "Knows each service and how long it takes, so bookings always fit your schedule.",
              "Clear after-hours choices: take a message, book for later, forward to your phone, or play a closed message.",
              "Free test call before you pay."]),
      ("h2", "Which should you pick?"),
      ("p", "Both are solid AI receptionists. If price matters and your calls are mostly bookings and questions, start with Vocallus. "
            "If you need complex call flows for a larger team, compare Goodcall's higher plans.")],
     [("Is Vocallus cheaper than Goodcall?", "Yes. Vocallus starts at $14.99/month; Goodcall's Starter plan is listed at about $79/month."),
      ("Do both answer 24/7?", "Yes. Both are AI receptionists that can answer at any hour."),
      ("Can I try Vocallus first?", "Yes. You can make a free test call to Solana on the website before choosing a plan.")]),

    # ---------------------------------------------------------------- guides
    ("Pages/receptionist-cost-vs-ai.html", "guide",
     "How Much Does a Receptionist Cost vs an AI Receptionist? (2026) | Vocallus",
     "A full-time receptionist costs about $38,000 a year in pay alone. Compare the real cost of a receptionist, an answering service and an AI receptionist.",
     "How much does a receptionist cost vs AI?",
     "Answering the phone is essential, but the way you do it can cost anywhere from $15 to $4,000+ a month. "
     "Here is what each option really costs a small business.",
     [("h2", "Option 1: an in-house receptionist"),
      ("p", "In the US, receptionists earned a median of <strong>$18.27 an hour, about $38,010 a year</strong>, in May 2025, according to the "
            "<a class=\"underline\" href=\"https://www.bls.gov/ooh/office-and-administrative-support/receptionists.htm\" rel=\"noopener\" target=\"_blank\">U.S. Bureau of Labor Statistics</a>. "
            "That is pay only. Payroll taxes, benefits, training and time off add more on top."),
      ("p", "A full-time receptionist also covers about 40 hours of a 168-hour week. Calls at lunch, after hours, on weekends and "
            "while they are on another line still go to voicemail."),
      ("h2", "Option 2: a live answering service"),
      ("p", "Services with human receptionists usually charge by the minute or by the call. Public starting prices in 2026 include about "
            "$250/month for 50 receptionist minutes (Ruby) and about $292.50/month for 30 calls (Smith.ai's human plans). "
            "A busy month can cost several hundred to a few thousand dollars."),
      ("h2", "Option 3: an AI receptionist"),
      ("p", "AI receptionists answer day and night, and can book appointments and take messages. "
            "Prices range from about $15 to a few hundred dollars a month. Vocallus starts at $14.99/month."),
      ("h2", "Side by side"),
      ("table", ["", "In-house receptionist", "Live answering service", "AI receptionist"],
       [["Typical monthly cost", "About $3,200+ in pay alone", "About $250 to $1,000+", "About $15 to $300"],
        ["Hours covered", "Working hours", "Depends on plan", "24/7"],
        ["Calls at the same time", "One at a time", "Several", "All of them"],
        ["Books appointments", "Yes", "Usually", "Yes"],
        ["Handles unusual calls", "Best", "Good", "Good for routine calls; takes a message for the rest"]]),
      ("note", "Monthly in-house cost is the BLS median annual pay divided by 12, before taxes and benefits."),
      ("h2", "Which is right for you?"),
      ("ul", ["<strong>Mostly booking and simple questions?</strong> An AI receptionist covers it for the least money.",
              "<strong>Need a person in the office anyway?</strong> Keep your receptionist and use AI for lunch, after hours and overflow.",
              "<strong>Complex, sensitive calls all day?</strong> A human receptionist or live service is worth the cost."]),
      ("p", "Many businesses do both: staff answer during the day, and an AI receptionist picks up everything they miss.")],
     [("How much does a receptionist cost per year?", "The median US receptionist pay was about $38,010 a year in May 2025 (BLS), before taxes and benefits."),
      ("Is an AI receptionist cheaper than an answering service?", "Usually, yes. AI receptionists start around $15/month, while live answering services usually start around $250/month."),
      ("Can an AI receptionist replace a front desk?", "For answering, booking and messages, often yes. For in-person tasks like checking people in, you still need a person.")]),

    ("Pages/stop-missing-calls.html", "guide",
     "How to Stop Missing Calls as a Small Business (7 Ways) | Vocallus",
     "Every missed call can be a missed customer. Seven practical ways a small business can answer more calls, from call forwarding to an AI receptionist.",
     "How to stop missing calls as a small business",
     "When you are with a customer, under a car or on a roof, the phone keeps ringing. Many callers who reach voicemail simply call the "
     "next business on the list. Here are seven ways to catch more of those calls.",
     [("h2", "1. Find out how many calls you miss"),
      ("p", "Check your phone or carrier's call log for a normal week. Count missed calls, and note when they happen. "
            "Most businesses find clusters: lunch, early morning, after closing and busy afternoons."),
      ("h2", "2. Put your real hours everywhere"),
      ("p", "Make sure your hours are correct on Google, your website and social pages, so people call when someone can answer."),
      ("h2", "3. Forward calls when you are busy"),
      ("p", "Most phone companies offer \"forward when busy\" and \"forward when unanswered.\" Send those calls to a cell phone, a coworker or an answering service."),
      ("h2", "4. Make voicemail work harder"),
      ("p", "Keep the greeting short, say when you will call back, and ask for a name, number and reason. Then call back the same day."),
      ("h2", "5. Text back missed callers"),
      ("p", "A quick text like \"Sorry we missed you, how can we help?\" keeps the conversation going when you cannot pick up."),
      ("h2", "6. Let callers book without you"),
      ("p", "Many calls are just people trying to book. Online booking, or a receptionist who can book for you, removes those calls from your plate."),
      ("h2", "7. Use an AI receptionist for overflow and after hours"),
      ("p", "An AI receptionist like Vocallus answers within a couple of rings, 24/7. It can book appointments into your calendar, "
            "answer common questions and take messages, then send you a summary. You can use it for every call, "
            "or only after hours and when you are busy."),
      ("h2", "Putting it together"),
      ("ul", ["Measure missed calls for one week.",
              "Fix your listed hours.",
              "Turn on forwarding for busy and unanswered calls.",
              "Let an AI receptionist catch the rest, especially after hours."])],
     [("Why do customers hang up instead of leaving a voicemail?", "Many people would rather call another business than wait for a call back, especially for urgent jobs or quick bookings."),
      ("What is the cheapest way to answer every call?", "An AI receptionist is usually the cheapest way to answer 24/7. Vocallus starts at $14.99/month."),
      ("Can I keep my business number?", "Yes. Forward your existing number to an AI receptionist; callers keep dialing the number they know.")]),

    ("Pages/best-ai-receptionist-for-dental-offices.html", "guide",
     "Best AI Receptionist for Dental Offices (2026 Guide) | Vocallus",
     "What to look for in an AI receptionist for a dental office, and how Vocallus, Smith.ai, Goodcall and Ruby compare on price and fit.",
     "Best AI receptionist for dental offices (2026)",
     "Dental front desks juggle check-ins, insurance questions and a phone that never stops. An AI receptionist can answer the overflow "
     "and book patients 24/7. Here is what to look for. (We make Vocallus, so we have tried to keep this fair.)",
     [("h2", "What a dental office needs from an AI receptionist"),
      ("ul", ["<strong>Books the right appointment.</strong> A cleaning and a crown take different amounts of time.",
              "<strong>Answers after hours.</strong> Many patients call in the evening or on weekends.",
              "<strong>Handles common questions.</strong> Hours, location, parking and which insurance you take.",
              "<strong>Takes clear messages.</strong> Name, number and reason, so staff can call back fast.",
              "<strong>Fits your privacy needs.</strong> If you need a signed BAA for HIPAA, ask every vendor before you share patient health details on calls."]),
      ("h2", "How the options compare"),
      ("table", ["", "Starting price", "Who answers", "Best for"],
       [["Vocallus", "$14.99/month", "AI (Solana)", "Small practices that want booking and after-hours coverage at a low flat price"],
        ["Smith.ai", "About $95/month (AI)", "AI or live humans", "Practices that want the option of live receptionists"],
        ["Goodcall", "About $79/month", "AI", "Practices that want unlimited minutes"],
        ["Ruby", "About $250/month", "Live humans", "Practices that want a person on every call"]]),
      ("note", _PRICE_NOTE),
      ("h2", "Why dental offices use Vocallus"),
      ("ul", ["Add your services (cleanings, exams, whitening, emergencies) and how long each takes. Solana only offers times that fit.",
              "Set your hours and choose what happens after hours: book for later, take a message, forward or play a closed message.",
              "Get a summary and transcript of every call.",
              "Keep your number by forwarding it to Solana."]),
      ("p", "Vocallus is built for scheduling and messages. It does not connect to practice management software like Dentrix or Open Dental, "
            "so if you need that, ask vendors who offer those integrations."),
      ("h2", "How to choose"),
      ("p", "Make a test call to each one you are considering, ask it to book a cleaning, and listen. The one that sounds natural and gets the "
            "booking right is usually the one your patients will like too.")],
     [("Can an AI receptionist book dental appointments?", "Yes. Vocallus books into open times on your calendar and uses the length you set for each service."),
      ("Is an AI receptionist HIPAA compliant?", "It depends on the vendor. If you need a signed BAA, ask before you start, and avoid collecting health details on calls until you have one."),
      ("How much does an AI receptionist cost for a dental office?", "From about $15 to a few hundred dollars a month. Vocallus starts at $14.99/month.")]),

    # ---------------------------------------------------------------- FAQ
    ("Pages/faq.html", "faq",
     "Vocallus FAQ: Questions About Our AI Receptionist | Vocallus",
     "Answers to common questions about Vocallus: how Solana answers calls, pricing, minutes, keeping your number, after hours, booking and more.",
     "Frequently asked questions",
     "Everything you need to know about Vocallus and Solana, your AI receptionist.",
     [],
     [("What is Vocallus?", "Vocallus gives your business Solana, an AI receptionist that answers your phone 24/7, books appointments into your calendar, answers common questions and takes messages."),
      ("How does Solana answer my calls?", "You either forward your existing business number to your Solana number, or use a new local number from Vocallus. Solana picks up around the second ring."),
      ("Can I keep my current phone number?", "Yes. Turn on call forwarding with your phone company and send calls to your Solana number. Callers keep dialing the number they know."),
      ("Does it sound like a robot?", "Solana speaks in a natural voice and keeps replies short, like a real receptionist. You can hear her yourself with a free test call on the website."),
      ("How much does it cost?", "Pro is $14.99/month and you connect your own Google AI key (Google bills you a few cents a minute for the AI). Max is $99.99/month with the AI included and more voices."),
      ("How many minutes do I get?", "Pro includes up to 300 call minutes a month and Max includes up to 1,000. Each call counts in whole minutes, like a phone bill."),
      ("What happens if I run out of minutes?", "New calls ring your backup number instead, so you never miss a customer. Your minutes reset at the start of each month."),
      ("Can Solana book appointments?", "Yes. She checks your open times and books callers straight into your calendar. Add your services and how long each takes, and she only offers times that fit."),
      ("What happens after hours?", "You choose: Solana takes a message, books the caller for later, forwards the call to your phone, or plays a closed message and hangs up."),
      ("Will I know what happened on each call?", "Yes. Every call is saved with a summary and a transcript in your dashboard, and you can get a notification after each call."),
      ("Can I change what Solana says?", "Yes. You describe your business, services and anything she should know, and you can change her name and voice."),
      ("Does Solana give legal or medical advice?", "No. She answers questions about your business, books appointments and takes messages. Anything else, she offers to have someone call back."),
      ("Can I try it before paying?", "Yes. Make a free test call to Solana on the website and hear how she handles your business."),
      ("Is there a setup fee?", "No. Plans are monthly with no setup fee.")]),
]

for _a in ARTICLES:
    _SEO[_a[0]] = (_a[2], _a[3])


def _art_blocks(blocks):
    out = []
    for b in blocks:
        k = b[0]
        if k == "h2":
            out.append('<h2 class="mt-12 first:mt-0 text-[26px] sm:text-[30px] font-bold leading-[1.2] tracking-[-0.02em] text-[#111111]">' + b[1] + '</h2>')
        elif k == "p":
            out.append('<p class="mt-4 text-[16.5px] leading-[1.75] text-[#3d3e44]">' + b[1] + '</p>')
        elif k == "note":
            out.append('<p class="mt-3 text-[13px] leading-[1.6] text-[#8a8b91]">' + b[1] + '</p>')
        elif k == "ul":
            out.append('<ul class="mt-4 space-y-3">' + "".join(
                '<li class="flex items-start gap-3"><span class="mt-[10px] w-1.5 h-1.5 rounded-full bg-[#111111] shrink-0"></span>'
                '<span class="text-[16.5px] leading-[1.7] text-[#3d3e44]">' + i + '</span></li>' for i in b[1]) + '</ul>')
        elif k == "table":
            head, rows = b[1], b[2]
            th = "".join('<th class="text-left font-semibold text-[#111111] px-4 py-3 ' + ('w-[30%]' if n == 0 else '') + '">' + h + '</th>'
                         for n, h in enumerate(head))
            trs = "".join('<tr class="border-t border-neutral-100">' + "".join(
                '<td class="px-4 py-3 align-top ' + ('font-semibold text-[#111111]' if n == 0 else 'text-[#3d3e44]') + '">' + c + '</td>'
                for n, c in enumerate(r)) + '</tr>' for r in rows)
            out.append('<div class="mt-6 overflow-x-auto rounded-2xl border border-neutral-200">'
                       '<table class="w-full min-w-[560px] text-[14.5px] leading-[1.5]"><thead class="bg-neutral-50">'
                       '<tr>' + th + '</tr></thead><tbody>' + trs + '</tbody></table></div>')
    return "\n".join(out)


def _art_faq(faq, open_first=False):
    items = "".join(
        '<details class="group border-b border-neutral-200 py-5"' + (' open' if (open_first and n == 0) else '') + '>'
        '<summary class="flex items-center justify-between gap-4 cursor-pointer list-none text-[17px] font-semibold text-[#111111]">'
        + q + '<span class="shrink-0 w-7 h-7 rounded-full border border-neutral-200 flex items-center justify-center text-[18px] leading-none '
        'transition group-open:rotate-45">+</span></summary>'
        '<p class="mt-3 text-[16px] leading-[1.7] text-[#3d3e44]">' + a + '</p></details>'
        for n, (q, a) in enumerate(faq))
    return '<div class="border-t border-neutral-200">' + items + '</div>'


def _art_related(ctx, path):
    picks = [a for a in ARTICLES if a[0] != path and a[0] != "Pages/faq.html"][:5]
    links = "".join(
        '<a href="' + ctx.u(a[0])[:-5] + '" class="block rounded-2xl border border-neutral-200 p-5 hover:bg-neutral-50 transition">'
        '<div class="text-[12px] font-semibold uppercase tracking-[0.08em] text-[#8a8b91]">' + ("Comparison" if a[1] == "compare" else "Guide") + '</div>'
        '<div class="mt-1.5 text-[16px] font-semibold text-[#111111] leading-[1.35]">' + a[4] + '</div></a>' for a in picks)
    return ('<div class="max-w-[1100px] mx-auto"><h2 class="text-[24px] font-bold tracking-[-0.02em] text-[#111111]">Keep reading</h2>'
            '<div class="mt-6 grid sm:grid-cols-2 lg:grid-cols-3 gap-4">' + links + '</div></div>')


def _art_cta(ctx):
    return (
        '<div class="max-w-[760px] mx-auto text-center">'
        '<h2 class="text-3xl sm:text-4xl lg:text-[44px] font-bold leading-[1.12] tracking-[-0.03em] text-[#111111]">Never miss another call</h2>'
        '<p class="mt-5 text-[17px] leading-[1.6] text-[#55565B]">Set up Solana for your business in minutes. Try a free test call first.</p>'
        '<div class="mt-8 flex items-center justify-center gap-3 flex-wrap">'
        '<a href="' + ctx.u("Pages/signup.html") + '" class="btn-primary inline-flex items-center justify-center px-6 py-3.5 rounded-xl font-semibold text-[15px]">Try it free</a>'
        '<a href="' + ctx.u("Pages/pricing.html") + '" class="inline-flex items-center justify-center px-6 py-3.5 rounded-xl border border-neutral-300 font-semibold text-[15px] text-[#111111] hover:bg-neutral-50 transition">See pricing</a>'
        '</div></div>')


def _article_page(art):
    path, kind, seo_t, seo_d, h1, lead, blocks, faq = art

    def build(ctx):
        body = page_hero(h1, lead)
        if kind == "faq":
            inner = '<div class="max-w-[820px]">' + _art_faq(faq, True) + '</div>'
            body += section_wrap("faq", inner)
        else:
            meta = ('<p class="text-[13px] text-[#8a8b91]">Updated October 2026 · By the Vocallus team</p>')
            inner = ('<article class="max-w-[760px]">' + meta + '<div class="mt-8">' + _art_blocks(blocks) + '</div>'
                     + ('<h2 class="mt-14 text-[26px] sm:text-[30px] font-bold tracking-[-0.02em] text-[#111111]">Questions</h2>'
                        '<div class="mt-4">' + _art_faq(faq) + '</div>' if faq else '') + '</article>')
            body += ('\n<section id="article" class="bg-white"><div class="max-w-[1400px] mx-auto px-6 lg:px-12 pb-16 lg:pb-24">'
                     + inner + '</div></section>\n')
            body += section_wrap("more", _art_related(ctx, path))
        body += section_wrap("start", _art_cta(ctx), "bg-neutral-50")
        return seo_t.split(" | ")[0], seo_d, body, ""
    return build


for _a in ARTICLES:
    if not any(p == _a[0] for p, _ in PAGES):
        PAGES.append((_a[0], _article_page(_a)))


def _guide_links(prefix):
    links = "".join(
        '<a href="' + prefix + a[0][:-5] + '" class="px-4 py-2 rounded-full border border-neutral-200 '
        'text-[14px] font-semibold text-[#111111] hover:bg-neutral-50 transition">' + a[4] + '</a>' for a in ARTICLES)
    return ('\n<section id="vs-guides" class="bg-white"><div class="max-w-[1400px] mx-auto px-6 lg:px-12 pb-12 text-center">'
            '<p class="text-[13px] font-semibold uppercase tracking-[0.08em] text-[#55565B]">Guides and comparisons</p>'
            '<div class="mt-4 flex flex-wrap justify-center gap-2">' + links + '</div></div></section>\n')


_prev_rp_pages = render_page


def render_page(path, builder):
    html = _prev_rp_pages(path, builder)
    if "VS_PAGES_MARKER" in html:
        return html
    name = Path(path).name
    art = next((a for a in ARTICLES if a[0] == path), None)
    data = []
    if art:
        if art[1] != "faq":
            data.append({"@context": "https://schema.org", "@type": "Article", "headline": art[4],
                         "description": art[3], "datePublished": _ART_DATE, "dateModified": _ART_DATE,
                         "mainEntityOfPage": _seo_url(path),
                         "author": {"@type": "Organization", "name": "Vocallus", "url": SEO_SITE + "/"},
                         "publisher": {"@type": "Organization", "name": "Vocallus",
                                       "logo": {"@type": "ImageObject", "url": SEO_SITE + "/Images/logo.png"}}})
        if art[7]:
            data.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in art[7]]})
    tag = "<!-- VS_PAGES_MARKER -->"
    if data:
        tag += '\n  <script type="application/ld+json">' + _seo_json.dumps(data if len(data) > 1 else data[0]).replace("</", "<\\/") + "</script>"
    html = html.replace("</head>", "  " + tag + "\n</head>", 1)
    # guides + comparisons links (helps Google find them)
    if (name in ("index.html", "resources.html", "solutions.html") or name.startswith("ai-receptionist-for-") or art) and "<footer" in html:
        prefix = "" if path == "index.html" else "../"
        i = html.rfind("<footer")
        html = html[:i] + _guide_links(prefix) + html[i:]
    return html


# --- end deepseek_python.py ---


# ======================= Home page: website box, live call card, how it works (VH_HOME_MARKER) =======================

_HOME_MAIN = r"""<main class="flex-1"><!-- VH_HOME_MARKER -->
  <style>
    .vh-hero { position: relative; overflow: hidden; }
    .vh-vid { pointer-events: none; background: #fff; }
    @media (min-width: 1024px) { .vh-vid { position: absolute; top: 0; right: 0; height: 100%; width: auto; aspect-ratio: 16/9; max-width: none; } }
    @media (max-width: 1023px) { .vh-hero { flex-direction: column; padding-bottom: 0; } .vh-vid { order: 2; width: 100%; max-width: 420px; aspect-ratio: 4/5; object-fit: cover; margin-top: 12px; } }
    .vh-orb { position: relative; width: 52px; height: 52px; flex-shrink: 0; display: grid; place-items: center; }
    .vh-orb img { position: absolute; inset: 0; border-radius: 50%; }
    .vh-orb svg { position: relative; width: 24px; height: 24px; filter: drop-shadow(0 1px 4px rgba(90,30,0,.65)); }
    .vh-ic-stop, .vh-play.on .vh-ic-play { display: none; }
    .vh-play.on .vh-ic-stop { display: block; }
    .vh-play.on .vh-orb img { animation: vhOrb 6s linear infinite; }
    @keyframes vhOrb { to { transform: rotate(360deg); } }
    .vh-play[hidden], .vh-pause[hidden] { display: none; }
    .vh-play:focus-visible, .vh-pause:focus-visible { outline: 3px solid #C2500C; outline-offset: 3px; }
    .vh-pause { position: absolute; right: 16px; bottom: 16px; z-index: 11; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; background: #fff; border: 1px solid #d4d4d4; color: #55565B; }
    .vh-pause svg { width: 18px; height: 18px; } .vh-pause .g { display: none; } .vh-pause.off .p { display: none; } .vh-pause.off .g { display: block; }
    .vh-in { opacity: 0; animation: vhIn .45s cubic-bezier(.16,1,.3,1) forwards; }
    @keyframes vhIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
    .vh-bar { width: 3px; border-radius: 2px; background: #fff; height: 22px; transform: scaleY(.25); animation: vhBar 1.1s ease-in-out infinite alternate; }
    @keyframes vhBar { to { transform: scaleY(1); } }
    .vh-box:focus-within { border-color: #111111; box-shadow: 0 0 0 4px rgba(17,17,17,.08); }
    @media (prefers-reduced-motion: reduce) { .vh-in { animation: none; opacity: 1; } .vh-bar { animation: none; transform: scaleY(.6); } }
  </style>
  <section class="hero-fit vh-hero bg-white">
    <video id="vh-vid" class="vh-vid" muted playsinline preload="none" aria-hidden="true" tabindex="-1"></video>
    <div class="vh-copy relative z-10 max-w-[1400px] mx-auto px-6 lg:px-12 pt-10 lg:py-16 w-full">
      <div class="lg:max-w-[440px] xl:max-w-[600px]">
        <h1 class="text-4xl sm:text-5xl lg:text-[52px] xl:text-[68px] font-bold leading-[1.04] tracking-[-0.04em] text-[#111111]" style="text-wrap:balance">Answer calls 24/7 with Solana</h1>
        <p class="mt-6 text-[17px] sm:text-[19px] leading-[1.55] text-[#55565B] max-w-[540px]">She picks up when you can't, answers questions about your business, books appointments and takes messages. Paste your website and she sets herself up.</p>
        <form class="vh-site mt-9 max-w-[560px]" novalidate>
          <div class="vh-box flex flex-col sm:flex-row lg:flex-col xl:flex-row gap-2 rounded-2xl border border-neutral-300 bg-white p-2 transition">
            <label for="vh-url" class="sr-only">Your business website</label>
            <input id="vh-url" name="site" type="text" inputmode="url" autocomplete="url" autocapitalize="off" spellcheck="false" placeholder="yourbusiness.com" class="flex-1 min-w-0 bg-transparent px-4 py-3 text-[17px] text-[#111111] placeholder-neutral-500 focus:outline-none">
            <button type="submit" class="btn-primary inline-flex items-center justify-center px-6 py-3.5 rounded-xl font-bold text-[16px] tracking-[-0.01em]">Create my receptionist</button>
          </div>
          <p class="vh-msg mt-3 text-[14px] text-[#55565B]" role="status">Free to try. No card needed. <a href="Pages/signup.html" class="font-semibold text-[#111111] underline underline-offset-2">I don't have a website</a></p>
        </form>
        <button id="vh-play" type="button" class="vh-play mt-8 inline-flex items-center gap-3.5 rounded-full border border-neutral-300 bg-white py-2 pl-2 pr-6 text-left hover:border-[#C2500C] transition">
          <span class="vh-orb"><img src="Images/voices/solana.webp" alt="" width="52" height="52"><svg class="vh-ic-play" viewBox="0 0 24 24" fill="#fff" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg><svg class="vh-ic-stop" viewBox="0 0 24 24" fill="#fff" aria-hidden="true"><rect x="6.5" y="6.5" width="11" height="11" rx="1.5"/></svg></span>
          <span><span id="vh-play-t" class="block text-[16px] font-bold text-[#111111]">Hear a sample call</span><span class="block text-[13.5px] text-[#55565B]">Solana books a cleaning</span></span>
        </button>
      </div>
    </div>
    <button id="vh-pause" type="button" hidden aria-label="Pause animation" class="vh-pause"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path class="p" d="M7 5h4v14H7zM13 5h4v14h-4z"/><path class="g" d="M8 5v14l11-7z"/></svg></button>
  </section>

  <section class="bg-neutral-50">
    <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-20 lg:py-24">
      <h2 class="text-3xl sm:text-[42px] font-bold tracking-[-0.03em] leading-[1.1] text-[#111111] max-w-[640px]" style="text-wrap:balance">Ready for calls in three steps</h2>
      <ol class="mt-12 grid grid-cols-1 md:grid-cols-3 gap-10 md:gap-8">
        <li class="border-t-2 border-[#111111] pt-6"><span class="text-[15px] font-bold text-[#111111]">1</span><h3 class="mt-3 text-[21px] font-bold tracking-tight text-[#111111]">Paste your website</h3><p class="mt-2 text-[16px] leading-[1.6] text-[#55565B]">Solana reads your pages and learns your services, hours and common questions. You check it before it's saved.</p></li>
        <li class="border-t-2 border-[#111111] pt-6"><span class="text-[15px] font-bold text-[#111111]">2</span><h3 class="mt-3 text-[21px] font-bold tracking-tight text-[#111111]">Talk to her for free</h3><p class="mt-2 text-[16px] leading-[1.6] text-[#55565B]">Try a call in your browser and hear how she answers for your business. Change anything you don't like.</p></li>
        <li class="border-t-2 border-[#111111] pt-6"><span class="text-[15px] font-bold text-[#111111]">3</span><h3 class="mt-3 text-[21px] font-bold tracking-tight text-[#111111]">Get your number</h3><p class="mt-2 text-[16px] leading-[1.6] text-[#55565B]">Pick a local number and use it on its own, or forward your current line to it when you're busy or closed.</p></li>
      </ol>
    </div>
  </section>

  <section class="bg-white">
    <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-20 lg:py-24 grid grid-cols-1 lg:grid-cols-12 gap-12">
      <h2 class="lg:col-span-5 text-3xl sm:text-[42px] font-bold tracking-[-0.03em] leading-[1.1] text-[#111111]" style="text-wrap:balance">What happens on every call</h2>
      <dl class="lg:col-span-7 divide-y divide-neutral-200">
        <div class="pb-6"><dt class="text-[18px] font-bold text-[#111111]">Questions get answered</dt><dd class="mt-1 text-[16px] leading-[1.6] text-[#55565B]">Hours, services, location, whatever you've told her. If she doesn't know, she says so and takes a message.</dd></div>
        <div class="py-6"><dt class="text-[18px] font-bold text-[#111111]">Appointments go on your calendar</dt><dd class="mt-1 text-[16px] leading-[1.6] text-[#55565B]">She only offers times you're open and free, and repeats the booking back before she saves it.</dd></div>
        <div class="py-6"><dt class="text-[18px] font-bold text-[#111111]">You get a summary</dt><dd class="mt-1 text-[16px] leading-[1.6] text-[#55565B]">An alert on your device says who called and what they needed. The full conversation is in your call history.</dd></div>
        <div class="py-6"><dt class="text-[18px] font-bold text-[#111111]">You choose what happens after hours</dt><dd class="mt-1 text-[16px] leading-[1.6] text-[#55565B]">Take messages, book for later, forward to your phone, or play a closed message.</dd></div>
        <div class="pt-6"><dt class="text-[18px] font-bold text-[#111111]">You can still pick up</dt><dd class="mt-1 text-[16px] leading-[1.6] text-[#55565B]">Turn on I'm available and your phone rings first. If you don't answer, Solana does. When a caller asks for a person, she can ring you.</dd></div>
      </dl>
    </div>
  </section>

  <section class="bg-[#111111]">
    <div class="max-w-[1400px] mx-auto px-6 lg:px-12 py-20 lg:py-24 grid grid-cols-1 lg:grid-cols-12 gap-10 items-end">
      <div class="lg:col-span-6"><h2 class="text-3xl sm:text-[42px] font-bold tracking-[-0.03em] leading-[1.1] text-white" style="text-wrap:balance">Hear her answer for your business</h2><p class="mt-4 text-[17px] text-white/70">Plans start at $14.99 a month. <a href="Pages/pricing.html" class="font-semibold text-white underline underline-offset-2">See pricing</a></p></div>
      <form class="vh-site lg:col-span-6" novalidate>
        <div class="flex flex-col sm:flex-row gap-2 rounded-2xl bg-white p-2">
          <label for="vh-url2" class="sr-only">Your business website</label>
          <input id="vh-url2" name="site" type="text" inputmode="url" autocomplete="url" autocapitalize="off" spellcheck="false" placeholder="yourbusiness.com" class="flex-1 min-w-0 bg-transparent px-4 py-3 text-[17px] text-[#111111] placeholder-neutral-500 focus:outline-none">
          <button type="submit" class="btn-primary inline-flex items-center justify-center px-6 py-3.5 rounded-xl font-bold text-[16px]">Create my receptionist</button>
        </div>
        <p class="vh-msg mt-3 text-[14px] text-white/70" role="status"></p>
      </form>
    </div>
  </section>
  <script>
    (function () {
      // The call plays once and ends on the Vocallus screen. Sound starts by itself; if the browser blocks that, it joins in on the first click or tap.
      var v = document.getElementById('vh-vid'), play = document.getElementById('vh-play'), label = document.getElementById('vh-play-t'), pz = document.getElementById('vh-pause');
      if (!v) return;
      var small = matchMedia('(max-width: 1023px)'), still = matchMedia('(prefers-reduced-motion: reduce)').matches, audio = null;
      function pick() {
        var n = small.matches ? 'solana-call-phone' : 'solana-call';
        if (v.dataset.n === n) return false;
        v.dataset.n = n; v.poster = 'Images/' + n + '.webp?v=3'; v.src = 'Videos/' + n + '.mp4?v=3';
        return true;
      }
      function go() { v.muted = true; var p = v.play(); if (p && p.catch) p.catch(function () {}); }
      function seek(t) { try { v.currentTime = t; } catch (e) {} }
      function icon() { pz.hidden = false; pz.classList.toggle('off', v.paused); pz.setAttribute('aria-label', v.ended ? 'Play again' : v.paused ? 'Play animation' : 'Pause animation'); }
      ['play', 'pause', 'ended'].forEach(function (e) { v.addEventListener(e, icon); });
      function off() { if (audio) { audio.pause(); audio = null; } play.classList.remove('on'); label.textContent = 'Hear a sample call'; }
      function sound(from) {
        var a = audio = new Audio('Audio/sample-call.mp3');
        a.addEventListener('ended', off);
        a.addEventListener('error', function () { if (audio === a) off(); });
        if (from) a.addEventListener('loadedmetadata', function () { try { a.currentTime = from; } catch (e) {} }, { once: true });
        // The words on the phone follow the recording.
        a.addEventListener('playing', function () {
          if (audio !== a) return;
          play.classList.add('on'); label.textContent = 'Stop the sound';
          seek(a.currentTime); go();
        }, { once: true });
        return a.play();
      }
      pick();
      if (small.addEventListener) small.addEventListener('change', function () { if (pick() && !still) { off(); go(); } });
      if (still) icon();
      else if (document.hidden) go();
      else sound(0).catch(function () {                          // blocked: play it silently until the first click or tap
        off(); go(); label.textContent = 'Tap for sound';
        document.addEventListener('click', join);
        v.addEventListener('ended', function () { document.removeEventListener('click', join); if (!audio) label.textContent = 'Hear a sample call'; }, { once: true });
      });
      function join(e) {
        if (e.target.closest && e.target.closest('a, button, input, label, select, textarea')) return;
        document.removeEventListener('click', join);
        if (!audio && !v.paused) sound(v.currentTime).catch(off);
      }
      play.addEventListener('click', function () {
        document.removeEventListener('click', join);
        if (audio) return off();
        sound(1.9).catch(off);
        if (small.matches) v.scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'center' });
      });
      pz.addEventListener('click', function () {
        var was = !v.paused; off();
        if (was) v.pause(); else { if (v.ended) seek(0); go(); }
      });
      document.addEventListener('visibilitychange', function () { if (document.hidden) off(); });
    })();
    document.querySelectorAll('.vh-site').forEach(function (f) {
      f.addEventListener('submit', function (e) {
        e.preventDefault();
        var v = f.elements.site.value.trim(), host = '';
        try { host = new URL(/^https?:/i.test(v) ? v : 'https://' + v).hostname; } catch (err) {}
        if (!/\.[a-z]{2,}$/i.test(host)) { f.querySelector('.vh-msg').textContent = 'Enter your website, for example acmedental.com.'; f.elements.site.focus(); return; }
        try { localStorage.setItem('vc_site', v); } catch (err) {}
        window.location.href = 'Pages/signup.html';
      });
    });
  </script>
</main>
"""

_prev_rp_home = render_page
def render_page(path, builder):
    html = _prev_rp_home(path, builder)
    if path == "index.html":
        a, b = html.find("<main"), html.find("</main>")
        if a != -1 and b != -1:
            html = html[:a] + _HOME_MAIN + html[b + len("</main>"):]
    return _re_auth.sub(r"Answer every call, 24/7, with Solana.{1,9}the AI\s+receptionist\s+built\s+directly\s+into\s+your\s+business\s+phone\s+system[.]",
                        "Solana answers your calls 24/7, books appointments and takes messages.", html)


# ======================= app pages: look and phone layout (VC_APP) =======================
# Plain CSS on purpose: nothing here needs Assets/site.css to be made again.

_VC_APP_CSS = """
  <style>
    /* VC_APP */
    :root { --ink:#111; --mut:#6b6b70; --line:#ebebea; --soft:#f6f6f5; --peach:#f08a5d; }
    body.font-inter { font-family:'Plus Jakarta Sans',-apple-system,BlinkMacSystemFont,sans-serif; background:var(--soft); -webkit-font-smoothing:antialiased; }
    body > main, body > aside + main { background:#fff !important; border:1px solid var(--line) !important; border-radius:18px !important; margin:10px 10px 10px 0; height:auto !important; min-width:0; }
    main h1 { font-size:26px !important; font-weight:700 !important; letter-spacing:-.025em; color:var(--ink); line-height:1.2; }
    main h2 { font-weight:700 !important; letter-spacing:-.01em; }
    main .rounded-3xl { border-radius:18px; border-color:var(--line) !important; box-shadow:none !important; }
    main .uppercase, #vh-list .uppercase, aside .uppercase { text-transform:none !important; letter-spacing:0 !important; }
    main input:focus-visible, main textarea:focus-visible, main select:focus-visible, aside input:focus-visible, aside textarea:focus-visible { border-color:#111 !important; box-shadow:0 0 0 3px rgba(17,17,17,.08); }
    main button:focus-visible, main a:focus-visible, nav a:focus-visible, nav button:focus-visible, .va-row:focus-visible { outline:2px solid #111; outline-offset:2px; }
    .btn-primary { transition:background-color .15s ease, transform .1s ease; } .btn-primary:active { transform:scale(.98); }
    #vh-list .bg-black { background:var(--soft) !important; } #vh-list .bg-black svg { color:#111 !important; }

    main > div:has(> #vk-card) { display:flex; flex-direction:column; } #vk-card { order:5; margin-top:8px; }   /* calendar first, hours under it */
    aside[style*="translateX(100%)"] { box-shadow:none !important; }

    /* sidebar */
    body > nav { background:transparent !important; border:0 !important; }
    body > nav .app-bar { display:none; }
    body > nav .app-tab.bg-gray-200\\/80 { background:#fff !important; box-shadow:0 1px 2px rgba(0,0,0,.06), 0 0 0 1px var(--line); }
    body > nav .app-tab:not(.bg-gray-200\\/80):hover { background:rgba(0,0,0,.04) !important; }
    @media (min-width:1200px) {
      body > nav { width:216px !important; align-items:stretch !important; padding:22px 12px 16px !important; }
      body > nav > div { align-items:stretch !important; }
      body > nav > div:first-child > a { display:flex; align-items:center; gap:10px; padding:0 10px; margin-bottom:14px; }
      body > nav > div:first-child > a::after { content:'Vocallus'; font-size:18px; font-weight:800; letter-spacing:-.03em; color:var(--ink); }
      body > nav > div:first-child > a img { width:30px; height:30px; }
      body > nav .app-tab { flex-direction:row !important; justify-content:flex-start !important; gap:12px; padding:10px 12px !important; border-radius:11px; margin-top:2px !important; }
      body > nav .app-tab svg { margin:0 !important; width:19px; height:19px; } body > nav .app-tab span { font-size:14.5px !important; font-weight:600; letter-spacing:-.005em; }
      body > nav > div:last-child > * { margin-top:2px !important; }
      body > nav > div:last-child > a, #vu-acct { width:100% !important; height:auto !important; display:flex; align-items:center; justify-content:flex-start !important; gap:12px; padding:10px 12px !important; border-radius:11px !important; background:transparent !important; font-size:14.5px; font-weight:600; color:#6b7280; }
      body > nav > div:last-child > a:hover, #vu-acct:hover { background:rgba(0,0,0,.04) !important; color:#111; }
      body > nav > div:last-child > a::after { content:'Alerts'; } #vu-acct::after { content:'Account'; }
      body > nav > div:last-child > a > span { top:9px !important; left:25px; right:auto !important; }
    }

    /* home */
    .va-head { margin-bottom:20px; } .va-date { font-size:14px; color:var(--mut); margin-bottom:4px; } #banner-line { font-size:15px; color:var(--mut); margin-top:4px; }
    .va-hero { display:flex; align-items:center; gap:18px; padding:22px 24px; border-radius:18px; margin-bottom:16px; color:var(--ink);
      background:radial-gradient(120% 220% at 88% -30%, #ffb08a 0%, rgba(255,176,138,0) 58%), radial-gradient(90% 200% at 55% 130%, #ffe3a8 0%, rgba(255,227,168,0) 60%), linear-gradient(100deg,#fdeee6,#ffd9c7); }
    .va-orb { border-radius:50%; flex-shrink:0; box-shadow:0 4px 14px rgba(150,60,20,.18); }
    .va-hero-t { flex:1; min-width:0; } .va-hero-l { display:flex; align-items:center; gap:8px; font-size:14px; font-weight:600; color:#5b3a2b; min-height:21px; }
    .va-hero-n { font-size:26px; font-weight:700; letter-spacing:-.02em; line-height:1.25; }
    #va-dot { width:8px; height:8px; border-radius:50%; background:transparent; } .va-ok #va-dot { background:#138a43; } .va-off #va-dot { background:#8a5a44; }
    .va-hero-b { display:flex; gap:8px; flex-shrink:0; }
    .va-btn { font:600 14px/1 'Plus Jakarta Sans',sans-serif; padding:13px 17px; border-radius:11px; background:rgba(255,255,255,.8); color:#111; white-space:nowrap; transition:background-color .15s ease; } .va-btn:hover { background:#fff; }
    .va-btn[hidden] { display:none; } .va-dark { background:#111; color:#fff; } .va-dark:hover { background:#2a2a2a; }
    .va-card { border:1px solid var(--line); border-radius:18px; background:#fff; padding:20px 22px; min-width:0; }
    .va-stats { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:16px; margin-bottom:16px; }
    .va-lab { font-size:14px; font-weight:600; color:var(--mut); } .va-big { font-size:32px; font-weight:700; letter-spacing:-.03em; color:var(--ink); line-height:1.2; margin-top:8px; }
    .va-sub { font-size:13px; color:var(--mut); } .va-stat .va-sub { margin-top:4px; }
    .va-meter { height:6px; border-radius:6px; background:#efefee; overflow:hidden; margin:8px 0; } #minutes-bar { height:100%; min-width:4px; border-radius:6px; background:var(--peach); transition:width .4s ease; }
    .va-two { display:grid; grid-template-columns:minmax(0,1.7fr) minmax(0,1fr); gap:16px; margin-bottom:16px; }
    .va-ch { display:flex; align-items:baseline; justify-content:space-between; gap:14px; margin-bottom:14px; } .va-ch h2 { font-size:17px; color:var(--ink); }
    .va-ch a { font-size:13.5px; font-weight:600; color:var(--mut); } .va-ch a:hover { color:#111; }
    .va-chart { position:relative; display:flex; height:190px; border-bottom:1px solid #dcdcda; }
    .va-col { flex:1; display:flex; flex-direction:column; justify-content:flex-end; align-items:center; border-radius:10px 10px 0 0; } .va-col:hover { background:#f8f8f7; }
    .va-col span { font-size:13px; font-weight:700; color:var(--ink); margin-bottom:6px; } .va-col i { display:block; width:min(38px,56%); border-radius:6px 6px 0 0; background:#1a1a1a; } .va-now i { background:var(--peach); }
    .va-days { display:flex; margin-top:9px; font-size:13px; color:var(--mut); } .va-days div { flex:1; text-align:center; } .va-days div:last-child { color:#111; font-weight:700; }
    .va-none { font-size:14px; color:var(--mut); line-height:1.5; padding:10px 0; } .va-mid { position:absolute; inset:0; display:grid; place-items:center; }
    .va-next { display:flex; align-items:center; gap:13px; padding:8px; margin:0 -8px; border-radius:12px; } .va-next:hover { background:var(--soft); }
    .va-tile { width:44px; height:44px; border-radius:11px; background:var(--soft); display:flex; flex-direction:column; align-items:center; justify-content:center; line-height:1.15; flex-shrink:0; }
    .va-next:hover .va-tile { background:#fff; } .va-tile b { font-size:16px; } .va-tile span { font-size:11px; color:var(--mut); font-weight:600; }
    .va-grow { flex:1; min-width:0; } .va-t1 { font-size:14.5px; font-weight:600; color:var(--ink); } .va-t2 { font-size:13.5px; color:var(--mut); margin-top:2px; } .va-grow > div { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
    .va-calls { padding-bottom:10px; } .va-calls .va-ch { align-items:center; margin-bottom:8px; } .va-calls h2 { margin-right:auto; }
    .va-search { position:relative; } .va-search svg { position:absolute; left:11px; top:10px; width:16px; height:16px; color:#8a8a8e; }
    .va-search input { width:200px; font-size:14px; padding:8px 12px 8px 34px; border:1px solid var(--line); border-radius:10px; background:#fff; outline:none; }
    .va-row { display:flex; align-items:center; gap:14px; padding:13px 10px; margin:0 -10px; border-radius:12px; cursor:pointer; } .va-row:hover { background:var(--soft); }
    .va-ic { width:38px; height:38px; border-radius:50%; background:var(--soft); display:grid; place-items:center; flex-shrink:0; } .va-row:hover .va-ic { background:#fff; } .va-ic svg { width:16px; height:16px; }
    .va-end { text-align:right; flex-shrink:0; } .va-pill { display:inline-block; font-size:12px; font-weight:600; padding:3px 9px; border-radius:99px; }

    @media (max-width:1000px) { .va-stats { grid-template-columns:1fr 1fr; } .va-two { grid-template-columns:minmax(0,1fr); } }

    /* phones: menu along the bottom, logo + bell + account along the top */
    @media (max-width:767px) {
      body.font-inter { display:block; height:auto; min-height:100dvh; overflow:visible; background:#fff; padding:56px 0 calc(74px + env(safe-area-inset-bottom)); }
      html.vo-open body.font-inter { overflow:hidden; }
      body > nav { view-transition-name:none !important; position:static !important; display:block !important; width:0 !important; height:0; padding:0 !important; }
      body > nav::before { content:''; position:fixed; z-index:40; top:0; left:0; right:0; height:56px; background:rgba(255,255,255,.94); border-bottom:1px solid var(--line); }
      body > nav > div:first-child > a { position:fixed; z-index:41; top:12px; left:16px; margin:0; display:flex; align-items:center; gap:9px; }
      body > nav > div:first-child > a img { width:30px; height:30px; } body > nav > div:first-child > a::after { content:'Vocallus'; font-size:18px; font-weight:800; letter-spacing:-.03em; color:#111; }
      body > nav > div:first-child > div { position:fixed; z-index:41; left:0; right:0; bottom:0; width:auto !important; flex-direction:row !important; padding:6px 4px calc(6px + env(safe-area-inset-bottom)); background:rgba(255,255,255,.96); border-top:1px solid var(--line); }
      body > nav .app-tab { flex:1; margin:0 !important; padding:7px 0 !important; } body > nav .app-tab.bg-gray-200\\/80 { box-shadow:none; background:var(--soft) !important; } body > nav .app-tab span { font-size:11px !important; font-weight:600; }
      body > nav > div:last-child { position:fixed; z-index:41; top:8px; right:12px; width:auto !important; flex-direction:row !important; gap:4px; } body > nav > div:last-child > * { margin:0 !important; }
      body > nav > div:last-child > a, #vu-acct { width:40px; height:40px; display:grid; place-items:center; }
      body > main, body > aside + main { margin:0; border:0 !important; border-radius:0 !important; overflow:visible !important; }
      body > aside.w-\\[320px\\] { width:100%; border:0; border-top:1px solid var(--line); background:#fff; } body > aside .overflow-y-auto { overflow:visible; }
      main .px-8 { padding-left:16px !important; padding-right:16px !important; } main .py-8 { padding-top:20px !important; padding-bottom:28px !important; } main .p-7, main .p-6 { padding:18px !important; }
      main h1 { font-size:24px !important; }
      input:not([type=time]):not([type=checkbox]):not([type=radio]), textarea { font-size:16px !important; }
      #va-pop { left:12px !important; right:12px; width:auto; bottom:calc(84px + env(safe-area-inset-bottom)) !important; } #va-toast { left:12px !important; bottom:calc(84px + env(safe-area-inset-bottom)); }
      #demo-banner, #paid-banner { bottom:calc(84px + env(safe-area-inset-bottom)); }
      .va-hero { flex-wrap:wrap; padding:18px; gap:14px; } .va-hero-n { font-size:23px; } .va-hero-b { width:100%; } .va-btn { flex:1; text-align:center; }
      .va-stats, .va-two { gap:10px; margin-bottom:10px; } .va-hero { margin-bottom:10px; } .va-card { padding:16px; } .va-big { font-size:27px; margin-top:4px; } .va-chart { height:150px; }
      .va-search input { width:150px; font-size:14px !important; } .va-end .va-t2 { font-size:12px; } .va-row { align-items:flex-start; } .va-row .va-grow .va-t2 { white-space:normal; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; }
      .vh-btn { padding-left:14px !important; padding-right:14px !important; white-space:nowrap; }
      #vk-days > div { padding-left:12px; padding-right:10px; gap:10px; } #vg-cal .ml-auto.flex { margin-left:0; width:100%; flex-wrap:wrap; } #vg-cal .ml-auto.flex > button { padding-left:12px; padding-right:12px; } #vg-cal .vg-v { padding-left:12px; padding-right:12px; }
      #vk-card { padding:14px !important; } #vk-days > div > div:first-child { width:74px; font-size:13px; } #vk-days .vk-tog { zoom:.9; } #vk-days .vk-open { gap:5px; } #vk-days input { padding:6px 4px; font-size:12px !important; min-width:0; flex:1; } #vk-days input::-webkit-calendar-picker-indicator { display:none; }
    }
    @media (prefers-reduced-motion:reduce) { #minutes-bar, .btn-primary { transition:none; } }
  </style>
"""

_VC_HERO_JS = """
  <script>
    /* VC_HERO_MARKER */
    (function () {
      var num = document.getElementById('right-number'), plan = document.getElementById('right-plan'), name = document.getElementById('right-agent-name');
      var box = document.getElementById('va-hero'), copy = document.getElementById('va-copy'), cta = document.getElementById('va-cta');
      if (!box) return;
      function set(id, t) { document.getElementById(id).textContent = t; }
      function paint() {
        var n = num.textContent, who = name.textContent || 'Solana', paid = plan.textContent && plan.textContent !== 'None';
        if (!n) return;
        var has = n !== 'None';
        box.className = 'va-hero ' + (has && paid ? 'va-ok' : 'va-off');
        set('va-state', has && paid ? who + ' is ready for calls' : has ? 'Phone calls need a plan' : who + ' isn\\u2019t taking calls yet');
        set('va-num', has ? n : paid ? 'Pick your phone number' : 'Choose a plan to get a number');
        copy.hidden = !has;
        cta.textContent = has && paid ? 'Test ' + who : paid ? 'Get a number' : 'See plans';
        cta.href = has && paid ? 'solana.html' : paid ? 'dashboard.html#number' : 'pricing.html';
      }
      new MutationObserver(paint).observe(num.parentNode, { childList: true, characterData: true, subtree: true });
      copy.addEventListener('click', function () {
        navigator.clipboard.writeText(num.textContent).then(function () { copy.textContent = 'Copied'; setTimeout(function () { copy.textContent = 'Copy number'; }, 1200); });
      });
    })();
  </script>
"""

# ======================= "I'm available": your phone rings first (VC_TEAM) =======================

_VC_TEAM_JS = """
  <style>
    #vt { border: 1px solid var(--line); border-radius: 18px; margin-bottom: 16px; background: #fff; overflow: hidden; } #vt.on { border-color: #138a43; }
    #vt-top { display: flex; align-items: center; gap: 18px; width: 100%; padding: 18px 24px; text-align: left; } #vt-top > span:first-child { flex: 1; min-width: 0; }
    #vt-top strong { display: block; font-size: 18px; font-weight: 700; letter-spacing: -.01em; color: var(--ink); } #vt-top small { display: block; font-size: 14.5px; line-height: 1.5; color: var(--mut); margin-top: 2px; }
    #vt .vt-sw { position: relative; width: 60px; height: 35px; border-radius: 99px; background: #cfcfd3; flex-shrink: 0; transition: background .2s; } #vt .vt-sw::after { content: ''; position: absolute; top: 3px; left: 3px; width: 29px; height: 29px; border-radius: 50%; background: #fff; box-shadow: 0 1px 3px rgba(0,0,0,.25); transition: transform .2s cubic-bezier(.4,0,.2,1); }
    #vt [aria-checked="true"] .vt-sw { background: #138a43; } #vt [aria-checked="true"] .vt-sw::after { transform: translateX(25px); }
    #vt-set { display: flex; flex-wrap: wrap; gap: 14px; padding: 2px 24px 18px; } #vt-set[hidden] { display: none; } #vt-set label { font-size: 13px; font-weight: 600; color: var(--mut); }
    #vt-set input, #vt-set select { display: block; margin-top: 5px; height: 42px; border: 1px solid #dcdcda; border-radius: 10px; padding: 0 12px; font: 500 15px 'Plus Jakarta Sans',sans-serif; color: var(--ink); background: #fff; }
    #vt-ph { width: 180px; } #vt-cus { display: flex; gap: 10px; } #vt-cus[hidden] { display: none; } #vt-msg { flex-basis: 100%; font-size: 13.5px; line-height: 1.55; color: var(--mut); } #vt-msg.bad { color: #c81e1e; font-weight: 600; }
    @media (max-width: 767px) { #vt { margin-bottom: 10px; } #vt-top { padding: 16px; } #vt-set { padding: 0 16px 16px; } #vt-ph, #vt-set select, #vt-set label { width: 100%; } #vt-cus { width: 100%; } }
  </style>
  <script type="module">
    /* VC_TEAM_MARKER */
    const hero = document.getElementById('va-hero');
    if (hero) {
      const $ = (id) => document.getElementById(id), box = document.createElement('section');
      box.id = 'vt';
      box.innerHTML = '<button id="vt-top" type="button" role="switch" aria-checked="false"><span><strong>I’m available</strong><small id="vt-say">Loading</small></span><span class="vt-sw"></span></button>' +
        '<div id="vt-set" hidden><label>Phone to ring<input id="vt-ph" type="tel" autocomplete="tel" placeholder="(555) 123-4567"></label>' +
        '<label>When<select id="vt-wh"><option value="open">My business hours</option><option value="custom">Hours I pick</option><option value="always">Any time</option></select></label>' +
        '<div id="vt-cus" hidden><label>From<input id="vt-fr" type="time" value="09:00"></label><label>To<input id="vt-to" type="time" value="17:00"></label></div>' +
        '<p id="vt-msg" role="status"></p></div>';
      hero.insertAdjacentElement('afterend', box);
      let d = null, uid = null, fs = null, db = null, auth = null, wantOn = false;
      const ten = (v) => { let x = String(v || '').replace(/[^0-9]/g, ''); if (x.length === 11 && x[0] === '1') x = x.slice(1); return /^[2-9][0-9]{9}$/.test(x) ? x : ''; };
      const nice = (v) => { const x = ten(v); return x ? '(' + x.slice(0, 3) + ') ' + x.slice(3, 6) + '-' + x.slice(6) : ''; };
      const mins = (t) => { const p = String(t).split(':').map(Number); return p[0] * 60 + p[1]; };
      function inHours() {                          // same rule as the phone server
        if (d.teamWhen === 'always') return true;
        const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: d.timezone || 'America/Chicago', hour12: false, weekday: 'short', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date()).map(x => [x.type, x.value]));
        const now = (Number(p.hour) % 24) * 60 + Number(p.minute);
        if (d.teamWhen === 'custom') { const a = mins(d.teamFrom || '09:00'), b = mins(d.teamTo || '17:00'); return a <= b ? now >= a && now < b : now >= a || now < b; }
        const day = p.weekday.toLowerCase(), h = d.hours ? d.hours[day] : { open: '09:00', close: '17:00', closed: day === 'sat' || day === 'sun' };
        return !!(h && !h.closed && now >= mins(h.open) && now < mins(h.close));
      }
      function msg(t, bad) { $('vt-msg').textContent = t; $('vt-msg').className = bad ? 'bad' : ''; }
      function paint() {
        const on = d.teamOn === true && !!ten(d.teamPhone), same = ten(d.teamPhone) && ten(d.teamPhone) === ten(d.forwardingFrom), show = on || wantOn;
        box.classList.toggle('on', on); $('vt-top').setAttribute('aria-checked', show);
        $('vt-say').textContent = !show ? 'Off. Solana answers every call. Turn this on to have your phone ring first.'
          : !on ? 'Add your phone number to turn this on.'
          : !inHours() ? 'On, but it is outside the hours you picked. Solana is answering for now.'
          : same ? 'On. Solana rings your phone when a caller asks for a person.'
          : 'On. Your phone rings first. Solana answers if you don’t pick up in about 4 rings.';
        $('vt-set').hidden = !show;
        if (document.activeElement !== $('vt-ph')) $('vt-ph').value = nice(d.teamPhone) || $('vt-ph').value;
        $('vt-wh').value = ['open', 'custom', 'always'].indexOf(d.teamWhen) !== -1 ? d.teamWhen : 'open';
        $('vt-cus').hidden = $('vt-wh').value !== 'custom';
        [['vt-fr', d.teamFrom || '09:00'], ['vt-to', d.teamTo || '17:00']].forEach(x => { if (document.activeElement !== $(x[0])) $(x[0]).value = x[1]; });
        if (on) msg(same ? 'This is the phone that forwards to Solana, so it already rings before she does.' : 'When you pick up, press 1 to take the call. Calls you take use your plan minutes too.');
      }
      async function save(o) {
        if (!uid) return;
        try { await fs.updateDoc(fs.doc(db, 'users', uid), o); } catch (e) { msg('Could not save: ' + e.message, true); paint(); }
      }
      $('vt-top').onclick = () => {
        if (!d) return;
        const on = d.teamOn === true && !!ten(d.teamPhone);
        if (on || wantOn) { wantOn = false; msg(''); if (on) return save({ teamOn: false }); return paint(); }
        if (ten(d.teamPhone)) return save({ teamOn: true, teamWhen: d.teamWhen || 'open' });
        wantOn = true; paint(); $('vt-ph').focus();
      };
      function phone() {
        const v = ten($('vt-ph').value);
        if (!v) { if ($('vt-ph').value.trim() || !wantOn) msg('Enter a 10-digit US phone number.', true); return; }
        if (v === ten(d.phoneNumber)) return msg('That is your Solana number. Use your own phone.', true);
        if (v === ten(d.teamPhone) && d.teamOn) return;
        wantOn = false; save({ teamPhone: '+1' + v, teamOn: true, teamWhen: $('vt-wh').value });
      }
      $('vt-ph').addEventListener('change', phone);
      $('vt-ph').addEventListener('input', () => { const x = $('vt-ph').value.replace(/[^0-9]/g, ''); if (x.length === 10 && x[0] !== '1') phone(); });
      $('vt-wh').onchange = () => { $('vt-cus').hidden = $('vt-wh').value !== 'custom'; save({ teamWhen: $('vt-wh').value }); };
      ['vt-fr', 'vt-to'].forEach(id => { $(id).onchange = () => {
        if (!$('vt-fr').value || !$('vt-to').value) return;
        if ($('vt-fr').value === $('vt-to').value) return msg('The two times can’t be the same.', true);
        save({ teamFrom: $('vt-fr').value, teamTo: $('vt-to').value });
      }; });
      setInterval(() => { if (d && !wantOn) paint(); }, 60000);
      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        db = fs.getFirestore(app); auth = getAuth(app);
        onAuthStateChanged(auth, (user) => {
          if (!user) return;
          uid = user.uid;
          fs.onSnapshot(fs.doc(db, 'users', uid), (snap) => { d = snap.exists() ? snap.data() : {}; paint(); }, () => {});
        });
      } catch (e) { console.error(e); }
    }
  </script>
"""

# ======================= Solana page: what she asks before booking (VC_ASK) =======================

_VC_ASK_JS = """
  <script type="module">
    /* VC_ASK_MARKER */
    const prompt = document.getElementById('system-prompt'), at = prompt && prompt.parentElement;
    if (at) {
      const $ = (id) => document.getElementById(id), box = document.createElement('div');
      const f = 'w-full rounded-xl border border-gray-200 px-3.5 py-2.5 text-[13.5px] leading-[1.5] focus:outline-none focus:border-gray-400 bg-white', l = 'block text-[12.5px] text-gray-500 mb-1 mt-3';
      box.innerHTML = '<div class="text-[13px] font-semibold text-gray-700">Before she books</div>' +
        '<p class="text-[12px] text-gray-400 mt-0.5">Solana always gets their full name and the right phone number.</p>' +
        '<label class="' + l + '" for="vq-ad">Ask for their address</label><select id="vq-ad" class="' + f + '"><option value="auto">Only when the job is at their place</option><option value="always">Always</option><option value="never">Never</option></select>' +
        '<label class="flex items-center gap-2.5 text-[13.5px] text-gray-800 mt-3 cursor-pointer"><input id="vq-em" type="checkbox" class="w-4 h-4 accent-black">Ask for their email</label>' +
        '<label class="' + l + '" for="vq-ex">Anything else to ask?</label><textarea id="vq-ex" rows="2" maxlength="300" placeholder="What is leaking, and is the water off?" class="' + f + '" style="resize:vertical"></textarea>' +
        '<label class="' + l + '" for="vq-nx">What happens after they book?</label><textarea id="vq-nx" rows="2" maxlength="300" placeholder="Mike will call you when he is on the way." class="' + f + '" style="resize:vertical"></textarea>' +
        '<p id="vq-st" role="status" class="text-[12px] text-gray-400 mt-1.5" style="min-height:18px"></p>';
      at.parentNode.insertBefore(box, at);
      let d = null, uid = null, fs = null, db = null, auth = null, t = null;
      const M = [['vq-ad', 'askAddress', 'value', 'auto'], ['vq-em', 'askEmail', 'checked', false], ['vq-ex', 'askExtra', 'value', ''], ['vq-nx', 'bookingNext', 'value', '']];
      function paint() { M.forEach(m => { if (document.activeElement !== $(m[0])) $(m[0])[m[2]] = d[m[1]] == null ? m[3] : d[m[1]]; }); }
      async function save() {
        clearTimeout(t);
        if (!uid || !d) return;
        const o = {}; M.forEach(m => { let v = $(m[0])[m[2]]; if (typeof v === 'string') v = v.trim(); if (v !== (d[m[1]] == null ? m[3] : d[m[1]])) o[m[1]] = v; });
        if (!Object.keys(o).length) return;
        try { await fs.updateDoc(fs.doc(db, 'users', uid), o); $('vq-st').textContent = 'Saved. Used on your next call.'; } catch (e) { $('vq-st').textContent = 'Could not save: ' + e.message; }
      }
      M.forEach(m => { $(m[0]).addEventListener('change', save); $(m[0]).addEventListener('input', () => { clearTimeout(t); t = setTimeout(save, 1200); }); });
      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        db = fs.getFirestore(app); auth = getAuth(app);
        onAuthStateChanged(auth, (user) => {
          if (!user) return;
          uid = user.uid;
          fs.onSnapshot(fs.doc(db, 'users', uid), (snap) => { d = snap.exists() ? snap.data() : {}; paint(); }, () => {});
        });
      } catch (e) { console.error(e); }
    }
  </script>
"""

# ======================= Number page: move a number to Vocallus (VC_PORT) =======================

_VC_PORT_JS = """
  <script type="module">
    /* VC_PORT_MARKER */
    const panel = document.getElementById('panel-number');
    if (panel) {
      const $ = (id) => document.getElementById(id), box = document.createElement('section');
      box.className = 'bg-white rounded-3xl border border-gray-100 p-6 sm:p-8 mt-6'; box.hidden = true; panel.appendChild(box);
      const f = 'w-full rounded-xl border border-gray-200 px-4 py-3 text-[15px] focus:outline-none focus:border-gray-400 bg-white';
      const nice = (v) => { const x = String(v || '').replace(/[^0-9]/g, '').slice(-10); return '(' + x.slice(0, 3) + ') ' + x.slice(3, 6) + '-' + x.slice(6); };
      const H = '<h2 class="text-[18px] text-gray-900 mb-1">Move your number to Vocallus</h2>';
      let d = null, uid = null, fs = null, db = null, auth = null, last = '', open = false;
      const field = (id, label, ph, more) => '<div><label for="' + id + '" class="block text-[13px] font-semibold text-gray-700 mb-1.5">' + label + '</label><input id="' + id + '" class="' + f + '" placeholder="' + ph + '" ' + (more || '') + '></div>';
      function paint() {
        const p = d.portRequest || {}, paid = d.plan === 'pro' || d.plan === 'max', key = [paid, p.status, p.phone, open].join();
        box.hidden = !paid;
        if (!paid || key === last) return;
        last = key;
        if (p.status === 'requested' || p.status === 'submitted' || p.status === 'done') {
          box.innerHTML = H + '<p class="text-[14.5px] text-gray-600 leading-[1.6]"></p>';
          box.lastChild.textContent = p.status === 'done' ? nice(p.phone) + ' is on Vocallus now. You can cancel your old phone plan if you no longer need it.'
            : p.status === 'submitted' ? nice(p.phone) + ' is being moved. This can take a few weeks. Keep your old phone plan until it is finished, or you could lose the number.'
            : 'We got your request for ' + nice(p.phone) + '. We will email you for a recent phone bill to prove it is yours. Keep your old phone plan for now.';
          return;
        }
        box.innerHTML = H + '<p class="text-[14px] text-gray-600 leading-[1.6]">' + (p.status === 'problem' ? '<b>Your last request could not be finished.</b> Check your details and try again. ' : '') + 'Your number leaves your old phone company and lives here for good. It can take a few weeks. Most people don’t need this: call forwarding is faster and keeps your phone the way it is.</p>' +
          (!open ? '<button id="vm-open" type="button" class="mt-4 px-4 py-2.5 rounded-xl border border-gray-200 text-[14px] font-semibold hover:bg-gray-50">Move my number</button>' :
          '<form id="vm-form" class="grid sm:grid-cols-2 gap-4 mt-5" novalidate>' + field('vm-ph', 'Number to move', '(555) 123-4567', 'type="tel" autocomplete="tel"') + field('vm-ca', 'Phone company now', 'Verizon') + field('vm-na', 'Name on the phone bill', 'Ace Plumbing LLC') + field('vm-ad', 'Address on the phone bill', '123 Main St, Spring, TX 77373', 'autocomplete="street-address"') +
            '<label class="sm:col-span-2 flex items-start gap-2.5 text-[14px] text-gray-800 leading-[1.5] cursor-pointer"><input id="vm-ok" type="checkbox" class="mt-0.5 w-4 h-4 accent-black flex-shrink-0">This number is mine, and I want to move it. When it moves, my old phone company stops service on it.</label>' +
            '<div class="sm:col-span-2 flex items-center gap-3 flex-wrap"><button id="vm-go" class="btn-primary px-5 py-3 rounded-xl font-semibold text-[14px]">Send request</button><span id="vm-er" role="status" class="text-[13.5px] font-semibold text-red-600"></span></div></form>');
        if (!open) { $('vm-open').onclick = () => { open = true; paint(); $('vm-ph').focus(); }; return; }
        $('vm-ph').value = d.forwardingFrom ? nice(d.forwardingFrom) : ''; $('vm-na').value = d.company || '';
        $('vm-form').onsubmit = async (e) => {
          e.preventDefault();
          const go = $('vm-go'), er = $('vm-er'); go.disabled = true; go.textContent = 'Checking'; er.textContent = '';
          try {
            const tok = await auth.currentUser.getIdToken();
            let r; try { r = await fetch('https://site--vocallus-bridge--y2bwrgfqb8qs.code.run/api/numbers/port', { method: 'POST', headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/json' },
              body: JSON.stringify({ phone: $('vm-ph').value, carrier: $('vm-ca').value, name: $('vm-na').value, address: $('vm-ad').value, agree: $('vm-ok').checked }) }); } catch (x) { throw new Error('Could not reach Vocallus. Try again.'); }
            const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || 'Something went wrong. Try again.');
            open = false;
          } catch (x) { er.textContent = x.message; }
          go.disabled = false; go.textContent = 'Send request';
        };
      }
      try {
""" + _DP_FB + """
        const { getAuth, onAuthStateChanged } = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js");
        fs = await import("https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js");
        db = fs.getFirestore(app); auth = getAuth(app);
        onAuthStateChanged(auth, (user) => {
          if (!user) return;
          uid = user.uid;
          fs.onSnapshot(fs.doc(db, 'users', uid), (snap) => { d = snap.exists() ? snap.data() : {}; paint(); }, () => {});
        });
      } catch (e) { console.error(e); }
    }
  </script>
"""

# ======================= Privacy + Terms (VC_LEGAL) =======================
# First drafts in plain English. Have a lawyer read them before you rely on them.

_LEGAL_DATE = "December 28, 2026"
_LEGAL = [
    ("Pages/privacy.html", "Privacy Policy", "What Vocallus collects, why, who helps us run it, and how to delete it.", [
        ("p", "This policy covers vocallus.com and the Vocallus phone service. We run a phone receptionist for businesses. That means we handle two kinds of information: details about our customers (the businesses), and details about the people who call them."),
        ("h2", "What we collect from customers"),
        ("ul", ["Your name, email and sign-in details.", "Your business details: name, website, services, hours, phone numbers and what you want Solana to say.",
                "Your plan and payment status. Card numbers go straight to Stripe. We never see or store them.",
                "If you add your own AI key, we store it so your calls can use it."]),
        ("h2", "What we collect from callers"),
        ("ul", ["Their phone number, and the time and length of the call.", "What was said, as text, plus a short summary.",
                "Anything they give Solana to book or leave a message, such as a name, address or email."]),
        ("p", "Call audio is passed to our AI provider while the call is happening. We do not keep a recording of it. We keep the written version."),
        ("p", "When you call a business that uses Vocallus, that business decides how your information is used. Please contact them first with questions about your call."),
        ("h2", "How we use it"),
        ("ul", ["To answer calls, book appointments, take messages and show the business its call history.", "To bill for plans, send alerts you turn on, and give support.", "To keep the service working and stop abuse."]),
        ("p", "We do not sell personal information, and we do not use it for advertising."),
        ("h2", "Companies that help us run Vocallus"),
        ("ul", ["Google: sign-in, database, alerts and AI.", "OpenAI: AI for calls, only if a customer picks it.", "Twilio: phone numbers and calls.", "Stripe: payments.", "Netlify and Northflank: hosting."]),
        ("p", "They get only what they need to do their job, and they have their own privacy policies. We may also share information if the law requires it."),
        ("h2", "How long we keep it"),
        ("p", "We keep account and call information while your account is open. You can delete your account from the dashboard at any time. That erases your calls, calendar and settings from our database. Stripe and Twilio keep some records longer because of tax and phone laws."),
        ("h2", "Your choices"),
        ("p", "You can ask to see, fix or delete your information by emailing hello@vocallus.com. Depending on where you live, the law may give you more rights, and we will respect them."),
        ("h2", "Storage in your browser"),
        ("p", "We use your browser's storage to keep you signed in and remember simple settings. We do not use advertising cookies."),
        ("h2", "Security"),
        ("p", "Information is encrypted while it travels between you and us. Each customer can only see their own calls. No system is perfectly safe, so please use a strong password and tell us right away if something looks wrong."),
        ("h2", "Health information and children"),
        ("p", "Vocallus is not set up for HIPAA. Do not use it to collect medical details. The service is for businesses and is not meant for children under 13."),
        ("h2", "Changes"),
        ("p", "If we change this policy, we will update this page and the date at the top. Questions? Email hello@vocallus.com."),
    ]),
    ("Pages/terms.html", "Terms of Service", "The rules for using Vocallus: plans, billing, calls and what each of us is responsible for.", [
        ("p", "These terms are the agreement between you and Vocallus. By making an account or using the service, you agree to them. If you sign up for a business, you confirm you are allowed to do that. You must be at least 18."),
        ("h2", "What Vocallus does"),
        ("p", "Solana is an AI receptionist. She answers calls to your Vocallus number, answers questions using what you give her, books appointments, takes messages and can ring your phone. AI can make mistakes. Check your bookings and messages, and keep your business details up to date."),
        ("h2", "Not for emergencies"),
        ("p", "Vocallus can't call 911 and should not be the only way to reach you in an emergency."),
        ("h2", "Plans and billing"),
        ("ul", ["Plans are billed each month until you cancel. The current prices are on the pricing page.", "Each plan includes a set number of call minutes a month. Each call counts in whole minutes. Calls that ring through to you count too.",
                "When your minutes run out, calls go to your backup number if you set one. If not, callers hear a short message.",
                "You can cancel any time by deleting your account in the dashboard or emailing hello@vocallus.com. Payments already made are not refunded unless the law says so.",
                "If you use your own AI key, that company bills you separately."]),
        ("h2", "Phone numbers"),
        ("p", "If you delete a number or your account, a number we gave you is released and you may not get it back. If you ask us to move your own number here, you confirm it is yours. Keep your old phone plan until the move is finished."),
        ("h2", "Your responsibilities"),
        ("ul", ["Follow the laws that apply to your business and your calls. Some places require you to tell callers that they are talking to an AI, or that a call is being written down. That is your job, and you can add it to what Solana says.",
                "Do not use Vocallus for spam, scams, harassment, or anything illegal.", "Do not use it to collect card numbers, medical details or other very sensitive information.",
                "Do not try to break, copy or overload the service.", "Keep your sign-in private."]),
        ("h2", "Your content"),
        ("p", "Your business details and call history are yours. You let us use them only to run the service for you."),
        ("h2", "Ending service"),
        ("p", "You can stop any time. We may pause or close an account that breaks these terms, does not pay, or puts others at risk. When it is fair to do so, we will warn you first."),
        ("h2", "No promises of perfection"),
        ("p", "We work hard to keep Vocallus running, but it is provided as is. We can't promise it will never go down, miss a call or make a mistake. As far as the law allows, we are not responsible for lost profits or lost business, and the most we would owe you is what you paid us in the 3 months before the problem."),
        ("h2", "Changes"),
        ("p", "We may update these terms. If a change matters, we will post it here and tell you by email or in the dashboard. Using Vocallus after that means you accept it. Questions? Email hello@vocallus.com."),
    ]),
]


def _legal_page(item):
    path, title, lead, blocks = item

    def build(ctx):
        html = _art_blocks(blocks).replace(">Security</h2>", ' id="security">Security</h2>')
        body = page_hero(title, lead) + (
            '\n<section class="bg-white"><div class="max-w-[1400px] mx-auto px-6 lg:px-12 pb-16 lg:pb-24"><article class="max-w-[760px]">'
            '<p class="text-[13px] text-[#8a8b91]">Last updated ' + _LEGAL_DATE + '</p><div class="mt-8">' + html + '</div></article></div></section>\n')
        return title, lead, body, ""
    return build


for _l in _LEGAL:
    if not any(p == _l[0] for p, _ in PAGES):
        PAGES.append((_l[0], _legal_page(_l)))


_prev_rp_app = render_page


def render_page(path, builder):
    html = _prev_rp_app(path, builder)
    if path.split("/")[-1] in _APP_NAMES_AUTH:
        html = html.replace("</head>", _VC_APP_CSS + "</head>", 1)
        if path.endswith("dashboard.html"):
            i = html.rfind("</body>")
            html = html[:i] + _VC_HERO_JS + _VC_TEAM_JS + _VC_PORT_JS + html[i:]
        if path.endswith("solana.html"):
            i = html.rfind("</body>")
            html = html[:i] + _VC_ASK_JS + html[i:]
    return html


# ======================= Speed: ready-made styles, no blocking scripts, loading logo (VC_FAST) =======================
# Assets/site.css holds the styles for every class the pages use. If you add new classes, it has to be made again
# (npx tailwindcss@3 -i in.css -o Assets/site.css --minify --content "index.html,Pages/*.html").

import hashlib as _hashlib
_CSS_FILE = ROOT / "Assets" / "site.css"
_CSS_VER = _hashlib.md5(_CSS_FILE.read_bytes()).hexdigest()[:8] if _CSS_FILE.exists() else ""
_FB_URL = "https://www.gstatic.com/firebasejs/10.12.2/firebase-"
_prev_rp_fast = render_page


def render_page(path, builder):
    html = _prev_rp_fast(path, builder)
    up = "" if path == "index.html" else "../"
    if _CSS_VER:
        html = html.replace('  <script src="https://cdn.tailwindcss.com"></script>\n', "")
        html = html.replace("</head>", '  <link rel="stylesheet" href="' + up + "Assets/site.css?v=" + _CSS_VER + '">\n</head>', 1)
    html = html.replace('lucide.min.js"></script>',
                        'lucide.min.js" defer></script>\n  <script>document.addEventListener("DOMContentLoaded", function () { if (window.lucide) lucide.createIcons(); });</script>', 1)
    pre = ""
    if path.split("/")[-1] in ("dashboard.html", "solana.html", "calendar.html", "history.html", "login.html", "signup.html", "checkout.html"):
        pre = "".join('  <link rel="modulepreload" crossorigin href="' + _FB_URL + m + '.js">\n' for m in ("app", "auth", "firestore"))
    return html.replace("  <link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">", _LOADER_CSS + pre + "  <link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">", 1)


if __name__ == "__main__":
    build()