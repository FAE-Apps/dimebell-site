#!/usr/bin/env python3
"""Build the Dimebell support site (GitHub Pages, served from the root of main).

Usage:
    python3 build.py            # sync content/ from ../dimebell, then render HTML
    python3 build.py --no-sync  # render from the committed content/ only

Sources (copied into content/ so the site builds without the app repo):
    ../dimebell/docs/legal/{terms,charge-authorization,privacy}.md
    ../dimebell/docs/design/copy.json   (name, tagline, platform limits, how it works)
    ../dimebell/docs/design/tokens.json (colors)

Launch day: set STORE_STATUS below to "preorder" or "live" and rebuild. That turns the "Coming soon"
badge into an App Store button and adds the Smart App Banner on every page.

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
BASE_URL = "https://fae-apps.github.io/dimebell-site/"

# "soon" until the app has a public App Store page, then "preorder" or "live".
STORE_STATUS = "soon"
APP_ID = "6846474954"
# The account provider ID. After launch, check it against a link made in App Store Connect > App Analytics > Campaigns.
PROVIDER_TOKEN = "129312181"

# Fee examples on the home, support and snooze-fee pages. check_fee_terms() stops the build if the synced
# fee authorization no longer says the same thing.
SNOOZE_MINUTES, LATE_MINUTES = 10, 30
SNOOZE_CENTS, LATE_CENTS, DAY_CAP_CENTS = 10, 100, 200

DESCRIPTIONS = {
    "": "An iPhone alarm with optional snooze fees: $0.10 a snooze, capped at $2 a day. One alarm is free.",
    "support/": "Get help with Dimebell: contact us, dispute a fee, and see how alarms, fees and the Dime Jar work.",
    "terms/": "The terms for using Dimebell, the alarm with small snooze fees.",
    "privacy/": "What Dimebell keeps on your phone, and the little that leaves it.",
    "charge-authorization/": "Every Dimebell fee, limit and rule you agree to before fees can start.",
    "snooze-fees/": "How an alarm that charges you to snooze works: what each snooze costs, the daily cap, and who keeps the money.",
}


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


def money(cents):
    return f"${cents // 100}" if cents % 100 == 0 else f"${cents / 100:.2f}"


def fee_after(snoozes):
    """Fees for one alarm stopped at the ring that follows this many snoozes, with no Grace used."""
    late = LATE_CENTS if snoozes * SNOOZE_MINUTES > LATE_MINUTES else 0
    return min(snoozes * SNOOZE_CENTS + late, DAY_CAP_CENTS)


def check_fee_terms():
    text = (CONTENT / "charge-authorization.md").read_text().replace("**", "")
    for want in (
        f"Snooze: ${SNOOZE_CENTS / 100:.2f} each time you tap Snooze ({SNOOZE_MINUTES} minutes)",
        f"Late: ${LATE_CENTS / 100:.2f} if an alarm is not stopped within {LATE_MINUTES} minutes",
        f"${DAY_CAP_CENTS / 100:.2f} a day",
    ):
        if want not in text:
            raise SystemExit(f"fee examples in build.py don't match charge-authorization.md: {want!r} not found")


def fee_table():
    rows = [("Up at the first ring", 0), ("Snooze once", 1), ("Snooze twice", 2), ("Snooze three times", 3), ("Snooze four times", 4)]
    body = "".join(f"<tr><td>{label}</td><td>{money(fee_after(n))}</td></tr>" for label, n in rows)
    return f"""<table class="fees"><thead><tr><th>Your morning</th><th>Fee</th></tr></thead><tbody>{body}
<tr><td>The most in one day</td><td>{money(DAY_CAP_CENTS)}</td></tr></tbody></table>
<p class="muted">Each snooze is {SNOOZE_MINUTES} minutes and costs {money(SNOOZE_CENTS)}. If the alarm still isn't stopped {LATE_MINUTES} minutes after it first rang, there is a {money(LATE_CENTS)} late fee, once per alarm. A fourth snooze runs past that mark, which is why the price jumps. Fees are optional: they stay off until you sign the fee authorization and fill your Dime Jar.</p>"""


