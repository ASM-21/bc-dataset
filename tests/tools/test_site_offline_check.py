from pathlib import Path

import pytest

from tools import site_offline_check as soc

ALLOW = Path(__file__).resolve().parents[2] / "tools" / "site_offline_allow.txt"

CLEAN_HTML = """<!doctype html>
<html lang="en">
<head>
  <link rel="stylesheet" href="style.css">
  <link rel="canonical" href="https://asm-21.github.io/SYNTHETIC-repo/">
  <script type="module" src="./app.js"></script>
  <script type="application/ld+json">{"@context": "https://schema.org"}</script>
</head>
<body>
  <a href="https://example.org/wiki/Page">Read more on the wiki</a>
  <img src="img/local.png" srcset="img/a.png 1x, img/b.png 2x" alt="">
  <svg xmlns="http://www.w3.org/2000/svg"><use href="#icon"></use></svg>
  <img src="data:image/png;base64,AAAA" alt="">
</body>
</html>
"""

CLEAN_JS = """// See https://example.org/docs for background (a comment, not a load)
/* Also https://example.org/in/a/block/comment */
import { x } from "./lib.js";
const ns = "http://www.w3.org/2000/svg";
const data = await fetch("./data/rows.json");
"""


def make_site(tmp_path, files: dict[str, str]):
    site = tmp_path / "site"
    for name, text in files.items():
        path = site / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return site


def scan(site):
    return soc.scan_site(site, soc.load_allowlist(ALLOW))


def test_clean_site_passes(tmp_path):
    site = make_site(tmp_path, {"index.html": CLEAN_HTML, "app.js": CLEAN_JS,
                                "style.css": "body { background: url(img/bg.png); }"})
    assert scan(site) == []


@pytest.mark.parametrize(
    ("name", "text", "kind", "url"),
    [
        ("a.html", '<script src="https://cdn.example.com/lib.js"></script>',
         "<script src>", "https://cdn.example.com/lib.js"),
        ("b.html", '<link rel="stylesheet" href="//fonts.example.com/css">',
         "<link href>", "//fonts.example.com/css"),
        ("c.html", '<img srcset="a.png 1x, https://img.example.com/b.png 2x">',
         "<img srcset>", "https://img.example.com/b.png"),
        ("d.html", '<form action="https://collect.example.com/submit"></form>',
         "<form action>", "https://collect.example.com/submit"),
        ("e.html", '<div style="background:url(\'https://x.example.com/bg.png\')"></div>',
         "style attribute css url()", "https://x.example.com/bg.png"),
        ("f.html", "<style>@import 'https://x.example.com/a.css';</style>",
         "inline css @import", "https://x.example.com/a.css"),
        ("g.html", '<script>fetch("https://api.example.com/v1")</script>',
         "inline js fetch(", "https://api.example.com/v1"),
        ("h.css", "@import url(https://x.example.com/b.css);",
         "css @import", "https://x.example.com/b.css"),
        ("i.css", "@font-face { src: url('https://fonts.example.com/f.woff2'); }",
         "css url()", "https://fonts.example.com/f.woff2"),
        ("j.js", 'const m = await import("https://esm.example.com/m.js");',
         "js import(", "https://esm.example.com/m.js"),
        ("k.js", 'import { y } from "https://esm.example.com/y.js";',
         "js import from", "https://esm.example.com/y.js"),
        ("l.js", 'importScripts("https://cdn.example.com/w.js");',
         "js importScripts(", "https://cdn.example.com/w.js"),
        ("m.js", 'const x = new XMLHttpRequest();\nx.open("GET", "https://api.example.com/d");',
         "js XMLHttpRequest open(", "https://api.example.com/d"),
        ("n.js", "const w = new Worker(`//cdn.example.com/w.js`);",
         "js new Worker(", "//cdn.example.com/w.js"),
        ("o.js", 'img.src = "https://img.example.com/x.png";',
         "js url string", "https://img.example.com/x.png"),
        ("p.svg", '<svg xmlns="http://www.w3.org/2000/svg" '
                  'xmlns:xlink="http://www.w3.org/1999/xlink">'
                  '<image xlink:href="https://img.example.com/s.png"/></svg>',
         "<image xlink:href>", "https://img.example.com/s.png"),
        ("q.html", '<base href="https://other.example.com/">',
         "<base href>", "https://other.example.com/"),
        ("r.html", '<script type="importmap">{"imports": {"v": "https://esm.example.com/v"}}'
                   "</script>",
         "inline js url string", "https://esm.example.com/v"),
    ],
)
def test_planted_external_loads_are_caught(tmp_path, name, text, kind, url):
    site = make_site(tmp_path, {name: text})
    findings = scan(site)
    assert [(f.kind, f.url) for f in findings] == [(kind, url)]
    assert findings[0].path == f"site/{name}"


def test_line_numbers(tmp_path):
    site = make_site(tmp_path, {"index.html": "<html>\n<body>\n<script>\nlet a = 1;\n"
                                              'fetch("https://api.example.com/x");\n'
                                              "</script>\n</body>\n</html>\n"})
    (finding,) = scan(site)
    assert finding.line == 5


def test_anchor_links_are_allowed_but_ping_is_not(tmp_path):
    site = make_site(tmp_path, {"index.html":
                                '<a href="https://example.org/" ping="https://t.example.com/p">'
                                "x</a>"})
    assert [(f.kind, f.url) for f in scan(site)] == [("<a ping>", "https://t.example.com/p")]


def test_allowlist_controls_namespace_strings(tmp_path):
    site = make_site(tmp_path, {"a.js": 'document.createElementNS("http://www.w3.org/2000/svg",'
                                        ' "svg");'})
    assert scan(site) == []
    assert len(soc.scan_site(site, [])) == 1


def test_cli_exit_codes(tmp_path, capsys):
    assert soc.main([str(tmp_path / "site"), "--allow", str(ALLOW)]) == 0
    assert "nothing to check" in capsys.readouterr().out
    make_site(tmp_path, {"index.html": '<script src="https://cdn.example.com/x.js"></script>'})
    assert soc.main([str(tmp_path / "site"), "--allow", str(ALLOW)]) == 1
    assert "FAIL site/index.html:1" in capsys.readouterr().err
