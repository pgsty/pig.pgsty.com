#!/usr/bin/env python3
"""Validate rendered PIG routes, assets, fragments, and canonical targets.

Run this after Hugo has built the site. External hosts are deliberately not
requested: this gate proves the site's own link contract without making a local
build depend on third-party availability.
"""

from __future__ import annotations

import argparse
import collections
import html.parser
import pathlib
import re
import sys
import urllib.parse


SITE_HOSTS = {"pig.pgsty.com", "www.pig.pgsty.com"}
LINK_ATTRIBUTES = {"href", "src"}
SKIP_SCHEMES = {"data", "javascript", "mailto", "tel", "blob"}
MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[[^\]\n]+\]\(([^)\s]+)(?:\s+[^)]*)?\)")
ROOT_DOC_SLUGS = (
    "start",
    "intro",
    "install",
    "cmd",
    "repo",
    "ext",
    "build",
    "sty",
    "ops",
    "inventory",
    "do",
    "pg",
    "pt",
    "pe",
    "pb",
    "pitr",
)
SITE_DIR = pathlib.Path(__file__).resolve().parents[1]
ARCHIVE_HOMES = {
    f"/{archive.name}/{lang}": f"/{archive.name}/{lang}docs/"
    for archive in (SITE_DIR / "archive").glob("v[0-9]*.[0-9]*") if archive.is_dir()
    for lang in ("", "zh/")
}
MANUAL_ROOTS = ("/", "/zh/", *ARCHIVE_HOMES)
# The Inventory command first shipped in v1.6.
UNAVAILABLE_ROUTES = {f"/v1.{minor}/{lang}inventory/" for minor in range(6) for lang in ("", "zh/")}
# The module command reference first shipped in v1.14.
UNAVAILABLE_ROUTES.update(f"/v1.{minor}/{lang}ops/" for minor in range(14) for lang in ("", "zh/"))
REFERENCE_ROUTES = {f"{root}{slug}/" for root in MANUAL_ROOTS for slug in ROOT_DOC_SLUGS} - UNAVAILABLE_ROUTES
REQUIRED_ROUTES = {
    *(root + page for root in MANUAL_ROOTS for page in ("", "docs/", "download/")),
    *REFERENCE_ROUTES,
    *(f"{root}{slug}/" for root in ("/", "/zh/") for slug in ("blog", "design", "release")),
}
FORBIDDEN_ROUTE_PREFIXES = (
    "/blog/release/",
    "/zh/blog/release/",
    "/blog/design/",
    "/zh/blog/design/",
)
REQUIRED_OUTPUTS = {
    *(root[1:] + name for root in MANUAL_ROOTS for name in ("index.md", "llms.txt", "docs/index.md")),
    *(f"{route[1:]}index.md" for route in REFERENCE_ROUTES),
    "design/index.md",
    "release/index.md",
    "zh/design/index.md",
    "zh/release/index.md",
}


class DocumentParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.redirect_target: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): value for key, value in attrs if value is not None}
        if tag == "meta" and attributes.get("http-equiv", "").lower() == "refresh":
            match = re.search(r"(?:^|;)\s*url\s*=\s*(.+)\s*$", attributes.get("content", ""), re.I)
            if match:
                self.redirect_target = match.group(1).strip(" \"'")
        for key, value in attrs:
            if value is None:
                continue
            if key == "id" or (tag == "a" and key == "name"):
                self.ids.add(value)
            if key in LINK_ATTRIBUTES:
                self.links.append(value.strip())


def parse_document(path: pathlib.Path) -> DocumentParser:
    parser = DocumentParser()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    return parser


def route_for_file(public: pathlib.Path, path: pathlib.Path) -> str:
    relative = path.relative_to(public).as_posix()
    if relative == "index.html":
        return "/"
    if relative.endswith("/index.html"):
        return "/" + relative[: -len("index.html")]
    return "/" + relative


def target_candidates(public: pathlib.Path, route: str) -> list[pathlib.Path]:
    route = urllib.parse.unquote(route)
    relative = route.lstrip("/")
    direct = public / relative
    candidates = [direct]
    if route.endswith("/") or direct.suffix == "":
        candidates.append(direct / "index.html")
    if direct.suffix == "":
        candidates.append(public / f"{relative}.html")
    return candidates


