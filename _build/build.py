#!/usr/bin/env python3
"""Static site generator for grumpyweather.com (Whatever Weather).

Run from repo root:  python3 _build/build.py
Inputs:  _build/phrases.json (extract_phrases.py from the app's phrases.ts),
         ../../mobile/src/constants/weather-assets.ts (art map), weather comes from the Cloudflare Worker in ../weather-proxy (key is a Worker secret).
Outputs: index.html, <slug>/index.html, assets/ww-data.js, sitemap.xml.
Rule for copy: no em/en dashes as separators in visible text.
"""
import html, json, os, re, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://grumpyweather.com"
TODAY = datetime.date.today().isoformat()
APP_ID = "6810740621"
ASSETS_TS = os.path.join(ROOT, "..", "..", "mobile", "src", "constants", "weather-assets.ts")

# ---------------------------------------------------------------- data
raw = json.load(open(os.path.join(ROOT, "_build", "phrases.json"), encoding="utf-8"))
WEATHER_KEYS = ["clear_day", "clear_night", "clouds", "rain", "storm", "snow_ice",
                "low_visibility", "wind", "heat", "cold", "unknown"]
ERROR_KEYS = ["location", "network", "provider", "unexpected"]
merged = {**raw["weather"], **raw.get("errors", {})}

def censor(s):
    s = re.sub(r"(?i)f(u)(ck)", lambda m: m.group(0)[0] + "*" + m.group(0)[2:], s)
    s = re.sub(r"(?i)s(h)(i)(t)", lambda m: m.group(0)[:2] + "*" + m.group(0)[3:], s)
    return s

def sentence(s):
    s = s.lower()
    s = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), s)
    s = re.sub(r"\bi\b", "I", s)
    s = re.sub(r"\bi'(m|ll|ve|d)\b", lambda m: "I'" + m.group(1), s)
    s = s.replace("gods sake", "God's sake").replace("god ", "God ")
    return s

def clean(s):
    return not re.search(r"(?i)fuck|shit|crap|damn|\bass\b|hell", s)

P = {}
for k in WEATHER_KEYS + ERROR_KEYS:
    items = [sentence(censor(x)) for x in merged[k]]
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x); out.append(x)
    P[k] = out
RAW_CLEAN = {k: [sentence(x) for x in merged[k] if clean(x)] for k in WEATHER_KEYS}

def ordered(group):
    """Clean lines first, then the censored rest. Keeps every app line."""
    c = [sentence(x) for x in merged[group] if clean(x)]
    rest = [x for x in P[group] if x not in c]
    out = []
    for x in c + rest:
        if x not in out:
            out.append(x)
    return out

# art map from the app
ts = open(ASSETS_TS, encoding="utf-8").read()
def parse_map(block):
    return {k: v for k, v in re.findall(r"(\w+): require\('\.\./\.\./assets/weather/(\w+)\.png'\)", block)}
white = parse_map(re.search(r"const WHITE_PICTOGRAMS[^{]*\{(.*?)\n\};", ts, re.S).group(1))
char_block = re.search(r"const CHARACTER_ASSETS[^=]*= \{(.*?)\n\};", ts, re.S).group(1)
CHAR = {}
for name, body in re.findall(r"\n  (\w+): \{(.*?)\n  \},", char_block, re.S):
    CHAR[name] = parse_map(body)
WEATHER_API = "https://grumpyweather-weather.agilelabs-pl.workers.dev/"  # Cloudflare Worker in ../weather-proxy

data = {"phrases": {k: P[k] for k in WEATHER_KEYS}, "errors": {k: P[k] for k in ERROR_KEYS},
        "assets": CHAR, "pictos": white, "api": WEATHER_API}
os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
with open(os.path.join(ROOT, "assets", "ww-data.js"), "w", encoding="utf-8") as f:
    f.write("window.WW_DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")

def img(char, state):
    f = white.get(state) if char == "pictograms" else CHAR[char].get(state)
    return "/img/w/%s.webp" % (f or "cat_default")

import hashlib
def ver(path):
    """Cache-busting query from file content, so browsers never mix new HTML with old JS/CSS."""
    return hashlib.md5(open(os.path.join(ROOT, path.lstrip("/")), "rb").read()).hexdigest()[:8]

# ---------------------------------------------------------------- html helpers
e = html.escape
def store_url(place):
    return "https://apps.apple.com/app/id%s?ct=web_%s" % (APP_ID, place)

def badge(place, h=52):
    return ('<a class="badge" href="%s" data-place="%s" target="_blank" rel="noopener">'
            '<img src="/img/download-on-the-app-store.png" alt="Download Whatever Weather on the App Store" '
            'height="%d" width="%d"></a>' % (store_url(place), place, h, int(h * 3)))

def tool(state, char="cat", live=False, label="", place="tool", mode="now"):
    first = (RAW_CLEAN.get(group_of(state)) or P[group_of(state)])[0]
    form = ""
    if live:
        form = ('<form class="tool-form" autocomplete="off"><input name="city" type="search" '
                'placeholder="Type a city, e.g. London" aria-label="City"><button class="btn btn-sun" type="submit">Check</button></form>'
                '<button type="button" class="btn btn-ghost" data-act="geo" style="width:100%;margin-bottom:12px">Use my location</button>')
    fc = mode == "forecast"
    skeleton = "".join('<div class="tool-day"><div>&nbsp;</div><img alt="" src="%s"><div>&nbsp;</div></div>' % img(char, st)
                       for st in ("overcast", "rain", "clear_day")) if fc else ""
    return f'''<div class="tool{' is-forecast' if fc else ''}" data-state="{state}" data-char="{char}" data-label="{e(label)}" data-mode="{mode}">
  {form}
  <div class="tool-top"><span class="tool-place">{e(label)}</span><span class="tool-temp" title="Tap to switch C/F"></span></div>
  <img class="tool-art" src="{img(char, state)}" alt="Whatever Weather character reacting to the weather" width="220" height="200">
  <p class="tool-phrase">{e(first)}</p>
  <div class="tool-days">{skeleton}</div>
  <div class="tool-chars" aria-label="Pick a character"></div>
  <div class="tool-actions">
    <button type="button" class="btn btn-ghost" data-act="again">New line</button>
    <button type="button" class="btn btn-sun" data-act="share">Share</button>
    <button type="button" class="btn btn-ghost" data-act="card">Save card</button>
  </div>
  <div class="share-menu" hidden>
    <a data-net="whatsapp" target="_blank" rel="noopener">WhatsApp</a>
    <a data-net="x" target="_blank" rel="noopener">X</a>
    <a data-net="facebook" target="_blank" rel="noopener">Facebook</a>
    <a data-net="email">Email</a>
    <button type="button" data-net="link">Copy link</button>
  </div>
  <p class="tool-msg" role="status"></p>
  <div class="tool-cta"><span>Get this on your Home Screen, every day.</span>{badge(place, 42)}</div>
</div>'''

