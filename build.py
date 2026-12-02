#!/usr/bin/env python3
"""Build the AustIn Coding Academy static site.

Usage:
  python3 build.py                 # base path for GitHub Pages project site (/austin-coding-academy)
  ACA_BASE= python3 build.py       # base path "" for a custom domain (austincodingacademy.com)
Output goes to ./docs (GitHub Pages serves it from main:/docs).
"""
import html, io, json, os, re, shutil, sys, zipfile
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("ACA_OUT", ROOT / "docs"))
BASE = os.environ.get("ACA_BASE", "/austin-coding-academy").rstrip("/")
CONTACT_EMAIL = os.environ.get("ACA_CONTACT_EMAIL", "hello.mindpress@agentmail.to")
NAME = "AustIn Coding Academy"
BRAND_HTML = 'Aust<span class="i">I</span>n Coding Academy'
FIRST_LESSON = "/learn/python/first-program/"
CTA = "Sign up and start learning"

# Supabase project "aca" (us-east-1). The URL and publishable key are public by design;
# row level security keeps each learner to their own rows. Never put a service_role/secret key here.
AUTH = {
    "provider": os.environ.get("ACA_AUTH_PROVIDER", "supabase"),
    "supabaseUrl": os.environ.get("ACA_SUPABASE_URL", "https://rkseqgeuvfzagawvsdss.supabase.co"),
    "supabaseAnonKey": os.environ.get("ACA_SUPABASE_ANON_KEY", "sb_publishable_Y-K-n3b2xeAjr2C6Lc19sQ_2fzJYilq"),
    "google": os.environ.get("ACA_GOOGLE", "") == "1",
}

sys.path.insert(0, str(ROOT / "content"))
from python_lessons import LESSONS as PY_LESSONS  # noqa: E402

AI_ORDER = ["structured-output", "rag-cited", "hallucination-detector", "prompt-versioning", "eval-pipeline",
            "semantic-cache", "llm-gateway", "observability", "local-llm-api", "small-model-narrow",
            "synthetic-data", "doc-pipeline", "agent-approval", "voice-agent", "red-team"]
SAFE_ORDER = ["sec-s1-threat-model", "sec-s3-tool-guard", "sec-s4-rag-poisoning", "sec-s5-pii-masking",
              "sec-s6-scoped-tokens", "sec-s7-output-guard", "sec-s11-audit-log", "sec-s12-disclosure"]

# ---------- scrubbing ----------
SCRUB = [
    (r"\s*\(DRAFT v0\)", ""), (r"DRAFT v0", ""),
    (r"\s*\((?:production|security) [^)]*\)", ""),
    (r"\s*\(\s*FDE-[^)]*\)", ""),
    (r"#\s*FDE-LO\d+[A-Z-]*:\s*", "# "),
    (r"FDE-[A-Z0-9-]+,?\s*", ""),
    (r"MindPress School", NAME), (r"MindPress", NAME),
    (r",?\s*board may change", ""),
    (r"\s*\(draft thresholds\)", ""),
    (r"a rule the client signed off on", "a rule you set ahead of time"),
    (r"Menu: [^.]*\.\s*", ""),
    (r"Missing: no sourced benchmark target for precision/recall\. The board sets the bar after the first measured runs\.", "Set your own target for precision and recall after your first measured runs."),
    (r"Missing: no sourced industry latency benchmark\. The 1-second target comes from the source post and board decision t908u, not from a measured study\.", "Treat 1 second as a starting goal. Measure your own runs, then set your bar."),
    (r"\s*\(the LO\d+ target\)", ""),
]
def scrub(t: str) -> str:
    for a, b in SCRUB:
        t = re.sub(a, b, t)
    return t

def main_inner(path: Path) -> str:
    t = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"(?s)<main[^>]*>(.*)</main>", t)
    return m.group(1) if m else ""

def drop_h1(h: str):
    m = re.search(r"(?s)<h1[^>]*>(.*?)</h1>", h)
    title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""
    return title, re.sub(r"(?s)<h1[^>]*>.*?</h1>", "", h, count=1)

