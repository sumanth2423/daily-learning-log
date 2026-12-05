#!/usr/bin/env python3
"""Build the daily learning log into ./site.

Plain Markdown files in posts/ become static HTML. GitHub Pages and the
S3 publish script both ship that same ./site directory.
"""

from __future__ import annotations

import html
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "posts"
SITE_DIR = ROOT / "site"
ASSETS_DIR = ROOT / "assets"

SITE_TITLE = "Daily Learning Log"
SITE_DESCRIPTION = (
    "Notes on how technologies actually work, and the system design ideas behind them."
)
AUTHOR = "Sumanth Pasupuleti"
REPO_URL = "https://github.com/sumanth2423/daily-learning-log"

TOKEN = re.compile(
    r"(`[^`]+`)"
    r"|(\*\*[^*]+\*\*)"
    r"|(\*[^*]+\*)"
    r"|(\[[^\]]+\]\([^)\s]+\))"
)


@dataclass
class Post:
    title: str
    date: datetime
    tag: str
    summary: str
    body_html: str
    slug: str


def inline(text: str) -> str:
    pieces: list[str] = []
    pos = 0
    for match in TOKEN.finditer(text):
        if match.start() > pos:
            pieces.append(html.escape(text[pos : match.start()]))
        token = match.group(0)
        if token.startswith("`"):
            pieces.append(f"<code>{html.escape(token[1:-1])}</code>")
        elif token.startswith("**"):
            pieces.append(f"<strong>{inline(token[2:-2])}</strong>")
        elif token.startswith("*"):
            pieces.append(f"<em>{inline(token[1:-1])}</em>")
        else:
            label, url = token[1:-1].split("](", 1)
            pieces.append(
                f'<a href="{html.escape(url, quote=True)}">{inline(label)}</a>'
            )
        pos = match.end()
    pieces.append(html.escape(text[pos:]))
    return "".join(pieces)


def is_heading(line: str) -> bool:
    return bool(re.match(r"#{1,3} ", line))


def is_ul(line: str) -> bool:
    return bool(re.match(r"[-*] ", line))


def is_ol(line: str) -> bool:
    return bool(re.match(r"\d+\. ", line))


def is_quote(line: str) -> bool:
    return line.startswith("> ")


IMAGE_LINE = re.compile(r"^!\[([^\]]*)\]\(([^)\s]+)\)$")


def is_image(line: str) -> bool:
    return bool(IMAGE_LINE.match(line.strip()))


def markdown_to_html(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    blocks: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            lang = line[3:].strip()
            i += 1
            code: list[str] = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            class_attr = (
                f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            )
            blocks.append(
                f"<pre><code{class_attr}>{html.escape(chr(10).join(code))}</code></pre>"
            )
            continue
        if is_heading(line):
            level = len(line) - len(line.lstrip("#"))
            blocks.append(f"<h{level}>{inline(line[level + 1 :])}</h{level}>")
            i += 1
            continue
        if is_ul(line) or is_ol(line):
            ordered = is_ol(line)
            items: list[str] = []
            while i < len(lines) and (is_ol(lines[i]) if ordered else is_ul(lines[i])):
                item = re.sub(r"^([-*]|\d+\.) ", "", lines[i], count=1)
                items.append(f"<li>{inline(item)}</li>")
                i += 1
            tag = "ol" if ordered else "ul"
            blocks.append(f"<{tag}>{''.join(items)}</{tag}>")
            continue
        if is_quote(line):
            quoted: list[str] = []
            while i < len(lines) and is_quote(lines[i]):
                quoted.append(lines[i][2:])
                i += 1
            blocks.append(f"<blockquote><p>{inline(' '.join(quoted))}</p></blockquote>")
            continue
        if line.strip() == "---":
            blocks.append("<hr>")
            i += 1
            continue
        image = IMAGE_LINE.match(line.strip())
        if image:
            alt, src = image.group(1), image.group(2)
            blocks.append(
                "<figure>"
                f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(alt)}">'
                "</figure>"
            )
            i += 1
            continue
        paragraph: list[str] = []
        while i < len(lines) and lines[i].strip() and not _starts_block(lines[i]):
            paragraph.append(lines[i].strip())
            i += 1
        blocks.append(f"<p>{inline(' '.join(paragraph))}</p>")
    return "\n".join(blocks)


def _starts_block(line: str) -> bool:
    return (
        line.startswith("```")
        or is_heading(line)
        or is_ul(line)
        or is_ol(line)
        or is_quote(line)
        or is_image(line)
        or line.strip() == "---"
    )