STATE_GROUP = {"clear_day": "clear_day", "clear_night": "clear_night", "overcast": "clouds", "rain": "rain",
               "heavy_rain": "rain", "thunderstorm": "storm", "snow": "snow_ice", "heavy_snow": "snow_ice",
               "mist_fog": "low_visibility", "strong_wind": "wind", "extreme_heat": "heat", "cold": "cold",
               "extreme_cold": "cold", "partly_cloudy_day": "clouds", "unknown": "unknown"}
def group_of(state):
    return STATE_GROUP[state]

def quote_list(lines):
    return '<ol class="quotes">' + "".join(
        '<li><span class="q">%s</span></li>' % e(x) for x in lines) + "</ol>"

def faq_html(items):
    return '<div class="faq">' + "".join(
        "<details><summary>%s</summary><p>%s</p></details>" % (e(q), a) for q, a in items) + "</div>"

def faq_schema(items):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", a)}}
        for q, a in items]}

NAV = [("/funny-weather-quotes/", "Quotes"), ("/sarcastic-weather-forecast/", "Forecast"),
       ("/funny-weather-widget/", "Widget"), ("/characters/", "Characters")]

FOOT = {
    "The app": [("/", "Whatever Weather app"), ("/funny-weather-widget/", "Funny weather widget"),
                ("/characters/", "The characters"), ("/grumpy-cat-weather/", "Tommy, the grumpy weather cat"),
                ("/best-funny-weather-apps/", "Best funny weather apps")],
    "Free tools": [("/sarcastic-weather-forecast/", "Sarcastic weather forecast"),
                   ("/funny-weather-quotes/", "Funny weather quotes"),
                   ("/weather-captions-for-instagram/", "Weather captions"),
                   ("/funny-things-to-say-about-the-weather/", "Funny things to say about the weather")],
    "Quotes by weather": [("/funny-rain-quotes/", "Rain"), ("/funny-snow-quotes/", "Snow"),
                          ("/funny-hot-weather-quotes/", "Hot weather"), ("/funny-cold-weather-quotes/", "Cold weather"),
                          ("/funny-sunny-day-quotes/", "Sunny day")],
    "More weather": [("/funny-cloudy-day-quotes/", "Cloudy day"), ("/funny-windy-day-quotes/", "Windy day"),
                     ("/funny-thunderstorm-quotes/", "Thunderstorm"), ("/funny-foggy-day-quotes/", "Foggy day"),
                     ("/funny-weather-memes/", "Weather memes")],
}

def layout(slug, title, desc, body, crumbs=None, schema=None, og_img="/img/og/home.jpg"):
    url = SITE + ("/" if not slug else "/%s/" % slug)
    sch = schema or []
    if crumbs:
        sch = sch + [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + h} for i, (h, n) in enumerate(crumbs)]}]
    crumb_html = ""
    if crumbs:
        crumb_html = '<nav class="crumbs shell" aria-label="Breadcrumb">' + " / ".join(
            ('<a href="%s">%s</a>' % (h, e(n))) if i < len(crumbs) - 1 else e(n) for i, (h, n) in enumerate(crumbs)) + "</nav>"
    nav = "".join('<a href="%s">%s</a>' % (h, n) for h, n in NAV)
    foot = "".join("<div><h4>%s</h4><ul>%s</ul></div>" % (t, "".join('<li><a href="%s">%s</a></li>' % (h, n) for h, n in links))
                   for t, links in FOOT.items())
    ld = "".join('<script type="application/ld+json">%s</script>' % json.dumps(s, ensure_ascii=False) for s in sch)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#1a1a2e">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Whatever Weather">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}{og_img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="apple-itunes-app" content="app-id={APP_ID}">
<link rel="icon" type="image/png" href="/img/w/apple-touch-icon.png">
<link rel="apple-touch-icon" href="/img/w/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css?v={ver("/assets/site.css")}">
<script src="/assets/consent.js?v={ver("/assets/consent.js")}"></script>
{ld}
</head>
<body>
<header class="topbar"><div class="shell topbar-inner">
<a class="brand" href="/"><img src="/img/w/app-icon.webp" alt="" width="36" height="36">Whatever Weather</a>
<nav class="nav" aria-label="Main">{nav}<a class="nav-cta" href="{store_url("nav")}" data-place="nav" target="_blank" rel="noopener">Get the app</a></nav>
</div></header>
{crumb_html}
<main>
{body}
</main>
<footer><div class="shell">
<div class="foot-grid">{foot}</div>
<p>Whatever Weather (formerly Grumpy Weather) is a sarcastic weather app for iPhone. Weather data on this site comes from OpenWeather, the same source the app uses.</p>
<p>Apple, the Apple logo, iPhone and App Store are trademarks of Apple Inc.</p>
<p>&copy; 2026 Whatever Weather &middot; <a href="#" data-consent-open>Cookie settings</a></p>
</div></footer>
<script src="/assets/ww-data.js?v={ver("/assets/ww-data.js")}" defer></script>
<script src="/assets/ww.js?v={ver("/assets/ww.js")}" defer></script>
</body>
</html>
'''

def cta_band(place, line="One sarcastic line about your actual weather. Every morning. On your Home Screen."):
    return f'''<section class="cta-band"><div class="narrow">
