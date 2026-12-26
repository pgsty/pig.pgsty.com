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

PIG is a package manager for PostgreSQL extensions, and a command-line toolbox for running
PostgreSQL on Linux. You name an extension; PIG finds the right package for your distribution,
CPU architecture, and PostgreSQL version, and installs it with `apt` or `dnf`.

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

The current catalog lists [{{< param pgext_count >}} entries](/ext/#catalog-count). It
records, for each extension, the package name on every supported platform, the PostgreSQL versions
it is built for, and what it needs at runtime. The packages themselves come from PGDG and from the
Pigsty repositories, which build the extensions PGDG lacks for the same set of platforms.

## How package installation works {#how-package-installation-works}

```bash
sudo pig install vector -v 18
```

1. PIG looks up `vector` in the catalog and resolves it to `pgvector_18` on EL or
   `postgresql-18-pgvector` on Debian and Ubuntu.
2. It hands that name to `dnf` or `apt`, which resolves dependencies and installs the files.
3. You enable the extension in each database that needs it:

   ```sql
   CREATE EXTENSION vector;
   ```

Run `pig ext info NAME` before installing an unfamiliar extension: it tells you whether the
extension needs preloading, which other extensions it depends on, and which package provides it.
[Package and database operations](/ext/#package-layer-vs-database-layer) explains how upgrades
and removal split between the two layers.

PIG is not a runtime dependency. It installs ordinary RPM and DEB packages, so PostgreSQL and its
extensions keep working if you remove PIG, and you can use the
[Pigsty repositories](https://pigsty.io/docs/repo/pgsql/) with plain `apt` or `dnf` instead.

## What else it does {#what-you-can-do}

Once PostgreSQL is installed, the same tool covers routine work on the host. These commands wrap
the standard tools (`pg_ctl`, `psql`, pgBackRest, patronictl) and know Pigsty's conventions: data
in `/pg/data`, the `postgres` OS user, the usual config paths. You type `pig pg restart` instead of
switching to the `postgres` user and finding the right `pg_ctl`. Before automating a command,
check its [output, preview, and confirmation options](/cmd/#automation).

| Task | Command | Reference |
|:---|:---|:---|
| Find an extension and check where it is available | `pig ext list`, `pig ext avail` | [Extensions](/ext/) |
| Add the PGDG and Pigsty repositories | `pig repo add pgsql -u` | [Repositories](/repo/) |
| Install PostgreSQL 18 and pgvector | `pig install -v 18 pg18 vector` | [Getting started](/start/) |
| Build an extension package from source | `pig build pkg NAME` | [Build](/build/) |
| Start, stop, connect to, or copy a local instance | `pig pg` | [PostgreSQL](/pg/) |
| Operate a Patroni cluster | `pig pt` | [Patroni](/pt/) |
| Back up, or restore to a point in time | `pig pb`, `pig pitr` | [pgBackRest](/pb/), [PITR](/pitr/) |
| Install and administer Pigsty | `pig sty`, `pig inventory`, `pig do` | [Pigsty](/sty/) |
{.full-width}

## Linux compatibility {#linux-compatibility}

PIG v{{< param source_version >}} supports PostgreSQL **15 to 19** on the platforms below, on **x86_64** and **aarch64**. For the PostgreSQL 14–18 matrix, see the [v1.11 manual](/v1.11/intro/#linux-compatibility). Package operations normally use the active installation and fall back to PG 19. EL 8 and Babelfish cap implicit targets at PG 18. See [version selection](/ext/#select-a-postgresql-installation) for kernel-specific defaults.

| OS code | Distribution | Version |
|:---|:---|:---|
| `el8` | RHEL, Rocky Linux, AlmaLinux | 8 (PGDG through PG 18, IvorySQL 6.0 on PG 19) |
| `el9` | RHEL, Rocky Linux, AlmaLinux | 9.9 (current deployment baseline) |
| `el10` | RHEL, Rocky Linux, AlmaLinux | 10.3 (current deployment baseline) |
| `d12` | Debian | 12 |
| `d13` | Debian | 13 |
| `u22` | Ubuntu | 22.04 LTS |
| `u24` | Ubuntu | 24.04 LTS |
| `u26` | Ubuntu | 26.04 LTS |
{.full-width}

Not every extension is built for every combination. Check before you plan around one:

```bash
pig ext avail vector
```

Older PostgreSQL versions such as 14 can still be selected with `-v 14` or a `pg14` alias, as
long as a configured repository provides the packages. EL 7 and Debian 11 fall outside the current build matrix. Some legacy repository definitions remain available for these systems.

PIG also runs on macOS, for catalog queries, inventory editing, and other commands that do not
install Linux packages. See [Installation](/install/) for the downloads.

## Choose a workflow {#choose-a-workflow}

- **Add extensions to an existing PostgreSQL host:** `pig repo add pgsql -u`, then
  `pig ext add NAME`. The [tutorial](/start/) walks through it.
- **Set up a fresh host:** `pig repo set` replaces the host's repository definitions with a
  known-good set (after backing them up), then install as above.
- **Install without internet access:** download packages with `pig ext import`, build a local
  repository with `pig repo create`, and pack it with `pig repo cache`. See
  [offline repositories](/repo/).
- **Package an extension yourself:** prepare a build host and run [`pig build`](/build/).
- **Deploy a full PostgreSQL platform:** [`pig sty`](/sty/) installs Pigsty, which adds high
  availability, monitoring, and backups on top.
- **Automate with scripts or an AI agent:** start with [scripts and agents](/cmd/#automation).

[Design Records](/design/) explain why PIG works the way it does. [Release notes](/release/)
list the changes in each version.