def resolve_internal_url(source_route: str, raw_url: str) -> tuple[str, str] | None:
    if not raw_url or raw_url == "#":
        return None
    parsed = urllib.parse.urlsplit(raw_url)
    if parsed.scheme.lower() in SKIP_SCHEMES:
        return None
    if parsed.netloc and parsed.hostname not in SITE_HOSTS:
        return None
    if parsed.scheme and parsed.scheme not in {"http", "https"}:
        return None

    base = f"https://pig.pgsty.com{source_route}"
    absolute = urllib.parse.urlsplit(urllib.parse.urljoin(base, raw_url))
    if absolute.hostname and absolute.hostname not in SITE_HOSTS:
        return None
    return absolute.path or "/", urllib.parse.unquote(absolute.fragment)


def rendered_markdown_links(path: pathlib.Path) -> list[str]:
    source = path.read_text(encoding="utf-8", errors="replace")
    return [match.group(1) for match in MARKDOWN_LINK_RE.finditer(source)]


def main() -> int:
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument("public", nargs="?", default="public", type=pathlib.Path)
    args = argument_parser.parse_args()
    public = args.public.resolve()
    if not public.is_dir():
        argument_parser.error(f"rendered site directory does not exist: {public}")

    html_files = sorted(public.rglob("*.html"))
    documents: dict[pathlib.Path, DocumentParser] = {
        path.resolve(): parse_document(path) for path in html_files
    }

    failures: dict[str, list[str]] = collections.defaultdict(list)
    rendered_routes = {route_for_file(public, path) for path in html_files}
    for route in sorted(REQUIRED_ROUTES - rendered_routes):
        failures[f"missing required route {route}"].append("site contract")
    for route in sorted(UNAVAILABLE_ROUTES & rendered_routes):
        failures[f"command unavailable in this release at {route}"].append("site contract")
    for route, overview in ARCHIVE_HOMES.items():
        home = documents.get((public / route.lstrip("/") / "index.html").resolve())
        if home and home.redirect_target != overview:
            failures[f"archive home {route} must open {overview}"].append("site contract")
    nested_doc_routes = {f"{root}docs/{slug}/" for root in MANUAL_ROOTS for slug in ROOT_DOC_SLUGS}
    for route in sorted(rendered_routes):
        if route in nested_doc_routes:
            failures[f"forbidden /docs/ document route {route}"].append("site contract")
        if route.startswith(FORBIDDEN_ROUTE_PREFIXES):
            failures[f"forbidden /blog/ release route {route}"].append("site contract")

    for relative in sorted(REQUIRED_OUTPUTS):
        if not (public / relative).is_file():
            failures[f"missing generated output /{relative}"].append("output contract")

    checked = 0
    for source_path, document in documents.items():
        source_route = route_for_file(public, source_path)
        for raw_url in document.links:
            target = resolve_internal_url(source_route, raw_url)
            if target is None:
                continue
            checked += 1
            route, fragment = target
            candidates = target_candidates(public, route)
            existing = next((candidate.resolve() for candidate in candidates if candidate.is_file()), None)
            if existing is None:
                failures[f"missing target {route}"].append(source_route)
                continue
            if existing.suffix.lower() == ".html":
                target_document = documents.get(existing)
                if target_document is None:
                    target_document = parse_document(existing)
                    documents[existing] = target_document
                if target_document.redirect_target:
                    if not fragment and ARCHIVE_HOMES.get(route) == target_document.redirect_target:
                        continue
                    failures[
                        f"non-canonical redirect target {route} -> {target_document.redirect_target}"
                    ].append(source_route)
                    continue
            if fragment and existing.suffix.lower() == ".html":
                if fragment not in target_document.ids:
                    failures[f"missing fragment {route}#{fragment}"].append(source_route)

    markdown_files = sorted(public.rglob("*.md"))
    markdown_files.extend(sorted(public.rglob("llms.txt")))
    markdown_checked = 0
    for source_path in markdown_files:
        source_route = "/" + source_path.relative_to(public).as_posix()
        for raw_url in rendered_markdown_links(source_path):
            target = resolve_internal_url(source_route, raw_url)
            if target is None:
                continue
            markdown_checked += 1
            route, _ = target
            candidates = target_candidates(public, route)
            if not any(candidate.is_file() for candidate in candidates):
                failures[f"missing generated-content target {route}"].append(source_route)

    if failures:
        print(f"internal link check failed: {len(failures)} distinct target errors", file=sys.stderr)
        for problem, sources in sorted(failures.items()):
            unique_sources = sorted(set(sources))
            sample = ", ".join(unique_sources[:5])
            remainder = len(unique_sources) - 5
            if remainder > 0:
                sample += f", and {remainder} more"
            print(f"- {problem} <- {sample}", file=sys.stderr)
        return 1

    print(
        "site link check passed: "
        f"{checked} HTML and {markdown_checked} Markdown/LLMS internal references "
        f"across {len(html_files)} HTML and {len(markdown_files)} generated text files"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
