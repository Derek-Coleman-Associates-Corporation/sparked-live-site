#!/usr/bin/env python3
"""Static site generator for Sparked Live Network.

Zero dependencies, stdlib only — emits a complete static site into dist/:
landing page, creator page (/creators/), apply page, privacy policy, terms, 404,
sitemap, robots.

Launch gating
-------------
NETWORK_STATUS controls the claims the site makes:

  prelaunch (default) — we are an applicant to TikTok's LIVE Backstage network
                        program. Copy uses founding-creator/waitlist framing and
                        carries an explicit "not affiliated with TikTok" notice.
  live                — onboarding approved and contract accepted. Copy switches
                        to operating-network language and the partner notice.

Never set NETWORK_STATUS=live before LIVE Backstage approval: claiming an
affiliation we do not yet have would be inaccurate (TikTok Terms 3.2(c), 2.3(d)).
That rule is enforced below, not merely documented here — live mode also requires
BACKSTAGE_APPROVAL naming the approval, and falls back to prelaunch without it.

Optional env: GA4_MEASUREMENT_ID, SITE_DOMAIN (writes CNAME), APPLY_LINK,
BASE_PATH (URL prefix when served from a subpath, e.g. GitHub project pages).
"""

import html
import json
import os
import shutil
from pathlib import Path
from interest_content import COPY, MARKETS, PHONE, WHATSAPP, TIKTOK_PROFILE, wa, interest_form, market_cards, country_body, international_body, shop_body

STATUS = os.environ.get("NETWORK_STATUS", "prelaunch").strip().lower()

# Live mode drops the "not affiliated with TikTok" notice from every page footer
# and asserts an operating TikTok LIVE Creator Network partnership. That is a
# claim about a signed relationship, so one switch must not be able to make it:
# live also requires BACKSTAGE_APPROVAL naming the approval (date, who granted
# it). Missing approval degrades to prelaunch — the truthful state — rather than
# publishing a partnership we cannot evidence. NETWORK_STATUS=live sat in this
# repo for 26 days in 2026-08 while the contract was still unaccepted; a comment
# saying "never do this" did not stop it, so the check now runs at build time.
BACKSTAGE_APPROVAL = os.environ.get("BACKSTAGE_APPROVAL", "").strip()
LIVE = STATUS == "live" and bool(BACKSTAGE_APPROVAL)
CLAIM_BLOCKED = STATUS == "live" and not BACKSTAGE_APPROVAL
DOMAIN = os.environ.get("SITE_DOMAIN", "").strip()
BASE_URL = ("https://" + DOMAIN) if DOMAIN else ""
# Serving from a subpath (GitHub project pages) breaks root-absolute links, so
# every internal href is built through u(). Empty for a custom domain at apex.
BASE_PATH = "/" + os.environ.get("BASE_PATH", "").strip().strip("/") \
    if os.environ.get("BASE_PATH", "").strip().strip("/") else ""


def u(path):
    """Internal URL: u('/apply/') -> '<base>/apply/'."""
    return BASE_PATH + path
GA4 = os.environ.get("GA4_MEASUREMENT_ID", "").strip()
# TikTok's own application link, from LIVE Backstage -> Creators -> Scout
# creators -> "Share application info". A creator who applies through this
# lands in Scout creators -> Creators and needs NO invitation code.
#
# ⚠ The `agency_scout_source` parameter on the resolved URL is ATTRIBUTION.
# This short link is the QR-code variant (agency_scout_source=qr_code_leads),
# so web traffic through it is reported as QR scans. Backstage's "Copy link"
# button yields a differently-tagged link — use that one here once captured,
# and keep this one for printed/QR use, or the source column lies.
APPLY_LINK = os.environ.get("APPLY_LINK", "").strip() or "https://www.tiktok.com/t/ZTAynpxHM/"

COMPANY = "Derek Coleman & Associates Inc., trading as Sparked Live Network"
EMAIL = "derek@sparkedlive.com"
API_EMAIL = "api@sparkedlive.com"
ADDRESS = "1800 JFK Blvd, Suite 300, PMB 92814, Philadelphia, PA 19103"
UPDATED = "December 9, 2026"

OUT = Path(__file__).parent / "dist"

