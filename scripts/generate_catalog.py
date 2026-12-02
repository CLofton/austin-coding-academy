#!/usr/bin/env python3
"""Generate ACA's course catalog with local Qwen + ScaleDown constrained extraction.

Qwen drafts original course material through the local LM Studio endpoint. ScaleDown
Compress condenses Firecrawl research and Extract constrains each draft to the catalog
schema. Batches are resumable; no cloud general-purpose LLM is used.
"""
import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "catalog"
RESEARCH = ROOT.parent / ".firecrawl" / "aca-curriculum-research.json"

TRACKS = [
    ("web-development", "Web Development", "Build fast, accessible, resilient experiences for the modern web.", "MDN Web Docs", "https://developer.mozilla.org/", [
        "Semantic HTML", "Modern CSS Layout", "Responsive Web Design", "Web Accessibility", "CSS Animation",
        "Design Systems", "Web Performance", "Progressive Web Apps", "Web Components", "SVG for the Web",
        "Browser DevTools", "Technical SEO", "Web Forms", "Browser Security", "WebGL Foundations",
        "Web Audio", "Browser Automation", "Internationalization", "Sustainable Web Design", "Core Web Vitals Lab"]),
    ("programming-foundations", "Programming Foundations", "Learn the durable ideas and tools behind confident software work.", "freeCodeCamp", "https://www.freecodecamp.org/learn/", [
        "Computational Thinking", "Command Line Essentials", "Git Version Control", "GitHub Collaboration", "Debugging Strategies",
        "Data Structures", "Algorithmic Problem Solving", "Regular Expressions", "Database Concepts", "Networking Foundations",
        "Operating System Concepts", "Software Testing", "Clean Code", "Functional Programming", "Object-Oriented Design",
        "Error Handling", "Code Review Practice", "Technical Documentation", "Open Source Contribution", "Math for Programmers"]),
    ("javascript-typescript", "JavaScript & TypeScript", "Create interactive products with JavaScript, TypeScript, and modern frameworks.", "MDN JavaScript", "https://developer.mozilla.org/en-US/docs/Web/JavaScript", [
        "JavaScript Essentials", "DOM Programming", "Asynchronous JavaScript", "JavaScript Modules", "TypeScript Fundamentals",
        "React Interfaces", "Next.js Applications", "Vue Applications", "Svelte Applications", "Node.js Services",
        "Express APIs", "Application State", "React Native", "Electron Desktop Apps", "Three.js Experiences",
        "D3 Data Visualizations", "WebRTC Applications", "Browser Extensions", "JavaScript Testing", "Full-Stack TypeScript"]),
    ("python-automation", "Python & Automation", "Turn repetitive work into useful scripts, tools, and applications.", "Python Documentation", "https://docs.python.org/3/", [
        "Python Essentials", "File Automation", "API Automation", "Responsible Web Scraping", "Data Cleaning with Python",
        "Spreadsheet Automation", "PDF Automation", "Email Automation", "Python CLI Tools", "FastAPI Services",
        "Django Applications", "Flask Applications", "Testing with pytest", "Python Packaging", "Asynchronous Python",
        "SQLite with Python", "Python Desktop Apps", "Computer Vision with Python", "Python for IoT", "Python Performance Lab"]),
    ("data-analytics", "Data & Analytics", "Move from raw information to trustworthy analysis and clear decisions.", "Kaggle Learn", "https://www.kaggle.com/learn", [
        "Spreadsheet Analysis", "SQL Querying", "Relational Data Modeling", "PostgreSQL", "Data Visualization",
        "Practical Statistics", "Experiment Design", "Data Analysis with pandas", "Data Analysis with Polars", "Jupyter Workflows",
        "ETL Pipelines", "Data Quality", "Streaming Data", "Apache Spark", "Analytics with dbt",
        "Data Warehousing", "BI Storytelling", "Geospatial Analysis", "Time Series Analysis", "Analytics Engineering"]),
    ("ai-machine-learning", "AI & Machine Learning", "Design, evaluate, and ship AI systems that solve real problems responsibly.", "Hugging Face Learn", "https://huggingface.co/learn", [
        "Machine Learning Foundations", "Feature Engineering", "Supervised Learning", "Unsupervised Learning", "Model Evaluation",
        "Neural Networks", "Deep Learning with PyTorch", "Natural Language Processing", "Embeddings and Semantic Search", "Retrieval-Augmented Generation",
        "Prompt Design", "Structured AI Outputs", "AI Evaluation Systems", "AI Agent Workflows", "Local LLM Applications",
        "Fine-Tuning Language Models", "Multimodal AI", "Voice AI", "Responsible AI", "AI Product Prototyping"]),
    ("apps-apis", "Apps & APIs", "Connect products and services with secure, observable, developer-friendly interfaces.", "MDN HTTP", "https://developer.mozilla.org/en-US/docs/Web/HTTP", [
        "REST API Design", "GraphQL APIs", "User Authentication", "Application Authorization", "API Testing",
        "API Documentation", "Webhook Systems", "WebSocket Applications", "Microservice Design", "Event-Driven Applications",
        "Application Caching", "API Rate Limiting", "Search Experiences", "Payment Integrations", "Notification Systems",
        "File Upload Systems", "Real-Time Collaboration", "Mobile Backends", "API Observability", "Legacy API Modernization"]),
    ("cloud-devops", "Cloud & DevOps", "Automate delivery and operate reliable systems from laptop to cloud.", "Docker Documentation", "https://docs.docker.com/", [
        "Linux Server Administration", "Docker Containers", "Kubernetes", "Terraform", "Continuous Integration and Delivery",
        "GitHub Actions", "AWS Foundations", "Azure Foundations", "Google Cloud Foundations", "Serverless Applications",
        "Cloud Observability", "Site Reliability Engineering", "Incident Response", "Infrastructure Security", "Cloud Cost Optimization",
        "Blue-Green Deployments", "Secrets Management", "Edge Computing", "Backup and Disaster Recovery", "Platform Engineering"]),
    ("cybersecurity-privacy", "Cybersecurity & Privacy", "Practice defensive security, thoughtful privacy, and resilient engineering.", "OWASP Top 10", "https://owasp.org/www-project-top-ten/", [
        "Security Mindset", "Threat Modeling", "Passwordless Authentication", "Web Application Security", "OWASP Top 10",
        "Secure Code Review", "Network Security", "Applied Cryptography", "Privacy by Design", "PII Protection",
        "AI Security", "Software Supply Chain Security", "Security Operations", "Digital Forensics", "Incident Response Tabletop",
        "Vulnerability Management", "Ethical Penetration Testing", "Zero Trust Architecture", "Mobile Application Security", "Cloud Detection Engineering"]),
    ("games-creative-tech", "Games & Creative Tech", "Combine code, art, sound, and interaction in playful digital experiences.", "p5.js Tutorials", "https://p5js.org/tutorials/", [
        "Game Design Foundations", "Godot Games", "Unity Games", "Phaser Browser Games", "Pygame",
        "Procedural Generation", "Pixel Art for Games", "Creative Coding with p5.js", "Generative Art", "Shader Art",
        "3D Modeling for Developers", "Blender for Interactive Media", "Animation for Games", "Interactive Storytelling", "Music with Code",
        "Sound Design for Games", "Augmented Reality", "Virtual Reality", "Physics Simulations", "Game AI"]),
    ("hardware-systems", "Hardware & Systems", "Explore the code beneath abstractions and connect software to the physical world.", "Arduino Documentation", "https://docs.arduino.cc/", [
        "C Programming", "Modern C++", "Rust Programming", "Embedded Systems", "Arduino Projects",
        "Raspberry Pi Projects", "Sensor Systems", "Robotics Foundations", "MQTT and Connected Devices", "Bluetooth Low Energy",
        "FPGA Foundations", "Assembly Language", "Memory Management", "Concurrent Systems", "Distributed Systems",
        "Compiler Construction", "Database Internals", "GPU Computing", "Edge AI", "Digital Twins"]),
    ("product-digital-work", "Product & Digital Work", "Discover what people need and turn that insight into useful digital products.", "Nielsen Norman Group", "https://www.nngroup.com/articles/", [
        "User Research", "Product Discovery", "Product Strategy", "Product Roadmapping", "UX Writing",
        "Information Architecture", "Rapid Prototyping", "Usability Testing", "No-Code Prototypes", "Product Analytics",
        "Growth Experiments", "Product Requirements", "Technical Project Management", "Agile Facilitation", "Stakeholder Communication",
        "Design Critique", "Developer Portfolio", "Freelance Development", "AI at Work", "Digital Entrepreneurship"]),
]


