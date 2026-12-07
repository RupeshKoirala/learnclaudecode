"""HTML templates for build.py. Plain f-strings, no template engine."""
from html import escape

REPO = "https://github.com/RupeshKoirala/learnclaudecode"
SITE_NAME = "Learn Claude Code"
THEME_BOOT = ("<script>try{var t=localStorage.getItem('lcc-theme');"
              "if(t)document.documentElement.dataset.theme=t}catch(e){}</script>")
# Open by default so it works without JS; collapsed on small screens before first paint.
MENU_BOOT = ("<script>if(matchMedia('(max-width:860px)').matches)"
             "document.currentScript.previousElementSibling.open=false</script>")
ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
        "%3Crect width='32' height='32' rx='7' fill='%230b6b5e'/%3E"
        "%3Cpath d='M9 11l6 5-6 5M17 22h7' stroke='%23fff' stroke-width='2.6' fill='none' "
        "stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E")


CUR = ' aria-current="page"'


def num(item):
    return f"{int(item['order']):02d}"


def sidebar(nav, root, current):
    parts = []
    for module in nav["modules"]:
        rows = "".join(
            f'<li><a href="{root}lessons/{l["slug"]}.html" data-slug="{l["slug"]}"'
            f'{CUR if l["slug"] == current else ""}>'
            f'<span class="n">{num(l)}</span>{escape(l["title"])}</a></li>'
            for l in nav["lessons"] if l["module"] == module)
        parts.append(f'<h2>{module}</h2><ul>{rows}</ul>')
    rows = "".join(
        f'<li><a href="{root}projects/{p["slug"]}.html" data-slug="{p["slug"]}"'
        f'{CUR if p["slug"] == current else ""}>'
        f'<span class="n">P{p["order"]}</span>{escape(p["title"])}</a></li>'
        for p in nav["projects"])
    parts.append(f'<h2>Projects</h2><ul>{rows}</ul>')
    parts.append(f'<h2>Reference</h2><ul>'
                 f'<li><a href="{root}cheatsheet.html"{CUR if current == "cheatsheet" else ""}>'
                 f'<span class="n">&bull;</span>Cheat sheet</a></li>'
                 f'<li><a href="{root}about.html"{CUR if current == "about" else ""}>'
                 f'<span class="n">&bull;</span>About and licence</a></li></ul>')
    return "".join(parts)


def row(href, label, item, slug):
    return (f'<li><a class="row" href="{href}" data-slug="{slug}">'
            f'<span class="n">{label}</span>'
            f'<span class="t"><strong>{escape(item["title"])}</strong>'
            f'<span class="s">{escape(item["summary"])}</span></span>'
            f'<span class="m">{escape(item["level"])}<i> &middot; </i><br>{escape(item["time"])}</span></a></li>')


def home_body(nav):
    lessons, projects = nav["lessons"], nav["projects"]
    first = lessons[0]["slug"] if lessons else ""
    path = "\n".join(
        f'<span class="p">&gt;</span> {m.lower():<20}<span class="d">'
        f'{", ".join(num(l) for l in lessons if l["module"] == m)}</span>'
        for m in nav["modules"])
    out = [f'''<section class="hero">
<div>
<p class="eyebrow">Free and open &middot; no sign-up &middot; no tracking</p>
<h1>Learn Claude Code, properly.</h1>
<p class="lede">{len(lessons)} lessons and {len(projects)} hands-on projects that take you from your first session to hooks, MCP servers, plugins, agent teams and unattended runs in CI. Every command and setting is checked against the official documentation, and each lesson says what was actually run.</p>
<p class="actions"><a class="btn" id="resume" href="lessons/{first}.html">Start with lesson 01</a>
<a class="btn ghost" href="cheatsheet.html">Open the cheat sheet</a></p>
<p class="progress" id="progress" aria-live="polite"></p>
</div>
<pre class="map" aria-label="Course map" translate="no"><span class="p">$</span> claude --course
{path}
<span class="p">&gt;</span> {"projects":<20}<span class="d">{", ".join("P" + p["order"] for p in projects)}</span></pre>
</section>
<label class="search"><span>Filter lessons</span>
<input id="filter" type="search" name="filter" autocomplete="off" spellcheck="false" placeholder="hooks, permissions, worktrees…"></label>''']
    for module in nav["modules"]:
        rows = "".join(row(f'lessons/{l["slug"]}.html', num(l), l, l["slug"])
                       for l in lessons if l["module"] == module)
        out.append(f'<section class="module"><h2>{module}</h2><ol class="rows">{rows}</ol></section>')
    rows = "".join(row(f'projects/{p["slug"]}.html', "P" + p["order"], p, p["slug"]) for p in projects)
    out.append(f'<section class="module"><h2>Projects</h2>'
               f'<p class="note">Each project has a starter folder in the repository with tests you can run before spending a single token.</p>'
               f'<ol class="rows">{rows}</ol></section>')
    out.append('''<section class="module how"><h2>How each lesson works</h2>
<ol class="steps">
<li><strong>A mental picture</strong> so the details have somewhere to hang.</li>
<li><strong>What it is and when to use it</strong>, with the cases where you should not.</li>
<li><strong>A worked example</strong> you run yourself, step by step.</li>
<li><strong>Going deeper</strong>: precedence rules, edge cases and the settings experienced users rely on.</li>
<li><strong>Common mistakes</strong> and a short <strong>self-check</strong> quiz.</li>
<li><strong>What was verified</strong>: the doc pages checked, what was run, and what was not.</li>
</ol></section>''')
    return "".join(out)