CSS = """
:root{color-scheme:light dark;--bg:#ffffff;--fg:#14181d;--muted:#5b6570;--card:#f6f8fa;--accent:#e8355a;
--accent2:#00c2c7;--border:#e1e6eb;--ok:#0f9d58;accent-color:var(--accent)}
@media(prefers-color-scheme:dark){:root{--bg:#0d1116;--fg:#e9eef4;--muted:#96a3b0;
--card:#161c23;--accent:#ff5c7c;--accent2:#2ee6ea;--border:#252d36}}
*{box-sizing:border-box}
body{margin:0;font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,
Helvetica,Arial,sans-serif;background:var(--bg);color:var(--fg);
-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:940px;margin:0 auto;padding:0 20px}
header.site{border-bottom:1px solid var(--border);padding:16px 0;position:sticky;
top:0;background:var(--bg);z-index:10}
header.site .wrap{display:flex;justify-content:space-between;align-items:center;
gap:12px;flex-wrap:wrap}
.brand{font-weight:800;color:var(--fg);font-size:1.05rem;letter-spacing:-.01em}
.brand span{color:var(--accent)}
nav a{margin-left:20px;color:var(--muted);font-size:.94rem}
.hero{padding:64px 0 44px;border-bottom:1px solid var(--border)}
.badge{display:inline-block;font-size:.78rem;font-weight:700;letter-spacing:.04em;
text-transform:uppercase;color:var(--accent2);border:1px solid var(--accent2);
border-radius:99px;padding:4px 12px;margin-bottom:18px}
h1{font-size:2.6rem;line-height:1.12;margin:0 0 18px;letter-spacing:-.025em}
@media(max-width:640px){h1{font-size:1.95rem}.hero{padding:40px 0 32px}}
h2{font-size:1.45rem;margin:2.2em 0 .6em;letter-spacing:-.015em}
h3{font-size:1.05rem;margin:1.6em 0 .35em}
p.lede{color:var(--muted);font-size:1.16rem;max-width:44em;margin:0 0 26px}
.btn{display:inline-block;background:var(--accent);color:#fff;font-weight:700;
padding:13px 26px;border-radius:8px;margin:6px 10px 6px 0}
.btn:hover{opacity:.9;text-decoration:none}
.btn.alt{background:transparent;color:var(--fg);border:1px solid var(--border)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));
gap:16px;margin:26px 0}
.card{background:var(--card);border:1px solid var(--border);border-radius:11px;
padding:20px}
.card h3{margin:0 0 7px;font-size:1.02rem}
.card p{margin:0;color:var(--muted);font-size:.95rem}
.big{font-size:2.1rem;font-weight:800;color:var(--accent);line-height:1;
margin:0 0 6px;letter-spacing:-.02em}
ul.check{list-style:none;padding:0;margin:14px 0}
ul.check li{padding:9px 0 9px 30px;position:relative;border-bottom:1px solid var(--border)}
ul.check li:before{content:"\\2713";position:absolute;left:4px;color:var(--ok);font-weight:700}
ul.no{list-style:none;padding:0;margin:14px 0}
ul.no li{padding:9px 0 9px 30px;position:relative;border-bottom:1px solid var(--border)}
ul.no li:before{content:"\\00D7";position:absolute;left:6px;color:var(--muted);
font-weight:700;font-size:1.15rem}
details{border-bottom:1px solid var(--border);padding:13px 0}
summary{cursor:pointer;font-weight:600}
details p{color:var(--muted);margin:9px 0 0}
.note{background:var(--card);border-left:3px solid var(--accent2);padding:14px 18px;
border-radius:0 8px 8px 0;margin:26px 0;color:var(--muted);font-size:.94rem}
form.apply{margin:24px 0}
form.apply .f{margin-bottom:18px}
form.apply label{display:block;font-weight:600;margin-bottom:6px}
form.apply .hint{display:block;font-weight:400;color:var(--muted);font-size:.88rem;
margin-top:2px}
form.apply input[type=text],form.apply input[type=email],form.apply input[type=tel],
form.apply input[type=url],form.apply select,form.apply textarea{width:100%;
padding:11px 13px;font:inherit;color:var(--fg);background:var(--bg);
border:1px solid var(--border);border-radius:8px}
form.apply textarea{min-height:110px;resize:vertical}
form.apply input:focus,form.apply select:focus,form.apply textarea:focus{outline:none;
border-color:var(--accent2);box-shadow:0 0 0 3px rgba(0,194,199,.18)}
form.apply .consent{display:flex;gap:10px;align-items:flex-start;
background:var(--card);padding:14px 16px;border-radius:8px}
form.apply .consent input{margin-top:4px;flex:none}
form.apply .consent label{font-weight:400;font-size:.93rem;margin:0}
form.apply button{background:var(--accent);color:#fff;font:inherit;font-weight:700;
padding:13px 26px;border:0;border-radius:999px;cursor:pointer}
form.apply button:hover{opacity:.9}
form.apply .hp{position:absolute;left:-9999px}
.req{color:var(--accent)}
/* Vertical phone capture — constrain by HEIGHT or it swallows a desktop page. */
figure.howto{margin:26px 0;text-align:center}
figure.howto video{display:block;margin:0 auto;max-height:74vh;max-width:100%;
width:auto;height:auto;border-radius:16px;border:1px solid var(--border);
background:#000}
figure.howto figcaption{color:var(--muted);font-size:.9rem;margin-top:12px}
ol.steps{counter-reset:s;list-style:none;padding:0;margin:18px 0}
ol.steps li{counter-increment:s;position:relative;padding:11px 0 11px 46px;
border-bottom:1px solid var(--border)}
ol.steps li:before{content:counter(s);position:absolute;left:0;top:11px;
width:28px;height:28px;border-radius:50%;background:var(--accent);color:#fff;
font-size:.85rem;font-weight:700;display:flex;align-items:center;
justify-content:center}
footer.site{border-top:1px solid var(--border);margin-top:60px;padding:30px 0 50px;
color:var(--muted);font-size:.89rem}
footer.site a{color:var(--muted)}
footer.site .fnav{margin-bottom:14px}
footer.site .fnav a{margin-right:18px}
.legal h2{font-size:1.15rem}
.legal p,.legal li{color:var(--muted)}
/* A clearer application hierarchy, with comfortable mobile targets. */
:root{--accent:#b92447;--accent2:#087b80}
@media(prefers-color-scheme:dark){:root{--accent:#ff8199;--accent2:#55dbe0}}
.wrap{max-width:1100px}
.brand{font-size:1.25rem;line-height:1.2;white-space:nowrap}
.brand small{display:block;font-size:.58rem;letter-spacing:.18em;margin-top:5px}
nav{display:flex;align-items:center;flex-wrap:wrap;gap:8px 20px}
nav a{margin:0;padding:8px 0;font-size:.9rem}
.nav-contact{font-weight:700;color:var(--fg)}
.hero{padding:68px 0 46px}
h1{font-size:clamp(2.2rem,5.4vw,4.2rem);max-width:17ch;letter-spacing:-.045em;line-height:1.07}
.hero .lede{max-width:47em;margin-top:22px}
.home-hero{display:grid;grid-template-columns:1.2fr 1fr;gap:44px;align-items:center}
.home-hero h1{max-width:13ch}
.home-hero>*,.grid>*{min-width:0}
.home-hero .lede{font-size:1.1rem}
.coaching-panel{background:var(--card);border:1px solid var(--border);border-top:4px solid var(--accent);border-radius:14px;padding:26px}
.coaching-panel h2{margin:12px 0 20px;font-size:1.6rem;line-height:1.3}
.coaching-panel .steps{margin:0}.coaching-panel .steps li:last-child{border:0}
.eyebrow{font-size:.73rem;font-weight:750;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.btn,form.apply button{background:#b92447;color:white;border:1px solid transparent;border-radius:9px;line-height:1.4;min-height:46px;text-align:center}
.btn.alt{background:transparent;color:var(--fg);border-color:var(--border)}
.btn.whatsapp{background:#126847}
.fine{font-size:.83rem;color:var(--muted);max-width:76em}
.value-strip{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;padding:18px 0;border-bottom:1px solid var(--border)}
.value-strip strong,.value-strip span{display:block}.value-strip span{font-size:.9rem;color:var(--muted)}
.value-strip strong{font-size:1.12rem}
.card{padding:25px;border-radius:14px}.card .eyebrow{display:block;margin-bottom:15px}
.card h2{font-size:1.2rem;margin:0 0 12px}
.text-link{display:inline-block;font-weight:650;margin-top:16px;padding:6px 0}
.founder{border-left:4px solid var(--accent);padding:8px 26px;margin:52px 0;max-width:800px}
.founder h2{margin-top:10px}.founder p{max-width:64ch}
.market-list{border-top:1px solid var(--border);margin:22px 0 38px}
.market-link{display:flex;align-items:center;justify-content:space-between;gap:18px;padding:23px 5px;border-bottom:1px solid var(--border);color:var(--fg)}
.market-link strong{font-size:1.3rem}.market-link small{display:block;color:var(--muted);font-size:.87rem}
.market-link:hover{color:var(--accent);text-decoration:none;background:var(--card)}
.closing{padding:26px;margin:48px 0 0;background:var(--card);border-radius:14px}.closing h2{margin:0 0 14px}
.application-route{margin-top:36px;padding:28px;border:1px solid var(--border);border-radius:14px}.application-route h2{margin-top:10px}
.interest-panel{scroll-margin-top:110px;margin-top:46px;max-width:820px;padding:28px;background:var(--card);border:1px solid var(--border);border-radius:14px}
.interest-panel h2{margin-top:0}.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:0 24px}
.hint{font-size:.87rem;color:var(--muted);display:block}
.message-review{border:1px solid var(--accent2);padding:18px;border-radius:10px;margin-top:24px;background:var(--bg)}
.message-review h3{margin-top:0}.message-review textarea{font-size:.9rem}
.country-nav{margin-top:38px;font-size:.87rem}
.creator-callout{border-left-color:var(--accent);color:var(--fg);font-size:1rem}
.creator-callout a{font-weight:700;white-space:nowrap}
.coaching-panel ul.check{margin:0}.coaching-panel ul.check li:last-child{border:0}
.money-flow{max-width:760px}
ul.benefits{max-width:820px}ul.benefits li{padding-top:13px;padding-bottom:13px}
.card p.big{font-size:2.6rem;font-weight:800;color:var(--accent);line-height:1;margin:0 0 14px;letter-spacing:-.03em}
.closing p{max-width:60ch;color:var(--muted)}
.code-block{margin:18px 0 0}
.code-block figcaption{font-size:.8rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.code-block pre{color-scheme:dark;margin:0;padding:16px 18px;border-radius:10px;background:#0d1116;color:#e9eef4;accent-color:#55dbe0;border:1px solid #252d36;overflow-x:auto;font:13.5px/1.55 ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;tab-size:2}
.code-block pre:focus-visible{outline:3px solid #55dbe0;outline-offset:3px}
.code-block code{font:inherit;color:inherit}
.inline-code{font:0.9em/1.4 ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;background:var(--card);border:1px solid var(--border);border-radius:5px;padding:1px 6px}
.pill-row{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 6px}
.pill{display:inline-block;font-size:.78rem;font-weight:650;padding:4px 10px;border-radius:999px;background:var(--card);border:1px solid var(--border);color:var(--fg)}
.table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:min(540px,80vh);container-type:inline-size;margin:24px 0;border:1px solid var(--border);border-radius:12px;background:var(--bg)}
.table-wrapper:focus-visible{outline:3px solid var(--accent2);outline-offset:3px}
.api-table{width:100%;border-collapse:separate;border-spacing:0;font-size:.94rem;--label-1:"Endpoint";--label-2:"Purpose";--label-3:"Networks"}
.api-table caption{text-align:left;font-weight:700;padding:14px 16px;border-bottom:1px solid var(--border);color:var(--fg);background:var(--card)}
.api-table thead{position:sticky;inset-block-start:0;z-index:2;background:var(--card)}
.api-table th,.api-table td{text-align:left;padding:12px 16px;border-bottom:1px solid var(--border);vertical-align:top}
.api-table thead th{font-size:.78rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
.api-table tbody th{position:sticky;inset-inline-start:0;z-index:1;background:var(--bg);font-weight:700;white-space:nowrap}
.api-table tbody tr:last-child th,.api-table tbody tr:last-child td{border-bottom:0}
@container (width < 600px){
.api-table,.api-table thead,.api-table tbody,.api-table tr,.api-table th,.api-table td{display:block}
.api-table thead{display:none}
.api-table tr{padding:12px 14px;border-bottom:1px solid var(--border)}
.api-table tbody th{position:static;padding:4px 0 8px;border:0;white-space:normal}
.api-table td{padding:4px 0;border:0}
.api-table td:nth-child(2)::before{content:var(--label-2) ": ";font-weight:700;color:var(--fg)}
.api-table td:nth-child(3)::before{content:var(--label-3) ": ";font-weight:700;color:var(--fg)}
}
footer.site .fnav{display:flex;flex-wrap:wrap;gap:8px 18px}
footer.site .fnav a{margin-right:0}
a:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid var(--accent2);outline-offset:4px}
.skip-link{position:absolute;top:-100px;left:15px;padding:12px;background:var(--bg);z-index:30}.skip-link:focus{top:10px}
main{overflow-wrap:anywhere}section[id],h2[id]{scroll-margin-top:120px}
[hidden]{display:none!important}
@media(max-width:800px){.home-hero{grid-template-columns:1fr;gap:20px}.coaching-panel{max-width:580px}.hero{padding-top:36px}.home-hero h1{max-width:none}header.site{position:relative}header.site .wrap{align-items:flex-start}nav{gap:4px 16px}.badge{font-size:.7rem}.value-strip{gap:12px}.value-strip strong{font-size:1rem}}
@media(max-width:520px){.form-grid{grid-template-columns:1fr}.wrap{padding:0 18px}.grid{grid-template-columns:1fr}.interest-panel,.application-route,.coaching-panel{padding:20px}.btn{display:block;margin-right:0}.value-strip{grid-template-columns:1fr;gap:0}.value-strip p{margin:9px 0}.value-strip strong{display:inline}.value-strip span{display:inline;margin-left:7px}.founder{padding-left:18px}form.apply button{width:100%}h1{max-width:none}.country-nav{display:block}.country-nav a{display:inline-block}.fnav{line-height:2.4}}
"""


def ga_snippet():
    if not GA4:
        return ""
    return (
        '<script async src="https://www.googletagmanager.com/gtag/js?id=%s"></script>'
        "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push"
        "(arguments);}gtag('js',new Date());gtag('config','%s');</script>" % (GA4, GA4)
    )


