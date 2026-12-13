#!/usr/bin/env python3
"""Static site generator for grumpyweather.com (Whatever Weather).

Run from repo root:  python3 _build/build.py
Inputs:  _build/phrases.json (extract_phrases.py from the app's phrases.ts),
         ../../mobile/src/constants/weather-assets.ts (art map), _build/ow_key.txt (OpenWeather key).
Outputs: index.html, <slug>/index.html, assets/ww-data.js, sitemap.xml.
Rule for copy: no em/en dashes as separators in visible text.
"""
import html, json, os, re, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://grumpyweather.com"
TODAY = datetime.date.today().isoformat()
APP_ID = "6810740621"
GA = "G-9MNL4FW7WY"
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
OW_KEY = open(os.path.join(ROOT, "_build", "ow_key.txt")).read().strip()

data = {"phrases": {k: P[k] for k in WEATHER_KEYS}, "errors": {k: P[k] for k in ERROR_KEYS},
        "assets": CHAR, "pictos": white, "owKey": OW_KEY}
os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
with open(os.path.join(ROOT, "assets", "ww-data.js"), "w", encoding="utf-8") as f:
    f.write("window.WW_DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")

def img(char, state):
    f = white.get(state) if char == "pictograms" else CHAR[char].get(state)
    return "/img/w/%s.webp" % (f or "cat_default")

# ---------------------------------------------------------------- html helpers
e = html.escape
def store_url(place):
    return "https://apps.apple.com/app/id%s?ct=web_%s" % (APP_ID, place)

def badge(place, h=52):
    return ('<a class="badge" href="%s" data-place="%s" target="_blank" rel="noopener">'
            '<img src="/img/download-on-the-app-store.png" alt="Download Whatever Weather on the App Store" '
            'height="%d" width="%d"></a>' % (store_url(place), place, h, int(h * 3)))