def dash_lists(h: str) -> str:
    def fix(m):
        inner = m.group(1)
        if "\n- " not in inner:
            return m.group(0)
        parts = inner.split("\n- ")
        head = parts[0].strip()
        items = "".join(f"<li>{p.strip()}</li>" for p in parts[1:])
        return (f"<p>{head}</p>" if head else "") + f"<ul>{items}</ul>"
    return re.sub(r"(?s)<p>(.*?)</p>", fix, h)

def demote(h: str) -> str:
    return re.sub(r"<(/?)h2>", r"<\1h3>", h)

# ---------- layout ----------
def esc(s): return html.escape(s, quote=True)

def page(title, body, active="", desc="", body_attrs="", scripts=("auth", "app")):
    full_title = f"{title} | {NAME}" if title != NAME else f"{NAME}: free coding and AI lessons"
    desc = desc or "Learn to code and build with AI. Every lesson is free. Sign up and start your first lesson in under a minute."
    def nav(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return f'<a href="{BASE}{href}"{cur}>{label}</a>'
    js = "".join(f'<script src="{BASE}/js/{s}.js"></script>' for s in ("config", "courses", "account") + tuple(scripts))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full_title)}</title><meta name="description" content="{esc(desc)}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%232666EF'/%3E%3Ctext x='16' y='21' font-size='13' font-family='Arial' font-weight='700' fill='%23ffffff' text-anchor='middle'%3EACA%3C/text%3E%3C/svg%3E">
<meta name="theme-color" content="#2666EF"><link rel="preload" href="{BASE}/fonts/inter-400.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{BASE}/css/site.css"></head>
<body{body_attrs}><a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="wrap">
<a class="brand" href="{BASE}/"><span class="mark" aria-hidden="true">ACA</span><span>{BRAND_HTML}</span></a>
<nav class="main" aria-label="Main">{nav('/courses/', 'Courses', 'courses')}{nav('/about/', 'About', 'about')}{nav('/contact/', 'Contact', 'contact')}<span id="nav-account"><a href="{BASE}/login/">Log in</a></span></nav>
<a class="btn small hide-when-in cta" href="{BASE}/signup/"><span class="cta-full">{CTA}</span><span class="cta-short">Sign up</span></a>
</div></header>
<main id="main">{body}</main>
<footer class="site"><div class="wrap"><span>{BRAND_HTML} · Free coding and AI lessons</span><span><a href="{BASE}/courses/">Courses</a> · <a href="{BASE}/about/">About</a> · <a href="{BASE}/contact/">Contact</a></span></div></footer>
{js}</body></html>"""

def write(rel: str, content: str):
    p = OUT / rel.lstrip("/")
    if rel.endswith("/"):
        p = p / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")

# ---------- courses ----------
def project_lessons(order):
    out = []
    for slug in order:
        src = ROOT / "content" / "projects" / slug
        tagline, _ = drop_h1(main_inner(src / "index.html"))
        _, lesson = drop_h1(main_inner(src / "lesson.html"))
        gtitle, guide = drop_h1(main_inner(src / "build-guide.html"))
        gtitle = scrub(gtitle).replace("Build guide:", "").strip()
        bp = main_inner(src / "blueprint.html")
        show = re.search(r"(?s)<h2>What the learner must show</h2>\s*(<ol>.*?</ol>)", bp)
        rubric = re.search(r"(?s)<h2>Rubric[^<]*</h2>\s*(<table>.*?</table>)", bp)
        crit = re.search(r"(?s)(<p>Critical errors.*?</p>)", bp)
        zips = sorted(src.glob("*.zip"))
        out.append({
            "slug": slug, "title": scrub(html.unescape(tagline)), "summary": gtitle,
            "lesson": scrub(dash_lists(lesson)), "guide": scrub(demote(guide)),
            "show": scrub(show.group(1)) if show else "", "rubric": scrub(rubric.group(1)) if rubric else "",
            "crit": scrub(crit.group(1)).replace("Critical errors (automatic fail):", "Automatic fail:") if crit else "",
            "zip": zips[0] if zips else None,
        })
    return out

FLAGSHIP_COURSES = [
    {"id": "python", "title": "Python from zero", "level": "Start here",
     "blurb": "Write your first line of code today. It runs in your browser.",
     "lessons": PY_LESSONS, "kind": "python"},
    {"id": "build-with-ai", "title": "Build with AI", "level": "After Python from zero",
     "blurb": "Fifteen projects with starter code and tests.",
     "lessons": project_lessons(AI_ORDER), "kind": "project"},
    {"id": "keep-ai-safe", "title": "Keep AI safe", "level": "After Build with AI",
     "blurb": "Eight projects on keeping AI tools safe.",
     "lessons": project_lessons(SAFE_ORDER), "kind": "project"},
]

CATALOG = json.loads((ROOT / "content" / "catalog.json").read_text(encoding="utf-8"))
TRACKS = {t["id"]: t for t in CATALOG["tracks"]}
GUIDE_COURSES = []
for item in CATALOG["courses"]:
    track = TRACKS[item["track"]]
    GUIDE_COURSES.append({
        **item,
        "blurb": item["summary"],
        "kind": "guide",
        "track_title": track["title"],
        "reference": track["reference"],
    })
COURSES = FLAGSHIP_COURSES + GUIDE_COURSES

def zip_scrubbed(src: Path, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            try:
                data = scrub(data.decode("utf-8")).encode("utf-8")
            except UnicodeDecodeError:
                pass
            zout.writestr(item, data)

def lesson_page(course, idx):
    l = course["lessons"][idx]
    n = len(course["lessons"])
    lid = f'{course["id"]}/{l["slug"]}'
    prev_l = course["lessons"][idx - 1] if idx > 0 else None
    next_l = course["lessons"][idx + 1] if idx + 1 < n else None
    if course["kind"] == "python":
        content = l["body"].replace("{base}", BASE)
    elif course["kind"] == "guide":
        content = f"""<h2>The idea</h2><p>{esc(l["concept"])}</p>