def page(slug, title, description, body, legal=False, lang="en", territory=False):
    """Render a localized page, keeping market status explicit in its footer."""
    c = COPY[lang]
    contact_url = html.escape(wa(MARKETS[slug]["message"])) if slug in MARKETS else html.escape(wa())
    canonical = BASE_URL + u("/" + (slug + "/" if slug else "")) if BASE_URL else ""
    canon_tag = '<link rel="canonical" href="%s">' % html.escape(canonical) if canonical else ""
    footer_notice = c["territory_notice"] if territory else DISCLAIMER
    doc = f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<meta name="color-scheme" content="light dark">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(description)}">
{canon_tag}<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}"><meta property="og:type" content="website">
<meta property="og:url" content="{html.escape(canonical)}">
<style>{CSS}</style>{ga_snippet()}</head><body>
<a class="skip-link" href="#main">{c['skip']}</a>
<header class="site"><div class="wrap"><a class="brand" href="{u('/')}">Sparked <span>Live</span><small>CREATOR NETWORK</small></a>
<nav aria-label="{c['home']}"><a href="{u('/creators/')}">{c['creators']}</a><a href="{u('/api/')}">{c['api']}</a><a href="{u('/apply/')}">{c['apply']}</a><a href="{u('/shop/')}">Shop</a><a href="{u('/international/')}">{c['international']}</a><a href="{u('/managers/')}">{c['managers']}</a><a class="nav-contact" href="{contact_url}" target="_blank" rel="noopener noreferrer">WhatsApp ↗</a><a class="nav-contact" href="{TIKTOK_PROFILE}" target="_blank" rel="noopener noreferrer" aria-label="TikTok @sparkedlive">TikTok ↗</a></nav></div></header>
<main id="main" class="wrap{' legal' if legal else ''}">{body}</main>
<footer class="site"><div class="wrap"><div class="fnav"><a href="{u('/')}">{c['home']}</a><a href="{u('/creators/')}">{c['creators']}</a><a href="{u('/api/')}">{c['api']}</a><a href="{u('/apply/')}">{c['apply']}</a><a href="{u('/international/')}">{c['international']}</a><a href="{u('/managers/')}">{c['managers']}</a><a href="{u('/privacy/')}">{c['privacy']}</a><a href="{u('/terms/')}">{c['terms']}</a></div>
<p><a href="mailto:{EMAIL}">{EMAIL}</a> · <a href="mailto:{API_EMAIL}">{API_EMAIL}</a> · <a href="{contact_url}" target="_blank" rel="noopener noreferrer">WhatsApp {PHONE}</a> · <a href="{TIKTOK_PROFILE}" target="_blank" rel="noopener noreferrer">TikTok @sparkedlive</a></p>
<p>&copy; 2026 {html.escape(COMPANY)} · {html.escape(ADDRESS)}</p><p>{footer_notice}</p><p>{c['footer_status']}</p>
</div></footer></body></html>"""
    d = OUT / slug if slug else OUT
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(doc, encoding="utf-8")
    return slug


# The affiliation notice is the single most important compliance string on the
# site. Pre-launch we are an independent applicant; only after LIVE Backstage
# approval may we describe ourselves as a partner network.
#
# The notice and the header brand line appear on every page, so they describe
# what exists: a creator network, and a Challenge Management API that is in
# design (see the note above CHALLENGE_EXAMPLE). From 2026-11-25 to 2026-12-10
# they read "AI SOCIAL PLATFORM" and "an independent AI social media software
# platform ... In addition to its software and Challenge API", which presented
# the API as a product. test_interest_flow.py fails the build if that returns.
DISCLAIMER = (
    "Sparked Live is an independent creator network and is not affiliated with, "
    "endorsed by, or sponsored by TikTok or Kick.com. The Sparked Live Challenge "
    "Management API is in design and is not yet available. TikTok and Kick.com "
    "are trademarks of their respective owners."
) if not LIVE else (
    "Sparked Live is operated by Derek Coleman & Associates Inc. "
    "Sparked Live Network is operating as a TikTok LIVE Creator Network partner "
    "in the United States only. This does not establish Shop, international, or "
    "Kick.com approval or affiliation. The Sparked Live Challenge Management API "
    "is in design and is not yet available. TikTok and Kick.com are trademarks of "
    "their respective owners."
)

# The Challenge Management API is IN DESIGN. On 2026-12-10 nothing served it:
# api.sparkedlive.com had no DNS record, no repository in the org implemented
# the endpoints, no Azure resource hosted them, nothing existed that could issue
# an API key and there was no TikTok or Kick.com integration. From 2026-11-25 to the fix
# this site nevertheless offered "Request API key", "v1 Preview", "sandbox
# credentials" and sk_live_ keys. Until a public endpoint exists, every API
# statement below must read as planned, and test_interest_flow.py fails the
# build if the availability wording comes back. Both examples are drafts of a
# planned request and payload; neither works today.
CHALLENGE_EXAMPLE = html.escape("""POST https://api.sparkedlive.com/v1/challenges
Authorization: Bearer YOUR_API_KEY
Content-Type: application/json

{
  "title": "Weekend 10K Live Goal",
  "networks": ["tiktok", "kick"],
  "rules": {
    "metric": "verified_stream_milestones",
    "window_hours": 48,
    "ai_moderation": true
  },
  "webhook_url": "https://app.example.com/webhooks/sparked"
}""")

WEBHOOK_EXAMPLE = html.escape("""{
  "event": "challenge.milestone.verified",
  "challenge_id": "chl_01JFK92814",
  "network": "kick",
  "creator_handle": "@sparkedcreator",
  "ai_verification": {
    "status": "verified",
    "confidence": 0.98
  },
  "leaderboard_rank": 1,
  "timestamp": "2026-11-25T20:15:00Z"
}""")


def index_body():
    badge = "Challenge API in design · US LIVE creators" if LIVE else "Challenge API in design"
    status = "" if LIVE else '<div class="note">The Challenge Management API is in design and is independent of TikTok and Kick.com. Separately, our TikTok LIVE Backstage network application is in review while approval is pending.</div>'
    return f"""<section class="hero home-hero"><div><span class="badge">{badge}</span>
<h1>Challenge API<br>in design.</h1><p class="lede">Sparked Live is designing a Challenge Management API: one planned REST and webhook service for creating, scoring and tracking live creator challenges on networks such as TikTok and Kick.com. It is not yet available. There is no public endpoint, no API keys are issued, and no TikTok or Kick.com integration exists today.</p>
<a class="btn" href="{u('/api/')}">Explore Challenge API design</a><a class="btn alt" href="{u('/apply/')}">Apply to join</a>
<p class="fine">Challenge API in design · US LIVE creator information · International interest</p></div>
<aside class="coaching-panel"><p class="eyebrow">Challenge Management API · in design</p><h2>The planned shape of one API call.</h2><div class="pill-row"><span class="pill">Design draft</span><span class="pill">Not yet available</span></div>
<figure class="code-block"><figcaption id="home-api-caption">Draft of a planned request. It does not work today.</figcaption><pre role="region" aria-labelledby="home-api-caption" tabindex="0"><code class="language-http">{CHALLENGE_EXAMPLE}</code></pre></figure></aside></section>
<div class="note creator-callout"><strong>Are you a LIVE creator?</strong> 0% network cut, no joining fee, computer streaming setup, PK battle matchups and 1-on-1 coaching. <a href="{u('/creators/')}">See what you get and how to apply →</a></div>
{status}
<div class="value-strip"><p><strong>Challenge API</strong><span>In design, not yet available</span></p><p><strong>Planned networks</strong><span>TikTok &amp; Kick.com, no integration yet</span></p><p><strong>0% network cut</strong><span>Creators keep native platform payouts</span></p></div>
<p class="fine">Sparked Live is independent and does not take a cut of creators’ LIVE gifts. TikTok’s and Kick.com’s own rules, payouts, and platform terms apply. Earnings and platform outcomes are not guaranteed.</p>
<h2 id="platform">What the Challenge API is planned to do</h2>
<div class="grid"><article class="card"><span class="eyebrow">01 / Planned: challenge lifecycle</span><h3>Programmatic challenge lifecycles</h3><p>The design covers creating, scheduling, updating and settling creator challenges through versioned REST endpoints, API keys and signed webhooks. None of these endpoints is live yet.</p></article><article class="card"><span class="eyebrow">02 / Planned: scoring</span><h3>Automated scoring &amp; recaps</h3><p>The plan is to score milestone events against each challenge’s rules, flag duplicate or anomalous entries, and write stream recaps with an AI model, replacing manual spreadsheet tracking. This does not run as a service today.</p></article><article class="card"><span class="eyebrow">03 / Planned: creator-authorized access</span><h3>Keep your native audience &amp; accounts</h3><p>The design uses each network’s official, creator-authorized access where a network offers it, and never asks for account passwords. Sparked Live has no TikTok or Kick.com integration today, and neither company has reviewed or approved this project.</p></article></div>
<section class="founder"><p class="eyebrow">About the company</p><h2>Software designed from inside live creator communities.</h2><p>Sparked Live is operated by Delaware C-Corporation Derek Coleman &amp; Associates Inc. in Philadelphia, PA, and started from firsthand experience inside live creator rooms. The Challenge Management API is the software we are designing from that experience. It has not launched.</p><p><a href="{u('/api/')}">Read the Challenge API design →</a> · <a href="mailto:{API_EMAIL}?subject=Sparked%20Live%20Challenge%20API%20interest">Ask about the API by email</a> · <a href="{TIKTOK_PROFILE}" target="_blank" rel="noopener noreferrer">Meet Sparked on TikTok ↗</a></p></section>
<h2 id="what-you-get">Choose your path</h2><div class="grid"><article class="card"><h3>Challenge Management API (in design)</h3><p>Read the draft endpoints and webhook events and tell us what you would need. Nothing is available to use yet.</p><a class="text-link" href="{u('/api/')}">Read the design →</a></article><article class="card"><h3>US LIVE creators</h3><p>See what the Sparked LIVE network offers, what it costs, what we ask and how to apply through TikTok’s official flow.</p><a class="text-link" href="{u('/creators/')}">Creator information →</a></article><article class="card"><h3>Shop &amp; brand partners</h3><p>Discuss product content, affiliate workflows, and Shop opportunities with separate eligibility and terms.</p><a class="text-link" href="{u('/shop/')}">Discuss Shop →</a></article><article class="card"><h3>Managers and recruiters</h3><p>Share your creator operations experience, regional availability, and proposed scope.</p><a class="text-link" href="{u('/managers/')}">Work with Sparked →</a></article></div>
<h2>International creator expansion</h2><p>UK, Brazil and Mexico: expressions of interest only while local operations and program approvals are assessed.</p>{market_cards(u)}
<section aria-labelledby="faq-heading"><h2 id="faq-heading">Frequently asked questions</h2><details name="faq"><summary>Is the Challenge Management API available?</summary><p>Not yet. It is in design. There is no public endpoint, no API keys or sandbox are offered, and the endpoint list and OpenAPI file on the API page are drafts that may change. You can email us to say what you would build or to hear when there is something to test.</p></details><details name="faq"><summary>Does Sparked Live have a TikTok or Kick.com integration?</summary><p>No. Sparked Live is independent of both, and no integration with either exists today. The design is to use each network’s official, creator-authorized access where one is offered, and never to ask for account passwords. Neither company has reviewed or approved the Challenge Management API.</p></details><details name="faq"><summary>Who is the Challenge Management API being designed for?</summary><p>Independent creators, multi-stream communities, interactive overlay builders, and brand-challenge organizers who want one consistent way to manage challenge rules, milestones and webhooks.</p></details><details name="faq"><summary>Who can apply for US LIVE creator onboarding?</summary><p>Adults aged 18+ based in the US can discuss eligibility with us. Tell us if you already belong to another network. We confirm current TikTok criteria before onboarding.</p></details><details name="faq"><summary>Does Sparked take a cut of LIVE gifts?</summary><p>No. Sparked’s network cut is zero. Platform payout rules and deductions on TikTok or Kick.com are controlled by each respective network, and earnings are never guaranteed.</p></details><details name="faq"><summary>Does registering interest or contacting us sign me up?</summary><p>No. An email or WhatsApp conversation does not enroll you or bind you to commercial terms. Any US LIVE invitation or commercial arrangement requires explicit acceptance under its applicable terms. No API plans are offered today.</p></details></section>
<section class="closing"><h2>Follow the Challenge API design.</h2><a class="btn" href="{u('/api/')}">Explore Challenge API design</a><a class="btn alt" href="mailto:{API_EMAIL}?subject=Sparked%20Live%20Challenge%20API%20interest">Register interest by email</a><a class="btn alt" href="{html.escape(wa())}" target="_blank" rel="noopener noreferrer">Message on WhatsApp</a></section>"""


def api_body():
    interest = f"mailto:{API_EMAIL}?subject=Sparked%20Live%20Challenge%20API%20interest"
    return f"""<section class="hero"><span class="badge">Challenge Management API · In design</span><h1>A planned API for<br>live creator challenges.</h1><p class="lede">Sparked Live is designing a Challenge Management API: a planned REST and webhook service for challenge rules, scoring, moderation and leaderboards on live networks such as TikTok and Kick.com. This page describes the design. Nothing on it can be called yet.</p>
