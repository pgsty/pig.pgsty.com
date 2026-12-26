# PIG Documentation

This repository contains the bilingual website for **PIG** — *Postgres
Install Guide*, the PostgreSQL extension package manager by
[Pigsty](https://pigsty.io). It is built with
[Hugo](https://gohugo.io/) and the [OINK](https://github.com/pgsty/oink)
documentation theme, with English at `/` and Simplified Chinese at `/zh/`.

- Site: <https://pig.pgsty.com>
- Project: <https://github.com/pgsty/pig>
- Theme: <https://github.com/pgsty/oink>

## Layout

Documentation pages live at the **site root** — `/install/`, `/repo/`,
`/pg/` — with no `/docs/` path prefix. `/docs/` is only the
documentation overview page, and the sidebar tree is built from the top-level
pages by front-matter `weight`.

The current manual lives in `content/`. Hugo mounts it as the default edition, v1.15.
Earlier minor series from v1.0 onward live under `archive/vX.Y/`, sharing common
archived-home metadata in `archive/common/`. Each directory name supplies the menu
label, and installation examples, downloads, and catalog counts correspond to the
last published patch in that series. `archive/v1.0/` through `archive/v1.10/` contain
manuals reconstructed from the tagged commands and contemporary documentation, with
each reference linking to its sources and historical downloads listing the files from
the corresponding GitHub release. `archive/v1.11/` comes from
[the v1.11.0 documentation revision](https://github.com/pgsty/pig.pgsty.com/tree/038631f63197a0cc9953b8024d0e90b2089d4a85/content). The v1.12 archive comes from
[the v1.12.2 documentation revision](https://github.com/pgsty/pig.pgsty.com/tree/1dc8db1576bcdfc70f6aa6435adcf2ff13a01200/content). The v1.13 archive uses
[the v1.13.0 documentation revision](https://github.com/pgsty/pig.pgsty.com/tree/1b51e481ee3a8babbbc5e61029085fd2e86254c9/content). The v1.14 archive uses
[the v1.14.1 documentation revision](https://github.com/pgsty/pig.pgsty.com/tree/14984701086b835ab6366a6506b464ea18a20e0b/content).

The version menu switches between matching pages, such as `/zh/pg/` and `/v1.0/zh/pg/`.
If a command did not exist in that release, the menu opens its documentation overview
in the same language. Archive metadata and Hugo mounts are in `hugo.yaml`.
Blog posts, design records and release notes are shared across editions.

```text
content/
  _index.md            # landing page metadata (driven by data/home/<lang>.yaml)
  download.md          # /download/ — the release matrix page (layouts/download/landing.html)
  docs/_index.md       # /docs/ — documentation overview, listed in the sidebar root menu
  start.md             # /start/      weight 10
  intro.md             # /intro/      weight 20
  install.md           # /install/    weight 30
  _link_release.md     # sidebar entry pointing at /release/ (manual_link, not a page)
  _div_cmd.md          # sidebar group heading (sidebar_divider, not a page)
  cmd.md               # /cmd/        weight 100
  repo.md ext.md build.md sty.md inventory.md do.md pg.md pt.md pe.md pb.md pitr.md
  blog/                # /blog/ — all posts, newest first
    article/           # /article/ — topical bilingual articles and their bundled media
    design/            # /design/ and dated bilingual decision records
  release/             # /release/ and /release/pig-X.Y.Z/
  authors/vonng/       # /authors/vonng/ — an author profile (the `authors` taxonomy term)
archive/
  common/              # shared archived-home metadata for v1.0–v1.14
  v1.0/ .. v1.14/      # bilingual archived manuals mounted by minor series
data/
  home/{en,zh}.yaml    # OINK native homepage sections
  footer/{en,zh}.yaml  # shared fat footer
```

Blog URLs drop the `blog` prefix: `permalinks.page` and
`permalinks.section` in `hugo.yaml` use `:sections[1:]`, so
`content/blog/design/agent-native-cli.md` publishes at
`/design/agent-native-cli/`. A new blog subsection is a new top-level prefix with
no config change. Only `content/blog/_index.md` pins its own
`url: /blog/`, because slicing its single section would resolve to `/`.

Release notes are one dated post per version under
`content/release/`. Adding a release means adding a
`pig-X.Y.Z.md` / `.zh.md` pair with `weight` ascending from the newest.

Design records are dated bilingual posts under `content/blog/design/`. Their historical
`date` is the evidence-backed decision date; `lastmod` records the latest editorial or status
review. They explain why a contract exists and link back to the current reference page.

Topical articles live as bilingual leaf bundles under `content/blog/article/`. The bundles keep each
article's featured image and inline media beside `index.md` / `index.zh.md`. Republished historical
articles retain their original date and contemporary figures, carry an archive note linking the
source, and point readers to current PIG documentation and the live extension catalog.

Each page ships as an English `.md` plus a Chinese `.zh.md`. Two sections
stay out of the docs sidebar tree via `toc_root: true` — `docs/` and
`blog/` — because the sidebar root menu already lists them.

## Taxonomy

Three taxonomies are declared in `hugo.yaml`: `categories`, `tags`, and OINK
1.5.0's `authors`.

- **categories** name the kind of page, and they are localized. Only
  documentation carries them, using the Diátaxis four — `Tutorial` / `Task` /
  `Concept` / `Reference` (`教程` / `任务` / `概念` / `参考`). Release notes and
  design records carry no category: their sections already identify the page kind.
- **tags** name the pig subsystem a page is about, from one closed vocabulary
  shared by documentation and release notes, in English on both language
  trees: `repo`, `ext`, `postgres`, `patroni`, `pgbackrest`, `pitr`, `sty`,
  `build`, `inventory`, `catalog`, `cli`, `install`. That shared vocabulary is
  the point — `/tags/repo/` lists the `pig repo` reference page next to every
  release that touched repository handling. Cap a page at four.
- **authors** is a taxonomy, not a string. A post declares `authors: [Vonng]`;
  the profile is the term page at `content/authors/vonng/_index.md`, whose
  title is the display name, description the one-line bio, body the long one,
  and bundled `featured-avatar.png` the portrait. The pre-0.6 `author:` string
  is not used here.

Blog indexes publish as OINK's default row list. `params.ui.blog_index_toggle`
puts a control in the index toolbar so a reader can cycle any of them through
list, cards, and table.

## Design records

`/design/` is the canonical rationale and decision-history surface. Current syntax remains in
the root documentation pages, delivery timing remains in `/release/`, and implementation evidence
links to fixed source commits. A design record uses the same explicit heading anchors in English
and Chinese: `decision`, `context`, `alternatives`, `contract`, `impact`, `verification`, and
`status`.

Do not publish raw planning prompts, local absolute paths, temporary review transcripts, secrets,
or unverified completion claims. `bin/check_design.py` enforces pairing, front matter, tag vocabulary,
anchor parity, visible decision metadata, source evidence, and the main publication-safety rules.

Each release note is written in OINK's native release forms rather than by
hand:

- `release_url` in front matter is the one release fact. Everything else — the
  owner, the project, the tag, the source archive URLs — is parsed out of it,
  and the date is the page's own.
- `{{< release-card >}}` closes the post with the tag, the date, and links to
  the release, both source archives, and the repository. It sits at the *end*
  because blog list rows summarise from `.Plain`, and a card at the top would
  become the summary.
- A ```` ```checksums ```` fence turns `sha256sum` / `md5sum` output into the
  asset table: one row per file with a download link, OS and architecture
  badges, the algorithm (detected from the hex length), a truncated hash with
  a copy button, and a copy-all control. The base URL comes from
  `release_url`, so the filenames in the fence are the only thing to paste.
  Print, Markdown, and RSS output fall back to the plain listing.

## Comments and analytics

Google Analytics 4 (`services.googleAnalytics.id`) and giscus comments
(`params.comments`) are both configured in `hugo.yaml`. Analytics is injected
in production builds only. Comments render at the end of ordinary documentation
and blog pages; the landing page and the download page are standalone
templates with no page-end block, so they carry neither. Discussions live in
the site repository (`pgsty/pig.pgsty.com`), not the product repository, so
that user questions filed against `pgsty/pig` stay separate from page comments.

## Theme boundary

The pinned OINK module owns the documentation and blog layouts, navigation shell, search, table
of contents, blocks and shortcodes, styles, scripts, fonts, and third-party
runtimes. The site pins the OINK Hugo Module in `go.mod`. The [Hugo 0.173 compatibility fix](https://github.com/pgsty/oink/commit/b11c41030838179b9103fae41b63098b49fe91d3) is required for repository and directory links.

The home page uses OINK's native data-driven landing sections (`data/home/en.yaml`
and `data/home/zh.yaml`), while the download page keeps its release-matrix layout inside
the theme shell: OINK supplies `<head>`, the navbar, the fat footer, the search box and
command palette, fonts, and the script bundle. Documentation uses the search metadata,
sidebar icon policy, content primitives, and assistant page actions. The blog root provides
`pig.webp` as its fallback featured image. Release and Design replace that fallback with
`pig-release.webp` and `pig-design.webp` on both the section page and its descendant cascade,
so an article's own featured resource or explicit `images` value can still take precedence.

The local layout surface is intentionally small:

- `data/home/<lang>.yaml` and `static/img/pig-hero-*.svg` drive the native OINK
  home page, styled via `assets/css/project.css`.
- `layouts/download/landing.html` is the bespoke download page body (`{{ define "main" }}`
  inside OINK's landing shell), paired with `static/css/download.css` and
  `static/js/download.js` loaded only on `.Type == "download"` via
  `layouts/_partials/hooks/head-end.html` and `body-end.html`.
- `layouts/_partials/version-banner.html` suppresses the top snapshot notice on
  archived manuals, while each edition's `docs/_index*.md` and sidebar root link
  explicitly display `PIG vX.Y`.
- `data/footer/<lang>.yaml` drives OINK's fat footer, and the copyright line
  comes from each language's `params.copyright.authors` (rendered as Markdown).
  ICP filings, if ever needed, belong in `params.footer_center_info`.
- The home page cascade targets `kind: '{page,section}'` on purpose. Taxonomy
  and term pages are descendants of home too, and colouring them `type: docs`
  would route them to OINK's `docs/list.html` instead of the term layout that
  renders the author profile and the blog rows.
- `layouts/index.md` and `layouts/index.llms.txt` index PIG's intentionally
  root-level documents; the generic OINK indexes assume documents live below
  `/docs/`.
- `params.ui.docs_sidebar_root: home` keeps root-level documentation rooted at
  `Site.Home`; `/docs/` remains an overview rather than a content container.
- OINK renders the `sidebar_divider` grouping row; the project stylesheet only
  applies PIG's visual treatment to that theme-owned semantic row.
- the favicon, robots, and math render-hook files contain site policy rather
  than theme chrome.

Do not copy OINK layouts, blocks, or assets into this repository for ordinary
customization. Prefer OINK configuration and upstream generic theme changes;
keep local overrides limited to PIG-specific behavior.

## Local development

Use standard Hugo with native content versioning (tested with 0.173.1), the Go version in `go.mod`, and Git.
OINK vendors its runtime assets.

Debug against the latest sibling OINK checkout with an inline Hugo Module
replacement (no Go workspace file is created):

```bash
make d
```

Serve or build with the theme version pinned in `go.mod` using:

```bash
make s
make b
```

Run module verification, the production build, Markdown
hygiene checks, and internal-link validation with:

```bash
make c
```

The corresponding long targets are `debug`, `serve`, `build`, and `check`;
`make dev` uses the sibling OINK checkout while `make serve` retains the pinned-theme preview. Preview targets let Hugo choose an
available port unless `PORT` is set explicitly.

The production build also publishes Markdown copies for pages and sections,
printable section bundles under `/_print/`, bilingual `llms.txt` indexes, and
language-local search indexes consumed by the shared OINK command palette.

## Writing conventions

- Every page ships as an English `.md` / Chinese `.zh.md` pair with
  aligned content.
- Do not set `url:` in front matter — the file path already produces the
  intended URL. Chinese pages get the `/zh/` prefix automatically.
- In-site links are written as absolute paths: `/install/` in English pages,
  `/zh/install/` in Chinese pages.
- Links into the rest of the Pigsty manual are absolute and language-specific:
  `https://pigsty.io/...` for English and `https://pigsty.cc/...` for
  Chinese.
- Command transcripts are real executions against the current `pig` binary;
  do not invent output.
- Version numbers come from site params, not prose:
  `{{< param version >}}` selects the published PIG binaries,
  `{{< param source_version >}}` identifies the current manual's source version,
  `{{< param pigsty_version >}}` is the embedded Pigsty version, and
  `{{< param pgext_count >}}` is the catalog entry count, including SQL utilities and retained records. Keep them in
  sync with `internal/config/config.go` in the `pig` repository.

## License

The website content in this repository is licensed under the
[Creative Commons Attribution 4.0 International License](LICENSE) (CC BY 4.0).