def meta_line(item, kind):
    if kind == "lesson":
        return f'<p class="eyebrow">Lesson {num(item)} &middot; {item["module"]} &middot; {item["level"]} &middot; {item["time"]}</p>'
    if kind == "project":
        return f'<p class="eyebrow">Project {item["order"]} &middot; {item["level"]} &middot; {item["time"]}</p>'
    return ""


def extras(item, kind, root):
    if kind == "lesson":
        docs = "".join(f'<li><a href="{escape(u.strip())}" rel="noopener">{escape(u.strip())}</a></li>'
                       for u in item["docs"].split(",") if u.strip())
        prev, nxt = item["prev"], item["next"]
        links = ""
        if prev:
            links += f'<a class="prev" href="{prev["slug"]}.html"><span>Previous</span>{num(prev)} {escape(prev["title"])}</a>'
        if nxt:
            links += f'<a class="next" href="{nxt["slug"]}.html"><span>Next</span>{num(nxt)} {escape(nxt["title"])}</a>'
        return (f'<section class="docs"><h2 id="official-docs">Official docs</h2><ul>{docs}</ul></section>'
                f'<p><button class="btn" type="button" id="done" data-slug="{item["slug"]}">Mark lesson complete</button></p>'
                f'<nav class="pager" aria-label="Lesson">{links}</nav>')
    if kind == "project":
        used = "".join(f'<li><a href="../lessons/{s.strip()}.html">{s.strip()}</a></li>'
                       for s in item["lessons"].split(",") if s.strip())
        return (f'<section class="docs"><h2 id="lessons-used">Lessons this project uses</h2><ul>{used}</ul></section>'
                f'<p><button class="btn" type="button" id="done" data-slug="{item["slug"]}">Mark project complete</button></p>')
    return ""


def page(item, nav, kind, root):
    title = item["title"] if kind == "home" else f'{item["title"]} | {SITE_NAME}'
    desc = escape(item.get("summary", ""), quote=True)
    if kind == "home":
        main = f'<main id="main" class="home">{item["html"]}</main>'
    else:
        toc = "".join(f'<li><a href="#{t["id"]}">{t["name"]}</a></li>' for t in item["toc"])
        toc_html = f'<aside class="toc" aria-label="On this page"><h2>On this page</h2><ul>{toc}</ul></aside>' if toc else ""
        lede = f'<p class="lede">{escape(item["summary"])}</p>' if item.get("summary") else ""
        edit = (f'<p class="edit"><a href="{REPO}/blob/main/{item["src"]}" rel="noopener">Suggest an edit on GitHub</a></p>'
                if item["src"] else "")
        main = (f'<div class="shell"><nav class="side" aria-label="Course">'
                f'<details class="menu" open><summary>Course menu</summary>{sidebar(nav, root, item["slug"])}</details>'
                f'{MENU_BOOT}</nav>'
                f'<main id="main"><article>{meta_line(item, kind)}<h1>{escape(item["title"])}</h1>{lede}'
                f'{item["html"]}{extras(item, kind, root)}{edit}</article></main>{toc_html}</div>')
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#faf8f3" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#121413" media="(prefers-color-scheme: dark)">
<link rel="icon" href="{ICON}">
{THEME_BOOT}
<link rel="stylesheet" href="{root}assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
<a class="brand" href="{root}index.html" translate="no"><span class="mark" aria-hidden="true">&gt;_</span>{SITE_NAME}</a>
<nav aria-label="Site">
<a class="wide" href="{root}index.html#filter">Lessons</a>
<a class="wide" href="{root}cheatsheet.html">Cheat sheet</a>
<a href="{REPO}" rel="noopener">GitHub</a>
<button type="button" id="theme" aria-label="Switch colour theme">Theme</button>
</nav>
</header>
{main}
<footer class="foot">
<p>Created by <a href="https://github.com/RupeshKoirala" rel="noopener">Rupesh Koirala</a>. Lessons are <a href="{root}about.html">CC&nbsp;BY&nbsp;4.0</a>, code is MIT. An independent community course, not affiliated with or endorsed by Anthropic.</p>
</footer>
<script src="{root}assets/app.js" defer></script>
</body>
</html>
'''
