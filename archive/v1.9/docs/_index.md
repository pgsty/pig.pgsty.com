---
title: "PIG v1.9 Documentation"
linkTitle: "Docs"
description: "Install PIG, choose a supported platform, and find a command for PostgreSQL 14–18."
search_keywords: [pig, PostgreSQL, extension, package manager, CLI]
search_boost: 1.5
weight: 1
type: docs
icon: fa-solid fa-book
# 根下拉已经把「文档」列为当前文档集，树里不必再出现一次。
toc_root: true
---

PIG resolves PostgreSQL extension names to RPM and DEB packages. This release ships a catalog of 600 entries. Use the package for your Linux distribution and CPU architecture, then select the PostgreSQL major version on the target host. The companion Pigsty release is 4.5.0.

## Try it {#install-postgresql-and-extensions}

[Install PIG v1.9.0](/install/) on a [supported Linux host](/intro/#linux-compatibility). Search the embedded catalog as your regular user.

```bash
pig ext list pg_duckdb
```

The matching row identifies `pg_duckdb` 1.1.1 in the OLAP category. To install PostgreSQL and an extension, configure repositories as root or with `sudo`.

```bash
sudo pig repo add pgsql -u
sudo pig install -v 18 pg18 vector
```

The first command adds PGDG and Pigsty repositories and refreshes the package index. The second installs PostgreSQL 18 and pgvector on a host for which those repositories provide packages. Enable `vector` in the database that will use it.

## Start here {#start-here}

- [Introduction](/intro/) covers platform compatibility and how PIG selects packages.
- [Getting started](/start/) walks through the first installation.
- [Installation](/install/) lists downloads for this release.
- [Command overview](/cmd/) lists entry points and global options.
{.cards}

## Command reference {#command-reference}

| Task | Command |
|:---|:---|
| Configure package repositories | [`pig repo`](/repo/) |
| Find and install PostgreSQL extensions | [`pig ext`](/ext/) |
| Prepare a build host and build extension packages | [`pig build`](/build/) |
| Initialize, start and connect to a local instance | [`pig pg`](/pg/) |
| Operate a Patroni cluster | [`pig pt`](/pt/) |
| Create backups and restore backup files | [`pig pb`](/pb/) |
| Orchestrate recovery of a PostgreSQL instance | [`pig pitr`](/pitr/) |
| Inspect pg_exporter | [`pig pe`](/pe/) |
| Install and configure Pigsty | [`pig sty`](/sty/) |
| Read and edit a Pigsty inventory | [`pig inventory`](/inventory/) |
| Run Pigsty administration playbooks | [`pig do`](/do/) |
| Collect host and database context | [`pig context`](/cmd/) |
{.wide .expand}

## Find more information {#find-more-information}

Use `pig help ext` for built-in help. The [release record](https://github.com/pgsty/pig/releases/tag/v1.9.0) includes the published packages. The [design records](https://pig.pgsty.com/design/) explain decisions across releases.

Press {{< kbd "Ctrl" "K" >}} ({{< kbd "⌘" "K" >}} on macOS) to search this edition.

PIG is the package manager for [Pigsty](https://pigsty.io/), a PostgreSQL distribution with high availability, monitoring and backups. PIG is released under [Apache 2.0](https://github.com/pgsty/pig/blob/9eb5488847ea34827a74c9f8bb7b2dd3778f5190/LICENSE). Report problems using [GitHub Issues](https://github.com/pgsty/pig/issues).

---

[PIG v1.9.0](https://github.com/pgsty/pig/tree/9eb5488847ea34827a74c9f8bb7b2dd3778f5190) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/c2d435e7568a20f80bb02bad9d8c3ac99c8a428e/content/docs/_index.md)
