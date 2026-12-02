---
title: "pig v0.2.0"
linkTitle: "v0.2.0"
date: 2025-02-14
description: "PGDG YUM repository changes, updated build prerequisites, and a correction to the DocumentDB catalog entry."
tags: [catalog, repo, build]
weight: 49
authors: [Vonng]
release_url: https://github.com/pgsty/pig/releases/tag/v0.2.0
---

## Extension catalog {#new-extensions}

The bundled catalog retained the 400 entries shipped in v0.1.4. The `documentdb_core` entry now records that it requires preloading. Six existing entries received new catalog IDs.

## Repositories and builds {#extension-updates}

- The PGDG YUM definitions dropped `pgdg12` and `pgdg12-nonfree`. The non-free repositories for PostgreSQL 13–16 now target x86_64 only.
- `pig ext build` updated the build dependencies for EL, Debian, and Ubuntu, logs the packages it installs, and dropped the `-y` / `--yes` option.

[Changes from v0.1.4 to v0.2.0](https://github.com/pgsty/pig/compare/v0.1.4...v0.2.0)

{{< release-card >}}
