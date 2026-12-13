---
title: "Introduction"
linkTitle: "Introduction"
description: "Why PIG exists, how it turns an extension name into the right package, what else it does, and which platforms it supports"
search_keywords: [overview, architecture, scope, package boundary]
search_boost: 1.25
weight: 20
icon: fas fa-lightbulb
categories: [Concept]
tags: [catalog, ext]
---

PIG is a package manager for PostgreSQL extensions. Name an extension and PIG finds its package for your Linux distribution, CPU architecture and PostgreSQL major version.

## Why PIG {#why-pig}

Extensions are what make PostgreSQL a vector database, a time-series store, or a GIS engine. Getting
them onto a server is harder than it should be:

- **They are scattered.** PGDG packages the popular ones. The rest live in vendor repositories,
  on GitHub as source code, or nowhere.
- **Package names change with the platform.** pgvector for PostgreSQL 18 is `pgvector_18` on
  Rocky Linux and `postgresql-18-pgvector` on Ubuntu, and one package may contain several
  extensions.
- **Availability varies.** An extension may exist for PostgreSQL 17 but not 18, or for x86_64
  but not ARM. You often find out when the install fails.
- **Installing is not enabling.** Some extensions must be preloaded through
  `shared_preload_libraries` and need a restart before `CREATE EXTENSION` works.

The 626 entries in the [embedded catalog](/ext/) record package names, PostgreSQL versions and runtime requirements. The packages come from PGDG and the Pigsty repositories.

## How package installation works {#how-package-installation-works}

```bash
sudo pig install vector -v 18
```

1. PIG looks up `vector` in the catalog and resolves it to `pgvector_18` on EL or
   `postgresql-18-pgvector` on Debian and Ubuntu.
2. It hands that name to `dnf` or `apt-get`, which resolves dependencies and installs the files.
3. You enable the extension in each database that needs it:

   ```sql
   CREATE EXTENSION vector;
   ```

Run `pig ext info NAME` before installing an unfamiliar extension: it tells you whether the
extension needs preloading, which other extensions it depends on, and which package provides it. [Extension reference](/ext/).

PIG is not a runtime dependency. It installs ordinary RPM and DEB packages, so PostgreSQL and its
extensions keep working if you remove PIG, and you can use the
[Pigsty repositories](https://pigsty.io/docs/repo/pgsql/) with plain `apt` or `dnf` instead.

## What else it does {#what-you-can-do}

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

## Linux compatibility {#linux-compatibility}

The published package matrix covers PostgreSQL 14–18 on x86_64 and aarch64. Individual extension packages can have narrower coverage.

| OS code | Distribution | Release |
|:---|:---|:---|
| `el8` | RHEL / Rocky Linux / AlmaLinux | 8 |
| `el9` | RHEL / Rocky Linux / AlmaLinux | 9 |
| `el10` | RHEL / Rocky Linux / AlmaLinux | 10 |
| `d12` | Debian | 12 |
| `d13` | Debian | 13 |
| `u22` | Ubuntu | 22.04 LTS |
| `u24` | Ubuntu | 24.04 LTS |
| `u26` | Ubuntu | 26.04 LTS |
{.full-width}

When PIG cannot detect an installed PostgreSQL and you omit `-v`, package installation falls back to PostgreSQL 18. Specify `-v 18` to select that major explicitly.

PostgreSQL 19 is an explicit beta target in this release. Use PostgreSQL 18 for the normal installation examples.

```bash
pig ext avail vector
```

The matrix shows which package versions are listed for each PostgreSQL major and platform. Use `pig ext info vector` to look up the RPM and DEB package names.

The release also provides macOS binaries for catalog queries. See [Installation](/install/).

## Choose a workflow {#choose-a-workflow}

- Add an extension to an existing host using the [getting started guide](/start/).
- Download packages with `pig ext import` and index them with `pig repo create` for an [offline repository](/repo/).
- Prepare an extension build host using [`pig build`](/build/).
- Install and configure Pigsty with [`pig sty`](/sty/).

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/intro.md)
