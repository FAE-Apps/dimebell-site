#!/usr/bin/env python3
"""Build the Dimebell support site (GitHub Pages, served from the root of main).

Usage:
    python3 build.py            # sync content/ from ../dimebell, then render HTML
    python3 build.py --no-sync  # render from the committed content/ only

Sources (copied into content/ so the site builds without the app repo):
    ../dimebell/docs/legal/{terms,charge-authorization,privacy}.md
    ../dimebell/docs/design/copy.json   (name, tagline, platform limits, how it works)
    ../dimebell/docs/design/tokens.json (colors)

Requires: pip install markdown
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
APP = ROOT.parent / "dimebell"
SOURCES = {
    "terms.md": APP / "docs/legal/terms.md",
    "charge-authorization.md": APP / "docs/legal/charge-authorization.md",
    "privacy.md": APP / "docs/legal/privacy.md",
    "copy.json": APP / "docs/design/copy.json",
    "tokens.json": APP / "docs/design/tokens.json",
}
LEGAL = [
    ("terms", "terms.md"),
    ("privacy", "privacy.md"),
    ("charge-authorization", "charge-authorization.md"),
]
SUPPORT_EMAIL = "mike@formeragencyexecs.com"


# Only these files may sit in content/: this repo is public. docs/legal/README.md (internal attorney
# notes and risk ranking) must never be copied here.
PUBLIC_CONTENT = set(SOURCES)


def check_public_content():
    extra = sorted(p.name for p in CONTENT.iterdir() if p.is_file() and p.name not in PUBLIC_CONTENT)
    if extra:
        raise SystemExit(f"content/ has files that must not be public: {extra}")


def sync():
    if not APP.is_dir():
        print(f"note: {APP} not found, using committed content/")
        return
    CONTENT.mkdir(exist_ok=True)
    for name, src in SOURCES.items():
        shutil.copyfile(src, CONTENT / name)


def md(text):
    return markdown.markdown(text, extensions=["tables", "sane_lists"], output_format="html5")


def fix_links(text):
    # Legal docs link to each other as sibling .md files; map to site paths.
    for slug, file in LEGAL:
        text = text.replace(f"]({file})", f"](../{slug}/)")
    return text


def css(tokens):
    lt, dk = tokens["color"]["light"], tokens["color"]["dark"]
    keys = ["bg", "surface", "surfaceAlt", "text", "textMuted", "primary", "onPrimary", "accent", "accentFill", "border", "focus"]

    def vars_(c):
        return "".join(f"--{k}:{c[k]};" for k in keys)

    return f"""
:root{{{vars_(lt)}color-scheme:light dark}}
@media (prefers-color-scheme:dark){{:root{{{vars_(dk)}}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--text);font:17px/24px -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}}
a{{color:var(--primary)}}
a:focus-visible{{outline:3px solid var(--focus);outline-offset:2px}}
header,main,footer{{max-width:760px;margin:0 auto;padding:0 20px}}
header{{display:flex;align-items:center;justify-content:space-between;padding-top:24px;padding-bottom:24px;flex-wrap:wrap;gap:12px}}
.brand{{display:flex;align-items:center;gap:12px;font-weight:800;font-size:22px;text-decoration:none;color:var(--text)}}
.brand img{{width:40px;height:40px;border-radius:9px}}
nav a{{margin-left:16px;font-size:15px;font-weight:500;text-decoration:none}}
nav a:first-child{{margin-left:0}}
h1{{font-size:40px;line-height:46px;font-weight:800;margin:32px 0 12px}}
h2{{font-size:22px;line-height:28px;margin:32px 0 12px}}
h3{{font-size:17px;line-height:22px}}
.lead{{font-size:22px;line-height:30px;color:var(--textMuted)}}
.hero{{text-align:center;padding:48px 0}}
.hero img{{width:128px;height:128px;border-radius:28px}}
.badge{{display:inline-block;margin-top:24px;padding:12px 24px;border-radius:999px;background:var(--primary);color:var(--onPrimary);font-weight:600}}
.card{{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:16px 24px;margin:16px 0}}
.card>:first-child{{margin-top:8px}}
.muted{{color:var(--textMuted);font-size:15px}}
.notice{{background:var(--surfaceAlt);border-radius:12px;padding:12px 16px;font-size:15px}}
table{{border-collapse:collapse;width:100%;font-size:15px;line-height:20px;display:block;overflow-x:auto}}
th,td{{border-bottom:1px solid var(--border);padding:8px;text-align:left;vertical-align:top}}
th{{background:var(--surfaceAlt)}}
code{{font-size:14px}}
footer{{padding-top:48px;padding-bottom:48px;color:var(--textMuted);font-size:13px}}
footer a{{color:var(--textMuted);margin-right:16px}}
"""


def page(title, body, depth, copy):
    up = "../" * depth
    name = copy["brand"]["appName"]
    full_title = name if title == name else f"{title} · {name}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(copy['brand']['tagline'])}">
<link rel="icon" href="{up}assets/favicon.png">
<link rel="stylesheet" href="{up}assets/site.css">
</head>
<body>
<header>
<a class="brand" href="{up or './'}"><img src="{up}assets/icon.png" alt="">{html.escape(name)}</a>
<nav><a href="{up}support/">Support</a><a href="{up}terms/">Terms</a><a href="{up}privacy/">Privacy</a></nav>
</header>
<main>
{body}
</main>
<footer>
<p><a href="{up}terms/">Terms of Use</a><a href="{up}privacy/">Privacy Policy</a><a href="{up}charge-authorization/">Fee Authorization</a><a href="{up}support/">Support</a></p>
<p>{html.escape(name)} is for adults 18 and older in the US. It is an alarm with small fees, not a sleep or health product.</p>
</footer>
</body>
</html>
"""