<section class="practice"><h2>Your turn</h2><p>{esc(l["practice"])}</p></section>
<section class="check"><h2>Check your work</h2><p>{esc(l["check"])}</p></section>
<p class="note">Course project: <a href="{BASE}/learn/{course["id"]}/#project">{esc(course["project"]["title"])}</a>. Use this lesson to move it forward.</p>"""
    else:
        parts = [f'<h2>The idea</h2>{l["lesson"]}', f'<h2>Build it</h2>{l["guide"]}']
        if l["show"]:
            parts.append(f'<h2>You are done when you can show</h2>{l["show"]}')
        if l["rubric"]:
            parts.append(f'<h3>Check your work</h3>{l["rubric"]}{l["crit"]}')
        if l["zip"]:
            zname = f'{l["slug"]}-starter.zip'
            zip_scrubbed(l["zip"], OUT / "learn" / course["id"] / l["slug"] / zname)
            parts.append(f'<h2>Get the starter code</h2><p><a class="btn" href="{BASE}/learn/{course["id"]}/{l["slug"]}/{zname}" download>Download the starter</a></p>'
                         '<p>Unzip it. Open a terminal in the folder. Then run the tests:</p>'
                         '<pre><code>python3 -m unittest discover -s tests -v</code></pre>'
                         f'<p class="note">Uses only the Python standard library. New to the terminal? See <a href="{BASE}/learn/python/your-own-computer/">Set up Python on your own computer</a>.</p>')
        content = "".join(parts)
    nav = '<div class="lesson-foot"><div>'
    nav += f'<button class="btn" id="complete" type="button">Mark complete</button> <span id="done-msg" class="donemsg" hidden>Saved.</span></div><div class="actions">'
    if prev_l:
        nav += f'<a class="btn ghost small" href="{BASE}/learn/{course["id"]}/{prev_l["slug"]}/">Back</a>'
    if next_l:
        nav += f'<a class="btn small" id="next-lesson" href="{BASE}/learn/{course["id"]}/{next_l["slug"]}/">Next: {esc(next_l["title"])}</a>'
    else:
        ci = [c["id"] for c in COURSES].index(course["id"])
        if ci + 1 < len(COURSES):
            nc = COURSES[ci + 1]
            nav += f'<a class="btn small" id="next-lesson" href="{BASE}/learn/{nc["id"]}/">Next course: {esc(nc["title"])}</a>'
        else:
            nav += f'<a class="btn small" id="next-lesson" href="{BASE}/account/">See your progress</a>'
    nav += "</div></div>"
    body = f"""<div class="wrap narrow lesson-wrap"><div class="lesson">
