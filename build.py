#!/usr/bin/env python3
"""Build the AustIn Coding Academy static site.

Usage:
  python3 build.py                 # base path for GitHub Pages project site (/austin-coding-academy)
  ACA_BASE= python3 build.py       # base path "" for a custom domain (austincodingacademy.com)
Output goes to ./docs (GitHub Pages serves it from main:/docs).
"""
import html, io, json, os, re, shutil, sys, zipfile
from pathlib import Path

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
    js = "".join(f'<script src="{BASE}/js/{s}.js"></script>' for s in ("config", "courses") + tuple(scripts))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full_title)}</title><meta name="description" content="{esc(desc)}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%2308060a' stroke='%232ee8d6' stroke-width='2'/%3E%3Ccircle cx='24' cy='8' r='3' fill='%23ff2e2e'/%3E%3Ctext x='16' y='21' font-size='13' font-family='Arial' font-weight='700' fill='%232ee8d6' text-anchor='middle'%3EACA%3C/text%3E%3C/svg%3E">
<meta name="theme-color" content="#08060a"><link rel="preload" href="{BASE}/fonts/orbitron.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{BASE}/css/site.css"></head>
<body{body_attrs}><a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="sysbar" aria-hidden="true"><span>SYS.ONLINE</span><span class="hide-sm">30.267°N 97.743°W</span><span class="hide-sm" data-hud-clock>LOCAL</span><span>CHANNEL OPEN // 100% FREE</span></div>
<div class="wrap">
<a class="brand" href="{BASE}/"><span class="mark" aria-hidden="true">ACA</span><span>{BRAND_HTML}</span></a>
<nav class="main" aria-label="Main">{nav('/courses/', 'Courses', 'courses')}{nav('/about/', 'About', 'about')}{nav('/contact/', 'Contact', 'contact')}<span id="nav-account"><a href="{BASE}/login/">Log in</a></span><a class="btn small hide-when-in" href="{BASE}/signup/">{CTA}</a></nav>
</div></header>
<main id="main">{body}</main>
<footer class="site"><div class="wrap"><span>{BRAND_HTML} · Free coding and AI lessons</span><span class="flavor">The machines are learning. So should you.</span><span><a href="{BASE}/courses/">Courses</a> · <a href="{BASE}/about/">About</a> · <a href="{BASE}/contact/">Contact</a></span></div></footer>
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

COURSES = [
    {"id": "python", "title": "Python from zero", "level": "Start here",
     "blurb": "Write your first line of code today. Learn the Python you need for AI work. Code runs in your browser.",
     "lessons": PY_LESSONS, "kind": "python"},
    {"id": "build-with-ai", "title": "Build with AI", "level": "After Python from zero",
     "blurb": "Fifteen hands-on projects. Build tools that use AI models and check that they work. Each one comes with starter code and tests.",
     "lessons": project_lessons(AI_ORDER), "kind": "project"},
    {"id": "keep-ai-safe", "title": "Keep AI safe", "level": "After Build with AI",
     "blurb": "Eight projects on keeping AI tools safe: limit what they can do, protect personal data, and keep a record you can trust.",
     "lessons": project_lessons(SAFE_ORDER), "kind": "project"},
]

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
    body = f"""<div class="wrap narrow page"><p class="crumbs"><a href="{BASE}/courses/">Courses</a> / {esc(c["title"])}</p>
<h1>{esc(c["title"])}</h1><p class="sub" style="font-size:1.1rem;color:var(--ink2)">{esc(c["blurb"])}</p>
<div data-course-progress="{c["id"]}"></div>
<p class="actions" style="margin:20px 0 28px"><a class="btn" href="{BASE}/learn/{c["id"]}/{first}/">Start lesson 1</a></p>
<ol class="lessons">{rows}</ol></div>"""
    write(f'/learn/{c["id"]}/', page(c["title"], body, active="courses", desc=c["blurb"]))