<a class="btn" href="{interest}">Register interest by email</a><a class="btn alt" href="#endpoints">View planned endpoints</a><a class="btn alt" href="{u('/api/openapi.json')}">Draft OpenAPI 3.1 file (JSON)</a></section>
<div class="note"><strong>Status: in design, not yet available.</strong> There is no public endpoint: the planned address <code class="inline-code">api.sparkedlive.com</code> does not resolve yet. No API keys are issued and there is no sandbox. Sparked Live has no integration with TikTok or Kick.com today, and neither company has reviewed, approved or endorsed this project. The endpoint names, fields and events below are a draft and may change.</div>
<div class="grid"><article class="card"><span class="eyebrow">01 / Planned model</span><h2>Cross-network challenge schema</h2><p>The design defines duration, milestone thresholds, participant rosters and settlement criteria once, so that one schema can describe a challenge on TikTok, on Kick.com, or on both.</p></article><article class="card"><span class="eyebrow">02 / Planned scoring</span><h2>Automated event scoring &amp; safety</h2><p>The plan is to score milestone events against the challenge rules, flag duplicate or anomalous submissions, and write short recaps with an AI model. None of this runs as a service today.</p></article><article class="card"><span class="eyebrow">03 / Planned events</span><h2>Webhooks &amp; overlays</h2><p>HMAC-signed HTTPS webhooks are planned so that OBS browser overlays, Discord bots, mobile apps and creator dashboards can react to verified state changes.</p></article></div>
<h2 id="endpoints">Planned REST endpoints (draft)</h2>
<p>Planned base URL: <code class="inline-code">https://api.sparkedlive.com/v1</code> (not live) · Planned authentication: a Bearer API key. No keys exist yet.</p>
<div tabindex="0" role="region" aria-labelledby="api-endpoints-caption" class="table-wrapper">
<table class="api-table">
<caption id="api-endpoints-caption">Sparked Live Challenge Management API: planned v1 endpoints (draft, not live)</caption>
<thead><tr><th scope="col">Method &amp; Endpoint</th><th scope="col">Planned purpose</th><th scope="col">Planned networks</th></tr></thead>
<tbody>
<tr><th scope="row"><code>POST /v1/challenges</code></th><td>Create and configure a live challenge with timing, scoring rules, and moderation flags.</td><td>TikTok, Kick.com, Multi-network</td></tr>
<tr><th scope="row"><code>GET /v1/challenges/{{id}}</code></th><td>Fetch current challenge metadata, active status, participant counts, and normalized metrics.</td><td>TikTok, Kick.com</td></tr>
<tr><th scope="row"><code>POST /v1/challenges/{{id}}/participants</code></th><td>Enroll authorized creator handles or community teams into an active challenge session.</td><td>TikTok, Kick.com</td></tr>
<tr><th scope="row"><code>POST /v1/challenges/{{id}}/events</code></th><td>Ingest live stream milestones and check them against the configured challenge rules.</td><td>TikTok, Kick.com, Custom overlays</td></tr>
<tr><th scope="row"><code>GET /v1/challenges/{{id}}/leaderboard</code></th><td>Return ranked standings, verified progress, and a recap of the stream.</td><td>Cross-network unified</td></tr>
<tr><th scope="row"><code>POST /v1/webhooks</code></th><td>Register signed callback URLs for <code class="inline-code">challenge.started</code>, <code class="inline-code">milestone.verified</code>, and <code class="inline-code">challenge.completed</code>.</td><td>All events</td></tr>
</tbody>
</table>
</div>
<h2 id="examples">Draft request &amp; webhook examples</h2>
<p>These show the planned shape of a request and of a webhook payload. They are illustrations with made-up values, not working calls.</p>
<div class="grid">
<figure class="code-block"><figcaption id="api-create-caption">Draft request: create a cross-network challenge</figcaption><pre role="region" aria-labelledby="api-create-caption" tabindex="0"><code class="language-http">{CHALLENGE_EXAMPLE}</code></pre></figure>
<figure class="code-block"><figcaption id="api-webhook-caption">Draft webhook payload: verified milestone</figcaption><pre role="region" aria-labelledby="api-webhook-caption" tabindex="0"><code class="language-json">{WEBHOOK_EXAMPLE}</code></pre></figure>
</div>
<h2 id="ai-architecture">What the design aims for</h2>
<p>These are design goals, not shipped features.</p>
<ul class="check">
<li><strong>Normalized events across networks:</strong> One schema for live engagement and challenge events from TikTok and Kick.com.</li>
<li><strong>Rule verification &amp; anomaly flags:</strong> Check challenge milestones in near real time and flag inconsistent or abusive inputs before the leaderboard updates.</li>
<li><strong>Automated creator recaps:</strong> AI-written summaries of challenge performance, peak moments, and audience participation for post-stream review.</li>
<li><strong>Creator-authorized data only:</strong> Use only data that creators or developers have explicitly authorized, through each network’s official access where one is offered, and never ask for platform passwords.</li>
</ul>
<section class="closing"><h2>Want to follow the design?</h2><p>Email <a href="mailto:{API_EMAIL}">{API_EMAIL}</a> or <a href="mailto:{EMAIL}">{EMAIL}</a> to tell us what you would build, or to hear when there is something to test. There is no sandbox and there are no API keys to request yet.</p><a class="btn" href="{interest}">Register interest by email</a><a class="btn alt" href="{u('/creators/')}">Information for creators</a></section>"""


def creators_body():
    """Everything a US LIVE creator needs before deciding, on one page.

    Facts here mirror recruitment/outreach-scripts.md in the private repo. Three
    of them have been wrong on this site before, so keep them exact:
      * leaving: free for the first 15 days, then by the network's agreement
        (TikTok rule change of 2026-10-29) — never "leave any time";
      * activity: 8 days / 20 hours a month, 60-minute sessions — not 7 / 15;
      * money: 0% is Sparked's cut. TikTok takes its own share at conversion,
        so never write that a creator receives 100% of what viewers spend.
    Never state how much TikTok pays networks (confidential).

    The benefits list is the pitch the site carried from July to November 2026
    (zero cut, account protection, computer streaming setup, PK battles, 1-on-1
    coaching). Anything TikTok controls (unbans, stream keys, placement) is
    described as a request we make, never as a result. Never offer gifts, money
    or perks for joining: that is inducement under TikTok's network terms.
    """
    question = html.escape(wa("Hi Sparked Live, I am a creator and I have a question about joining."))
    if LIVE:
        badge = "US LIVE creator applications open"
        intro = "Sparked Live Network is a US creator network for TikTok LIVE, built from the gifting side of the screen. We take 0% of your LIVE gifts and charge nothing to join."
        status = ""
        benefits = """<li><strong>Zero-cut earnings.</strong> We deduct $0 from your gifts, ever. What reaches your account is yours.</li>