<img class="icon" src="/img/w/app-icon.webp" alt="Whatever Weather app icon" width="96" height="96">
<h2>Whatever Weather for iPhone</h2>
<p class="muted">{e(line)} Free download. No account. No ads.</p>
<div class="store-row">{badge(place)}</div>
</div></section>'''

def related(exclude):
    pages = [(s, t) for s, t in QUOTE_LINKS if s != exclude]
    return '<div class="grid-3">' + "".join(
        '<a class="card" href="/%s/"><h3>%s</h3><span class="go">See the lines &rarr;</span></a>' % (s, e(t)) for s, t in pages) + "</div>"

# ---------------------------------------------------------------- quote pages
QUOTE_PAGES = [
    dict(slug="funny-rain-quotes", group="rain", state="rain", char="cat", label="Rainy day",
         title="Funny Rain Quotes: Sarcastic Lines for Rainy Days",
         h1="Funny rain quotes for people who are done with rain",
         desc="Funny, sarcastic rain quotes from the Whatever Weather app. Short lines for captions and texts, plus a free tool that writes a grumpy line for the rain in your city.",
         intro="Rain again. These are the lines our grumpy characters say when it rains in the app. Short enough for an Instagram caption, rude enough for the group chat. Type your city in the tool to get one for your own weather, then share it.",
         uses=["Caption a window photo with water running down it.", "Reply to the friend who said the forecast looked fine.", "Put one under a photo of your ruined shoes."],
         faq=[("What is a good short funny rain quote?", "Try “{q0}” or “{q1}”. Both fit in a caption and need no context."),
              ("Can I use these rain quotes on Instagram?", "Yes. Use any line as a caption or story. If you want a picture, the Save card button makes a square image with the character and the line."),
              ("Where do these quotes come from?", "They are written for the Whatever Weather iPhone app, where a character says one of them whenever it rains where you are.")]),
    dict(slug="funny-snow-quotes", group="snow_ice", state="snow", char="dog", label="Snow day",
         title="Funny Snow Quotes: Sarcastic Lines for Snow and Ice",
         h1="Funny snow quotes for people who did not ask for snow",
         desc="Funny snow quotes and sarcastic winter lines from the Whatever Weather app. Use them for captions or make a snow day picture card for free.",
         intro="Snow is pretty for about ten minutes. After that you get these lines. They come from the app, where a character reacts to snow, sleet and ice where you live.",
         uses=["Caption the photo of your car under a snow pile.", "Send one to the friend who loves winter.", "Use as a letter board line for January."],
         faq=[("What is a funny thing to say about snow?", "“{q0}” works for most people. For a darker one try “{q2}”."),
              ("Are these good winter captions for Instagram?", "Yes. They are short and work for snow, sleet and ice photos. Tap Share or save a picture card."),
              ("Does the app react to real snow?", "Yes. Whatever Weather checks the weather where you are and shows a snow line when it snows.")]),
    dict(slug="funny-hot-weather-quotes", group="heat", state="extreme_heat", char="devil", label="Heatwave",
         title="Funny Hot Weather Quotes: Sarcastic Lines for a Heatwave",
         h1="Funny hot weather quotes for when the sun is personal",
         desc="Funny and sarcastic hot weather quotes for heatwaves and summer days. Use one as a caption or make a picture card with the grumpy characters.",
         intro="When it gets hot, the characters in Whatever Weather lose what little patience they had. These are the heat lines from the app. Use them before you melt.",
         uses=["Caption a photo of a thermometer.", "Reply to the coworker who says it is a lovely day.", "Send one from the only shady spot in the park."],
         faq=[("What is a funny saying about hot weather?", "“{q0}” is a favourite. “{q1}” also works."),
              ("When does the app use hot weather lines?", "The app switches to heat lines when the temperature reaches 30°C (86°F) on a calm day."),
              ("Can I share these quotes?", "Yes. Tap Share or save a picture card and post it anywhere.")]),
    dict(slug="funny-cold-weather-quotes", group="cold", state="cold", char="death", label="Freezing",
         title="Funny Cold Weather Quotes: Sarcastic Lines for Freezing Days",
         h1="Funny cold weather quotes for freezing days",
         desc="Funny, sarcastic cold weather quotes for freezing mornings. Use one as a caption, or make a grumpy picture card for free.",
         intro="Cold weather gets its own set of lines in Whatever Weather. These show up when it is at or below freezing and the sky is calm. Wrap up, then complain.",
         uses=["Caption the frost on your windshield.", "Send one when someone asks if you are coming out.", "Post with a photo of your breath in the air."],
         faq=[("What is a funny cold weather quote?", "“{q0}” or “{q1}”. Short and easy to send."),
              ("When does the app show cold weather lines?", "When the temperature is 0°C (32°F) or below on a calm day. Snow and storms get their own lines."),
              ("Is there a cold weather picture I can share?", "Yes. Pick a character in the tool above and tap Save card.")]),
    dict(slug="funny-sunny-day-quotes", group="clear_day", state="clear_day", char="cat", label="Sunny day",
         title="Funny Sunny Day Quotes: Sarcastic Lines About the Sun",
         h1="Funny sunny day quotes for people who hate sunny days",
         desc="Funny, sarcastic sunny day quotes for people who are not impressed by blue skies. Grab a caption or make a picture card with a grumpy character.",
         intro="Everyone posts happy sunny day quotes. These are the other kind. In Whatever Weather a clear sky gets a grumpy line, because someone has to say it.",
         uses=["Caption your beach photo ironically.", "Answer the friend who says it is a perfect day.", "Post one under the brightest selfie you have."],
         faq=[("What is a short funny sunny day quote?", "“{q0}”, or “{q1}”."),
              ("Are there clean versions?", "Yes. Every line on this page is clean. The app has ruder ones too."),
              ("Does the app have night lines too?", "Yes. A clear night gets its own set of lines in the app.")]),
    dict(slug="funny-cloudy-day-quotes", group="clouds", state="overcast", char="death", label="Cloudy day",
         title="Funny Cloudy Day Quotes: Sarcastic Lines for Gloomy Days",
         h1="Funny cloudy day quotes for grey, gloomy days",
         desc="Funny cloudy day quotes and sarcastic lines for gloomy grey weather. Use one as a caption or make a picture card for free.",
         intro="Not raining, not sunny, just grey. The app has a set of lines for clouds and overcast skies. Here they are.",
         uses=["Caption a grey skyline.", "Send one on a Monday that looks like this.", "Use on a gloomy day story."],
         faq=[("What is a funny quote about a cloudy day?", "“{q0}” is a good start."),
              ("When does the app use cloudy lines?", "For partly cloudy, scattered clouds and overcast skies."),
              ("Can I make a picture with this quote?", "Yes. Use Save card in the tool above.")]),
    dict(slug="funny-windy-day-quotes", group="wind", state="strong_wind", char="dog", label="Windy day",
         title="Funny Windy Day Quotes: Sarcastic Lines for Wind",
         h1="Funny windy day quotes for bad hair days",
         desc="Funny windy day quotes and sarcastic lines about wind. Short captions, plus a free grumpy picture card maker.",
         intro="Wind ruins hair, umbrellas and plans. The app has lines for strong wind, and they are below.",
         uses=["Caption a photo with your hair everywhere.", "Send one with a picture of a broken umbrella.", "Post on a blustery day story."],
         faq=[("What is a funny caption for a windy day?", "“{q0}” or “{q1}”."),
              ("When does the app show wind lines?", "When OpenWeather reports squalls or strong wind where you are."),
              ("Can I share these?", "Yes. Tap Share or save a picture card.")]),
    dict(slug="funny-thunderstorm-quotes", group="storm", state="thunderstorm", char="devil", label="Thunderstorm",
         title="Funny Thunderstorm Quotes: Sarcastic Lines for Storms",
         h1="Funny thunderstorm quotes for loud, dramatic weather",
         desc="Funny thunderstorm quotes and sarcastic storm lines from the Whatever Weather app. Share one or make a free picture card.",
         intro="Thunder, lightning, hail and the odd tornado all share one set of lines in the app. Stay inside and read them.",
         uses=["Caption a lightning photo.", "Text one to the friend who is scared of thunder.", "Post during a power cut, if your battery lasts."],
         faq=[("What is a funny thunderstorm quote?", "“{q0}” is a good one."),
              ("Does the app joke during dangerous weather?", "The characters stay grumpy, but the app always shows the real condition. Check official warnings for safety."),
              ("Can I make a storm picture?", "Yes. Use Save card in the tool above.")]),
    dict(slug="funny-foggy-day-quotes", group="low_visibility", state="mist_fog", char="cat", label="Foggy day",
         title="Funny Foggy Day Quotes: Sarcastic Lines for Fog and Haze",
         h1="Funny foggy day quotes for when you cannot see a thing",
         desc="Funny foggy day quotes and sarcastic lines for mist, haze and dust. Share one or make a free picture card.",
         intro="Fog, mist, haze, smoke and dust get one set of lines in the app. They are below. You may need to squint.",
         uses=["Caption a misty morning photo.", "Send one when you are late because of fog.", "Post a hazy skyline with one of these."],
         faq=[("What is a funny caption for fog?", "“{q0}” works well."),
              ("When does the app use these lines?", "For mist, fog, haze, smoke, dust and sand."),
              ("Can I share these quotes?", "Yes. Tap Share or save a picture card.")]),
]
QUOTE_LINKS = [(q["slug"], q["h1"].split(" for ")[0].replace("Funny ", "Funny ")) for q in QUOTE_PAGES]

PAGES = []  # (slug, html)

def quote_page(q):
    lines = ordered(q["group"])
    n = len(lines)
    qs = RAW_CLEAN[q["group"]] or lines
    fill = {"q0": e(qs[0]), "q1": e(qs[1 % len(qs)]), "q2": e(qs[2 % len(qs)])}
    faq = [(a, b.format(**fill)) for a, b in q["faq"]]
    title = q["title"]
    crumbs = [("/", "Home"), ("/funny-weather-quotes/", "Funny weather quotes"), ("/%s/" % q["slug"], q["label"] + " quotes")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div>
<div class="eyebrow">From the Whatever Weather app</div>
<h1>{e(q["h1"])}</h1>
<p class="lead">{e(q["intro"])}</p>
</div>
{tool(q["state"], q["char"], live=True, label=q["label"], place=q["slug"])}
</div></section>
<section class="block"><div class="narrow">
<h2>A few {e(q["label"].lower())} lines</h2>
{quote_list(qs[:6])}
<p class="muted" style="margin-top:14px">The app has {n} lines for this weather and picks one every time you check. Type your city in the tool above to see yours.</p>
</div></section>
<section class="block"><div class="narrow prose">
<h2>How to use them</h2>
<ul>{"".join("<li>%s</li>" % e(u) for u in q["uses"])}</ul>
<p>Want the line for the weather outside right now? The <a href="/sarcastic-weather-forecast/">sarcastic weather forecast</a> checks your city and picks one for you.</p>
</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
<section class="block"><div class="shell"><h2>More funny weather quotes</h2>{related(q["slug"])}</div></section>
{cta_band(q["slug"])}'''
    PAGES.append((q["slug"], layout(q["slug"], title + " | Whatever Weather", q["desc"], body, crumbs, [faq_schema(faq)],
                                     og_img="/img/og/%s.jpg" % q["slug"])))