def store_cta():
    if STORE_STATUS == "soon":
        return '<span class="badge">Coming soon to the App Store</span>'
    label = {"preorder": "Pre-order on the App Store", "live": "Get it on the App Store"}[STORE_STATUS]
    url = f"https://apps.apple.com/us/app/id{APP_ID}"
    if PROVIDER_TOKEN:
        url += f"?pt={PROVIDER_TOKEN}&amp;ct=site-hero&amp;mt=8"
    return f'<a class="badge" href="{url}">{label}</a>'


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
.hero .phone{{width:260px;max-width:70%;height:auto;border-radius:0;margin-top:40px}}
@media (min-width:720px){{.hero.split{{display:grid;grid-template-columns:1fr 280px;gap:40px;align-items:center;text-align:left}}.hero .phone{{width:280px;max-width:100%;margin-top:0}}}}
a.badge:hover{{text-decoration:underline}}
.fees td:last-child,.fees th:last-child{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
table.fees{{display:table}}
.badge{{display:inline-block;text-decoration:none;margin-top:24px;padding:12px 24px;border-radius:999px;background:var(--primary);color:var(--onPrimary);font-weight:600}}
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


def page(title, body, path, copy):
    """path is the page's address under BASE_URL: "" for home, "support/" and so on."""
    up = "../" * path.count("/")
    name = copy["brand"]["appName"]
    full_title = f"{name}: snooze costs a dime" if title == name else f"{title} · {name}"
    share_title = "Snooze costs a dime" if title == name else full_title
    desc, url = DESCRIPTIONS[path], BASE_URL + path
    banner = "" if STORE_STATUS == "soon" else f'\n<meta name="apple-itunes-app" content="app-id={APP_ID}">'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{html.escape(name)}">
<meta property="og:title" content="{html.escape(share_title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE_URL}assets/share.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Snooze costs a dime. Dimebell, an alarm clock for iPhone.">
<meta name="twitter:card" content="summary_large_image">{banner}
<link rel="icon" href="{up}assets/favicon.png">
<link rel="stylesheet" href="{up}assets/site.css">
</head>
<body>
<header>
<a class="brand" href="{up or './'}"><img src="{up}assets/icon.png" alt="">{html.escape(name)}</a>
<nav><a href="{up}snooze-fees/">Snooze fees</a><a href="{up}support/">Support</a><a href="{up}terms/">Terms</a><a href="{up}privacy/">Privacy</a></nav>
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

    landing = f"""<section class="hero split">
<div>
<h1>Snooze costs a dime.</h1>
<p class="lead">{html.escape(name)} is an iPhone alarm that can take {money(SNOOZE_CENTS)} when you snooze. Get up at the first ring and it takes nothing. One alarm is free.</p>
{store_cta()}
</div>
<img class="phone" src="assets/ring.png" width="560" height="1181" alt="The {html.escape(name)} alarm ringing at 7:00 AM. The snooze button reads Snooze, $0.10, above a large Stop button.">
</section>
<h2>What a morning costs</h2>
{fee_table()}
<h2>Before you start</h2>
<div class="card">
<ul>
<li>One alarm is free and rings with fees off: no purchase, no sign-up.</li>
<li>Snooze fees are optional. Turn them on by signing the fee authorization and filling a Dime Jar: packs are In-App Purchases from $4.99, and fees come out of the jar.</li>
<li>Fees stop at $2 a day, $10 a week and $30 a month. An empty jar means no fees, never a debt.</li>
<li>No ring, no charge. If the app can't confirm your alarm rang, there is no fee.</li>
<li>Dispute any fee in the app within 30 days and it goes back in your jar.</li>
<li>Dimebell Plus ($29.99 a year with a 7-day free trial, or $5.99 a month) adds unlimited alarms, your full history and Grace: with fees on, on-time mornings earn cover for a snooze. Grace is not money.</li>
</ul>
</div>
<h2>Who keeps the dimes?</h2>
<p>We do, after Apple takes its share of each pack. We'd rather you kept them. <a href="snooze-fees/">More about snooze fees</a></p>
"""
    write("index.html", page(name, landing, "", copy))

    for slug, file in LEGAL:
        text = (CONTENT / file).read_text()
        title = re.search(r"^#\s+(.+)$", text, re.M).group(1).strip()
        if "[" in re.sub(r"\[[^\]]*\]\([^)]*\)", "", text):
            raise SystemExit(f"{file} still has a [PLACEHOLDER]; fill it before publishing")
        body = md(fix_links(text))
        write(f"{slug}/index.html", page(title, body, f"{slug}/", copy))

    pl = copy["platformLimits"]
    support = f"""<h1>Support</h1>
<p class="lead">Questions, a fee to dispute, or something not ringing right? We're here.</p>
<div class="card">
<h2>Contact us</h2>
<p>Email <strong>{html.escape(SUPPORT_EMAIL)}</strong>. For a fee, include the alarm date. You can also dispute any fee in the app within 30 days (Dime Jar &rarr; the fee &rarr; Dispute).</p>
<p>There is no account. To remove your data, open Settings &rarr; Erase all data. Anything left in your Dime Jar is given up; the app shows the amount before you confirm. Purchase refunds go through Apple at reportaproblem.apple.com.</p>
</div>
<h2>What a morning costs</h2>
{fee_table()}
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
    write("support/index.html", page("Support", support, "support/", copy))

    answers = f"""<h1>An alarm that charges you to snooze</h1>
<p class="lead">{html.escape(name)} can take {money(SNOOZE_CENTS)} from a prepaid jar each time you tap Snooze, if you turn fees on. Here is how that works, and the questions people ask first.</p>
<h2>What does a snooze cost?</h2>
{fee_table()}
<h2>Can it run up a big bill?</h2>
<p>No. All fees together stop at $2 a day, $10 a week and $30 a month, and you can set lower limits. Fees come only out of the Dime Jar you filled. When it's empty, alarms you already set still ring with no fees. We never have your card, and you never owe a debt.</p>
<h2>Who keeps the money?</h2>
<p>We do. You buy a pack through Apple, Apple takes its share, and the rest goes to FAE Apps, which makes {html.escape(name)}. It doesn't go to charity, and what's in the jar can't be cashed out. Get up on time and the jar stays as it is.</p>
<h2>So you profit when I fail?</h2>
<p>When you snooze, yes, up to the cap. That's why the limits are low, why every fee sends a notice, and why every dispute you make in the app within 30 days is approved. You can pause fees or revoke your agreement in Settings any time.</p>
<h2>What if the alarm doesn't ring?</h2>
<p>No ring, no charge. If your phone was off, or the app has no record that the alarm rang, it takes no fee.</p>
<h2>What about sick days?</h2>
<p>You get 4 sick days every 30 days. Use one up to 12 hours after the alarm and that alarm's fees go back in your jar. For a vacation, pause for as long as you need.</p>
<h2>What do I need?</h2>
<p>An iPhone with iOS 26 or later. You must be 18 or older and in the US. One alarm is free. For snooze fees, sign the fee authorization and fill a Dime Jar: $4.99 adds $5, $9.99 adds $10 and $19.99 adds $20. Dimebell Plus adds unlimited alarms for $29.99 a year (7-day free trial) or $5.99 a month.</p>
<p>{store_cta()}</p>
<p class="muted">The full rules are in the <a href="../charge-authorization/">Fee Authorization</a> and <a href="../terms/">Terms</a>.</p>
"""
    write("snooze-fees/index.html", page("An alarm that charges you to snooze", answers, "snooze-fees/", copy))

    # Submit this in Search Console. A robots.txt here would do nothing: crawlers read it only at the domain root.
    urls = "".join(f"<url><loc>{BASE_URL}{path}</loc></url>\n" for path in DESCRIPTIONS)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')

    for src, dst in [("icon.png", "assets/icon.png"), ("favicon.png", "assets/favicon.png")]:
        p = APP / "assets/images" / src
        if p.exists():
            shutil.copyfile(p, ROOT / dst)


if __name__ == "__main__":
    if "--no-sync" not in sys.argv:
        sync()
    check_public_content()
    check_fee_terms()
    build()
    check_public_pages()