<li><strong>Account protection.</strong> When a false strike or ban hits, a real person works your case through our network support channel. We file, escalate and keep you updated. Outcomes are TikTok’s call; the advocacy is ours.</li>
<li><strong>Computer streaming setup (Windows or Mac).</strong> Going LIVE from a computer instead of your phone gets you sharper video, on-screen alerts and graphics. We request a stream key for you through our partner channel, then set you up end to end in OBS Studio (Open Broadcaster Software), the free streaming program most creators use, with overlays, alerts and gift-triggered effects. TikTok decides who gets a key.</li>
<li><strong>PK battles and matchmaking.</strong> A PK (player knockout) battle is a head-to-head LIVE match: you and another creator side by side, with viewers sending gifts to pick the winner. We organize matches against partners at your level, a fast way to put your stream in front of an audience that has never seen you.</li>
<li><strong>1-on-1 growth coaching.</strong> Stream structure, hook timing, gift-goal design, schedule strategy and a monthly walk through your numbers.</li>"""
        apply_cta = f'<a class="btn" href="{html.escape(APPLY_LINK)}" target="_blank" rel="noopener noreferrer">Apply to join</a>'
        ready = "Applications are reviewed by a person, and you will get a real reply, not a template. Never streamed from a computer, never done a PK battle? That is fine. That is what we are here to teach you."
        join = f"""<ol class="steps"><li><strong>Apply on TikTok.</strong> Tap Apply to join to open TikTok’s official application form directly. It takes about two minutes and needs no invitation code.</li><li><strong>We talk.</strong> A person reads every application. We discuss your content, your schedule and the support you want.</li><li><strong>You accept inside TikTok.</strong> If it is a fit, the invitation arrives in the TikTok app. Applying does not enroll you, and you can decline.</li></ol>
{apply_cta}<a class="btn alt" href="{u('/invitation-code/')}">See the application walkthrough</a>"""
        key_help = " We can request one for you and help you set up once it is granted."
        unban = """<details name="faq"><summary>Can you get my account unbanned?</summary><p>We can file and escalate a case through our network support channel and stay on it until there is an answer. We cannot promise an outcome, because that decision is TikTok’s.</p></details>"""
        real = "Network invitations arrive through TikTok’s own system inside the app."
    else:
        badge = "US LIVE founding-creator interest"
        intro = "Sparked Live Network is building a US creator network for TikTok LIVE, from the gifting side of the screen. Our network cut will be 0% of your LIVE gifts, with nothing to pay to join."
        status = '<div class="note">Our TikTok LIVE Backstage network application is in review. We are gathering interest while approval is pending, and we will tell you where it stands when you write to us.</div>'
        benefits = """<li><strong>Zero-cut earnings.</strong> Sparked’s network cut is zero. What reaches your account is yours.</li>
<li><strong>Help when something goes wrong.</strong> Talk through how to respond when a stream or account needs attention. Platform outcomes cannot be guaranteed.</li>
<li><strong>Computer streaming setup (Windows or Mac).</strong> Guidance on going LIVE from a computer with OBS Studio (Open Broadcaster Software), the free streaming program most creators use: overlays, alerts, sound and lighting. TikTok controls access to stream keys.</li>
<li><strong>PK battles and matchmaking.</strong> A PK (player knockout) battle is a head-to-head LIVE match: you and another creator side by side, with viewers sending gifts to pick the winner. We help you plan matches with creators at your level.</li>
<li><strong>1-on-1 growth coaching.</strong> Stream structure, hook timing, gift-goal design and schedule strategy.</li>"""
        apply_url = u('/apply/')
        apply_cta = f'<a class="btn" href="{apply_url}">Apply to join</a>'
        ready = "Write to us and a person will reply, not a template. Never streamed from a computer, never done a PK battle? That is fine. That is what we are here to teach you."
        join = f"""<p>Our network application is in review, so we are not sending invitations yet. Tell us you are interested and we will explain the next step once approval is confirmed.</p>
<a class="btn" href="{question}" target="_blank" rel="noopener noreferrer">Register interest on WhatsApp</a><a class="btn alt" href="{u('/apply/')}">See the application routes</a>"""
        key_help = ""
        unban = ""
        real = "Any network invitation would arrive through TikTok’s own system inside the app."
    return f"""<section class="hero home-hero"><div><span class="badge">{badge}</span>
<h1>Your LIVE.<br>Your next level.</h1><p class="lede">{intro} You get computer streaming setup, battle matchups, 1-on-1 coaching and a person in your corner.</p>
{apply_cta}<a class="btn alt" href="{question}" target="_blank" rel="noopener noreferrer">Ask a question on WhatsApp</a>
<p class="fine">For creators aged 18 or older who live in the United States.</p></div>
<aside class="coaching-panel"><p class="eyebrow">At a glance</p><h2>What joining means</h2><ul class="check"><li><strong>0% network cut</strong> of your LIVE gifts</li><li><strong>No joining fee</strong> and nothing to buy</li><li><strong>Computer streaming setup</strong> in OBS Studio</li><li><strong>PK battle matchups</strong> at your level</li><li><strong>1-on-1 coaching</strong> from a real person</li></ul></aside></section>
{status}
<div class="note">Outside the US? This page covers the US LIVE network only. See <a href="{u('/international/')}">UK, Brazil and Mexico interest</a>. Shop has its <a href="{u('/shop/')}">own inquiry route</a>.</div>
<h2 id="benefits">Why creators join Sparked</h2>
<div class="grid"><article class="card"><p class="big">0%</p><h3>Our cut of your gifts</h3><p>Not a reduced cut. Not a tiered cut. Zero.</p></article><article class="card"><p class="big">$0</p><h3>To join</h3><p>No joining fee, no subscription, no starter package.</p></article><article class="card"><p class="big">1:1</p><h3>A real person</h3><p>A dedicated person, not a Discord role.</p></article></div>
<section class="founder"><p class="eyebrow">Why a gifter, not a manager</p><h2>Built from the viewer’s side of LIVE.</h2><p>Every network says it helps you grow. Here is what is different about us: Derek Coleman built his side of TikTok LIVE as a gifter. We have watched thousands of hours of LIVE from the viewer’s seat and know, concretely, what makes someone send a gift at minute forty of a stream, and what makes them close the app. That is the knowledge we hand our creators.</p><a href="{TIKTOK_PROFILE}" target="_blank" rel="noopener noreferrer">Meet Sparked on TikTok ↗</a></section>
<h2 id="what-you-get">What you get</h2>
<ul class="check benefits">
{benefits}
</ul>
<h2 id="cost">What it costs</h2>
<p>Nothing. Sparked takes 0% of your LIVE gifts and charges no joining fee. This is how the money moves:</p>
<ol class="steps money-flow"><li><strong>You go LIVE and viewers send gifts.</strong></li><li><strong>Gifts convert to diamonds on your account.</strong> TikTok takes its own share at this step and pays you directly under its rewards rules.</li><li><strong>Sparked takes none of it.</strong> What reaches your account is yours.</li><li><strong>TikTok pays creator networks separately,</strong> from its own program, based on how the whole roster performs. It does not come out of your gifts.</li></ol>
<p class="fine">Sparked’s network cut is zero. That is a statement about our side only: TikTok’s conversion, deductions and payout conditions still apply, and earnings are not guaranteed. Shop collaborations have separate terms.</p>
<h2 id="what-we-ask">What we ask</h2>
<ul class="check"><li>You are <strong>18 or older</strong> and live in the <strong>United States</strong>.</li><li>You are <strong>not in another TikTok LIVE creator network</strong>. If you are, tell us. We do not recruit creators away from their network.</li><li>You can <strong>go LIVE regularly</strong>. Plan on about 8 days a month, at least 60 minutes each time, about 20 hours in total.</li><li>You follow TikTok’s rules for LIVE.</li></ul>
<p class="fine">TikTok sets the activity criteria for creator networks and can change them. We confirm the current ones with you before you accept an invitation. Just starting out? Tell us. We would rather plan a ramp with you than set a target you will miss.</p>
<h2 id="how-to-join">How to join</h2>
{join}
<h2 id="leaving">Leaving a network</h2>
<p>Know this before you join any network. Under TikTok’s current rules:</p>
<ul class="check"><li><strong>First 15 days:</strong> you can leave on your own.</li><li><strong>After that:</strong> you ask the network to release you. The network has 7 days to answer, and you can ask once every 30 days.</li><li><strong>If a request is declined:</strong> you can ask TikTok to step in within 7 days if you have grounds, for example a network that breaks platform rules.</li></ul>
<p class="fine">TikTok’s current rules and your agreement govern the process, and TikTok can change its rules. Ask us about any of this before you accept an invitation.</p>
<h2 id="never">What we will never do</h2>
<ul class="no"><li><strong>Ask for your password or a verification code.</strong> Not us, and not anyone working with us.</li><li><strong>Charge you.</strong> No joining fee, no subscription, no starter package.</li><li><strong>Promise unbans, reach, feature placement or earnings.</strong> Those depend on TikTok and on your stream.</li><li><strong>Pull you out of a network you already belong to.</strong></li></ul>
<section aria-labelledby="faq-heading"><h2 id="faq-heading">Questions creators ask</h2>
<details name="faq"><summary>Do you really take nothing from my gifts?</summary><p>Yes. Sparked’s network cut is zero. TikTok takes its own share when gifts convert to diamonds, before anything reaches you. That is TikTok, not us. This is not an earnings guarantee.</p></details>
<details name="faq"><summary>What is the catch? Why is it free?</summary><p>TikTok pays creator networks separately, from its own program, based on how the whole roster performs, not out of your gifts. We do well only when our creators do. If anyone asks you for a cut of your diamonds or a joining fee in our name, it is not us.</p></details>
<details name="faq"><summary>Does applying or messaging you sign me up?</summary><p>No. An application or a WhatsApp conversation does not enroll you. Network invitations are accepted inside TikTok, and you can decline.</p></details>
<details name="faq"><summary>I am already in another network. Can I join?</summary><p>Not while you are with them. TikTok’s rules for networks do not allow recruiting creators away, and we do not do it. If that changes for you later, you are welcome to write to us.</p></details>
{unban}
<details name="faq"><summary>Can I go LIVE from a computer?</summary><p>Many creators do, using OBS Studio (Open Broadcaster Software). You need a stream key, the code that lets a computer broadcast to TikTok, and TikTok decides who gets one.{key_help}</p></details>
<details name="faq"><summary>I stream in a language other than English. Can I apply?</summary><p>Yes, if you live in the United States. Tell us which language you stream in when you apply.</p></details>
<details name="faq"><summary>How do I know a message is really from Sparked?</summary><p>{real} Our WhatsApp is {PHONE} and our TikTok account is <a href="{TIKTOK_PROFILE}" target="_blank" rel="noopener noreferrer">@sparkedlive</a>. Nobody from Sparked will ask you for a password, a verification code or money. If a message looks wrong, <a href="{question}" target="_blank" rel="noopener noreferrer">ask us directly</a>.</p></details></section>
<h2 id="glossary">Words you will hear</h2>
<div class="grid"><article class="card"><h3>Gifts and diamonds</h3><p>Viewers send gifts during your LIVE. Gifts convert to diamonds on your account, and TikTok pays you for diamonds under its rewards rules.</p></article><article class="card"><h3>LIVE match (battle)</h3><p>A head-to-head LIVE with another creator, side by side, where viewers send gifts to decide the winner. Some creators call it a PK (player knockout) battle.</p></article><article class="card"><h3>Creator network</h3><p>A company that supports LIVE creators under TikTok’s Creator Network program. Many people say “agency”.</p></article><article class="card"><h3>OBS Studio</h3><p>Open Broadcaster Software: the free program most creators use to stream from a computer, with overlays and alerts.</p></article><article class="card"><h3>Stream key</h3><p>A code from TikTok that lets a computer broadcast to your account. TikTok decides who gets one.</p></article><article class="card"><h3>Valid LIVE day</h3><p>A day when you were LIVE for at least 60 minutes in one session. Shorter sessions do not count as a valid day.</p></article></div>
<section class="closing"><h2>Ready?</h2><p>{ready}</p>{apply_cta}<a class="btn alt" href="{question}" target="_blank" rel="noopener noreferrer">Message Sparked on WhatsApp</a></section>"""


def apply_body():
    us_action = (f'<a class="btn" href="{html.escape(APPLY_LINK)}" target="_blank" rel="noopener noreferrer">Apply on TikTok — US LIVE</a>' if LIVE else f'<p>Our network application is in review. <a href="{html.escape(wa())}">Discuss US LIVE interest on WhatsApp</a>.</p>')
    return f"""<section class="hero"><span class="badge">Find your path</span><h1>Start with your country.<br>Choose what you create.</h1><p class="lede">LIVE streaming and Shop are different opportunities. Choose the route that fits you so your inquiry reaches us with the right context.</p></section>
