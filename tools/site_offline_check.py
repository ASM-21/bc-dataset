"""Fail if the static site in site/ loads anything from another origin.

A suite site loads data, scripts, styles, fonts and images only from its own
origin (CLAUDE.md section 2). This scans site/ for:

  HTML and SVG  src, srcset, poster, background, object data, form action,
                formaction, ping, manifest, base href, link href (except
                rel=canonical, alternate, author, license or me), href and
                xlink:href on other non-anchor elements, inline style and
                inline script
  CSS           @import and url()
  JS            every string literal holding an absolute or protocol-relative
                URL; the finding names the call when it is fetch(, import(,
                import ... from, importScripts(, XMLHttpRequest .open(,
                new Worker(, new WebSocket(, new EventSource( or sendBeacon(

Plain <a href> and <area href> links to other sites are navigation, not
loads, and are allowed. Namespace URIs such as the SVG namespace and other
known-safe prefixes go in tools/site_offline_allow.txt, one URL prefix per
line ("#" starts a comment).

Limit: the JS scan is lexical. A URL built at run time from pieces is not
seen, and a regular expression literal that contains a quote can confuse it.

Examples:
  python tools/site_offline_check.py
  python tools/site_offline_check.py site --allow tools/site_offline_allow.txt

Exit codes: 0 no external loads (or no site/ folder), 1 external loads found.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML_SUFFIXES = {".html", ".htm", ".svg"}
JS_SUFFIXES = {".js", ".mjs", ".cjs"}
CSS_SUFFIXES = {".css"}
EXEMPT_LINK_RELS = {"canonical", "alternate", "author", "license", "me"}
URL_ATTRS = {"src", "poster", "background", "manifest", "formaction", "ping"}
NON_EXEC_SCRIPT_TYPES = {"application/ld+json", "application/json"}
_SCHEME_RE = re.compile(r"^([a-z][a-z0-9+.-]*):", re.I)
_EXTERNAL_SCHEMES = {"http", "https", "ws", "wss", "ftp"}


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str
    url: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.kind}: {self.url}"


def is_external(url: str) -> bool:
    u = url.strip()
    if u.startswith("//") or u.startswith("\\\\"):
        return True
    m = _SCHEME_RE.match(u)
    return bool(m and m.group(1).lower() in _EXTERNAL_SCHEMES)


def load_allowlist(path: Path | None) -> list[str]:
    if path is None or not path.is_file():
        return []
    prefixes = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            prefixes.append(line.split()[0])  # text after the URL is a comment
    return prefixes


# ---- CSS -------------------------------------------------------------------

_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
_CSS_IMPORT_RE = re.compile(r"@import\s+(?:url\(\s*)?([\"']?)([^\"')\s;]+)\1", re.I)
_CSS_URL_RE = re.compile(r"url\(\s*([\"']?)(.*?)\1\s*\)", re.I | re.S)


def scan_css(text: str) -> list[tuple[int, str, str]]:
    clean = _CSS_COMMENT_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    found = []
    import_spans = []
    for m in _CSS_IMPORT_RE.finditer(clean):
        import_spans.append(m.span())
        found.append((clean.count("\n", 0, m.start()), "css @import", m.group(2)))
    for m in _CSS_URL_RE.finditer(clean):
        if any(start <= m.start() < end for start, end in import_spans):
            continue  # already reported as @import
        found.append((clean.count("\n", 0, m.start()), "css url()", m.group(2).strip()))
    return [(line, kind, url) for line, kind, url in found if is_external(url)]


# ---- JS --------------------------------------------------------------------

_JS_CONTEXTS = [
    (re.compile(r"\bfetch\s*\(\s*$"), "fetch("),
    (re.compile(r"\bimport\s*\(\s*$"), "import("),
    (re.compile(r"\bfrom\s*$|^\s*import\s*$|[;}\n]\s*import\s*$"), "import from"),
    (re.compile(r"\bimportScripts\s*\((?:[^)]*,)?\s*$"), "importScripts("),
    (re.compile(r"\.open\s*\(\s*[\"'`][A-Za-z]+[\"'`]\s*,\s*$"), "XMLHttpRequest open("),
    (re.compile(r"\bnew\s+(?:Shared)?Worker\s*\(\s*$"), "new Worker("),
    (re.compile(r"\bnew\s+WebSocket\s*\(\s*$"), "new WebSocket("),
    (re.compile(r"\bnew\s+EventSource\s*\(\s*$"), "new EventSource("),
    (re.compile(r"\bsendBeacon\s*\(\s*$"), "sendBeacon("),
]


def js_strings(text: str) -> list[tuple[int, str, str]]:
    """Return (offset, string value, code before it) for each string literal.

    Skips // and /* */ comments. Template literals are returned raw.
    """
    out = []
    i, n = 0, len(text)
    code_start = 0
    code_parts: list[str] = []
    while i < n:
        c = text[i]
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            code_parts.append(text[code_start:i])
            j = text.find("\n", i)
            i = n if j == -1 else j
            code_start = i
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            code_parts.append(text[code_start:i])
            j = text.find("*/", i + 2)
            i = n if j == -1 else j + 2
            code_start = i
            continue
        if c in "\"'`":
            code_parts.append(text[code_start:i])
            start = i
            i += 1
            buf = []
            while i < n and text[i] != c:
                if text[i] == "\\" and i + 1 < n:
                    buf.append(text[i + 1])
                    i += 2
                    continue
                if text[i] == "\n" and c != "`":
                    break
                buf.append(text[i])
                i += 1
            i += 1
            code_start = i
            before = "".join(code_parts)[-200:]
            out.append((start, "".join(buf), before))
            code_parts = [before, text[start:i]]  # keep the raw literal as context
            continue
        i += 1
    return out


def scan_js(text: str) -> list[tuple[int, str, str]]:
    found = []
    for offset, value, before in js_strings(text):
        candidate = value.strip()
        if not is_external(candidate):
            continue
        kind = "js url string"
        for pattern, label in _JS_CONTEXTS:
            if pattern.search(before):
                kind = f"js {label}"
                break
        found.append((text.count("\n", 0, offset), kind, candidate))
    return found


# ---- HTML ------------------------------------------------------------------


class _HTMLScanner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[tuple[int, str, str]] = []
        self._raw: str | None = None  # "script" or "style" while inside one

    def _add(self, line: int, kind: str, url: str) -> None:
        if is_external(url):
            self.found.append((line - 1, kind, url.strip()))

    def handle_starttag(self, tag, attrs):
        self._check_tag(tag, attrs)
        values = {k.lower(): (v or "") for k, v in attrs}
        if tag == "script":
            kind = values.get("type", "").strip().lower()
            self._raw = None if kind in NON_EXEC_SCRIPT_TYPES else "script"
        elif tag == "style":
            self._raw = "style"

    def handle_startendtag(self, tag, attrs):
        self._check_tag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._raw = None

    def handle_data(self, data):
        if self._raw is None:
            return
        line = self.getpos()[0]
        scan = scan_js if self._raw == "script" else scan_css
        for offset, kind, url in scan(data):
            self.found.append((line - 1 + offset, f"inline {kind}", url))

    def _check_tag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line = self.getpos()[0]
        tag = tag.lower()
        values = {k.lower(): (v or "") for k, v in attrs}
        rels = set(values.get("rel", "").lower().split())
        for name, value in ((k.lower(), v or "") for k, v in attrs):
            if name.startswith("xmlns"):
                continue
            if name in URL_ATTRS:
                for url in value.split() if name == "ping" else [value]:
                    self._add(line, f"<{tag} {name}>", url)
            elif name in ("srcset", "imagesrcset"):
                for candidate in value.split(","):
                    parts = candidate.split()
                    if parts:
                        self._add(line, f"<{tag} {name}>", parts[0])
            elif name == "data" and tag == "object":
                self._add(line, "<object data>", value)
            elif name == "action" and tag == "form":
                self._add(line, "<form action>", value)
            elif name in ("href", "xlink:href"):
                if tag in ("a", "area"):
                    continue
                if tag == "link" and rels and rels <= EXEMPT_LINK_RELS:
                    continue
                self._add(line, f"<{tag} {name}>", value)
            elif name == "style":
                for offset, kind, url in scan_css(value):
                    self.found.append((line - 1 + offset, f"style attribute {kind}", url))


def scan_html(text: str) -> list[tuple[int, str, str]]:
    parser = _HTMLScanner()
    parser.feed(text)
    parser.close()
    return parser.found


# ---- driver ----------------------------------------------------------------


def scan_file(path: Path) -> list[tuple[int, str, str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    suffix = path.suffix.lower()
    if suffix in HTML_SUFFIXES:
        return scan_html(text)
    if suffix in JS_SUFFIXES:
        return scan_js(text)
    if suffix in CSS_SUFFIXES:
        return scan_css(text)
    return []


def scan_site(site_dir: Path, allow: list[str], root: Path | None = None) -> list[Finding]:
    findings = []
    base = root or site_dir.parent
    for path in sorted(p for p in site_dir.rglob("*") if p.is_file()):
        for line0, kind, url in scan_file(path):
            if any(url.startswith(prefix) for prefix in allow):
                continue
            try:
                shown = path.relative_to(base).as_posix()
            except ValueError:
                shown = str(path)
            findings.append(Finding(shown, line0 + 1, kind, url))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fail if site/ loads scripts, styles, data or media from another origin.",
        epilog=(
            "examples:\n"
            "  python tools/site_offline_check.py\n"
            "  python tools/site_offline_check.py site --allow tools/site_offline_allow.txt\n"
            "exit codes: 0 clean or no site/ folder, 1 external loads found"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("site", nargs="?", type=Path, default=ROOT / "site")
    parser.add_argument("--allow", type=Path, default=ROOT / "tools" / "site_offline_allow.txt")
    args = parser.parse_args(argv)
    if not args.site.is_dir():
        print(f"note: no {args.site.name}/ folder; nothing to check")
        return 0
    findings = scan_site(args.site, load_allowlist(args.allow))
    if findings:
        for finding in findings:
            print(f"FAIL {finding}", file=sys.stderr)
        print(f"site_offline_check: {len(findings)} external load(s). What to do: vendor the "
              "file into site/ and use a relative path, or, for a namespace URI that is never "
              "fetched, add its prefix to tools/site_offline_allow.txt.", file=sys.stderr)
        return 1
    print("site_offline_check: ok (no external loads)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
