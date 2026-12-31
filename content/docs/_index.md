---
title: "PIG v1.15 Documentation"
linkTitle: "Docs"
description: "Install PostgreSQL extensions by name on any major Linux distribution, then run, back up, and restore PostgreSQL with the same CLI"
search_keywords: [pig, PostgreSQL, extension, package manager, CLI]
search_boost: 1.5
weight: 1
type: docs
icon: fa-solid fa-book
# 根下拉已经把「文档」列为当前文档集，树里不必再出现一次。
toc_root: true
---

PIG is a package manager for PostgreSQL extensions. Name an extension, such as `vector`,
`postgis`, or `pg_duckdb`, and PIG installs the right package for your Linux distribution, CPU
architecture, and PostgreSQL version through `apt` or `dnf`. The same CLI also runs PostgreSQL on the host: start and
stop instances, back up and restore with pgBackRest, operate Patroni, and deploy Pigsty.

This manual covers PIG v{{< param source_version >}} and Pigsty v{{< param pigsty_version >}}. PIG supports PostgreSQL 15–19 and bundles [{{< param pgext_count >}} catalog entries](/ext/#catalog-count). On a fresh host, generic packages default to PG 19. EL 8 and Babelfish default to PG 18. See [version selection](/ext/#select-a-postgresql-installation) for existing installations.

The [download page](/download/) offers stable PIG v{{< param version >}}. Run `pig version` to check your installation. If you use v1.14.x, see the [v1.14.1 manual](/v1.14/docs/). See the [release notes](/release/pig-{{< param version >}}/) for upgrade advice.

## Try it {#install-postgresql-and-extensions}

On a Linux host with root or `sudo`:

```bash
curl -fsSL https://repo.pigsty.io/pig | bash   # install pig
sudo pig repo add pgsql -u                     # PGDG + Pigsty repositories
sudo pig install -v 18 pg18 vector             # PostgreSQL 18 + pgvector
```

In mainland China, install from `https://repo.pigsty.cc/pig`. [Getting started](/start/)
continues from here: start an instance and run a vector query.

## Start here {#start-here}

- [Introduction](/intro/) — Why PIG exists, how it turns an extension name into a package, and which platforms it supports.
- [Getting started](/start/) — Install PostgreSQL and pgvector, start a test instance, and run a first query.
- [Installation](/install/) — Install, update, or remove pig: install script, package repository, or release archive.
- [Command overview](/cmd/) — Global options, the database user, plans and confirmation, and output for scripts and agents.
{.cards}

## Command reference {#command-reference}

| Task | Command |
|:---|:---|
| Add the PGDG and Pigsty repositories, or build an offline repository | [`pig repo`](/repo/) |
| Find, install, update, or remove extension packages | [`pig ext`](/ext/), [`pig install`](/cmd/#pig-install) |
| Build extension packages from source | [`pig build`](/build/) |
| Initialize, run, connect to, maintain, or copy a local instance | [`pig pg`](/pg/) |
| Operate a Patroni cluster with patronictl | [`pig pt`](/pt/) |
| Take and manage pgBackRest backups | [`pig pb`](/pb/) |
| Restore an instance to a point in time | [`pig pitr`](/pitr/) |
| Read pg_exporter metrics | [`pig pe`](/pe/) |
| Install Pigsty and manage its Grafana dashboards | [`pig sty`](/sty/) |
| View, edit, and validate the Pigsty inventory | [`pig inventory`](/inventory/) |
| Select module targets, observe state, preview and apply changes | [`pig pgsql`, `node`, `infra`, `etcd`, `redis`](/ops/) |
| Run Pigsty administration playbooks | [`pig do`](/do/) |
| Snapshot the host for troubleshooting or an agent | [`pig context`](/cmd/#pig-context) |
{.wide .expand}

For automation, inspect a command with `pig -o json <command> --help` to see its flags, risk,
and required privileges. The [automation reference](/cmd/#automation) also covers
JSONL log snapshots, raw Inventory YAML, and native patronictl output.

## Archived manuals {#historical-manuals}

Each manual covers the last published patch in its minor series. The version menu also lets you switch releases while reading a command reference.

{{% pig-manual-versions %}}

## Find more information {#find-more-information}

Press {{< kbd "Ctrl" "K" >}} ({{< kbd "⌘" "K" >}} on macOS) to search the site.

- [Design Records](/design/): why PIG works the way it does, and the alternatives that were rejected.
- [Release notes](/release/): what changed in each version, with download files.
- The [bundled catalog](https://github.com/pgsty/pig/blob/v{{< param source_version >}}/cli/ext/assets/extension.csv) lists all {{< param pgext_count >}} entries in this release. The [Pigsty extension catalog](https://pigsty.io/ext/list/) lists packages by platform.
- [GitHub Issues](https://github.com/pgsty/pig/issues): report a problem or request a feature.

PIG is developed by [Vonng](https://vonng.com/en/) and released under
[Apache 2.0](https://github.com/pgsty/pig/blob/main/LICENSE). It is the package manager of
[Pigsty](https://pigsty.io/), a PostgreSQL distribution with high availability, monitoring, and
backups.