<section class="application-route" id="us-live"><p class="eyebrow">United States / LIVE</p><h2>Apply to the US LIVE network</h2><p>For creators aged 18 or older who live in the US. TikTok determines eligibility; tell us if you are already in another network.</p>{us_action}<a class="btn alt" href="{html.escape(wa('Hi Sparked Live, I have a question about the US LIVE application.'))}" target="_blank" rel="noopener noreferrer">Ask a question on WhatsApp</a>
<ol class="steps"><li><strong>Open the TikTok application.</strong> Use the account you create with. The shared application link identifies Sparked; no invitation code is needed for this route.</li><li><strong>We review eligibility and fit.</strong> Discuss your content, schedule and support needs with us.</li><li><strong>Accept an invitation inside TikTok.</strong> Applying alone does not enroll you, and we never need your password.</li></ol><p>Need help with the app? <a href="{u('/invitation-code/')}">View our application walkthrough</a>.</p></section>
<section id="international"><h2>Outside the US?</h2><p>Register interest in your local market. These pages do not enroll creators into the US network or promise a local launch.</p>{market_cards(u)}</section>
<div class="grid"><article class="card"><h2>Interested in Shop?</h2><p>Product videos, affiliate content and LIVE shopping have their own eligibility and commercial terms.</p><a class="text-link" href="{u('/shop/')}">Register Shop interest →</a></article><article class="card"><h2>Manager or recruiter?</h2><p>Tell us about your market, experience and availability.</p><a class="text-link" href="{u('/managers/')}">Discuss working with us →</a></article></div>
<div class="note">We do not charge a joining fee for the Sparked LIVE network and never ask for your password or verification codes. If an invitation looks suspicious, <a href="{html.escape(wa())}" target="_blank" rel="noopener noreferrer">ask us directly</a>.</div>"""


def invitation_code_body():
    return """
<h1>US LIVE application walkthrough</h1>
<div class="note">This walkthrough is for US LIVE creators. For UK, Brazil or Mexico, use our <a href="%(uinternational)s">international interest pages</a>. Shop has a separate inquiry route.</div>
<p class="lede">The quickest way in is our TikTok application link. Tap it, send
your details, and we take it from there &mdash; <strong>no invitation code
needed</strong>.</p>

<p><a class="btn" href="%(applylink)s" rel="noopener">Open the application on TikTok</a></p>

<figure class="howto" style="margin-top:18px">
<img src="%(qr)s" alt="QR code linking to the Sparked Live Network application on TikTok"
     width="240" height="240"
     style="width:240px;height:auto;border-radius:12px;border:1px solid var(--border);background:#fff;padding:10px">
<figcaption>On a second device? Scan this with your phone camera or the TikTok app.</figcaption>
</figure>

<div class="note">Applying through this link means TikTok already knows which
network you are applying to, so <strong>you can skip the invitation code
entirely</strong>. The rest of this page is only for people who did not use it.</div>

<h2>If you are applying without our link</h2>
<p>TikTok will ask you for a 6-character invitation code. Here is where to find
it &mdash; it takes about thirty seconds.</p>

<figure class="howto">
<video controls playsinline preload="none"
       poster="%(poster)s"
       aria-label="Screen recording showing where to find the invitation code in the TikTok app">
<source src="%(video)s" type="video/mp4">
<p>Your browser cannot play this video.
<a href="%(video)s">Download it instead</a>, or follow the written steps below.</p>
</video>
<figcaption>Recorded in the TikTok app. The code in the video is blurred on purpose.</figcaption>
</figure>

<h2>The same steps, written down</h2>
<ol class="steps">
<li>Open <strong>TikTok Studio</strong> and tap the <strong>LIVE</strong> tab.</li>
<li>Scroll down to <strong>Tools and resources</strong>.</li>
<li>Tap <strong>Join Creator Network</strong>.</li>
<li>Tap <strong>View how to join</strong>.</li>
<li>Under step 2, <em>Apply to join</em>, tap the <strong>invitation code</strong> link.</li>
<li>Your code appears &mdash; six characters, letters and numbers.</li>
<li>Tap <strong>Copy code</strong> and send it to us.</li>
</ol>

<div class="note"><strong>Your code expires after 24 hours.</strong> The screen
shows the exact time it runs out. Follow the expiry shown in your app. If yours has
lapsed, open the same screen again to check the available options.</div>

<h2>What the code does, and what it doesn't</h2>
<ul class="check">
<li>It lets us send you a Creator Network invitation through TikTok's own system</li>
<li>It is tied to your handle and expires on its own</li>
</ul>
<ul class="no">
<li>It does not give anyone access to your account</li>
<li>It does not sign you up for anything &mdash; you still have to accept the
invitation inside the TikTok app, and you can decline it</li>
</ul>

<div class="note"><strong>Nobody should ever ask you for your password.</strong>
Not us, not TikTok, not anyone claiming to work with either. The invitation code
is the only thing we need from you, and Sparked does not charge a LIVE joining fee or take a network cut of your LIVE gifts.</div>

<p><a class="btn" href="%(applylink)s" rel="noopener">Open the application on TikTok</a>
<a class="btn alt" href="%(uapply)s">What we look for</a></p>
""" % {"video": u("/assets/invitation-code-howto.mp4"),
       "poster": u("/assets/invitation-code-howto-poster.jpg"),
       "qr": u("/assets/apply-qr.png"),
       "applylink": html.escape(APPLY_LINK),
       "uapply": u("/apply/"), "uinternational": u("/international/")}


def managers_body():
    return f"""<section class="hero"><span class="badge">Managers &amp; recruiters</span><h1>Know creators?<br>Let’s build together.</h1><p class="lede">Tell us about the market you know, the creators you support and the work you want to do. We welcome proposals for a defined scope, availability and compensation.</p><a class="btn" href="#interest">Introduce yourself</a></section>