def tool(state, char="cat", live=False, label="", place="tool"):
    first = (RAW_CLEAN.get(group_of(state)) or P[group_of(state)])[0]
    form = ""
    if live:
        form = ('<form class="tool-form" autocomplete="off"><input name="city" type="search" '
                'placeholder="Type a city, e.g. London" aria-label="City"><button class="btn btn-sun" type="submit">Check</button></form>'
                '<button type="button" class="btn btn-ghost" data-act="geo" style="width:100%;margin-bottom:12px">Use my location</button>')
    return f'''<div class="tool" data-state="{state}" data-char="{char}" data-label="{e(label)}">
  {form}
  <div class="tool-top"><span class="tool-place">{e(label)}</span><span class="tool-temp" title="Tap to switch C/F"></span></div>
  <img class="tool-art" src="{img(char, state)}" alt="Whatever Weather character reacting to the weather" width="220" height="200">
  <p class="tool-phrase">{e(first)}</p>
  <div class="tool-days"></div>
  <div class="tool-chars" aria-label="Pick a character"></div>
  <div class="tool-actions">
    <button type="button" class="btn btn-ghost" data-act="again">New line</button>
    <button type="button" class="btn btn-ghost" data-act="copy">Copy</button>
    <button type="button" class="btn btn-sun" data-act="card">Save card</button>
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
        '<li><span class="q">%s</span><button type="button">Copy</button></li>' % e(x) for x in lines) + "</ol>"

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
                ("/characters/", "The characters"), ("/grumpy-cat-weather/", "Grumpy cat weather"),
                ("/carrot-weather-alternative/", "CARROT Weather alternative")],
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
<link rel="stylesheet" href="/assets/site.css">
<script async src="https://www.googletagmanager.com/gtag/js?id={GA}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA}');</script>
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
<p>Apple, the Apple logo, iPhone and App Store are trademarks of Apple Inc. CARROT Weather is a trademark of its owner. This site is not affiliated with them.</p>
<p>&copy; 2026 Whatever Weather</p>
</div></footer>
<script src="/assets/ww-data.js" defer></script>
<script src="/assets/ww.js" defer></script>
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
         title="Funny Rain Quotes: %d Sarcastic Lines for Rainy Days",
         h1="Funny rain quotes for people who are done with rain",
         desc="%d funny, sarcastic rain quotes from the Whatever Weather app. Short lines for captions and texts, plus a free tool that writes a grumpy line for the rain in your city.",
         intro="Rain again. These are the lines our grumpy characters say when it rains in the app. Short enough for an Instagram caption, rude enough for the group chat. Tap Copy, or make a picture card with the tool.",
         uses=["Caption a window photo with water running down it.", "Reply to the friend who said the forecast looked fine.", "Put one under a photo of your ruined shoes."],
         faq=[("What is a good short funny rain quote?", "Try “{q0}” or “{q1}”. Both fit in a caption and need no context."),
              ("Can I use these rain quotes on Instagram?", "Yes. Copy any line for a caption or story. If you want a picture, the Save card button makes a square image with the character and the line."),
              ("Where do these quotes come from?", "They are written for the Whatever Weather iPhone app, where a character says one of them whenever it rains where you are.")]),
    dict(slug="funny-snow-quotes", group="snow_ice", state="snow", char="dog", label="Snow day",
         title="Funny Snow Quotes: %d Sarcastic Lines for Snow and Ice",
         h1="Funny snow quotes for people who did not ask for snow",
         desc="%d funny snow quotes and sarcastic winter lines from the Whatever Weather app. Copy them for captions or make a snow day picture card for free.",
         intro="Snow is pretty for about ten minutes. After that you get these lines. They come from the app, where a character reacts to snow, sleet and ice where you live.",
         uses=["Caption the photo of your car under a snow pile.", "Send one to the friend who loves winter.", "Use as a letter board line for January."],
         faq=[("What is a funny thing to say about snow?", "“{q0}” works for most people. For a darker one try “{q2}”."),
              ("Are these good winter captions for Instagram?", "Yes. They are short and work for snow, sleet and ice photos. Copy one or save a picture card."),
              ("Does the app react to real snow?", "Yes. Whatever Weather checks the weather where you are and shows a snow line when it snows.")]),
    dict(slug="funny-hot-weather-quotes", group="heat", state="extreme_heat", char="devil", label="Heatwave",
         title="Funny Hot Weather Quotes: %d Sarcastic Lines for a Heatwave",
         h1="Funny hot weather quotes for when the sun is personal",
         desc="%d funny and sarcastic hot weather quotes for heatwaves and summer days. Copy a line for a caption or make a picture card with the grumpy characters.",
         intro="When it gets hot, the characters in Whatever Weather lose what little patience they had. These are the heat lines from the app. Use them before you melt.",
         uses=["Caption a photo of a thermometer.", "Reply to the coworker who says it is a lovely day.", "Send one from the only shady spot in the park."],
         faq=[("What is a funny saying about hot weather?", "“{q0}” is a favourite. “{q1}” also works."),
              ("When does the app use hot weather lines?", "The app switches to heat lines when the temperature reaches 30°C (86°F) on a calm day."),
              ("Can I share these quotes?", "Yes. Copy the text or save a picture card and post it anywhere.")]),
    dict(slug="funny-cold-weather-quotes", group="cold", state="cold", char="death", label="Freezing",
         title="Funny Cold Weather Quotes: %d Sarcastic Lines for Freezing Days",
         h1="Funny cold weather quotes for freezing days",
         desc="%d funny, sarcastic cold weather quotes for freezing mornings. Copy one for a caption or text, or make a grumpy picture card for free.",
         intro="Cold weather gets its own set of lines in Whatever Weather. These show up when it is at or below freezing and the sky is calm. Wrap up, then complain.",
         uses=["Caption the frost on your windshield.", "Send one when someone asks if you are coming out.", "Post with a photo of your breath in the air."],
         faq=[("What is a funny cold weather quote?", "“{q0}” or “{q1}”. Short and easy to send."),
              ("When does the app show cold weather lines?", "When the temperature is 0°C (32°F) or below on a calm day. Snow and storms get their own lines."),
              ("Is there a cold weather picture I can share?", "Yes. Pick a character in the tool above and tap Save card.")]),
    dict(slug="funny-sunny-day-quotes", group="clear_day", state="clear_day", char="cat", label="Sunny day",
         title="Funny Sunny Day Quotes: %d Sarcastic Lines About the Sun",
         h1="Funny sunny day quotes for people who hate sunny days",
         desc="%d funny, sarcastic sunny day quotes for people who are not impressed by blue skies. Copy a caption or make a picture card with a grumpy character.",
         intro="Everyone posts happy sunny day quotes. These are the other kind. In Whatever Weather a clear sky gets a grumpy line, because someone has to say it.",
         uses=["Caption your beach photo ironically.", "Answer the friend who says it is a perfect day.", "Post one under the brightest selfie you have."],
         faq=[("What is a short funny sunny day quote?", "“{q0}”, or “{q1}”."),
              ("Are there clean versions?", "Yes. The first lines on this page have no swearing. Lines with swearing are near the end and partly hidden."),
              ("Does the app have night lines too?", "Yes. A clear night gets its own set of lines in the app.")]),
    dict(slug="funny-cloudy-day-quotes", group="clouds", state="overcast", char="death", label="Cloudy day",
         title="Funny Cloudy Day Quotes: %d Sarcastic Lines for Gloomy Days",
         h1="Funny cloudy day quotes for grey, gloomy days",
         desc="%d funny cloudy day quotes and sarcastic lines for gloomy grey weather. Copy one for a caption or make a picture card for free.",
         intro="Not raining, not sunny, just grey. The app has a set of lines for clouds and overcast skies. Here they are.",
         uses=["Caption a grey skyline.", "Send one on a Monday that looks like this.", "Use on a gloomy day story."],
         faq=[("What is a funny quote about a cloudy day?", "“{q0}” is a good start."),
              ("When does the app use cloudy lines?", "For partly cloudy, scattered clouds and overcast skies."),
              ("Can I make a picture with this quote?", "Yes. Use Save card in the tool above.")]),
    dict(slug="funny-windy-day-quotes", group="wind", state="strong_wind", char="dog", label="Windy day",
         title="Funny Windy Day Quotes: %d Sarcastic Lines for Wind",
         h1="Funny windy day quotes for bad hair days",
         desc="%d funny windy day quotes and sarcastic lines about wind. Short captions you can copy, plus a free grumpy picture card maker.",
         intro="Wind ruins hair, umbrellas and plans. The app has lines for strong wind, and they are below.",
         uses=["Caption a photo with your hair everywhere.", "Send one with a picture of a broken umbrella.", "Post on a blustery day story."],
         faq=[("What is a funny caption for a windy day?", "“{q0}” or “{q1}”."),
              ("When does the app show wind lines?", "When OpenWeather reports squalls or strong wind where you are."),
              ("Can I share these?", "Yes. Copy them or save a picture card.")]),
    dict(slug="funny-thunderstorm-quotes", group="storm", state="thunderstorm", char="devil", label="Thunderstorm",
         title="Funny Thunderstorm Quotes: %d Sarcastic Lines for Storms",
         h1="Funny thunderstorm quotes for loud, dramatic weather",
         desc="%d funny thunderstorm quotes and sarcastic storm lines from the Whatever Weather app. Copy one or make a free picture card.",
         intro="Thunder, lightning, hail and the odd tornado all share one set of lines in the app. Stay inside and read them.",
         uses=["Caption a lightning photo.", "Text one to the friend who is scared of thunder.", "Post during a power cut, if your battery lasts."],
         faq=[("What is a funny thunderstorm quote?", "“{q0}” is a good one."),
              ("Does the app joke during dangerous weather?", "The characters stay grumpy, but the app always shows the real condition. Check official warnings for safety."),
              ("Can I make a storm picture?", "Yes. Use Save card in the tool above.")]),
    dict(slug="funny-foggy-day-quotes", group="low_visibility", state="mist_fog", char="cat", label="Foggy day",
         title="Funny Foggy Day Quotes: %d Sarcastic Lines for Fog and Haze",
         h1="Funny foggy day quotes for when you cannot see a thing",
         desc="%d funny foggy day quotes and sarcastic lines for mist, haze and dust. Copy one or make a free picture card.",
         intro="Fog, mist, haze, smoke and dust get one set of lines in the app. They are below. You may need to squint.",
         uses=["Caption a misty morning photo.", "Send one when you are late because of fog.", "Post a hazy skyline with one of these."],
         faq=[("What is a funny caption for fog?", "“{q0}” works well."),
              ("When does the app use these lines?", "For mist, fog, haze, smoke, dust and sand."),
              ("Can I share these quotes?", "Yes. Copy them or save a picture card.")]),
]
QUOTE_LINKS = [(q["slug"], q["h1"].split(" for ")[0].replace("Funny ", "Funny ")) for q in QUOTE_PAGES]

PAGES = []  # (slug, html)

def quote_page(q):
    lines = ordered(q["group"])
    n = len(lines)
    qs = RAW_CLEAN[q["group"]] or lines
    fill = {"q0": e(qs[0]), "q1": e(qs[1 % len(qs)]), "q2": e(qs[2 % len(qs)])}
    faq = [(a, b.format(**fill)) for a, b in q["faq"]]
    title = q["title"] % n
    crumbs = [("/", "Home"), ("/funny-weather-quotes/", "Funny weather quotes"), ("/%s/" % q["slug"], q["label"] + " quotes")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div>
<div class="eyebrow">{n} lines from the app</div>
<h1>{e(q["h1"])}</h1>
<p class="lead">{e(q["intro"])}</p>
<p class="muted">Lines with swearing are partly hidden and listed last.</p>
</div>
{tool(q["state"], q["char"], live=False, label=q["label"], place=q["slug"])}
</div></section>
<section class="block"><div class="narrow">
<h2>All {n} {e(q["label"].lower())} lines</h2>
{quote_list(lines)}
</div></section>
<section class="block"><div class="narrow prose">
<h2>How to use them</h2>
<ul>{"".join("<li>%s</li>" % e(u) for u in q["uses"])}</ul>
<p>Want the line for the weather outside right now? The <a href="/sarcastic-weather-forecast/">sarcastic weather forecast</a> checks your city and picks one for you.</p>
</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
<section class="block"><div class="shell"><h2>More funny weather quotes</h2>{related(q["slug"])}</div></section>
{cta_band(q["slug"])}'''
    PAGES.append((q["slug"], layout(q["slug"], title + " | Whatever Weather", q["desc"] % n, body, crumbs, [faq_schema(faq)],
                                     og_img="/img/og/%s.jpg" % q["slug"])))