def write(rel, text):
    out = ROOT / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {rel}")


def how_it_works(description):
    """Turn the App Store description's CAPS sections into FAQ-style cards."""
    blocks, cur = [], None
    for line in description.split("\n"):
        line = line.strip()
        if not line:
            continue
        if re.fullmatch(r"[A-Z0-9 :'()&,.-]+", line) and len(line) > 3:
            cur = {"title": re.sub(r"\bdime jar\b", "Dime Jar", line.capitalize(), flags=re.I), "items": []}
            blocks.append(cur)
        elif cur is not None:
            cur["items"].append(line.lstrip("• ").strip())
    out = []
    for b in blocks:
        items = "".join(f"<li>{html.escape(i)}</li>" for i in b["items"])
        out.append(f'<div class="card"><h3>{html.escape(b["title"])}</h3><ul>{items}</ul></div>')
    return "\n".join(out)


def without_shared_lead(promo, tagline):
    """DJ-39: drop the promo's leading sentences that the hero tagline already says."""
    sentences = re.split(r"(?<=[.!?])\s+", promo.strip())
    while sentences and sentences[0] in tagline:
        sentences.pop(0)
    return " ".join(sentences)


# JQ-23 / JQ-24 / JQ-25 release check: the public pages are what App Review and iPhone users read.
# No draft banner, no other mobile platform, no card-era or internal engineering wording.
BANNED = re.compile(
    r"\b(Draft|Android|Stripe|stakes?|card charges?|tab|Expo Go|demo only|postAlert|setAlarmClock|App Group)\b", re.I
)


def check_public_pages():
    problems = []
    for p in sorted(ROOT.glob("**/*.html")):
        text = re.sub(r"<[^>]+>", " ", p.read_text(encoding="utf-8"))
        for m in BANNED.finditer(text):
            problems.append(f"{p.relative_to(ROOT)}: {m.group(0)!r} in ...{text[max(0, m.start() - 50):m.end() + 30].strip()}...")
    if problems:
        raise SystemExit("public pages fail the release check:\n" + "\n".join(problems))


def build():
    copy = json.loads((CONTENT / "copy.json").read_text())
    tokens = json.loads((CONTENT / "tokens.json").read_text())
    name, tagline = copy["brand"]["appName"], copy["brand"]["tagline"]

    write("assets/site.css", css(tokens).lstrip())

    promo = without_shared_lead(copy["appStore"]["promoText"], tagline)
    landing = f"""<section class="hero">
<img src="assets/icon.png" alt="{html.escape(name)} app icon">
<h1>{html.escape(name)}</h1>
<p class="lead">{html.escape(tagline)}</p>
<p>{html.escape(promo)}</p>
<span class="badge">Coming soon to the App Store</span>
</section>
<p class="muted" style="text-align:center"><a href="support/">Support</a> · <a href="terms/">Terms</a> · <a href="privacy/">Privacy</a> · <a href="charge-authorization/">Fee Authorization</a></p>
"""
    write("index.html", page(name, landing, 0, copy))

    for slug, file in LEGAL:
        text = (CONTENT / file).read_text()
        title = re.search(r"^#\s+(.+)$", text, re.M).group(1).strip()
        if "[" in re.sub(r"\[[^\]]*\]\([^)]*\)", "", text):
            raise SystemExit(f"{file} still has a [PLACEHOLDER]; fill it before publishing")
        body = md(fix_links(text))
        write(f"{slug}/index.html", page(title, body, 1, copy))

    pl = copy["platformLimits"]
    support = f"""<h1>Support</h1>
<p class="lead">Questions, a fee to dispute, or something not ringing right? We're here.</p>
<div class="card">
<h2>Contact us</h2>
<p>Email <strong>{html.escape(SUPPORT_EMAIL)}</strong>. For a fee, include the alarm date. You can also dispute any fee in the app within 30 days (Dime Jar &rarr; the fee &rarr; Dispute).</p>
<p>There is no account. To remove your data, open Settings &rarr; Erase all data. Anything left in your Dime Jar is given up; the app shows the amount before you confirm. Purchase refunds go through Apple at reportaproblem.apple.com.</p>
</div>
<h2>How Dimebell works</h2>
{how_it_works(copy["appStore"]["description"])}
<h2>{html.escape(pl["title"])}</h2>
<p>{html.escape(pl["lead"])}</p>
<ul>
<li>{html.escape(pl["iphone"])}</li>
<li>{html.escape(pl["neverSure"])}</li>
<li>{html.escape(pl["stop"])}</li>
</ul>
"""
    write("support/index.html", page("Support", support, 1, copy))

    for src, dst in [("icon.png", "assets/icon.png"), ("favicon.png", "assets/favicon.png")]:
        p = APP / "assets/images" / src
        if p.exists():
            shutil.copyfile(p, ROOT / dst)


if __name__ == "__main__":
    if "--no-sync" not in sys.argv:
        sync()
    check_public_content()
    build()
    check_public_pages()
