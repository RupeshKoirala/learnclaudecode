#!/usr/bin/env python3
"""Build the course site from content/ into site/. Usage: python3 build.py

Validates as it goes (front matter, section headings, quiz JSON, internal
links) and exits non-zero on any problem, so a green build is the check.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

import markdown

from templates import home_body, page

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
OUT = ROOT / "site"
MODULES = ["Start here", "Core control", "Extend", "Scale and automate", "Operate safely"]
LESSON_KEYS = {"title", "module", "order", "summary", "time", "level", "docs"}
PROJECT_KEYS = {"title", "order", "summary", "time", "level", "lessons"}
LESSON_SECTIONS = ["The mental picture", "What it is", "When to use it", "Worked example",
                   "Going deeper", "Common mistakes", "Self-check", "What was verified"]
PROJECT_SECTIONS = ["What you will build", "Setup", "Missions", "Stretch goals", "What was verified"]
QUIZ_RE = re.compile(r"^```quiz\n(.*?)\n```$", re.S | re.M)
errors = []


def parse(path):
    """Split a content file into (front matter dict, markdown body)."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not match:
        errors.append(f"{path.name}: missing front matter")
        return {}, text
    meta = dict((k.strip(), v.strip()) for k, v in
                (line.split(":", 1) for line in match.group(1).splitlines() if ":" in line))
    return meta, match.group(2)


def inline(text):
    """Escape a quiz string, turning `code` into <code>."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text))


def quiz_html(raw, name, number):
    try:
        questions = json.loads(raw)
    except json.JSONDecodeError as exc:
        errors.append(f"{name}: quiz JSON invalid: {exc}")
        return ""
    parts = ['<div class="quiz">']
    for i, q in enumerate(questions):
        if not 0 <= q.get("answer", -1) < len(q.get("options", [])):
            errors.append(f"{name}: quiz question {i + 1} has a bad answer index")
            continue
        options = "".join(
            f'<label><input type="radio" name="q{number}-{i}" value="{j}"><span>{inline(o)}</span></label>'
            for j, o in enumerate(q["options"]))
        parts.append(
            f'<fieldset data-answer="{q["answer"]}"><legend>{i + 1}. {inline(q["q"])}</legend>'
            f'{options}<p class="why" hidden><strong class="verdict"></strong> {inline(q["why"])}</p></fieldset>')
    parts.append('<p class="score" aria-live="polite"></p></div>')
    return "".join(parts)


def render(body, name):
    """Markdown to HTML. Returns (html, list of h2 tokens)."""
    quizzes = []

    def stash(match):
        quizzes.append(quiz_html(match.group(1), name, len(quizzes)))
        return f"QUIZSLOT{len(quizzes) - 1}"

    body = QUIZ_RE.sub(stash, body)
    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "toc", "codehilite", "sane_lists"],
        extension_configs={"codehilite": {"css_class": "hl", "guess_lang": False},
                           "toc": {"permalink": False}})
    out = md.convert(body)
    for i, block in enumerate(quizzes):
        out = out.replace(f"<p>QUIZSLOT{i}</p>", block)
    out = re.sub(r"<blockquote>\s*<p><strong>(Note|Tip|Warning):</strong>",
                 lambda m: f'<blockquote class="callout {m.group(1).lower()}"><p><strong>{m.group(1)}:</strong>', out)
    out = out.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    if "<pre><code>" in out:  # ponytail: fenced blocks without a language skip codehilite; wrap them the same way
        out = out.replace("<pre><code>", '<div class="hl"><pre><code>').replace("</code></pre>", "</code></pre></div>")
    return out, [t for t in md.toc_tokens if t["level"] == 2]


def check_sections(name, toc, wanted):
    got = [html.unescape(t["name"]) for t in toc]
    if wanted is PROJECT_SECTIONS:  # projects may add sections; the required ones must appear in order
        got = [name for name in got if name in wanted]
    if got != wanted:
        errors.append(f"{name}: sections are {got}, expected {wanted}")


def load(folder, keys, sections):
    items = []
    for path in sorted((CONTENT / folder).glob("*.md")):
        meta, body = parse(path)
        missing = keys - meta.keys()
        if missing:
            errors.append(f"{path.name}: front matter missing {sorted(missing)}")
            continue
        body_html, toc = render(body, path.name)
        check_sections(path.name, toc, sections)
        items.append({**meta, "slug": path.stem, "html": body_html, "toc": toc,
                      "src": f"content/{folder}/{path.name}"})
    return sorted(items, key=lambda item: int(item["order"]))


def write(rel, text):
    target = OUT / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def check_links():
    pages = {p.relative_to(OUT).as_posix() for p in OUT.rglob("*.html")}
    for rel in sorted(pages):
        text = (OUT / rel).read_text(encoding="utf-8")
        for href in re.findall(r'href="((?!/)[^"#:]+\.html)(?:#[^"]*)?"', text):
            target = (Path(rel).parent / href).as_posix()
            parts = []
            for part in target.split("/"):
                if part == "..":
                    if parts:
                        parts.pop()
                elif part != ".":
                    parts.append(part)
            if "/".join(parts) not in pages:
                errors.append(f"{rel}: broken link {href}")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    lessons = load("lessons", LESSON_KEYS, LESSON_SECTIONS)
    projects = load("projects", PROJECT_KEYS, PROJECT_SECTIONS)
    for lesson in lessons:
        if lesson["module"] not in MODULES:
            errors.append(f"{lesson['slug']}: unknown module {lesson['module']!r}")
    nav = {"modules": MODULES, "lessons": lessons, "projects": projects}

    for i, lesson in enumerate(lessons):
        lesson["prev"] = lessons[i - 1] if i else None
        lesson["next"] = lessons[i + 1] if i + 1 < len(lessons) else None
        write(f"lessons/{lesson['slug']}.html", page(lesson, nav, kind="lesson", root="../"))
    for project in projects:
        write(f"projects/{project['slug']}.html", page(project, nav, kind="project", root="../"))
    for path in sorted((CONTENT / "pages").glob("*.md")):
        meta, body = parse(path)
        body_html, toc = render(body, path.name)
        item = {**meta, "slug": path.stem, "html": body_html, "toc": toc, "src": f"content/pages/{path.name}"}
        write(f"{path.stem}.html", page(item, nav, kind="page", root=""))
    home = {"title": "Learn Claude Code", "slug": "index", "toc": [], "src": "",
            "summary": "A free, open, hands-on course on Claude Code, from first session to "
                       "hooks, MCP, plugins, agent teams and CI. Every lesson is checked against the official docs.",
            "html": home_body(nav)}
    write("index.html", page(home, nav, kind="home", root=""))
    write("404.html", page({"title": "Page not found", "slug": "404", "toc": [], "src": "", "summary": "",
                            "html": '<p>That page does not exist. <a href="/learnclaudecode/index.html">Back to the course</a>.</p>'},
                           nav, kind="page", root="/learnclaudecode/"))
    write(".nojekyll", "")
    check_links()
    if errors:
        print("\n".join(f"ERROR {e}" for e in errors), file=sys.stderr)
        sys.exit(1)
    print(f"Built {len(lessons)} lessons, {len(projects)} projects into {OUT}")


if __name__ == "__main__":
    main()