<p class="crumbs"><a href="{BASE}/courses/">Courses</a> / <a href="{BASE}/learn/{course["id"]}/">{esc(course["title"])}</a> / Lesson {idx + 1} of {n}</p>
<div id="welcome" class="banner welcome" hidden><strong>You're in, <span data-user-name>there</span>.</strong> This is lesson 1. Press Run on the first code box to begin.</div>
<div id="guest" class="banner" hidden>You can read every lesson for free. <a href="{BASE}/signup/?next={BASE}/learn/{course["id"]}/{l["slug"]}/">Sign up free</a> to save your progress.</div>
<h1>{esc(l["title"])}</h1><p class="sub">{esc(l["summary"])}</p>
{content}
{nav}</div></div>"""
    scripts = ("auth", "app", "runner") if course["kind"] == "python" else ("auth", "app")
    write(f'/learn/{course["id"]}/{l["slug"]}/', page(l["title"], body, desc=l["summary"],
          body_attrs=f' data-lesson-id="{lid}"', scripts=scripts))

def course_page(c):
    rows = "".join(
        f'<li data-lesson-row="{c["id"]}/{l["slug"]}"><a href="{BASE}/learn/{c["id"]}/{l["slug"]}/"><span class="n">{i + 1}</span><span><span class="t">{esc(l["title"])}</span><br><span class="s">{esc(l["summary"])}</span></span></a></li>'
        for i, l in enumerate(c["lessons"]))
    first = c["lessons"][0]["slug"]
    details = ""
    if c["kind"] == "guide":
        outcomes = "".join(f"<li>{esc(x)}</li>" for x in c["outcomes"])
        ref = c["reference"]
        details = f"""<p class="meta">{esc(c["track_title"])} · {esc(c["level"])} · {esc(c["format"])} · About {c["minutes"]} minutes</p>
<section class="course-brief"><h2>What you will be able to do</h2><ul>{outcomes}</ul></section>
<section class="project-brief" id="project"><h2>Guided project</h2><h3>{esc(c["project"]["title"])}</h3><p>{esc(c["project"]["brief"])}</p><p><strong>Finish with:</strong> {esc(c["project"]["deliverable"])}</p></section>
<p class="note">Keep exploring: <a href="{esc(ref["url"])}">{esc(ref["title"])}</a>.</p>"""
    body = f"""<div class="wrap narrow page"><p class="crumbs"><a href="{BASE}/courses/">Courses</a> / {esc(c["title"])}</p>
