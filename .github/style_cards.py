"""Render the six github-readme-stats SVGs from the workflow's input directory."""

import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

PROFILE = Path(__file__).resolve().parents[1] / "profile"
ICONS = {
    "pin-BiliKit-Mac": "M2 4h20v14H2z M8 21h8 M12 18v3 M10 8l5 3-5 3z",
    "pin-KotobaLab": "M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14",
    "pin-LabMate": "M5 7h14q2 0 2 2v10q0 2-2 2H5q-2 0-2-2V9q0-2 2-2z M12 7V3 M10 3h4 M8 12v2 M16 12v2 M10 17h4",
    "pin-BiliKit-Web": "M2 4h20v16H2z M2 9h20 M6 6.5h.1 M9 6.5h.1 M11 12l4 2.5-4 2.5z",
    "stats": "M3 20h18 M5 16v-5 M12 16V4 M19 16V8",
    "top-langs": "M7 7l-5 5 5 5 M17 7l5 5-5 5 M14 4l-4 16",
}

STYLE = """
    :root { --bg:#fff; --line:#d8dee4; --ink:#1f2328; --body:#424a53; --muted:#59636e; --accent:#d64024; }
    @media (prefers-color-scheme: dark) {
      :root { --bg:#161b22; --line:#363d46; --ink:#f0f3f6; --body:#c9d1d9; --muted:#a7afb9; --accent:#ff7a59; }
    }
    text, div { font: 14px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; fill:var(--body); color:var(--body); }
    .heading { font-size:18px; font-weight:650; fill:var(--ink); }
    .value { font: 600 13px ui-monospace, Menlo, Consolas, monospace; fill:var(--ink); text-anchor:end; }
    .meta { font-size:13px; fill:var(--muted); }
    .icon { fill:none; stroke:var(--accent); stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
"""


def field(root, key):
    node = root.find(f".//*[@data-testid='{key}']")
    if node is None:
        raise ValueError(f"Missing card field: {key}")
    return node


def text(node):
    return escape(" ".join("".join(node.itertext()).split()))


def color(node):
    value = node.get("fill", "")
    return value if re.fullmatch(r"#[0-9A-Fa-f]{6}", value) else "#858585"


def project(root):
    description = text(field(root, "description-text"))
    language = text(field(root, "lang-name"))
    dot = color(field(root, "lang-color"))
    body = f"""
  <path d="M365 33l11-11m-10 0h10v10" class="icon" style="stroke:var(--muted);stroke-width:1.6"/>
  <foreignObject x="21" y="50" width="358" height="63">
    <div xmlns="http://www.w3.org/1999/xhtml" style="line-height:20px;overflow-wrap:anywhere;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden">{description}</div>
  </foreignObject>
  <circle cx="27" cy="134" r="5.5" fill="{dot}"/>
  <text x="40" y="139" class="meta">{language}</text>"""
    right = 379
    for key, path in [
        ("forkcount", "M3 5a2 2 0 1 0 0-4 2 2 0 0 0 0 4v2l5 2 5-2V5a2 2 0 1 0 0-4 2 2 0 0 0 0 4 M8 9v2a2 2 0 1 0 0 4 2 2 0 0 0 0-4"),
        ("stargazers", "M8 1l2.2 4.5 5 .7-3.6 3.5.9 5L8 12.3l-4.5 2.4.9-5L.8 6.2l5-.7z"),
    ]:
        node = root.find(f".//*[@data-testid='{key}']")
        if node is not None:
            value = text(node)
            x = right - 22 - 8 * len(value)
            body += f"""
  <path transform="translate({x} 126)" d="{path}" fill="none" stroke="var(--muted)" stroke-width="1.35" stroke-linejoin="round"/>
  <text x="{x + 22}" y="139" class="meta">{value}</text>"""
            right = x - 18
    return 158, description, body


def stats(root):
    rank = text(field(root, "level-rank-icon"))
    body = f"""
  <rect x="301" y="15" width="78" height="25" rx="12.5" fill="var(--accent)" opacity=".1"/>
  <text x="340" y="32" text-anchor="middle" style="font-size:13px;font-weight:600;fill:var(--accent)">Rank {rank}</text>
  <path d="M21 52h358" stroke="var(--line)"/>"""
    rows = [("stars", "Stars earned"), ("commits", "Commits · last year"),
            ("prs", "Pull requests"), ("issues", "Issues"),
            ("contribs", "Repos contributed to · last year")]
    for index, (key, label) in enumerate(rows):
        y = 77 + index * 26
        body += f"""
  <text x="21" y="{y}">{label}</text>
  <text x="379" y="{y}" class="value">{text(field(root, key))}</text>"""
    return 204, text(root.find("{*}desc")), body


def languages(root):
    labels = [text(n) for n in root.findall(".//*[@data-testid='lang-name']")]
    colors = [color(n) for n in root.findall(".//*[@data-testid='lang-progress']")]
    if not labels or len(labels) != len(colors):
        raise ValueError("Missing language data or inconsistent progress bar")
    body = """
  <clipPath id="bar"><rect x="21" y="58" width="358" height="11" rx="5.5"/></clipPath>
  <g clip-path="url(#bar)">"""
    rows = ""
    x = 21
    for i, (label, fill) in enumerate(zip(labels, colors)):
        name, percent = label.rsplit(" ", 1)
        end = 379 if i == len(labels) - 1 else x + 3.58 * float(percent.rstrip("%"))
        body += f'\n    <rect x="{x:.2f}" y="58" width="{end-x:.2f}" height="11" fill="{fill}"/>'
        x = end
        left, y = 21 + (i // 3) * 190, 103 + (i % 3) * 36
        rows += f"""
  <circle cx="{left+5}" cy="{y-5}" r="5" fill="{fill}"/>
  <text x="{left+18}" y="{y}">{name}</text>
  <text x="{left+168}" y="{y}" class="value">{percent}</text>"""
    return 204, ", ".join(labels), body + "\n  </g>" + rows


def render(source, key):
    root = ET.parse(source).getroot()
    title = "GitHub Stats" if key == "stats" else text(field(root, "header"))
    renderer = {"stats": stats, "top-langs": languages}.get(key, project)
    height, description, body = renderer(root)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="{height+4}" viewBox="0 0 400 {height+4}" role="img" aria-labelledby="title" aria-describedby="desc">
  <title id="title">{title}</title>
  <desc id="desc">{description}</desc>
  <style>{STYLE}  </style>
  <rect x=".5" y=".5" width="399" height="{height-1}" rx="12" fill="var(--bg)" stroke="var(--line)"/>
  <path class="icon" transform="translate(21 17) scale(.85)" d="{ICONS[key]}"/>
  <text class="heading" x="51" y="34">{title}</text>{body}
</svg>
"""


if __name__ == "__main__":
    for key in ICONS:
        filename = key + ".svg"
        svg = render(Path(sys.argv[1]) / filename, key)
        ET.fromstring(svg)
        (PROFILE / filename).write_text(svg)