<div class="note">US LIVE opportunities and international planning are different stages. UK, Brazil and Mexico inquiries are exploratory, and Shop is a separate program. This page is not a job offer or a promise of paid work.</div>
<div class="grid"><article class="card"><h2>Local managers</h2><p>Coach creators, support their stream setup, plan schedules and follow through on questions. Show us relevant work and how you communicate.</p></article><article class="card"><h2>Recruiters</h2><p>Build real relationships with suitable creators and explain the opportunity accurately. We want thoughtful introductions, not bulk unsolicited messages.</p></article></div>
<h2>What to include</h2><ul class="check"><li>Your country and working languages</li><li>Experience with LIVE, Shop or both, with examples you have permission to share</li><li>Hours available each week and your proposed scope</li><li>Your proposed hourly, monthly or project rate and any commission expectations</li></ul>
<h2>Agree the work before it starts</h2><p>Scope, payment, responsibilities and any performance incentives must be agreed in writing before work begins. Your proposal does not commit either side. We do not ask candidates to pay a joining fee.</p>
<p>Prefer a local-language introduction? <a href="{u('/brazil/')}">Brasil — Português</a> · <a href="{u('/mexico/')}">México — Español</a> · <a href="{u('/uk/')}">UK — English</a></p>
{interest_form(u, managers=True)}"""


def privacy_body():
    return """
<h1>Privacy Policy</h1>
<p class="lede">Last updated %(updated)s</p>

<p>%(company)s ("we", "us") operates this site and a creator network for live
streamers, and is designing the Sparked Live Challenge Management API, which is not
yet available. This policy explains what we collect and why. We keep it short because our
practice is genuinely simple.</p>

<h2>What we collect</h2>
<p><strong>People who ask about the Challenge Management API.</strong> The API is in
design and is not yet available, so it collects nothing. If you email us about it, we
keep your contact details and what you tell us so that we can reply. We will update
this policy before the API collects any information.</p>
<p><strong>Applicants and creators.</strong> When you apply, you give us your TikTok
or Kick.com handle, contact details, and information about your streaming activity. If you join our
roster we also keep the records needed to manage the relationship &mdash; performance
statistics made available to us through TikTok's LIVE Backstage system, and our
correspondence with you.</p>
<p><strong>If you connect your TikTok or Kick.com account to a tool we operate.</strong> Some of our
creator tools ask you to authorize access through a network's official login or API. In that case
we receive only the information covered by the permissions you approve &mdash; typically
your public profile and your own content or stream statistics. We use it to power challenge
tracking and show you and your authorized team your own numbers. We do not access data belonging to people who have not
authorized us, and you can disconnect at any time from your TikTok or Kick.com settings, which
immediately ends our access.</p>
<p><strong>Visitors.</strong> Our hosting provider processes technical request information to serve this website. If analytics are enabled, they may process device and browsing information. Do not include personal or sensitive information in page URLs.</p>

<p><strong>WhatsApp inquiries, including international interest.</strong> Our message builder asks for your name, country, preferred language, role, program and optional TikTok handle, experience and availability. It creates a draft in your browser without saving it in browser storage or sending it to our application server. When you open WhatsApp, the draft text is passed to WhatsApp in the link; WhatsApp processes it under its own privacy policy. Sparked receives the message and your WhatsApp account contact information when you send it. We use those details to respond to your inquiry. This is not consent to bulk marketing or automated text messages.</p>
<p>WhatsApp is operated by Meta; see <a href="https://www.whatsapp.com/legal/privacy-policy">WhatsApp’s privacy policy</a>. TikTok and WhatsApp are separate services. We operate from the United States, so information you send may be processed in the US and other countries where our service providers operate. Please do not send identity documents, payment details, passwords or verification codes in an initial inquiry.</p>

<p><strong>If you tap &ldquo;Apply now&rdquo; on one of our TikTok videos.</strong> That
opens a form inside the TikTok app. We ask only for your <strong>name and email
address</strong> &mdash; we do not collect your phone number there, and we do not send
automated text messages. TikTok operates that form and holds your answers on its own
systems before passing them to us; TikTok's handling of it is governed by
<a href="https://www.tiktok.com/legal/privacy-policy">TikTok's privacy policy</a>, not
this one. We use what you send only to reply to you about joining the network.</p>

<p>Tapping that button does <strong>not</strong> apply you to the Creator Network and does
not sign you up to anything. A real Creator Network invitation only ever arrives through
TikTok's own LIVE Backstage system, inside the TikTok app, and you accept it there.</p>

<h2>What we do with it</h2>
<p>We use your information to evaluate applications, manage our roster, provide coaching
and support, advocate for you with TikTok when you ask us to, and meet our own legal and
tax obligations. We do not sell personal information. We do not share it with advertisers.
We share it only with TikTok where the relationship requires it, with service providers
who help us operate, and where the law requires.</p>

<h2>How long we keep it</h2>
<p>We keep applicant information only as long as needed to make and record a decision,
and creator information for the duration of the relationship plus the period our legal
and tax obligations require. Ask us to delete your information and we will, except where
we are legally required to keep it.</p>

<h2>Your choices</h2>
<p>Message us on <a href="https://wa.me/13053179940">WhatsApp at +1 305-317-9940</a> or email <a href="mailto:%(email)s">%(email)s</a> to see, correct, or delete the
information we hold about you, or to withdraw a permission you previously granted.
Depending on where you live, applicable privacy law may provide rights to access, correction, deletion, objection or withdrawal of consent. Contact us to make a request; we will respond as required by applicable law.</p>

<h2>Children</h2>
<p>Our network is for adults. We do not knowingly work with, or collect information from,
anyone under 18. If you believe a minor has given us information, contact us and we will
delete it.</p>

<h2>Changes and contact</h2>
<p>If we change this policy we will update the date above. Questions or requests:
<a href="mailto:%(email)s">%(email)s</a>, or %(company)s, %(addr)s.</p>
""" % {"updated": UPDATED, "company": COMPANY, "email": EMAIL,
       "addr": html.escape(ADDRESS), "umanagers": u("/managers/")}


def terms_body():
    return """
<h1>Terms of Use</h1>
<p class="lede">Last updated %(updated)s</p>

<h2>This site</h2>
<p>This website is operated by %(company)s. By using it you agree
to these terms. The content here is provided for information about the Sparked Live
creator network and about the Challenge Management API we are designing, which is not
yet available.</p>

<h2>What this site is not</h2>
<p>Nothing on this site is an offer of employment, a guarantee of earnings, or a promise
of any particular result on TikTok or any other platform. Creator earnings depend on
factors outside our control, and outcomes such as account reinstatements, stream-key
grants, and content distribution are decided by TikTok, not by us. Any working
relationship between you and us is governed by the separate agreement we sign with you,
which prevails over anything stated here. UK, Brazil and Mexico pages collect expressions of interest only. LIVE and Shop participation must be confirmed separately; inquiries do not guarantee launch, acceptance, work or earnings.</p>

<h2>Independence</h2>
<p>%(disclaimer)s</p>

<h2>Applications</h2>
<p>Submitting an application does not create a relationship between us, and we may decline
any application. Information you give us must be accurate; we rely on it. Invitations to
join our roster are issued only through TikTok's official LIVE Backstage system.</p>

<h2>Intellectual property</h2>
<p>The text, design, and marks on this site belong to us, except third-party marks, which
belong to their owners and are referred to here for identification only.</p>

<h2>Liability</h2>
<p>This site is provided "as is." To the fullest extent the law allows, we are not liable
for indirect or consequential losses arising from your use of it.</p>