<h1>{esc(c["title"])}</h1><p class="sub" style="font-size:1.1rem;color:var(--ink2)">{esc(c["blurb"])}</p>
<div data-course-progress="{c["id"]}"></div>
<p class="actions" style="margin:20px 0 28px"><a class="btn" href="{BASE}/learn/{c["id"]}/{first}/">Start lesson 1</a></p>
{details}<h2>Course lessons</h2><ol class="lessons">{rows}</ol></div>"""
    write(f'/learn/{c["id"]}/', page(c["title"], body, active="courses", desc=c["blurb"]))

def course_cards(courses=None):
    courses = FLAGSHIP_COURSES if courses is None else courses
    return '<ul class="cards">' + "".join(
        f'<li class="card"><span class="meta">{esc(c["level"])} · {len(c["lessons"])} lessons · Free</span><h3><a href="{BASE}/learn/{c["id"]}/">{esc(c["title"])}</a></h3><p>{esc(c["blurb"])}</p><div data-course-progress="{c["id"]}"></div><a class="go" href="{BASE}/learn/{c["id"]}/">See the lessons</a></li>'
        for c in courses) + "</ul>"


def guide_course_cards():
    cards = []
    for c in GUIDE_COURSES:
        search = " ".join((c["title"], c["summary"], c["subject"], c["track_title"])).casefold()
        cards.append(f'''<li class="card" data-course-card data-track="{esc(c["track"])}" data-level="{esc(c["level"])}" data-format="{esc(c["format"])}" data-search="{esc(search)}">
<span class="meta">{esc(c["track_title"])} · {esc(c["level"])}</span><h3><a href="{BASE}/learn/{c["id"]}/">{esc(c["title"])}</a></h3>
<p>{esc(c["blurb"])}</p><span class="meta">{esc(c["format"])} · About {c["minutes"]} min · 4 lessons</span>
<div data-course-progress="{c["id"]}"></div><span class="go">Explore course</span></li>''')
    return '<ul class="cards catalog-grid" id="catalog-grid">' + "".join(cards) + "</ul>"


def catalog_page():
    tracks = "".join(f'<option value="{esc(t["id"])}">{esc(t["title"])}</option>' for t in CATALOG["tracks"])
    count = len(GUIDE_COURSES)
    return f'''<div class="wrap page catalog-page"><h1>Free courses</h1>
<p class="intro">Start with a guided path or choose your own direction. Every course is free, practical, and built around something you can finish.</p>
<section class="flagship-paths"><h2>Start with a guided path</h2>{course_cards()}</section>
<section class="course-library" aria-labelledby="library-title"><div class="library-head"><div><h2 id="library-title">Explore {count} course guides</h2>
<p>Short, focused learning experiences with four lessons and a guided project.</p></div></div>
<div class="catalog-controls" role="search" aria-label="Filter course guides">
<label class="search-label" for="course-search">Search courses<input id="course-search" type="search" placeholder="Try Python, SQL, or design" autocomplete="off"></label>
<button class="btn ghost small filter-toggle" id="filter-toggle" type="button" aria-expanded="false" aria-controls="advanced-filters">Filters</button>
<div class="advanced-filters" id="advanced-filters">
<label for="track-filter">Track<select id="track-filter"><option value="">All tracks</option>{tracks}</select></label>
<label for="level-filter">Level<select id="level-filter"><option value="">All levels</option><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select></label>
<label for="format-filter">Experience<select id="format-filter"><option value="">All experiences</option><option>Build</option><option>Lab</option><option>Challenge</option><option>Deep dive</option></select></label>
<button class="btn ghost small" id="clear-filters" type="button">Clear filters</button></div></div>
<p class="catalog-count" id="catalog-count" role="status" aria-live="polite">{count} course guides</p>
{guide_course_cards()}<div class="no-results" id="no-results" hidden><h3>No courses match those filters.</h3><p>Try a broader search or clear a filter.</p></div>
</section><p class="actions" style="margin-top:28px"><a class="btn hide-when-in" href="{BASE}/signup/">{CTA}</a></p></div>'''

def build():
    seen_course_ids = set()
    for course in COURSES:
        course_id = course["id"]
        if course_id in seen_course_ids:
            raise ValueError(f"Duplicate course ID: {course_id}")
        seen_course_ids.add(course_id)

    for track in CATALOG["tracks"]:
        url = track["reference"]["url"]
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError(f"Track reference must be an absolute HTTPS URL with a hostname: {url}")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(ROOT / "static" / "css", OUT / "css")
    shutil.copytree(ROOT / "static" / "js", OUT / "js")
    shutil.copytree(ROOT / "static" / "fonts", OUT / "fonts")
    (OUT / ".nojekyll").write_text("")
    (OUT / "js" / "config.js").write_text(
        "window.ACA_CONFIG = " + json.dumps({"base": BASE, "firstLesson": FIRST_LESSON, "auth": AUTH}, indent=2) + ";\n")
    (OUT / "js" / "courses.js").write_text("window.ACA_COURSES = " + json.dumps(
        [{"id": c["id"], "title": c["title"], "lessons": [{"slug": l["slug"], "title": l["title"]} for l in c["lessons"]]} for c in COURSES]) + ";\n")

    total = sum(len(c["lessons"]) for c in COURSES)
    home = f"""<section class="hero"><div class="wrap narrow">
<h1>Learn to code and build with AI.</h1>
<p class="lede">Every lesson is free. Start with Python in your browser or explore {len(GUIDE_COURSES)} project-led course guides.</p>
<p class="actions"><a class="btn" href="{BASE}/signup/">{CTA}</a><a class="btn ghost" href="{BASE}/courses/">Browse all courses</a></p>
</div></section>
<section class="band"><div class="wrap">
<h2>How it works</h2>
<ol class="steps">
<li><strong>Sign up.</strong> Name and email. It takes under a minute.</li>
<li><strong>Your first lesson opens.</strong> You write code in your browser.</li>
<li><strong>Your progress saves.</strong> Pick up where you left off.</li>
</ol>
</div></section>
<section class="band"><div class="wrap">
<h2>Courses</h2>
{course_cards()}
</div></section>"""
    write("/", page(NAME, home))

    write("/courses/", page("Courses", catalog_page(), active="courses", scripts=("auth", "app", "catalog"),
          desc=f"Explore {len(GUIDE_COURSES)} free, project-led coding, AI, design, data, cloud, security, and product courses."))

    google = '<button type="button" class="btn google" hidden>Continue with Google</button><p class="or" hidden>or use your email</p>'
    write("/signup/", page("Sign up", f"""<div class="wrap narrow page"><h1>{CTA}</h1>