for q in QUOTE_PAGES:
    quote_page(q)

# ---------------------------------------------------------------- hub: funny weather quotes
def hub():
    total = sum(len(P[k]) for k in WEATHER_KEYS if k != "unknown")
    secs = ""
    for q in QUOTE_PAGES:
        top = (RAW_CLEAN[q["group"]] or P[q["group"]])[:4]
        secs += f'<h3 style="margin-top:28px"><a href="/{q["slug"]}/">{e(q["label"])} quotes</a></h3>{quote_list(top)}'
        secs += f'<p><a href="/{q["slug"]}/">All {len(P[q["group"]])} {e(q["label"].lower())} lines &rarr;</a></p>'
    night = RAW_CLEAN["clear_night"][:4]
    secs += '<h3 style="margin-top:28px">Clear night quotes</h3>' + quote_list(night)
    faq = [("What are some funny weather quotes?", "Short sarcastic lines like “%s” or “%s”. Every line on this page comes from the Whatever Weather app." % (e(RAW_CLEAN["clear_day"][0]), e(RAW_CLEAN["rain"][0]))),
           ("Are these sarcastic weather quotes free to use?", "Yes. Copy them for captions, texts and posts. A link back to grumpyweather.com is appreciated, not required."),
           ("Is there an app that says these things?", "Yes. Whatever Weather for iPhone checks your weather and shows one of these lines with a grumpy character. It also works as a Home Screen widget.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div>
<div class="eyebrow">{total} lines, sorted by weather</div>
<h1>Funny weather quotes and sarcastic weather sayings</h1>
<p class="lead">Every line here is written for the Whatever Weather app, where a grumpy character comments on your actual weather. Pick a weather type, copy a line, or turn one into a picture.</p>
</div>
{tool("rain", "cat", live=False, label="Today, probably", place="funny-weather-quotes")}
</div></section>
<section class="block"><div class="shell"><h2>Pick the weather</h2>{related("")}</div></section>
<section class="block"><div class="narrow"><h2>The best lines for each kind of weather</h2>{secs}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("funny-weather-quotes")}'''
    crumbs = [("/", "Home"), ("/funny-weather-quotes/", "Funny weather quotes")]
    PAGES.append(("funny-weather-quotes", layout("funny-weather-quotes",
        "Funny Weather Quotes: %d Sarcastic Weather Sayings | Whatever Weather" % total,
        "%d funny, sarcastic weather quotes sorted by weather: rain, snow, heat, cold, wind, sun, clouds, storms and fog. Copy a line or make a free picture card." % total,
        body, crumbs, [faq_schema(faq)], og_img="/img/og/funny-weather-quotes.jpg")))
hub()

# ---------------------------------------------------------------- captions
def captions():
    short = {}
    for q in QUOTE_PAGES:
        c = [x for x in RAW_CLEAN[q["group"]] if len(x) <= 42]
        short[q["label"]] = (c[::-1] or RAW_CLEAN[q["group"]])[:6]
    secs = "".join('<h2 style="margin-top:36px">%s captions</h2>%s' % (e(k), quote_list(v)) for k, v in short.items())
    n = sum(len(v) for v in short.values())
    faq = [("What is a good caption for a weather post?", "Keep it short and a bit rude. “%s” works for most sunny photos, “%s” for rain." % (e(short["Sunny day"][0]), e(short["Rainy day"][0]))),
           ("Are these captions free?", "Yes. Copy any of them."),
           ("Can I get a picture to go with the caption?", "Yes. Use Save card in the tool on this page. It makes a 1080 by 1350 image, the Instagram portrait size.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div><div class="eyebrow">{n} short captions</div>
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
        "Funny Weather Captions for Instagram: %d Short Sarcastic Captions | Whatever Weather" % n,
        "%d short, funny weather captions for Instagram: rain, snow, sunny, hot, cold, windy, cloudy, stormy and foggy days. Copy one or make a picture card." % n,
        body, crumbs, [faq_schema(faq)], og_img="/img/og/weather-captions-for-instagram.jpg")))
captions()

# ---------------------------------------------------------------- things to say
def things():
    parts = [("About hot weather", "heat"), ("About cold weather", "cold"), ("About rain", "rain"),
             ("About bad weather in general", "storm"), ("About a nice day (if you must)", "clear_day")]
    secs = ""
    for t, g in parts:
        secs += "<h2 style=\"margin-top:36px\">%s</h2>%s" % (e(t), quote_list(RAW_CLEAN[g][-5:]))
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
        "Funny things to say about the weather: replies for hot days, cold days, rain and bad weather. Copy a line or make a picture card for free.",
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
<p class="lead">Type a city or use your location. You get the real current weather, a three day outlook and a grumpy character who is not impressed by any of it.</p>
<p class="muted">Tap the temperature to switch between Celsius and Fahrenheit.</p></div>
{tool("overcast", "cat", live=True, label="", place="forecast")}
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
    ("death", "Grimmy the Death", "This heat is personal.", None),
]
def characters():
    cards = ""
    for cid, name, tag, link in CHARS:
        imgs = "".join(f'<img src="{img(cid, s)}" alt="{e(name)}, {s.replace("_", " ")}" width="110" height="100" loading="lazy" style="width:110px;display:inline-block;margin:0 4px">'
                       for s in ["clear_day", "rain", "snow", "extreme_heat"])
        more = f'<p><a href="/{link}/">More about {e(name.split()[0])} &rarr;</a></p>' if link else ""
        cards += f'<div class="card"><div style="text-align:center">{imgs}</div><h3>{e(name)}</h3><p class="muted">{e(tag)}</p>{more}</div>'
    faq = [("How many characters are there?", "Four: Tommy the Cat, Danny the Devil, Rexxy the Dog and Grimmy the Death. The app also has a free original pictogram style."),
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
        "Meet the grumpy weather characters of Whatever Weather: Tommy the Cat, Danny the Devil, Rexxy the Dog and Grimmy the Death. Each one reacts to your real weather.",
        body, crumbs, [faq_schema(faq)], og_img="/img/og/characters.jpg")))
characters()

def grumpy_cat():
    poses = ["clear_day", "rain", "heavy_rain", "snow", "heavy_snow", "thunderstorm", "extreme_heat", "mist_fog", "strong_wind", "clear_night", "overcast", "tornado"]
    gallery = "".join(f'<div class="card" style="text-align:center;padding:12px"><img src="{img("cat", s)}" alt="Grumpy cat in {s.replace("_", " ")}" width="160" height="146" loading="lazy"><p class="muted" style="font-size:13px">{s.replace("_", " ").capitalize()}</p></div>' for s in poses)
    faq = [("Is there a grumpy cat weather app?", "Yes. Whatever Weather for iPhone has Tommy the Cat, a grumpy cat who reacts to your real weather with a sarcastic line. He also works on the Home Screen widget."),
           ("Is Tommy free?", "The app is free with the original style. Tommy is an optional one-time purchase. You can try him free on this page."),
           ("Is this the Grumpy Cat from the internet?", "No. Tommy is an original character drawn for Whatever Weather.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div><div class="eyebrow">Tommy the Cat</div>
<h1>Grumpy cat weather: a cat who hates every forecast</h1>
<p class="lead">Tommy is the grumpy cat in Whatever Weather. Sun, rain, snow, fog. He has a pose for each one and a complaint for all of them. Check your weather with him below.</p></div>
{tool("rain", "cat", live=True, place="grumpy-cat")}
</div></section>
<section class="block"><div class="shell"><h2>Tommy in every kind of weather</h2><div class="grid-4">{gallery}</div></div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("grumpy-cat", "Tommy on your Home Screen, complaining about the weather every morning.")}'''
    crumbs = [("/", "Home"), ("/characters/", "Characters"), ("/grumpy-cat-weather/", "Grumpy cat weather")]
    PAGES.append(("grumpy-cat-weather", layout("grumpy-cat-weather", "Grumpy Cat Weather App: Tommy Hates Your Forecast | Whatever Weather",
        "A grumpy cat weather app for iPhone. Tommy the Cat reacts to your real weather with a sarcastic line, in the app and on a Home Screen widget. Try it free here.",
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

# ---------------------------------------------------------------- carrot alternative
def carrot():
    faq = [("What is a good CARROT Weather alternative?", "If you like the sarcasm but not the subscription, Whatever Weather is a free iPhone app with sarcastic lines, characters and Home Screen widgets. Characters are optional one-time purchases."),
           ("Does Whatever Weather have a subscription?", "No. The app is free. Character packs are one-time in-app purchases."),
           ("Is Whatever Weather as detailed as CARROT?", "No. CARROT has far more weather data, alerts, radar and settings. Whatever Weather is deliberately simple: current weather, three days, one grumpy line.")]
    body = f'''<section class="hero"><div class="shell">
<div class="eyebrow">Honest comparison</div>
<h1>A CARROT Weather alternative without a subscription</h1>
<p class="lead">CARROT Weather is the best known sarcastic weather app, and it is a great app. If you mostly want the attitude and a widget, and not another subscription, here is how Whatever Weather compares.</p>
</div></section>
<section class="block"><div class="narrow">
<table class="compare"><thead><tr><th></th><th>Whatever Weather</th><th>CARROT Weather</th></tr></thead><tbody>
<tr><td>Download</td><td>Free</td><td>Free</td></tr>
<tr><td>Paid model</td><td>Optional one-time character packs</td><td>Auto-renewing subscriptions (Premium, Premium Ultra)</td></tr>
<tr><td>Home Screen widgets</td><td>Small, medium, large, free</td><td>Listed as a Premium feature</td></tr>
<tr><td>Personality</td><td>Four grumpy characters plus a classic style</td><td>CARROT, a sarcastic robot, with adjustable personality</td></tr>
<tr><td>Weather detail</td><td>Current weather and three days</td><td>Much more: multiple data sources, alerts, radar, maps</td></tr>
<tr><td>Account</td><td>None</td><td>Not required to start</td></tr>
</tbody></table>
<p class="muted" style="margin-top:12px">CARROT details are from its App Store listing, checked on 13 December 2026. Prices and features can change, so check the App Store before you decide.</p>
<h2 style="margin-top:36px">Who should pick which</h2>
<p><strong>Pick CARROT</strong> if you want radar, alerts, multiple forecast sources and deep customisation, and you are happy to pay a subscription for it.</p>
<p><strong>Pick Whatever Weather</strong> if you want a quick look, a laugh and a widget, without a subscription.</p>
</div></section>
<section class="block"><div class="shell hero-grid"><div><h2>Try Whatever Weather in your browser</h2><p class="muted">Same weather source and lines as the app. No install.</p></div>{tool("rain", "cat", live=True, place="carrot-tool")}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("carrot")}'''
    crumbs = [("/", "Home"), ("/carrot-weather-alternative/", "CARROT Weather alternative")]
    PAGES.append(("carrot-weather-alternative", layout("carrot-weather-alternative", "CARROT Weather Alternative Without a Subscription | Whatever Weather",
        "Looking for a CARROT Weather alternative? Whatever Weather is a free sarcastic weather app for iPhone with widgets and grumpy characters, and no subscription.",
        body, crumbs, [faq_schema(faq)], og_img="/img/og/carrot-weather-alternative.jpg")))
carrot()

# ---------------------------------------------------------------- home
def home():
    char_cards = "".join(f'<a class="card" href="/characters/" style="text-align:center"><img src="{img(c, "rain")}" alt="{e(n)}" width="160" height="146" loading="lazy"><h3>{e(n)}</h3><p class="muted">{e(t)}</p></a>' for c, n, t, _ in CHARS)
    faq = [("What is Whatever Weather?", "A free iPhone weather app with attitude. It shows your current weather, a three day forecast and a sarcastic line from a grumpy character. It used to be called Grumpy Weather."),
           ("Is it free?", "Yes. The app and widgets are free. Four character packs are optional one-time purchases. No subscription, no ads, no account."),
           ("Where does the weather come from?", "OpenWeather, in the app and on this site."),
           ("Is there an Android version?", "Not right now. Whatever Weather is iPhone only.")]
    body = f'''<section class="hero"><div class="shell hero-grid">
<div>
<div class="eyebrow">Free on the App Store</div>
<h1>The sarcastic weather app that complains back</h1>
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
<section class="block"><div class="shell"><h2>Pick who complains</h2><div class="grid-4">{char_cards}</div></div></section>
<section class="block"><div class="shell"><h2>Steal the lines</h2><p class="muted">Every line from the app, sorted by weather. Free to copy.</p>{related("")}</div></section>
<section class="block"><div class="narrow"><h2>Questions</h2>{faq_html(faq)}</div></section>
{cta_band("home")}'''
    app_schema = {"@context": "https://schema.org", "@type": "MobileApplication", "name": "Whatever Weather",
                  "alternateName": "Grumpy Weather", "operatingSystem": "iOS 17.0 or later", "applicationCategory": "WeatherApplication",
                  "url": SITE + "/", "downloadUrl": "https://apps.apple.com/app/id%s" % APP_ID,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    PAGES.append(("", layout("", "Whatever Weather: Funny Sarcastic Weather App for iPhone (Grumpy Weather)",
        "Whatever Weather (formerly Grumpy Weather): a free sarcastic weather app for iPhone. Real forecast, grumpy characters, funny lines, widgets. Try it in your browser.",
        body, None, [app_schema, faq_schema(faq)], og_img="/img/og/home.jpg")))
home()

# ---------------------------------------------------------------- write
BAD = re.compile(r"[—–]| - ")
problems = []
for slug, doc in PAGES:
    path = os.path.join(ROOT, slug, "index.html") if slug else os.path.join(ROOT, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    visible = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", doc, flags=re.S)
    for m in BAD.finditer(visible):
        problems.append((slug, visible[max(0, m.start() - 40):m.end() + 40].strip()))

urls = "".join("<url><loc>%s</loc><lastmod>%s</lastmod></url>\n" % (SITE + ("/%s/" % s if s else "/"), TODAY) for s, _ in PAGES)
with open(os.path.join(ROOT, "sitemap.xml"), "w") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % urls)
print("pages:", len(PAGES))
for p in problems:
    print("DASH:", p)