def slugify(value):
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value or "lesson"


def atomic_write_text(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def atomic_write_json(path, value):
    atomic_write_text(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def api_key():
    if os.environ.get("SCALEDOWN_API_KEY"):
        return os.environ["SCALEDOWN_API_KEY"]
    for line in (Path.home() / ".hermes" / ".env").read_text().splitlines():
        if line.startswith("SCALEDOWN_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("SCALEDOWN_API_KEY is not configured")


def curl_json(url, payload, key=None, timeout=600):
    headers = ["Content-Type: application/json"]
    if key:
        headers.append(f"x-api-key: {key}")
    config = "\n".join(f"header = {json.dumps(header)}" for header in headers) + "\n"
    command = ["curl", "-sS", "--fail-with-body", "--max-time", str(timeout),
               "--config", "-", "-d", json.dumps(payload), url]
    for attempt in range(3):
        result = subprocess.run(
            command, input=config, capture_output=True, text=True, shell=False
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
        if attempt == 2:
            raise RuntimeError(f"API call failed: {result.stderr[-1000:]} {result.stdout[-1000:]}")
        time.sleep(2 ** attempt * 3)


def scaledown(path, payload, timeout=300):
    return curl_json(f"https://api.scaledown.ai{path}", payload, api_key(), timeout)


def qwen(prompt):
    result = curl_json("http://127.0.0.1:1235/v1/chat/completions", {
        "model": "qwen-local",
        "messages": [
            {"role": "system", "content": "You are an expert curriculum designer. Write accurate, specific, encouraging course material. Return only the requested JSON, without markdown or commentary. /no_think"},
            {"role": "user", "content": prompt},
        ],
        "chat_template_kwargs": {"enable_thinking": False},
        "temperature": 0.7,
        "top_p": 0.8,
        "max_tokens": 8192,
    }, timeout=700)
    if not isinstance(result, dict):
        raise ValueError("Qwen response must be an object")
    choices = result.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ValueError("Qwen response must contain a nonempty choices array")
    choice = choices[0]
    message = choice.get("message")
    if not isinstance(message, dict) or not isinstance(message.get("content"), str):
        raise ValueError("Qwen response choice must contain string message content")
    if choice.get("finish_reason") == "length":
        raise RuntimeError("Qwen draft reached its token limit")
    return message["content"].strip()


def observe_qwen_identity():
    """Resolve qwen-local from the currently loaded LM Studio model inventory."""
    try:
        result = subprocess.run(
            ["lms", "ps", "--json"], capture_output=True, text=True, shell=False, timeout=30
        )
    except OSError as error:
        raise ValueError("unable to query the loaded Qwen model with lms ps") from error
    if result.returncode != 0:
        raise ValueError(f"lms ps failed while verifying qwen-local: {result.stderr[-500:]}")
    try:
        loaded = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise ValueError("lms ps returned malformed JSON") from error
    if not isinstance(loaded, list):
        raise ValueError("lms ps JSON must be an array")
    matches = [
        model for model in loaded
        if isinstance(model, dict) and model.get("identifier") == "qwen-local"
    ]
    if len(matches) != 1:
        raise ValueError("qwen-local must resolve to exactly one currently loaded model")
    model = matches[0]
    if model.get("type") != "llm":
        raise ValueError("qwen-local must resolve to a loaded LLM")
    identity = {
        "alias": "qwen-local",
        "publisher": model.get("publisher"),
        "model_key": model.get("modelKey"),
        "path": model.get("path"),
        "revision": None,
        "source": "lms ps --json",
        "verified": True,
    }
    for field in ("publisher", "model_key", "path"):
        if not isinstance(identity[field], str) or not identity[field].strip():
            raise ValueError(f"loaded Qwen model is missing {field}")
    path_parts = identity["path"].split("/")
    if len(path_parts) != 2 or not all(path_parts) or path_parts[0].casefold() != identity["publisher"].casefold():
        raise ValueError("loaded Qwen publisher and model path are inconsistent")

    manifest_path = (
        Path.home() / ".lmstudio" / "models" / path_parts[0] / path_parts[1]
        / "download-manifest.json"
    )
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text())
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError("loaded Qwen download manifest is unreadable") from error
        if not isinstance(manifest, dict) or manifest.get("repository") != identity["path"]:
            raise ValueError("loaded Qwen download manifest does not match the model path")
        revision = manifest.get("commit")
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("loaded Qwen download manifest has no valid pinned revision")
        identity["revision"] = revision
        identity["source"] = "lms ps --json; download-manifest.json"
    return identity


PROHIBITED_COPY = re.compile(
    r"in-person|in person|campus|evening|corporate|team training|tuition|cohort|zollege|"
    r"mindpress school|austin ai academy|enroll(?:ment)?\b|buy now\b|sign up\b|limited time\b",
    re.I,
)
CATALOG_FORBIDDEN_COPY = re.compile(
    r"\b(?:in-person|in person|campus|evening|corporate|team training|tuition|cohort|"
    r"zollege|mindpress school|austin ai academy)\b",
    re.I,
)
DANGEROUS_MARKUP = re.compile(
    r"</?(?:script|iframe|object|embed|style|img|link|meta)\b", re.I
)
RESEARCH_RELEVANCE = re.compile(
    r"curricul|course|learn|project|interactive|self-paced|portfolio|skill|lesson|practice|"
    r"beginner|intermediate|advanced",
    re.I,
)


def _validate_research_text(context):
    if not isinstance(context, str) or not context.strip():
        raise ValueError("research context must be a nonempty string")
    if PROHIBITED_COPY.search(context):
        raise ValueError("research context contains promotional or prohibited copy")
    if not RESEARCH_RELEVANCE.search(context):
        raise ValueError("research context lacks curriculum relevance")
    return context


def _validate_research_details(details):
    if not isinstance(details, dict):
        raise ValueError("research cache must be an object")
    _validate_research_text(details.get("context"))
    sources = details.get("sources")
    if not isinstance(sources, list) or not sources or any(
        not isinstance(source, str) or not source.startswith("https://") for source in sources
    ):
        raise ValueError("research sources must be a nonempty list of HTTPS URLs")
    if not isinstance(details.get("compression"), dict):
        raise ValueError("research compression metadata must be an object")
    return details


def _compact_research_evidence(selected):
    evidence = []
    sources = []
    for item in selected:
        if not isinstance(item, dict):
            continue
        url = item.get("url")
        markdown = item.get("markdown") or item.get("content") or ""
        if not isinstance(url, str) or not url.startswith("https://") or not isinstance(markdown, str):
            continue
        fragments = []
        for fragment in re.split(r"(?<=[.!?])\s+|\n+", markdown):
            fragment = fragment.strip()
            if not fragment or PROHIBITED_COPY.search(fragment) or not RESEARCH_RELEVANCE.search(fragment):
                continue
            fragments.append(fragment[:1200])
            if len(fragments) == 6:
                break
        if fragments:
            sources.append(url)
            evidence.append(f"SOURCE: {url}\n" + "\n".join(fragments))
    if not evidence:
        raise ValueError("research input contains no usable curriculum evidence")
    return "\n\n".join(evidence), sources


def research_context():
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / "research-context.json"
    if cached.exists():
        try:
            return _validate_research_details(json.loads(cached.read_text()))
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            pass
    data = json.loads(RESEARCH.read_text())
    selected = [data["data"]["web"][i] for i in (0, 2, 5, 6)]
    evidence, sources = _compact_research_evidence(selected)
    prompt = "Preserve the useful curriculum design evidence: track taxonomy, learning levels, project-based practice, interactivity, self-paced learning, and portfolio outcomes. Remove navigation, sales, and duplication."
    result = scaledown("/compress/raw/", {"context": evidence, "prompt": prompt, "scaledown": {"rate": "auto"}})
    if not isinstance(result, dict) or not result.get("successful"):
        raise RuntimeError(f"ScaleDown Compress failed: {result}")
    compression_result = result.get("results")
    if not isinstance(compression_result, dict) or not compression_result.get("success"):
        raise RuntimeError(f"ScaleDown Compress failed: {result}")
    context = _validate_research_text(compression_result.get("compressed_prompt"))
    compression = {}
    for key in ("tokenizer", "model_used"):
        value = compression_result.get(key, result.get(key))
        if value is not None:
            compression[key] = value
    if "model_used" in compression:
        compression["model_used_meaning"] = (
            "Tokenizer/model name used to count tokens, as documented by ScaleDown; "
            "not evidence of compression inference or general-purpose drafting."
        )
    details = _validate_research_details({"context": context, "sources": sources, "compression": compression})
    atomic_write_json(CACHE / "research-compression.json", result)
    atomic_write_json(cached, details)
    return details


def schema(course_count=None):
    lesson_properties = {
        "title": {"type": "string", "description": "distinct lesson title"},
        "summary": {"type": "string", "description": "one-sentence lesson summary"},
        "concept": {"type": "string", "description": "35-65 word explanation of the key concept"},
        "practice": {"type": "string", "description": "15-35 word hands-on practice instruction"},
        "check": {"type": "string", "description": "10-25 word observable completion check"},
    }
    course_properties = {
        "title": {"type": "string", "description": "original course title based on the assigned subject"},
        "summary": {"type": "string", "description": "20-35 word course summary"},
        "outcomes": {"type": "array", "items": {"type": "string", "description": "specific 10-20 word learner outcome"}, "minItems": 3, "maxItems": 3},
        "project": {"type": "object", "properties": {
            "title": {"type": "string", "description": "guided project title"},
            "brief": {"type": "string", "description": "20-40 word project brief"},
            "deliverable": {"type": "string", "description": "10-20 word observable project deliverable"},
        }, "required": ["title", "brief", "deliverable"]},
        "lessons": {"type": "array", "items": {"type": "object", "properties": lesson_properties, "required": list(lesson_properties)}, "minItems": 4, "maxItems": 4},
    }
    courses = {
        "type": "array",
        "items": {"type": "object", "properties": course_properties, "required": list(course_properties)},
    }
    if course_count is not None:
        courses.update({"minItems": course_count, "maxItems": course_count})
    return {"type": "object", "properties": {"courses": courses}, "required": ["courses"]}


def parse_direct(raw):
    match = re.search(r"\[.*\]", raw, re.S)
    if not match:
        raise ValueError("no JSON array")
    value = json.loads(match.group())
    if not isinstance(value, list):
        raise ValueError("not an array")
    return value


def scaledown_structured_result(response):
    """Return a structured result or reject the complete response envelope."""
    if not isinstance(response, dict):
        raise ValueError("ScaleDown response must be an object")
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ValueError("ScaleDown response must contain a nonempty choices array")
    message = choices[0].get("message")
    if not isinstance(message, dict) or not isinstance(message.get("content"), str):
        raise ValueError("ScaleDown response choice must contain string message content")
    try:
        parsed = json.loads(message["content"])
    except (TypeError, json.JSONDecodeError) as error:
        raise ValueError("ScaleDown message content must be valid JSON") from error
    if not isinstance(parsed, dict) or "structured_result" not in parsed:
        raise ValueError("ScaleDown message JSON must contain structured_result")
    return parsed["structured_result"]


def generate_batch(track, subjects, context):
    model_identity = observe_qwen_identity()
    track_id, track_title, track_desc, _, _, _ = track
    prompt = f"""RESEARCH PRINCIPLES\n{context}\n\nCreate exactly {len(subjects)} original courses for the {track_title} track: {track_desc}\nAssigned subjects, in order: {json.dumps(subjects)}\n\nEach course must contain:\n- title: compelling and specific, based on its assigned subject; do not reuse another title\n- summary: 20-35 words describing a practical learner transformation\n- outcomes: exactly 3 specific outcomes, each 10-20 words, beginning with an action verb\n- project: title, brief (20-40 words), deliverable (10-20 words with observable result)\n- lessons: exactly 4 progressive lessons; each has a distinct title, one-sentence summary, concept (35-65 words of real instructional explanation), practice (15-35 words of hands-on work), and check (10-25 words describing observable evidence)\n\nUse realistic tools and tiny practice scenarios. Avoid hype, prerequisites not stated, duplicated phrasing, and invented employer or certification claims. These are self-contained course guides, not placeholders. Return ONLY a JSON array of {len(subjects)} course objects in the assigned order."""
    raw = ""
    drafts = None
    for attempt in range(3):
        raw = qwen(prompt)
        atomic_write_text(CACHE / f"raw-{track_id}-{slugify(subjects[0])}.txt", raw)
        try:
            candidate = parse_direct(raw)
            if len(candidate) != len(subjects):
                raise ValueError(f"expected {len(subjects)} courses, got {len(candidate)}")
            for course in candidate:
                _validate_draft_course(course)
            drafts = candidate
            break
        except (ValueError, json.JSONDecodeError) as error:
            print(f"QWEN RETRY {track_id}: invalid draft ({error})", flush=True)
    extraction_method = "scaledown-extract-1"
    course_methods = []
    courses = None
    if drafts and len(drafts) == len(subjects):
        courses = []
        course_schema = schema()["properties"]["courses"]["items"]
        for draft in drafts:
            try:
                response = scaledown("/v1/chat/completions", {
                    "model": "extract-1",
                    "messages": [{"role": "system", "content": "Extract this complete course exactly as written. Preserve all four lessons and all instructional text."}, {"role": "user", "content": json.dumps(draft)}],
                    "response_format": {"type": "json_schema", "json_schema": {"name": "course_catalog_entry", "schema": course_schema}},
                })
                extracted = scaledown_structured_result(response)
                _validate_draft_course(extracted)
                courses.append(extracted)
                course_methods.append("scaledown-extract-1")
            except (RuntimeError, ValueError, KeyError, json.JSONDecodeError) as error:
                print(f"SCALEDOWN COURSE FALLBACK {track_id}: {error}", flush=True)
                courses.append(draft)
                course_methods.append("direct-json-fallback")
                extraction_method = "direct-json-fallback"
    else:
        try:
            response = scaledown("/v1/chat/completions", {
                "model": "extract-1",
                "messages": [{"role": "system", "content": "Extract every complete course exactly as written. Preserve all four lessons and all instructional text."}, {"role": "user", "content": raw}],
                "response_format": {"type": "json_schema", "json_schema": {"name": "course_catalog_batch", "schema": schema(len(subjects))}},
            })
            structured = scaledown_structured_result(response)
            if not isinstance(structured, dict):
                raise ValueError("ScaleDown batch structured_result must be an object")
            courses = structured.get("courses")
        except (RuntimeError, ValueError, KeyError, json.JSONDecodeError) as error:
            print(f"SCALEDOWN BATCH FALLBACK {track_id}: {error}", flush=True)
        if not courses or len(courses) != len(subjects):
            courses = parse_direct(raw)
            extraction_method = "direct-json-fallback"
        course_methods = [extraction_method] * len(courses)
    if len(courses) != len(subjects):
        raise ValueError(f"expected {len(subjects)} courses, got {len(courses)}")
    extraction_method = course_methods[0] if all(method == course_methods[0] for method in course_methods) else "mixed"
    for index, (course, subject) in enumerate(zip(courses, subjects)):
        _validate_draft_course(course)
        course["id"] = slugify(subject)
        course["track"] = track_id
        course["subject"] = subject
        position = TRACKS[[t[0] for t in TRACKS].index(track_id)][5].index(subject)
        course["level"] = "Beginner" if position < 8 else "Intermediate" if position < 15 else "Advanced"
        course["format"] = ("Build", "Lab", "Challenge", "Deep dive")[position % 4]
        course["minutes"] = 75 + (position % 4) * 15 + (0 if position < 8 else 30 if position < 15 else 60)
        course["featured"] = position == 0
        lessons = course["lessons"]
        if len(lessons) != 4:
            raise ValueError(f"{subject}: expected four lessons")
        used = set()
        for number, lesson in enumerate(lessons, 1):
            slug = slugify(lesson["title"])
            if slug in used:
                slug = f"{slug}-{number}"
            used.add(slug)
            lesson["slug"] = slug
    return {"track": track_id, "subjects": subjects, "qwen_raw": raw, "draft_model": model_identity, "extraction_method": extraction_method, "course_extraction_methods": course_methods, "courses": courses}


def _validate_draft_course(course):
    if not isinstance(course, dict):
        raise ValueError("course must be an object")
    required = {"title", "summary", "outcomes", "project", "lessons"}
    missing = required - set(course)
    if missing:
        raise ValueError(f"course missing fields: {sorted(missing)}")
    for field in ("title", "summary"):
        if not isinstance(course[field], str) or not course[field].strip():
            raise ValueError(f"course {field} must be a nonempty string")
    outcomes = course["outcomes"]
    if not isinstance(outcomes, list) or len(outcomes) != 3:
        raise ValueError(f"{course['title']}: expected exactly three outcomes")
    if any(not isinstance(outcome, str) or not outcome.strip() for outcome in outcomes):
        raise ValueError(f"{course['title']}: outcomes must be nonempty strings")
    project = course["project"]
    if not isinstance(project, dict) or set(project) != {"title", "brief", "deliverable"}:
        raise ValueError(f"{course['title']}: project must contain exactly title, brief, and deliverable")
    for field in ("title", "brief", "deliverable"):
        if not isinstance(project.get(field), str) or not project[field].strip():
            raise ValueError(f"{course['title']}: project {field} must be a nonempty string")
    lessons = course["lessons"]
    if not isinstance(lessons, list) or len(lessons) != 4:
        raise ValueError(f"{course['title']}: expected exactly four lessons")
    for lesson in lessons:
        if not isinstance(lesson, dict):
            raise ValueError(f"{course['title']}: lessons must be objects")
        for field in ("title", "summary", "concept", "practice", "check"):
            if not isinstance(lesson.get(field), str) or not lesson[field].strip():
                raise ValueError(f"{course['title']}: lesson {field} must be a nonempty string")
    def reject_placeholders(value):
        if isinstance(value, dict):
            for nested in value.values():
                reject_placeholders(nested)
        elif isinstance(value, list):
            for nested in value:
                reject_placeholders(nested)
        elif isinstance(value, str) and value.strip().casefold() in {"null", "none", "n/a", "undefined"}:
            raise ValueError(f"{course['title']}: null-like placeholders are not valid course content")
    reject_placeholders(course)
    return course


def validate_course(course):
    _validate_draft_course(course)
    if len(course["summary"]) < 70:
        raise ValueError(f"{course['title']}: summary must be at least 70 characters")
    if any(len(outcome) < 25 for outcome in course["outcomes"]):
        raise ValueError(f"{course['title']}: outcomes must be at least 25 characters")
    if len(course["project"]["brief"]) < 60 or len(course["project"]["deliverable"]) < 30:
        raise ValueError(f"{course['title']}: project brief or deliverable is too short")
    for field in ("id", "track", "subject", "level", "format"):
        if not isinstance(course.get(field), str) or not course[field].strip():
            raise ValueError(f"course {field} must be a nonempty string")
    if course["level"] not in {"Beginner", "Intermediate", "Advanced"}:
        raise ValueError(f"{course['title']}: invalid level")
    if course["format"] not in {"Build", "Lab", "Challenge", "Deep dive"}:
        raise ValueError(f"{course['title']}: invalid format")
    if (
        not isinstance(course.get("minutes"), int) or isinstance(course["minutes"], bool)
        or not 45 <= course["minutes"] <= 360
    ):
        raise ValueError("course minutes must be an integer from 45 through 360")
    if not isinstance(course.get("featured"), bool):
        raise ValueError("course featured must be a boolean")
    for lesson in course["lessons"]:
        if not isinstance(lesson.get("slug"), str) or not lesson["slug"].strip():
            raise ValueError(f"{course['title']}: lesson slug must be a nonempty string")
        for field, minimum in (("concept", 100), ("practice", 50), ("check", 30)):
            if len(lesson[field]) < minimum:
                raise ValueError(f"{course['title']}: lesson {field} must be at least {minimum} characters")

    stack = [course]
    while stack:
        value = stack.pop()
        if isinstance(value, dict):
            stack.extend(value.values())
        elif isinstance(value, list):
            stack.extend(value)
        elif not isinstance(value, (str, int)):
            raise ValueError(f"{course['title']}: catalog leaves must be plain strings or integers")
        elif isinstance(value, str):
            if CATALOG_FORBIDDEN_COPY.search(value):
                raise ValueError(f"{course['title']}: forbidden promotional copy")
            if DANGEROUS_MARKUP.search(value):
                raise ValueError(f"{course['title']}: dangerous markup")
    return course


def unknown_model_identity():
    return {
        "alias": "qwen-local",
        "publisher": None,
        "model_key": None,
        "path": None,
        "revision": None,
        "source": "unknown: cached batch has no verifiable observed identity",
        "verified": False,
    }


def batch_model_identity(data):
    if not isinstance(data, dict):
        raise ValueError("batch model provenance must be an object")
    if "draft_model" not in data:
        return unknown_model_identity()
    identity = data["draft_model"]
    if not isinstance(identity, dict):
        raise ValueError("batch draft_model provenance must be an object")
    if identity.get("verified") is False:
        return unknown_model_identity()
    if identity.get("verified") is not True:
        raise ValueError("batch draft_model verification state must be boolean")
    for field in ("alias", "publisher", "model_key", "path", "source"):
        if not isinstance(identity.get(field), str) or not identity[field].strip():
            raise ValueError(f"verified batch model provenance is missing {field}")
    if not identity["source"].startswith("lms ps --json"):
        raise ValueError("verified batch model provenance must come from lms ps")
    path_parts = identity["path"].split("/")
    if len(path_parts) != 2 or not all(path_parts) or path_parts[0].casefold() != identity["publisher"].casefold():
        raise ValueError("cached model publisher and path are inconsistent")
    revision = identity.get("revision")
    if revision is not None and (
        not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision)
    ):
        raise ValueError("cached model revision must be a full hexadecimal commit")
    return dict(identity)


def summarize_draft_models(results):
    details = []
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("batch result must be an object")
        details.append({
            "track": result.get("track"),
            "subjects": result.get("subjects"),
            "identity": batch_model_identity(result),
        })
    identities = [detail["identity"] for detail in details]
    signatures = {
        (identity["alias"], identity["publisher"], identity["model_key"],
         identity["path"], identity["revision"])
        for identity in identities if identity["verified"]
    }
    if identities and all(identity["verified"] for identity in identities) and len(signatures) == 1:
        identity = identities[0]
        if identity["revision"]:
            summary = (
                f"Qwen alias {identity['alias']} via LM Studio; lms ps mapping observed: "
                f"{identity['path']}, pinned revision {identity['revision']} "
                "(alias mapping, not a per-response checkpoint claim)"
            )
        else:
            summary = (
                f"Qwen alias {identity['alias']} via LM Studio; lms ps mapping observed: "
                f"{identity['path']} (manifest revision unknown; alias mapping, "
                "not a per-response checkpoint claim)"
            )
    else:
        summary = "Qwen (mixed or unknown identities)"
    return summary, details


COURSE_EXTRACTION_METHODS = {"scaledown-extract-1", "direct-json-fallback"}


def validate_extraction_metadata(data, expected_count):
    if not isinstance(data, dict):
        raise ValueError("batch extraction metadata must be an object")
    methods = data.get("course_extraction_methods")
    if not isinstance(methods, list) or len(methods) != expected_count:
        raise ValueError("course_extraction_methods must match the batch course count")
    if any(not isinstance(method, str) or method not in COURSE_EXTRACTION_METHODS for method in methods):
        raise ValueError("course_extraction_methods contains an unsupported method")
    summary = data.get("extraction_method")
    expected_summary = methods[0] if methods and all(method == methods[0] for method in methods) else "mixed"
    if summary != expected_summary:
        raise ValueError("extraction_method is inconsistent with per-course methods")
    return methods


def aggregate_course_extraction_outcomes(results):
    outcomes = {}
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("batch result must be an object")
        subjects = result.get("subjects")
        courses = result.get("courses")
        if not isinstance(subjects, list) or not isinstance(courses, list) or len(courses) != len(subjects):
            raise ValueError("batch subjects and courses must have matching lengths")
        methods = validate_extraction_metadata(result, len(courses))
        for method in methods:
            outcomes[method] = outcomes.get(method, 0) + 1
    return {method: outcomes[method] for method in sorted(outcomes)}


def load_cached_batch(path, subjects, track_id=None):
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
        if not isinstance(data, dict) or data.get("subjects") != subjects:
            return None
        matching_tracks = [track for track in TRACKS if all(subject in track[5] for subject in subjects)]
        if track_id is not None:
            matching_tracks = [track for track in matching_tracks if track[0] == track_id]
        if len(matching_tracks) != 1 or data.get("track") != matching_tracks[0][0]:
            return None
        courses = data.get("courses")
        if not isinstance(courses, list) or len(courses) != len(subjects):
            return None
        validate_extraction_metadata(data, len(courses))
        batch_model_identity(data)
        for course, subject in zip(courses, subjects):
            validate_course(course)
            if course["id"] != slugify(subject) or course["track"] != matching_tracks[0][0] or course["subject"] != subject:
                return None
        return data
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return None


def validate_catalog(output, jobs, full=False):
    if not isinstance(output, dict) or not isinstance(output.get("courses"), list):
        raise ValueError("catalog must be an object with a courses array")
    if not isinstance(output.get("provenance"), dict):
        raise ValueError("catalog provenance must be an object")
    expected_pairs = []
    expected_tracks = []
    seen_tracks = set()
    for track, subjects, _ in jobs:
        if track[0] not in seen_tracks:
            expected_tracks.append(track)
            seen_tracks.add(track[0])
        expected_pairs.extend((track, subject) for subject in subjects)
    production_pairs = [(track, subject) for track in TRACKS for subject in track[5]]
    if full and (expected_pairs != production_pairs or len(output["courses"]) != 240):
        raise ValueError("full generation must contain exactly 240 courses in the 12-track production matrix")
    expected_track_objects = [
        {
            "id": track[0],
            "title": track[1],
            "description": track[2],
            "reference": {"title": track[3], "url": track[4]},
        }
        for track in expected_tracks
    ]
    if output.get("tracks") != expected_track_objects:
        raise ValueError("catalog tracks do not match the expected track contract")
    courses = output["courses"]
    if len(courses) != len(expected_pairs):
        raise ValueError(f"expected {len(expected_pairs)} courses, got {len(courses)}")
    ids = set()
    titles = set()
    for course, (track, subject) in zip(courses, expected_pairs):
        validate_course(course)
        expected_id = slugify(subject)
        if (course["id"], course["track"], course["subject"]) != (expected_id, track[0], subject):
            raise ValueError(f"course identity does not match {track[0]} / {subject}")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", course["id"]):
            raise ValueError(f"invalid course id: {course['id']}")
        if course["id"] in ids:
            raise ValueError(f"duplicate course id: {course['id']}")
        ids.add(course["id"])
        title = course["title"].strip().casefold()
        if title in titles:
            raise ValueError(f"duplicate course title: {course['title']}")
        titles.add(title)
        position = track[5].index(subject)
        expected_metadata = {
            "level": "Beginner" if position < 8 else "Intermediate" if position < 15 else "Advanced",
            "format": ("Build", "Lab", "Challenge", "Deep dive")[position % 4],
            "minutes": 75 + (position % 4) * 15 + (0 if position < 8 else 30 if position < 15 else 60),
            "featured": position == 0,
        }
        if any(course[field] != value for field, value in expected_metadata.items()):
            raise ValueError(f"course metadata does not match the production contract: {course['id']}")
        lesson_titles = [lesson["title"].strip().casefold() for lesson in course["lessons"]]
        lesson_slugs = [lesson["slug"] for lesson in course["lessons"]]
        if len(set(lesson_titles)) != 4 or len(set(lesson_slugs)) != 4:
            raise ValueError(f"lessons must have distinct titles and slugs: {course['id']}")
        if any(not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) for slug in lesson_slugs):
            raise ValueError(f"invalid lesson slug: {course['id']}")
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, help="generate only this many total subjects for a probe")
    parser.add_argument("--output", type=Path, help="write the catalog to this path")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    for option in ("limit", "batch_size", "workers"):
        value = getattr(args, option)
        if value is not None and value <= 0:
            parser.error(f"--{option.replace('_', '-')} must be a positive integer")
    canonical_path = ROOT / "content" / "catalog.json"
    output_path = args.output or (CACHE / "probe-catalog.json" if args.limit is not None else canonical_path)
    if args.limit is not None and output_path.resolve() == canonical_path.resolve():
        parser.error("--limit probes cannot write content/catalog.json; choose a cache or custom --output path")
    CACHE.mkdir(parents=True, exist_ok=True)
    research = research_context()
    if isinstance(research, dict):
        context = research["context"]
        research_sources = research["sources"]
        research_compression = research["compression"]
    else:
        context = research
        research_sources = []
        research_compression = {}
    jobs = []
    remaining = args.limit
    for track in TRACKS:
        subjects = track[5]
        if remaining is not None:
            subjects = subjects[:remaining]
            remaining -= len(subjects)
        for start in range(0, len(subjects), args.batch_size):
            batch = subjects[start:start + args.batch_size]
            path = CACHE / f"{track[0]}-{start // args.batch_size + 1:02d}.json"
            jobs.append((track, batch, path))
        if remaining is not None and remaining <= 0:
            break

    cancel_event = threading.Event()

    def run(job):
        if cancel_event.is_set():
            raise concurrent.futures.CancelledError()
        try:
            track, batch, path = job
            if not args.force:
                data = load_cached_batch(path, batch, track[0])
                if data is not None:
                    print(f"RESUME {path.name}: {len(batch)} courses", flush=True)
                    return data
            print(f"START {path.name}: {', '.join(batch)}", flush=True)
            data = generate_batch(track, batch, context)
            for course in data["courses"]:
                validate_course(course)
            atomic_write_json(path, data)
            print(f"DONE {path.name}: {len(batch)} courses", flush=True)
            return data
        except BaseException:
            cancel_event.set()
            raise

    results = []
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=args.workers)
    futures = []
    try:
        futures = [pool.submit(run, job) for job in jobs]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
    except BaseException:
        cancel_event.set()
        for future in futures:
            future.cancel()
        pool.shutdown(wait=True, cancel_futures=True)
        raise
    else:
        pool.shutdown(wait=True)
    by_key = {(r["track"], tuple(r["subjects"])): r for r in results}
    courses = []
    for track, batch, _ in jobs:
        courses.extend(by_key[(track[0], tuple(batch))]["courses"])
    tracks = [{"id": t[0], "title": t[1], "description": t[2], "reference": {"title": t[3], "url": t[4]}} for t in TRACKS if any(c["track"] == t[0] for c in courses)]
    course_extraction_outcomes = aggregate_course_extraction_outcomes(results)
    draft_model, draft_models = summarize_draft_models(results)
    output = {
        "provenance": {
            "draft_model": draft_model,
            "draft_models": draft_models,
            "structured_model": "ScaleDown Extract-1 constrained decoding",
            "research_tool": "Firecrawl search and scrape; ScaleDown Compress research synthesis",
            "research_sources": research_sources,
            "research_compression": research_compression,
            "extraction_batches": {method: sum(r.get("extraction_method") == method for r in results) for method in sorted({r.get("extraction_method", "unknown") for r in results})},
            "course_extraction_outcomes": course_extraction_outcomes,
        },
        "tracks": tracks,
        "courses": courses,
    }
    validate_catalog(output, jobs, full=args.limit is None)
    atomic_write_json(output_path, output)
    print(f"CATALOG {output_path}: {len(courses)} courses across {len(tracks)} tracks", flush=True)


if __name__ == "__main__":
    main()