def load_posts() -> list[Post]:
    posts: list[Post] = []
    for path in sorted(POSTS_DIR.glob("*.md")):
        if path.name.startswith("_"):
            continue
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            raise SystemExit(f"{path.name}: missing front matter")
        end = text.find("\n---\n", 4)
        if end == -1:
            raise SystemExit(f"{path.name}: front matter is not closed")
        meta: dict[str, str] = {}
        for line in text[4:end].splitlines():
            if not line.strip():
                continue
            if ":" not in line:
                raise SystemExit(f"{path.name}: bad front matter line: {line}")
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"').strip("'")
        for key in ("title", "date", "tag", "summary"):
            if not meta.get(key):
                raise SystemExit(f"{path.name}: missing {key}")
        try:
            date = datetime.strptime(meta["date"], "%Y-%m-%d")
        except ValueError as exc:
            raise SystemExit(f"{path.name}: date must be YYYY-MM-DD") from exc
        posts.append(
            Post(
                title=meta["title"],
                date=date,
                tag=meta["tag"],
                summary=meta["summary"],
                body_html=markdown_to_html(text[end + 5 :].lstrip("\n")),
                slug=path.stem,
            )
        )
    posts.sort(key=lambda post: (post.date, post.slug), reverse=True)
    return posts


def page(title: str, description: str, css: str, home: str, main: str, site_heading: str = "p") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <link rel="stylesheet" href="{css}">
</head>
<body>
  <header class="site-header">
    <p class="kicker">{html.escape(AUTHOR)}</p>
    <{site_heading} class="site-title"><a href="{home}">{html.escape(SITE_TITLE)}</a></{site_heading}>
    <p class="lede">{html.escape(SITE_DESCRIPTION)}</p>
  </header>
  <main>
{main}
  </main>
  <footer>
    <p>One Markdown file a day, in <code>posts/</code>.</p>
    <p><a href="{html.escape(REPO_URL, quote=True)}">Source on GitHub</a></p>
  </footer>
</body>
</html>
"""


def render_index(posts: list[Post]) -> str:
    if not posts:
        items = "    <p>No notes yet.</p>"
    else:
        rows = []
        for post in posts:
            rows.append(
                "    <li>\n"
                "      <article>\n"
                f'        <p class="meta"><time datetime="{post.date:%Y-%m-%d}">'
                f"{format_date(post.date)}</time>"
                f' <span class="tag">{html.escape(post.tag)}</span></p>\n'
                f'        <h2><a href="posts/{post.slug}.html">{html.escape(post.title)}</a></h2>\n'
                f'        <p class="summary">{html.escape(post.summary)}</p>\n'
                "      </article>\n"
                "    </li>"
            )
        items = '    <ol class="post-list">\n' + "\n".join(rows) + "\n    </ol>"
    return page(
        SITE_TITLE,
        SITE_DESCRIPTION,
        "assets/style.css",
        "index.html",
        items,
        site_heading="h1",
    )


def render_post(post: Post) -> str:
    main = (
        "    <article>\n"
        f'      <p class="meta"><time datetime="{post.date:%Y-%m-%d}">'
        f"{format_date(post.date)}</time>"
        f' <span class="tag">{html.escape(post.tag)}</span></p>\n'
        f"      <h1>{html.escape(post.title)}</h1>\n"
        f'      <p class="deck">{html.escape(post.summary)}</p>\n'
        f"{indent(post.body_html, 6)}\n"
        "    </article>"
    )
    return page(
        f"{post.title} · {SITE_TITLE}",
        post.summary,
        "../assets/style.css",
        "../index.html",
        main,
    )


def render_404() -> str:
    main = (
        "    <article>\n"
        "      <h1>That note is not here</h1>\n"
        '      <p><a href="index.html">Back to the log</a></p>\n'
        "    </article>"
    )
    return page("Not found · " + SITE_TITLE, "That page is not in the log.", "assets/style.css", "index.html", main)


def indent(text: str, spaces: int) -> str:
    pad = " " * spaces
    return "\n".join(pad + line if line else line for line in text.splitlines())


def format_date(date: datetime) -> str:
    return f"{date.strftime('%B')} {date.day}, {date.year}"


def build() -> None:
    if SITE_DIR.exists():
        shutil.rmtree(SITE_DIR)
    (SITE_DIR / "posts").mkdir(parents=True)
    (SITE_DIR / "assets").mkdir()
    for asset in ASSETS_DIR.iterdir():
        if asset.is_file():
            shutil.copy(asset, SITE_DIR / "assets" / asset.name)
    (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")
    posts = load_posts()
    (SITE_DIR / "index.html").write_text(render_index(posts), encoding="utf-8")
    (SITE_DIR / "404.html").write_text(render_404(), encoding="utf-8")
    for post in posts:
        (SITE_DIR / "posts" / f"{post.slug}.html").write_text(
            render_post(post), encoding="utf-8"
        )
    print(f"Built {len(posts)} posts into {SITE_DIR}")


if __name__ == "__main__":
    build()