for q in QUOTE_PAGES:
    quote_page(q)

# ---------------------------------------------------------------- hub: funny weather quotes
def hub():
    total = sum(len(P[k]) for k in WEATHER_KEYS if k != "unknown")
    secs = ""
    for q in QUOTE_PAGES:
        top = (RAW_CLEAN[q["group"]] or P[q["group"]])[:3]
        secs += f'<h3 style="margin-top:28px"><a href="/{q["slug"]}/">{e(q["label"])} quotes</a></h3>{quote_list(top)}'
        secs += f'<p><a href="/{q["slug"]}/">More {e(q["label"].lower())} lines &rarr;</a></p>'
    night = RAW_CLEAN["clear_night"][:3]
    secs += '<h3 style="margin-top:28px">Clear night quotes</h3>' + quote_list(night)
    faq = [("What are some funny weather quotes?", "Short sarcastic lines like “%s” or “%s”. Every line on this page comes from the Whatever Weather app." % (e(RAW_CLEAN["clear_day"][0]), e(RAW_CLEAN["rain"][0]))),
           ("Are these sarcastic weather quotes free to use?", "Yes, for captions, texts and posts. A link back to grumpyweather.com is appreciated, not required."),
           ("Is there an app that says these things?", "Yes. Whatever Weather for iPhone checks your weather and shows one of these lines with a grumpy character. It also works as a Home Screen widget.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div>
<div class="eyebrow">Sorted by weather</div>
<h1>Funny weather quotes and sarcastic weather sayings</h1>
<p class="lead">Every line here is written for the Whatever Weather app, where a grumpy character comments on your actual weather. Pick a weather type, or type your city in the tool and share what it says.</p>
</div>
{tool("rain", "cat", live=False, label="Today, probably", place="funny-weather-quotes")}
</div></section>
<section class="block"><div class="shell"><h2>Pick the weather</h2>{related("")}</div></section>
<section class="block"><div class="narrow"><h2>The best lines for each kind of weather</h2>{secs}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("funny-weather-quotes")}'''
    crumbs = [("/", "Home"), ("/funny-weather-quotes/", "Funny weather quotes")]
    PAGES.append(("funny-weather-quotes", layout("funny-weather-quotes",
        "Funny Weather Quotes and Sarcastic Weather Sayings | Whatever Weather",
        "Funny, sarcastic weather quotes sorted by weather: rain, snow, heat, cold, wind, sun, clouds, storms and fog. Plus a free sarcastic forecast for your city.",
        body, crumbs, [faq_schema(faq)], og_img="/img/og/funny-weather-quotes.jpg")))
hub()

# ---------------------------------------------------------------- captions
def captions():
    short = {}
    for q in QUOTE_PAGES:
        c = [x for x in RAW_CLEAN[q["group"]] if len(x) <= 42]
        short[q["label"]] = (c[::-1] or RAW_CLEAN[q["group"]])[:3]
    secs = "".join('<h2 style="margin-top:36px">%s captions</h2>%s' % (e(k), quote_list(v)) for k, v in short.items())
    n = sum(len(v) for v in short.values())
    faq = [("What is a good caption for a weather post?", "Keep it short and a bit rude. “%s” works for most sunny photos, “%s” for rain." % (e(short["Sunny day"][0]), e(short["Rainy day"][0]))),
           ("Are these captions free?", "Yes. Use any of them."),
           ("Can I get a picture to go with the caption?", "Yes. Use Save card in the tool on this page. It makes a 1080 by 1350 image, the Instagram portrait size.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div><div class="eyebrow">Short and sarcastic</div>
<h1>Funny weather captions for Instagram</h1>
<p class="lead">Short, sarcastic captions for rain, snow, sun, heat, cold, wind, clouds, storms and fog. All under 43 characters, so they fit a story without covering the photo.</p></div>
{tool("clear_day", "devil", label="Caption mood", place="captions")}
</div></section>
<section class="block"><div class="narrow">{secs}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
<section class="block"><div class="shell"><h2>Full quote lists</h2>{related("")}</div></section>
{cta_band("captions")}'''
    crumbs = [("/", "Home"), ("/weather-captions-for-instagram/", "Weather captions")]
    PAGES.append(("weather-captions-for-instagram", layout("weather-captions-for-instagram",
        "Funny Weather Captions for Instagram: Short and Sarcastic | Whatever Weather",
        "Short, funny weather captions for Instagram: rain, snow, sunny, hot, cold, windy, cloudy, stormy and foggy days. Pick one or make a picture card.",
        body, crumbs, [faq_schema(faq)], og_img="/img/og/weather-captions-for-instagram.jpg")))
captions()

# ---------------------------------------------------------------- things to say
def things():
    parts = [("About hot weather", "heat"), ("About cold weather", "cold"), ("About rain", "rain"),
             ("About bad weather in general", "storm"), ("About a nice day (if you must)", "clear_day")]
    secs = ""
    for t, g in parts:
        secs += "<h2 style=\"margin-top:36px\">%s</h2>%s" % (e(t), quote_list(RAW_CLEAN[g][-3:]))
    faq = [("What is a funny thing to say about the weather?", "“%s” is safe for small talk. “%s” is for people who know you." % (e(RAW_CLEAN["clouds"][-1]), e(RAW_CLEAN["rain"][-1]))),
           ("What do you say when someone says it is a lovely day?", "“%s”" % e(RAW_CLEAN["clear_day"][-2])),
           ("Where are these from?", "They are lines from the Whatever Weather iPhone app.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div><div class="eyebrow">Small talk, ruined</div>
<h1>Funny things to say about the weather</h1>
<p class="lead">Someone at work says “nice weather today”. You need a reply. Here are lines for hot days, cold days, rain and the rare nice day, picked from the app.</p></div>
{tool("overcast", "dog", label="Small talk", place="things-to-say")}
</div></section>
<section class="block"><div class="narrow">{secs}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
<section class="block"><div class="shell"><h2>More lines by weather</h2>{related("")}</div></section>
{cta_band("things-to-say")}'''
    crumbs = [("/", "Home"), ("/funny-things-to-say-about-the-weather/", "Funny things to say about the weather")]
    PAGES.append(("funny-things-to-say-about-the-weather", layout("funny-things-to-say-about-the-weather",
        "Funny Things to Say About the Weather (Hot, Cold, Rain) | Whatever Weather",
        "Funny things to say about the weather: replies for hot days, cold days, rain and bad weather. Pick a line or make a picture card for free.",
        body, crumbs, [faq_schema(faq)], og_img="/img/og/funny-things-to-say-about-the-weather.jpg")))
things()

# ---------------------------------------------------------------- memes gallery
def memes():
    combos = [("cat", "rain"), ("devil", "extreme_heat"), ("death", "cold"), ("dog", "snow"), ("cat", "clear_day"),
              ("devil", "thunderstorm"), ("death", "overcast"), ("dog", "strong_wind"), ("cat", "mist_fog"),
              ("devil", "clear_day"), ("death", "rain"), ("dog", "extreme_heat")]
    names = {"cat": "Tommy", "devil": "Danny", "dog": "Rexxy", "death": "Grimmy"}
    cards, used = "", {}
    for ch, st in combos:
        g = group_of(st)
        i = used.get(g, 0); used[g] = i + 1
        line = RAW_CLEAN[g][(i * 3) % len(RAW_CLEAN[g])]
        cards += (f'<div class="card" style="text-align:center"><img src="{img(ch, st)}" alt="{names[ch]} in {g.replace("_", " ")} weather" width="200" height="183" loading="lazy">'
                  f'<p style="font-family:var(--display);font-size:26px;line-height:1.05">{e(line)}</p><p class="muted" style="font-size:13px">{names[ch]}</p></div>')
    body = f'''<section class="hero"><div class="shell hero-grid">
<div><div class="eyebrow">Make your own</div>
<h1>Funny weather memes you can make in one tap</h1>
<p class="lead">Pick a character, get a sarcastic line, tap Save card. You get a 1080 by 1350 image ready for Instagram, WhatsApp or the group chat. Free, no sign up.</p></div>
{tool("rain", "cat", live=True, label="", place="memes")}
</div></section>
<section class="block"><div class="shell"><h2>A few to start with</h2><div class="grid-4">{cards}</div></div></section>
<section class="block"><div class="shell"><h2>More lines to put on a meme</h2>{related("")}</div></section>
{cta_band("memes")}'''
    crumbs = [("/", "Home"), ("/funny-weather-memes/", "Funny weather memes")]
    PAGES.append(("funny-weather-memes", layout("funny-weather-memes",
        "Funny Weather Memes: Free Grumpy Weather Meme Maker | Whatever Weather",
        "Make funny weather memes in one tap: a grumpy character, a sarcastic line about your weather, saved as a picture. Free, no sign up.",
        body, crumbs, og_img="/img/og/funny-weather-memes.jpg")))
memes()

# ---------------------------------------------------------------- forecast tool page
def forecast():
    rows = "".join(f'<tr><td><a href="/{q["slug"]}/">{e(q["label"])}</a></td><td>{len(P[q["group"]])}</td><td>{e((RAW_CLEAN[q["group"]] or P[q["group"]])[0])}</td></tr>' for q in QUOTE_PAGES)
    faq = [("How does the sarcastic forecast work?", "The page asks OpenWeather for the current weather in your city, sorts it into one of eleven weather types and picks a grumpy line for that type. It is the same logic as the iPhone app."),
           ("Is the forecast accurate?", "The numbers are real OpenWeather data. The attitude is not meant to be accurate."),
           ("Do you store my location?", "No. Your browser sends the city or coordinates straight to OpenWeather to get the weather. This site does not save them."),
           ("Can I link to the forecast for my city?", "Yes. Add ?city= and the city name to the address, for example grumpyweather.com/sarcastic-weather-forecast/?city=London.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div><div class="eyebrow">Free, live, rude</div>
<h1>Sarcastic weather forecast for your city</h1>
<p class="lead">Type a city or use your location. You get the next three days and a grumpy character who is already not impressed by them.</p>
<p class="muted">Tap a temperature to switch between Celsius and Fahrenheit.</p></div>
{tool("overcast", "cat", live=True, label="", place="forecast", mode="forecast")}
</div></section>
<section class="block"><div class="narrow"><h2>What the forecast says for each kind of weather</h2>
<table class="compare"><thead><tr><th>Weather</th><th>Lines</th><th>Example</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("forecast", "The app does this every time you open it, and the widget keeps it on your Home Screen.")}'''
    schema = [faq_schema(faq), {"@context": "https://schema.org", "@type": "WebApplication", "name": "Sarcastic weather forecast",
              "url": SITE + "/sarcastic-weather-forecast/", "applicationCategory": "WeatherApplication", "operatingSystem": "Web",
              "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}]
    crumbs = [("/", "Home"), ("/sarcastic-weather-forecast/", "Sarcastic weather forecast")]
    PAGES.append(("sarcastic-weather-forecast", layout("sarcastic-weather-forecast",
        "Sarcastic Weather Forecast: Funny Weather for Your City | Whatever Weather",
        "A free sarcastic weather forecast. Type your city and get the real weather plus a grumpy, funny line about it. Same logic as the Whatever Weather iPhone app.",
        body, crumbs, schema, og_img="/img/og/sarcastic-weather-forecast.jpg")))
forecast()

# ---------------------------------------------------------------- characters
CHARS = [
    ("cat", "Tommy the Cat", "Unimpressed. By everything.", "grumpy-cat-weather"),
    ("devil", "Danny the Devil", "It is finally his weather.", None),
    ("dog", "Rexxy the Dog", "Optimistic, somehow.", None),
    ("death", "Grimmy the Reaper", "This heat is personal.", None),
]
def characters():
    cards = ""
    for cid, name, tag, link in CHARS:
        imgs = "".join(f'<img src="{img(cid, s)}" alt="{e(name)}, {s.replace("_", " ")}" width="110" height="100" loading="lazy" style="width:110px;display:inline-block;margin:0 4px">'
                       for s in ["clear_day", "rain", "snow", "extreme_heat"])
        more = f'<p><a href="/{link}/">More about {e(name.split()[0])} &rarr;</a></p>' if link else ""
        cards += f'<div class="card"><div style="text-align:center">{imgs}</div><h3>{e(name)}</h3><p class="muted">{e(tag)}</p>{more}</div>'
    faq = [("How many characters are there?", "Four: Tommy the Cat, Danny the Devil, Rexxy the Dog and Grimmy the Reaper. The app also has a free original pictogram style."),
           ("Do the characters cost money?", "Each character pack is an optional one-time in-app purchase. There is no subscription."),
           ("Do characters show on the widget?", "Yes. The character you pick shows in the app and on your Home Screen widget.")]
    body = f'''<section class="hero"><div class="shell">
<div class="eyebrow">Meet the crew</div>
<h1>The grumpy weather characters</h1>
<p class="lead">Four characters, original artwork, a different pose for each kind of weather. Pick one in the tool below and see how they take the rain.</p>
</div></section>
<section class="block"><div class="shell grid-2">{cards}</div></section>
<section class="block"><div class="shell hero-grid"><div><h2>Try them on today's weather</h2><p class="muted">Switch characters with the buttons in the card.</p></div>{tool("rain", "death", live=True, place="characters")}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("characters")}'''
    crumbs = [("/", "Home"), ("/characters/", "Characters")]
    PAGES.append(("characters", layout("characters", "Grumpy Weather Characters: Tommy, Danny, Rexxy and Grimmy | Whatever Weather",
        "Meet the grumpy weather characters of Whatever Weather: Tommy the Cat, Danny the Devil, Rexxy the Dog and Grimmy the Reaper. Each one reacts to your real weather.",
        body, crumbs, [faq_schema(faq)], og_img="/img/og/characters.jpg")))
characters()

def grumpy_cat():
    poses = ["clear_day", "rain", "heavy_rain", "snow", "heavy_snow", "thunderstorm", "extreme_heat", "mist_fog", "strong_wind", "clear_night", "overcast", "tornado"]
    gallery = "".join(f'<div class="card" style="text-align:center;padding:12px"><img src="{img("cat", s)}" alt="Tommy the Cat in {s.replace("_", " ")}" width="160" height="146" loading="lazy"><p class="muted" style="font-size:13px">{s.replace("_", " ").capitalize()}</p></div>' for s in poses)
    faq = [("Is there a weather app with a grumpy cat?", "Yes. Whatever Weather for iPhone has Tommy the Cat, a grumpy cat who reacts to your real weather with a sarcastic line. He also works on the Home Screen widget."),
           ("Is Tommy free?", "The app is free with the original style. Tommy is an optional one-time purchase. You can try him free on this page."),
           ("Is Tommy related to the internet famous cat?", "No. Tommy is an original character drawn for Whatever Weather. He is not affiliated with any other cat brand.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div><div class="eyebrow">Tommy the Cat</div>
<h1>Tommy, the grumpy weather cat who hates every forecast</h1>
<p class="lead">Tommy is the grumpy cat in Whatever Weather. Sun, rain, snow, fog. He has a pose for each one and a complaint for all of them. Check your weather with him below.</p></div>
{tool("rain", "cat", live=True, place="grumpy-cat")}
</div></section>
<section class="block"><div class="shell"><h2>Tommy in every kind of weather</h2><div class="grid-4">{gallery}</div></div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("grumpy-cat", "Tommy on your Home Screen, complaining about the weather every morning.")}'''
    crumbs = [("/", "Home"), ("/characters/", "Characters"), ("/grumpy-cat-weather/", "Tommy the Cat")]
    PAGES.append(("grumpy-cat-weather", layout("grumpy-cat-weather", "Tommy the Grumpy Weather Cat Hates Your Forecast | Whatever Weather",
        "A grumpy weather cat for your iPhone. Tommy the Cat reacts to your real weather with a sarcastic line, in the app and on a Home Screen widget. Try it free here.",
        body, crumbs, [faq_schema(faq)], og_img="/img/og/grumpy-cat-weather.jpg")))
grumpy_cat()

# ---------------------------------------------------------------- widget
def widget():
    faq = [("Is there a funny weather widget for iPhone?", "Yes. Whatever Weather has small, medium and large Home Screen widgets that show the weather with a sarcastic line."),
           ("Is the widget free?", "Yes. The widget works with the free original style. Character packs are optional one-time purchases and also show on the widget."),
           ("What does the widget show?", "The current weather widget shows the icon, your city, a grumpy line and the temperature. Tap it to see three days. The large widget shows both at once."),
           ("Which iPhones are supported?", "iPhones running iOS 17 or later.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div><div class="eyebrow">Small, medium, large</div>
<h1>A funny weather widget for your iPhone Home Screen</h1>
<p class="lead">Your Home Screen, but moody. The Whatever Weather widget shows the real weather, a sarcastic line about it and a three day forecast.</p>
<div class="store-row">{badge("widget")}<span class="store-note">Free. iOS 17 or later.</span></div></div>
<img src="/img/w/widget-medium.webp" alt="Whatever Weather medium widget on an iPhone Home Screen" width="977" height="462" style="border-radius:22px">
</div></section>
<section class="block"><div class="shell grid-3">
<div class="card"><img src="/img/w/widget-small.webp" alt="Small sarcastic weather widget" width="482" height="481" loading="lazy" style="max-width:220px"><h3>Small</h3><p class="muted">Icon, city, line, temperature. Tap to flip to three days.</p></div>
<div class="card"><img src="/img/w/widget-medium.webp" alt="Medium sarcastic weather widget" width="977" height="462" loading="lazy"><h3>Medium</h3><p class="muted">More room for the line. Tap to flip to three days.</p></div>
<div class="card"><img src="/img/w/widget-large.webp" alt="Large sarcastic weather widget" width="953" height="1008" loading="lazy" style="max-width:240px"><h3>Large</h3><p class="muted">Current weather and three days at once.</p></div>
</div></section>
<section class="block"><div class="narrow prose"><h2>How to add the widget</h2>
<ol><li>Install Whatever Weather and open it once so it can get your weather.</li>
<li>Touch and hold an empty spot on your Home Screen until the icons jiggle.</li>
<li>Tap Edit, then Add Widget (or the + button on older iOS).</li>
<li>Search for Whatever Weather, pick a size and tap Add Widget.</li></ol></div></section>
<section class="block"><div class="shell hero-grid"><div><h2>Preview your widget line</h2><p class="muted">This is the line your widget would show right now.</p></div>{tool("overcast", "devil", live=True, place="widget-tool")}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("widget")}'''
    crumbs = [("/", "Home"), ("/funny-weather-widget/", "Funny weather widget")]
    PAGES.append(("funny-weather-widget", layout("funny-weather-widget", "Funny Weather Widget for iPhone: Sarcastic Home Screen Weather | Whatever Weather",
        "A funny, sarcastic weather widget for iPhone. Small, medium and large Home Screen widgets with the real weather, a grumpy line and a three day forecast. Free.",
        body, crumbs, [faq_schema(faq)], og_img="/img/og/funny-weather-widget.jpg")))
widget()

# ---------------------------------------------------------------- funny weather apps roundup
# Facts about other apps come only from their US App Store listings (iTunes lookup API, 13 Dec 2026).
APPS = [
    (None, "Whatever Weather", "Our app",
     "Four grumpy characters (Tommy, Danny, Rexxy and Grimmy) react to your real weather with a sarcastic line. Current weather, three days and small, medium and large Home Screen widgets. Free, no account, no ads. Characters are optional one-time purchases.",
     "A quick laugh and a moody widget."),
    ("961390574", "CARROT Weather: Alerts & Radar", "Grailr LLC",
     "A detailed weather app with a sarcastic weather robot. The listing describes five personalities, from \u201cprofessional\u201d to the profanity heavy \u201coverkill\u201d. Extra data sources, notifications and widgets come with its auto-renewing subscriptions.",
     "People who want deep weather data with their jokes."),
    ("1031653653", "What The Forecast?!!", "Affiliated Apps, LLC",
     "Rude phrases about the current weather. The listing mentions more than 12,600 of them and switchable profanity settings.",
     "Variety. You will not see the same line for a long time."),
    ("1499583238", "Funny Weather: Rude Forecasts", "epsilon ventures LLC",
     "Your weather plus a joke. According to the listing, the jokes and colours change with temperature and rain, and range from funny to offensive.",
     "A simple joke with the forecast."),
    ("1105703567", "Grumpy Cat's Funny Weather", "Weather Creative Inc.",
     "Weather with a famous grumpy cat. The listing includes hourly and 7 day forecasts, animated radar and sharing, with a subscription to unlock all features and remove ads.",
     "Fans of that particular cat."),
    ("1531063436", "(Not Boring) Weather", "Not Boring Software LLC",
     "Not sarcastic, but far from boring: a playful design inspired by 3D video games. The listing names AccuWeather, Foreca, Apple Weather and the National Weather Service as data sources.",
     "People who want weather to look fun."),
    ("6762048479", "The Frog: Funny Weather", "Filippo Boatto",
     "A cheerful frog that delivers the forecast with a smile. The opposite of grumpy.",
     "A mood boost instead of a roast."),
    ("6809489669", "Weather Fables: Cute Widgets", "Cristian Critelli",
     "Every morning a character tells your forecast as one hand-lettered line. The listing describes sixteen characters with their own personalities. Needs iOS 26.",
     "A gentle, storybook mood."),
    ("6752325638", "Sh-tstorm", "Wilf Horsfall",
     "A free weather app with an openly abusive tone. The listing says an optional paid version adds widgets, rain alerts and high resolution radar.",
     "Maximum rudeness."),
]
def apps_page():
    cards = ""
    for i, (aid, name, by, what, best) in enumerate(APPS):
        link = store_url("apps-list") if aid is None else "https://apps.apple.com/us/app/id%s" % aid
        tag = '<span class="eyebrow" style="margin:0 0 6px">Our app</span>' if aid is None else ""
        cards += (f'<div class="card" style="margin-bottom:14px">{tag}<h3>{i + 1}. {e(name)}</h3>' +
                  (f'<p class="muted" style="font-size:13px">by {e(by)}</p>' if aid else '') + f'<p>{e(what)}</p>' +
                  f'<p><strong>Best for:</strong> {e(best)}</p>'
                  f'<p><a href="{link}" target="_blank" rel="noopener"{" data-place=\"apps-list\"" if aid is None else ""}>View on the App Store &rarr;</a></p></div>')
    faq = [("What is the funniest weather app?", "It depends on your humour. For rude one liners try What The Forecast?!! or Sh-tstorm, for detail with jokes CARROT Weather, for grumpy characters and a widget Whatever Weather."),
           ("Are there free funny weather apps?", "Every app on this list is a free download. Most offer optional paid extras."),
           ("Is there a funny weather app without a subscription?", "Yes. Whatever Weather has no subscription: the app and widgets are free and characters are one-time purchases.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div><div class="eyebrow">Updated December 2026</div>
<h1>The best funny weather apps for iPhone</h1>
<p class="lead">Weather apps that make you laugh, roll your eyes or at least feel something. Sarcastic, rude, cute and plain weird.</p>
<p class="muted">We make Whatever Weather, so it comes first. Everything about the other apps comes from their App Store listings, checked on 13 December 2026. Features and prices change, so check the App Store before you download.</p></div>
{tool("rain", "cat", live=True, place="apps-tool")}
</div></section>
<section class="block"><div class="narrow">{cards}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("apps")}'''
    item_list = {"@context": "https://schema.org", "@type": "ItemList", "name": "Funny weather apps for iPhone",
                 "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": a[1]} for i, a in enumerate(APPS)]}
    crumbs = [("/", "Home"), ("/best-funny-weather-apps/", "Best funny weather apps")]
    PAGES.append(("best-funny-weather-apps", layout("best-funny-weather-apps", "Best Funny Weather Apps for iPhone (2026): 9 Picks | Whatever Weather",
        "The best funny weather apps for iPhone in 2026: sarcastic, rude, cute and weird weather apps, with what each one does and who it is for.",
        body, crumbs, [faq_schema(faq), item_list], og_img="/img/og/best-funny-weather-apps.jpg")))
apps_page()

# ---------------------------------------------------------------- home
def home():
    char_cards = "".join(f'<a class="card" href="/characters/" style="text-align:center"><img src="{img(c, "rain")}" alt="{e(n)}" width="160" height="146" loading="lazy"><h3>{e(n)}</h3><p class="muted">{e(t)}</p></a>' for c, n, t, _ in CHARS)
    faq = [("What is Grumpy Weather?", "Grumpy Weather is a free sarcastic weather app for iPhone, now called Whatever Weather. It shows your real weather and a three day forecast from OpenWeather, plus a grumpy line from a cartoon character who complains about it. It also has Home Screen widgets."),
           ("What is Whatever Weather?", "A free iPhone weather app with attitude. It shows your current weather, a three day forecast and a sarcastic line from a grumpy character. It used to be called Grumpy Weather."),
           ("Is it free?", "Yes. The app and widgets are free. Four character packs are optional one-time purchases. No subscription, no ads, no account."),
           ("Where does the weather come from?", "OpenWeather, in the app and on this site."),
           ("Is there an Android version?", "Not right now. Whatever Weather is iPhone only.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div>
<div class="eyebrow">Free on the App Store</div>
<h1>The funny, sarcastic weather app that complains back</h1>
<p class="lead">Whatever Weather gives you the real forecast and a grumpy line about it. Rain, sun, snow: nobody is impressed. Try it right here with your city.</p>
<div class="store-row">{badge("home-hero")}<span class="store-note">iPhone. No account. No ads.</span></div>
</div>
{tool("rain", "cat", live=True, place="home-tool")}
</div></section>
<section class="block"><div class="shell"><h2>How it works</h2><div class="grid-3">
<div class="card"><h3>1. It checks your weather</h3><p class="muted">Current conditions and three days, from OpenWeather.</p></div>
<div class="card"><h3>2. It reacts</h3><p class="muted">Eleven kinds of weather, each with its own set of sarcastic lines.</p></div>
<div class="card"><h3>3. It sits on your Home Screen</h3><p class="muted">Small, medium and large widgets. <a href="/funny-weather-widget/">See the widget</a>.</p></div>
</div></div></section>
<section class="block"><div class="narrow prose"><h2>Grumpy weather, with attitude</h2>
<p>Grumpy Weather started as a small joke: what if your weather app was as tired of the weather as you are? It is now called Whatever Weather, and it still does the same thing. You get a real forecast, then a grumpy, grouchy comment about it. Crummy weather gets the complaints it deserves. Nice weather gets complaints too.</p>
<p>Think of it as grumpy meteorology: real numbers, bad attitude. If you were looking for a grumpy forecast, a weather app with attitude or a grumpy cat weather app, this is the one.</p>
<p>Comparing options? See our list of the <a href="/best-funny-weather-apps/">best funny weather apps for iPhone</a>: sarcastic, rude, cute and weird, with what each one does.</p></div></section>
<section class="block"><div class="shell"><h2>Pick who complains</h2><div class="grid-4">{char_cards}</div></div></section>
<section class="block"><div class="shell"><h2>What it says about your weather</h2><p class="muted">Rain, snow, heat or fog. Each kind of weather has its own lines.</p>{related("")}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("home")}'''
    app_schema = {"@context": "https://schema.org", "@type": "MobileApplication", "name": "Whatever Weather",
                  "alternateName": ["Grumpy Weather", "Grumpy Weather App", "Grouchy Weather"],
                  "description": "A free sarcastic weather app for iPhone. Real forecast from OpenWeather, grumpy characters, funny lines and Home Screen widgets.",
                  "operatingSystem": "iOS 17.0 or later", "applicationCategory": "WeatherApplication",
                  "url": SITE + "/", "downloadUrl": "https://apps.apple.com/app/id%s" % APP_ID,
                  "sameAs": ["https://apps.apple.com/app/id%s" % APP_ID],
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    site_schema = {"@context": "https://schema.org", "@type": "WebSite", "name": "Whatever Weather",
                   "alternateName": ["Grumpy Weather", "grumpyweather.com"], "url": SITE + "/"}
    PAGES.append(("", layout("", "Grumpy Weather: Funny, Sarcastic Weather App for iPhone",
        "Grumpy Weather, now Whatever Weather: a free funny, sarcastic weather app for iPhone. Real forecast, grumpy characters, funny lines and widgets. Try it in your browser.",
        body, None, [site_schema, app_schema, faq_schema(faq)], og_img="/img/og/home.jpg")))
home()

# ---------------------------------------------------------------- write
BAD = re.compile(r"[—–]| - ")
problems = []
# lastmod changes only when a page's HTML actually changes
OLD_LASTMOD = {}
try:
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as f:
        OLD_LASTMOD = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", f.read()))
except FileNotFoundError:
    pass
LASTMOD = {}
for slug, doc in PAGES:
    path = os.path.join(ROOT, slug, "index.html") if slug else os.path.join(ROOT, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    loc = SITE + ("/%s/" % slug if slug else "/")
    try:
        with open(path, encoding="utf-8") as f:
            same = f.read() == doc
    except FileNotFoundError:
        same = False
    LASTMOD[loc] = OLD_LASTMOD.get(loc, TODAY) if same else TODAY
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    visible = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", doc, flags=re.S)
    for m in BAD.finditer(visible):
        problems.append((slug, visible[max(0, m.start() - 40):m.end() + 40].strip()))

# old URLs that moved: noindex + canonical + instant redirect
REDIRECTS = {"carrot-weather-alternative": "/best-funny-weather-apps/"}
for old, new in REDIRECTS.items():
    os.makedirs(os.path.join(ROOT, old), exist_ok=True)
    with open(os.path.join(ROOT, old, "index.html"), "w", encoding="utf-8") as f:
        f.write('<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>Moved</title>'
                '<meta name="robots" content="noindex,follow"><link rel="canonical" href="%s%s">'
                '<meta http-equiv="refresh" content="0; url=%s"></head><body><a href="%s">This page moved.</a></body></html>' % (SITE, new, new, new))

urls = "".join("<url><loc>%s</loc><lastmod>%s</lastmod></url>\n" % (loc, LASTMOD[loc]) for loc in LASTMOD)
with open(os.path.join(ROOT, "sitemap.xml"), "w") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % urls)

# llms.txt: plain summary for AI crawlers (llmstxt.org format)
def meta_of(doc):
    t = re.search(r"<title>(.*?)</title>", doc).group(1)
    d = re.search(r'<meta name="description" content="(.*?)">', doc).group(1)
    return html.unescape(t).replace(" | Whatever Weather", ""), html.unescape(d)
llms = ["# Whatever Weather (formerly Grumpy Weather)", "",
        "> A free sarcastic weather app for iPhone. It shows the real weather and a three day forecast from OpenWeather, "
        "plus a grumpy line from a cartoon character. Small, medium and large Home Screen widgets. No account, no ads, no subscription. "
        "Character packs are optional one-time purchases. iPhone only (iOS 17 or later).", "",
        "Grumpy Weather is the old name of Whatever Weather. Both names refer to the same app.", "",
        "- App Store: https://apps.apple.com/app/id%s" % APP_ID, "- Website: %s/" % SITE, "", "## Pages", ""]
for slug, doc in PAGES:
    t, d = meta_of(doc)
    llms.append("- [%s](%s): %s" % (t, SITE + ("/%s/" % slug if slug else "/"), d))
with open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(llms) + "\n")
print("pages:", len(PAGES))
for p in problems:
    print("DASH:", p)