def course_cards():
    return '<ul class="cards">' + "".join(
        f'<li class="card"><span class="meta">{esc(c["level"])} · {len(c["lessons"])} lessons · Free</span><h3><a href="{BASE}/learn/{c["id"]}/">{esc(c["title"])}</a></h3><p>{esc(c["blurb"])}</p><div data-course-progress="{c["id"]}"></div><a class="go" href="{BASE}/learn/{c["id"]}/">See the lessons</a></li>'
        for c in COURSES) + "</ul>"

def build():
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
    home = f"""<section class="hero">
<div class="hero-fx" aria-hidden="true">
<div class="haze"></div>
<div class="rain"></div>
<div class="rain rain-2"></div>
<svg class="skyline" viewBox="0 0 1200 180" preserveAspectRatio="xMidYMax slice" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="build" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a1016"/><stop offset="1" stop-color="#0a0608"/></linearGradient>
    <pattern id="w1" width="10" height="12" patternUnits="userSpaceOnUse"><rect x="2" y="3" width="4" height="5" fill="#2ee8d6" opacity=".45"/></pattern>
    <pattern id="w2" width="10" height="12" patternUnits="userSpaceOnUse"><rect x="2" y="3" width="4" height="5" fill="#ff7a2a" opacity=".4"/></pattern>
    <pattern id="w3" width="10" height="12" patternUnits="userSpaceOnUse"><rect x="2" y="3" width="4" height="5" fill="#7cff4d" opacity=".22"/></pattern>
  </defs>
  <g fill="url(#build)" stroke="#2a181c" stroke-width="1">
    <rect x="0" y="88" width="70" height="92"/>
    <rect x="68" y="46" width="86" height="134"/>
    <polygon points="200,180 200,30 248,12 248,30 292,30 292,180"/>
    <rect x="288" y="78" width="64" height="102"/>
    <rect x="348" y="54" width="96" height="126"/>
    <rect x="440" y="96" width="50" height="84"/>
    <rect x="486" y="38" width="78" height="142"/>
    <polygon points="560,180 560,22 600,4 610,22 640,22 640,180"/>
    <rect x="636" y="84" width="88" height="96"/>
    <rect x="720" y="60" width="70" height="120"/>
    <rect x="786" y="28" width="110" height="152"/>
    <rect x="890" y="72" width="58" height="108"/>
    <polygon points="944,180 944,40 980,18 1020,40 1020,180"/>
    <rect x="1016" y="88" width="80" height="92"/>
    <rect x="1090" y="50" width="110" height="130"/>
  </g>
  <g>
    <rect x="8" y="98" width="54" height="70" fill="url(#w2)" opacity=".7"/>
    <rect x="78" y="58" width="66" height="110" fill="url(#w1)"/>
    <rect x="212" y="40" width="68" height="120" fill="url(#w1)"/>
    <rect x="358" y="66" width="76" height="100" fill="url(#w2)"/>
    <rect x="498" y="50" width="56" height="116" fill="url(#w3)"/>
    <rect x="572" y="32" width="56" height="130" fill="url(#w1)"/>
    <rect x="732" y="72" width="50" height="96" fill="url(#w2)"/>
    <rect x="800" y="40" width="84" height="124" fill="url(#w1)"/>
    <rect x="956" y="52" width="52" height="108" fill="url(#w2)"/>
    <rect x="1104" y="62" width="84" height="104" fill="url(#w3)"/>
  </g>
  <line x1="248" y1="12" x2="248" y2="-8" stroke="#ff7a2a" stroke-width="2"/>
  <line x1="600" y1="4" x2="600" y2="-16" stroke="#2ee8d6" stroke-width="2"/>
  <line x1="980" y1="18" x2="980" y2="-6" stroke="#ff7a2a" stroke-width="1.5"/>
</svg>
<div class="horizon"></div>
<div class="eye"></div>
<div class="reticle"><b></b></div>
<div class="scan"></div>
<div class="frame"><i class="tl"></i><i class="tr"></i><i class="bl"></i><i class="br"></i></div>
<div class="hud hud-tl"><span>OPTICAL // 30.267°N 97.743°W</span><span class="ok">CAM-07 · ATX SECTOR</span></div>
<div class="hud hud-tr"><span class="sig">SIGNAL INTERCEPTED</span><span class="ok">CH-09 · OPEN</span></div>
<div class="hud hud-bl"><span>REC ● FEED 07</span><span>SRC <span class="redact"></span> ACA NODE</span></div>
<div class="hud hud-br"><span data-hud-clock>LOCAL</span><span class="ok">UPLINK ACTIVE</span></div>
<div class="holo holo-a">LEARNING NODE</div>
<div class="holo holo-b">OPEN ACCESS</div>
</div>
<div class="wrap">
<span class="free">100% free</span>
<h1 class="glitch" data-text="Learn to code and build with AI.">Learn to code and <span class="hl">build with AI.</span><span class="caret" aria-hidden="true"></span></h1>
<p class="lede">Start with your first line of Python today. Then build real AI tools, one project at a time. Every lesson is free.</p>
<div class="actions"><a class="btn" href="{BASE}/signup/">{CTA}</a><a class="btn ghost" href="{BASE}/courses/">See the courses</a></div>
</div></section>
<section class="band"><div class="wrap"><h2>How it works</h2><ol class="steps">
<li><strong>Sign up.</strong> Your name and email. It takes under a minute.</li>
<li><strong>Your first lesson opens.</strong> You write code right away.</li>
<li><strong>Code runs in your browser.</strong> Nothing to install to start.</li>
<li><strong>Your progress saves.</strong> Pick up where you left off.</li>
</ol></div></section>
<section class="band alt"><div class="wrap"><h2>Three courses, {total} lessons</h2>{course_cards()}</div></section>
<section class="band"><div class="wrap narrow"><h2>Who it is for</h2>
<p>Anyone who wants to learn. Bring a computer and some curiosity. You can start with zero experience.</p>
<p>You learn by doing. Each lesson has code you run and a quick check. Each project comes with starter code and tests, so you know when it works.</p>
<p class="actions" style="margin-top:24px"><a class="btn" href="{BASE}/signup/">{CTA}</a></p></div></section>"""
    write("/", page(NAME, home))

    write("/courses/", page("Courses", f"""<div class="wrap page"><h1>Free courses</h1>
<p style="font-size:1.1rem;color:var(--ink2);max-width:680px">Take them in order, or jump to what you need. Every lesson is free.</p>
{course_cards()}<p class="actions" style="margin-top:28px"><a class="btn hide-when-in" href="{BASE}/signup/">{CTA}</a></p></div>""", active="courses"))

    google = '<button type="button" class="btn google" hidden>Continue with Google</button><p class="or" hidden>or use your email</p>'
    write("/signup/", page("Sign up", f"""<div class="wrap narrow page"><h1>{CTA}</h1>
<p>Free, start to finish. Your first lesson opens as soon as you sign up.</p>
{google}
<form class="auth" id="signup-form" novalidate>
<label>First name<input name="name" autocomplete="given-name" required></label>
<label>Email<input name="email" type="email" autocomplete="email" required></label>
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

    write("/account/", page("My progress", f"""<div class="wrap page"><h1>My progress</h1><div id="account"><p>Loading...</p></div></div>"""))

    write("/about/", page("About", f"""<div class="wrap narrow page"><h1>About {BRAND_HTML}</h1>
<p>{BRAND_HTML} is a free online school. You learn to code, then you learn to build with AI.</p>
<p>Every course is free. You sign up and start right away.</p>
<h2>How you learn</h2>
<ul><li>Short lessons with code you run in your browser.</li><li>A quick check at the end of each lesson.</li><li>Projects with starter code and tests, so you can see your work pass.</li></ul>
<h2>Practice data</h2>
<p>Every example, name, and record in these lessons is made up for practice. Please keep real personal data out of your practice work too.</p>
<p class="actions" style="margin-top:24px"><a class="btn hide-when-in" href="{BASE}/signup/">{CTA}</a></p></div>""", active="about"))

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