<h2>Governing law and contact</h2>
<p>These terms are governed by the laws of the State of Delaware. Questions:
<a href="mailto:%(email)s">%(email)s</a>.</p>
""" % {"updated": UPDATED, "company": COMPANY, "email": EMAIL, "disclaimer": DISCLAIMER}


def build_openapi_spec():
    """Return the OpenAPI 3.1.0 design draft for the planned Challenge Management API.

    Nothing serves these paths yet (see the note above CHALLENGE_EXAMPLE), so
    the info block and the server entry say so in words a reader of the JSON
    file alone will see.
    """
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Sparked Live Challenge Management API (design draft)",
            "version": "0.1.0-draft",
            "summary": "Design draft of a planned challenge orchestration API. Not yet available.",
            "description": (
                "DESIGN DRAFT. Sparked Live (operated by Derek Coleman & Associates Inc.) is "
                "designing an independent REST and Webhook API for creating, managing, "
                "verifying, and scoring live creator challenges on networks such as TikTok "
                "and Kick.com. The API is not yet available: the server listed below does "
                "not exist yet, no API keys are issued, and Sparked Live has no integration "
                "with TikTok or Kick.com. Paths and schemas may change. This API is not a "
                "TikTok or Kick.com product and neither company has reviewed or approved it. "
                "Sparked Live is not affiliated with, endorsed by, or sponsored by Kick.com."
            ),
            "x-status": "design-draft",
            "contact": {
                "name": "Sparked Live",
                "email": API_EMAIL,
                "url": "https://sparkedlive.com/api/",
            },
        },
        "servers": [
            {
                "url": "https://api.sparkedlive.com/v1",
                "description": "Planned base URL. Not live: this host does not resolve yet.",
            }
        ],
        "security": [{"bearerAuth": []}],
        "paths": {
            "/challenges": {
                "post": {
                    "operationId": "createChallenge",
                    "summary": "Create a live creator challenge",
                    "description": "Configure a single-network or cross-network challenge across TikTok and Kick.com with AI scoring and moderation rules.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ChallengeCreate"}
                            }
                        },
                    },
                    "responses": {
                        "201": {
                            "description": "Challenge created",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Challenge"}
                                }
                            },
                        }
                    },
                },
                "get": {
                    "operationId": "listChallenges",
                    "summary": "List active and scheduled challenges",
                    "parameters": [
                        {
                            "name": "network",
                            "in": "query",
                            "schema": {"type": "string", "enum": ["tiktok", "kick"]},
                        },
                        {
                            "name": "status",
                            "in": "query",
                            "schema": {"type": "string", "enum": ["draft", "active", "completed"]},
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "List of challenges",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "data": {
                                                "type": "array",
                                                "items": {"$ref": "#/components/schemas/Challenge"},
                                            }
                                        },
                                    }
                                }
                            },
                        }
                    },
                },
            },
            "/challenges/{challengeId}": {
                "get": {
                    "operationId": "getChallenge",
                    "summary": "Retrieve challenge state and normalized metrics",
                    "parameters": [
                        {
                            "name": "challengeId",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Challenge details",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Challenge"}
                                }
                            },
                        }
                    },
                }
            },
            "/challenges/{challengeId}/participants": {
                "post": {
                    "operationId": "enrollParticipant",
                    "summary": "Enroll an authorized creator into a challenge",
                    "parameters": [
                        {
                            "name": "challengeId",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ParticipantEnroll"}
                            }
                        },
                    },
                    "responses": {"201": {"description": "Participant enrolled"}},
                }
            },
            "/challenges/{challengeId}/events": {
                "post": {
                    "operationId": "ingestChallengeEvent",
                    "summary": "Ingest a live stream milestone event for AI verification",
                    "parameters": [
                        {
                            "name": "challengeId",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/StreamEvent"}
                            }
                        },
                    },
                    "responses": {
                        "202": {
                            "description": "Event queued and scored",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/AIVerificationResult"}
                                }
                            },
                        }
                    },
                }
            },
            "/challenges/{challengeId}/leaderboard": {
                "get": {
                    "operationId": "getChallengeLeaderboard",
                    "summary": "Fetch real-time cross-network standings and AI stream highlights",
                    "parameters": [
                        {
                            "name": "challengeId",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Current ranked leaderboard",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/LeaderboardResponse"}
                                }
                            },
                        }
                    },
                }
            },
            "/webhooks": {
                "post": {
                    "operationId": "createWebhook",
                    "summary": "Register an HMAC-signed webhook destination",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/WebhookCreate"}
                            }
                        },
                    },
                    "responses": {"201": {"description": "Webhook subscription created"}},
                }
            },
        },
        "components": {
            "securitySchemes": {
                "bearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "API Key",
                }
            },
            "schemas": {
                "ChallengeCreate": {
                    "type": "object",
                    "required": ["title", "networks", "rules"],
                    "properties": {
                        "title": {"type": "string", "example": "Weekend 10K Live Goal"},
                        "networks": {
                            "type": "array",
                            "items": {"type": "string", "enum": ["tiktok", "kick"]},
                        },
                        "rules": {
                            "type": "object",
                            "properties": {
                                "metric": {"type": "string", "example": "verified_stream_milestones"},
                                "window_hours": {"type": "integer", "minimum": 1},
                                "ai_moderation": {"type": "boolean", "default": True},
                            },
                        },
                        "webhook_url": {"type": "string", "format": "uri"},
                    },
                },
                "Challenge": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string", "example": "chl_01JFK92814"},
                        "title": {"type": "string"},
                        "status": {"type": "string", "enum": ["draft", "active", "completed"]},
                        "networks": {
                            "type": "array",
                            "items": {"type": "string", "enum": ["tiktok", "kick"]},
                        },
                        "created_at": {"type": "string", "format": "date-time"},
                    },
                },
                "ParticipantEnroll": {
                    "type": "object",
                    "required": ["network", "creator_handle"],
                    "properties": {
                        "network": {"type": "string", "enum": ["tiktok", "kick"]},
                        "creator_handle": {"type": "string", "example": "@sparkedcreator"},
                        "team_id": {"type": "string"},
                    },
                },
                "StreamEvent": {
                    "type": "object",
                    "required": ["network", "creator_handle", "event_type"],
                    "properties": {
                        "network": {"type": "string", "enum": ["tiktok", "kick"]},
                        "creator_handle": {"type": "string"},
                        "event_type": {"type": "string", "example": "milestone_reached"},
                        "value": {"type": "number"},
                        "occurred_at": {"type": "string", "format": "date-time"},
                    },
                },
                "AIVerificationResult": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string", "enum": ["verified", "flagged", "pending"]},
                        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                        "anomaly_flags": {"type": "array", "items": {"type": "string"}},
                    },
                },
                "LeaderboardResponse": {
                    "type": "object",
                    "properties": {
                        "challenge_id": {"type": "string"},
                        "ai_summary": {"type": "string"},
                        "standings": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "rank": {"type": "integer"},
                                    "creator_handle": {"type": "string"},
                                    "network": {"type": "string"},
                                    "score": {"type": "number"},
                                },
                            },
                        },
                    },
                },
                "WebhookCreate": {
                    "type": "object",
                    "required": ["url", "events"],
                    "properties": {
                        "url": {"type": "string", "format": "uri"},
                        "events": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": [
                                    "challenge.started",
                                    "challenge.milestone.verified",
                                    "challenge.completed",
                                ],
                            },
                        },
                    },
                },
            },
        },
    }


def main():
    slugs = [
        page("", "Sparked Live — Challenge Management API in design and US LIVE creator information",
             "Sparked Live is designing a Challenge Management API for live creator "
             "challenges on networks such as TikTok and Kick.com. It is not yet "
             "available. Information for US LIVE creators is on the creator page.",
             index_body()),
        page("creators", "For Creators — Sparked Live Network",
             "What Sparked Live Network offers US TikTok LIVE creators: 0% network cut, "
             "no joining fee, coaching and setup help. What we ask, how to join and how "
             "leaving a network works.",
             creators_body()),
        page("api", "Challenge Management API (in design) — Sparked Live",
             "The Sparked Live Challenge Management API is in design: planned REST "
             "endpoints, webhooks and scoring for live creator challenges. It is not "
             "yet available.",
             api_body()),
        page("apply", "Apply — Sparked Live Network",
             "Apply to join Sparked Live Network. Two minutes, and a person reads every "
             "application.", apply_body()),
        page("invitation-code", "Apply on TikTok — Sparked Live Network",
             "Apply to Sparked Live Network through TikTok's own application link "
             "— no invitation code needed. Plus a thirty-second walkthrough showing "
             "where the invitation code lives if you need one.",
             invitation_code_body()),
        page("managers", "Work With Us — Talent Managers and Recruiters",
             "Connect with Sparked about local creator management and recruiting. "
             "Share your country, experience, availability and proposed rates.",
             managers_body()),
        page("privacy", "Privacy Policy — Sparked Live Network",
             "How Sparked Live collects, uses, and protects your "
             "information.", privacy_body(), legal=True),
        page("terms", "Terms of Use — Sparked Live Network",
             "Terms governing use of the Sparked Live Network website.",
             terms_body(), legal=True),
    ]

    slugs.extend([
        page("international", "International Creator Opportunities — Sparked Live", "Explore UK, Brazil and Mexico LIVE and Shop interest with Sparked. Regional approvals are pending confirmation.", international_body(u), territory=True),
        page("shop", "Shop Creator & Partner Interest — Sparked Live", "Discuss product content, affiliate and LIVE shopping interests with Sparked. Shop approval and terms must be confirmed separately.", shop_body(u), territory=True),
    ])
    for slug, market in MARKETS.items():
        slugs.append(page(slug, market["name"] + " — Sparked Live", market["lede"], country_body(slug, u), lang=market["lang"], territory=True))

    # Static assets (the how-to video and its poster). Copied rather than
    # generated, so the build stays reproducible from a clean checkout.
    src_assets = Path(__file__).parent / "assets"
    if src_assets.is_dir():
        shutil.copytree(src_assets, OUT / "assets", dirs_exist_ok=True)

    (OUT / "404.html").write_text(
        "<!doctype html><html lang=en><head><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1.0'>"
        "<meta name=color-scheme content='light dark'>"
        "<title>Not found — Sparked Live</title><style>%s</style></head>"
        "<body><main class=wrap><h1>That page doesn't exist</h1>"
        "<p class=lede>Try the <a href='%s'>home page</a>, the "
        "<a href='%s'>creator page</a>, the <a href='%s'>Challenge API</a>, "
        "or <a href='%s'>apply to join</a>.</p></main></body></html>"
        % (CSS, u("/"), u("/creators/"), u("/api/"), u("/apply/")),
        encoding="utf-8")

    (OUT / "api" / "openapi.json").write_text(
        json.dumps(build_openapi_spec(), indent=2) + "\n", encoding="utf-8")

    if BASE_URL:
        urls = "".join(
            "<url><loc>%s%s</loc></url>" % (BASE_URL, u("/" + (s + "/" if s else "")))
            for s in slugs)
        (OUT / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>'
            % urls, encoding="utf-8")
        (OUT / "robots.txt").write_text(
            "User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % BASE_URL,
            encoding="utf-8")
    else:
        (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")

    if DOMAIN:
        (OUT / "CNAME").write_text(DOMAIN + "\n", encoding="utf-8")

    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    print("Built %d pages into %s (status=%s, domain=%s)"
          % (len(slugs), OUT, STATUS, DOMAIN or "-"))
    if CLAIM_BLOCKED:
        # ::warning:: is a GitHub Actions annotation, so this surfaces on the run
        # summary instead of scrolling past in the log.
        print("::warning title=Live claim blocked::NETWORK_STATUS=live but "
              "BACKSTAGE_APPROVAL is empty — built in prelaunch mode. Set "
              "BACKSTAGE_APPROVAL to the approval reference once LIVE Backstage "
              "onboarding is approved and the contract is accepted.")
    if not LIVE:
        print("NOTE: prelaunch mode — 'not affiliated with TikTok' notice is active.")


if __name__ == "__main__":
    main()