<p>Free, start to finish. Your first lesson opens as soon as you sign up.</p>
{google}
<form class="auth" id="signup-form" novalidate>
<div class="name-row">
<label>First name<input name="first_name" autocomplete="given-name" required maxlength="100"></label>
<label>Last name<input name="last_name" autocomplete="family-name" required maxlength="100"></label>
</div>
<label>Email<input name="email" type="email" autocomplete="email" required></label>
<label>Phone<input name="phone" type="tel" autocomplete="tel" inputmode="tel" required maxlength="40" aria-describedby="phone-hint"></label>
<p class="hint" id="phone-hint">We use your number only to help with your learning. No marketing messages.</p>
<label>What do you want to learn about AI?<textarea name="learning_goals" rows="3" required maxlength="2000"></textarea></label>
<div class="chips" role="group" aria-label="Quick answers">
<button type="button" class="chip" data-goal="I want to write my first programs.">Write my first programs</button>
<button type="button" class="chip" data-goal="I want to build tools with AI.">Build tools with AI</button>
<button type="button" class="chip" data-goal="I want to keep AI tools safe.">Keep AI tools safe</button>
<button type="button" class="chip" data-goal="I'm just curious and want to start.">Just curious</button>
</div>
<button class="btn" type="submit">Start my first lesson</button>
<p id="signup-msg" class="msg" role="status"></p></form>
<p class="note">Already signed up? <a href="{BASE}/login/">Log in</a>.</p></div>""", desc="Sign up free and start your first coding lesson right away."))

    write("/login/", page("Log in", f"""<div class="wrap narrow page"><h1>Log in</h1>
<p>Welcome back. Pick up where you left off.</p>
{google}
<form class="auth" id="login-form" novalidate>
<label>Email<input name="email" type="email" autocomplete="email" required></label>
<button class="btn" type="submit">Log in</button>
<p id="login-msg" class="msg" role="status"></p></form>
<p class="note">New here? <a href="{BASE}/signup/">{CTA}</a>.</p></div>"""))

    write("/account/", page("My progress", f"""<div class="wrap page"><h1>My progress</h1><div id="account"><p>Loading...</p></div>
<template id="goal-chips-template"><div class="chips" role="group" aria-label="Quick answers">
<button type="button" class="chip" data-goal="I want to write my first programs.">Write my first programs</button>
<button type="button" class="chip" data-goal="I want to build tools with AI.">Build tools with AI</button>
<button type="button" class="chip" data-goal="I want to keep AI tools safe.">Keep AI tools safe</button>
<button type="button" class="chip" data-goal="I'm just curious and want to start.">Just curious</button>
</div></template>
</div>"""))

    write("/about/", page("About", f"""<div class="wrap narrow page"><h1>About {BRAND_HTML}</h1>
<p>{BRAND_HTML} is a free online school. You learn through short lessons, hands-on practice, and guided projects. Introductory Python lessons run directly in your browser.</p>
<p class="note">Every example is made up for practice. Please keep real personal data out of your work too.</p>
<p class="actions" style="margin-top:32px"><a class="btn hide-when-in" href="{BASE}/signup/">{CTA}</a></p></div>""", active="about"))

    write("/contact/", page("Contact", f"""<div class="wrap narrow page"><h1>Contact</h1>
<p>Questions about a lesson or your account? Email us.</p>
<p><a class="btn ghost" href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a></p></div>""", active="contact"))

    write("/404.html", page("Page not found", f"""<div class="wrap narrow page"><h1>That page is not here.</h1>
<p><a href="{BASE}/courses/">See the courses</a> or <a href="{BASE}/">go home</a>.</p></div>"""))

    for c in COURSES:
        course_page(c)
        for i in range(len(c["lessons"])):
            lesson_page(c, i)
    print(f"built {OUT} base={BASE!r} lessons={total}")

if __name__ == "__main__":
    build()
