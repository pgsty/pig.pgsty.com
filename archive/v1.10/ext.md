---
title: "pig ext"
description: "Find a PostgreSQL extension and install the right package for your OS, architecture, and PostgreSQL version"
weight: 120
icon: fas fa-puzzle-piece
categories: [Reference]
tags: [ext, catalog]
---

Use `pig ext` to find the Linux package for a PostgreSQL extension. For PG 18, pgvector is `pgvector_18` on EL and `postgresql-18-pgvector` on Debian and Ubuntu. PIG resolves the name and lets the package manager install the files. The command also accepts the names `e`, `ex`, `pgext` and `extension`.

## Quick start {#quick-start}

On a host with working OS repositories, add PostgreSQL sources, inspect pgvector, then install the package.

```bash
pig repo add pgsql -u            # configure PGDG and Pigsty, refresh metadata
pig ext list vector              # find pgvector in the catalog
pig ext info vector              # check its package and SQL name
pig ext add vector -v 18         # install for PostgreSQL 18
```

Package changes require root or sudo. Review the package manager’s transaction, or pass `-y` to accept it. With PostgreSQL running, connect to the database that needs pgvector and enable it. [Repository setup](/repo/)

```sql
CREATE EXTENSION vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
```

The query returns the version enabled in that database. The bundled catalog lists pgvector 0.8.7. Repository updates can supply a different package version.

## Packages and databases {#package-layer-vs-database-layer}

`pig ext` works on packages: it puts extension files on the host. Using an extension is a separate
step inside PostgreSQL, and PIG does not do it for you.

| Task | On the host (`pig ext`) | In each database (you) |
|:---|:---|:---|
| Install | `ext add NAME` | Add to `shared_preload_libraries` and restart if required, then `CREATE EXTENSION` |
| Upgrade | `ext update NAME` | `ALTER EXTENSION ... UPDATE`, following the extension's release notes |
| Remove | `ext rm NAME` | `DROP EXTENSION` or migrate dependents first |
| Inspect | `ext status`, `ext scan` read files on the host | `\dx` or `pg_extension` show what a database has enabled |
{.wide .expand}

## Select a PostgreSQL installation {#select-a-postgresql-installation}

Package names depend on the PostgreSQL major version, so every subcommand works against one target:

| Option | Target |
|:---|:---|
| `-v, --version 18` | PostgreSQL 18 |
| `-p, --path /usr/pgsql-18/bin/pg_config` | The installation that owns this `pg_config` |
{.full-width}

Use one or the other. Without either, PIG uses the installation whose `pg_config` is on `PATH`
(see [`ext link`](#ext-link)), and falls back to PostgreSQL 18. Pass `-v` in scripts so the result
does not depend on the host's `PATH`.

PGDG installs `pg_config` at `/usr/pgsql-18/bin/pg_config` on EL and
`/usr/lib/postgresql/18/bin/pg_config` on Debian and Ubuntu.

## Find extensions {#find-extensions}

### ext list {#ext-list}

Search by extension or package name, a word in its description, or a category. Aliases are `l`, `ls` and `find`. With no query PIG lists the catalog.

```bash
pig ext list duck                # find DuckDB-related entries
pig ext ls gis -v 16             # show GIS packages for PG 16
pig ext list --pkg               # show leading entries by package
```

Look at the State column with `-v`. It reports files found on the host, a package available for the target, or an unavailable entry. Common categories include `gis`, `rag`, `fts`, `olap`, `admin` and `fdw`.

#### Catalog count {#catalog-count}

The bundled catalog contains {{< param pgext_count >}} records. A record counts once, including bundled modules and utilities. Several entries can share a package. With this catalog, `pig ext list pg_duckdb` shows version `1.2.0`. [Release catalog](https://github.com/pgsty/pig/blob/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f/cli/ext/assets/extension.csv)

On a host covered by the package matrix, an empty cell means no package for that OS, architecture and major. Entries without a matrix can use the RPM/DEB metadata. An unfiltered `ext list` includes retained entries such as removed extensions. `--pkg` counts only leading entries. On macOS the status describes declared PostgreSQL version compatibility.

### ext info {#ext-info}

Read the package names, supported majors, shared-library requirements and SQL name before installing. `i` opens the same entry.

```bash
pig ext info pg_duckdb           # check preload and CREATE requirements
pig e i vector                   # show the pgvector catalog entry
```

For an extension that requires preloading, add its library to the existing `shared_preload_libraries` setting and restart PostgreSQL before running the extension’s SQL. The flags `b`, `d`, `s` and `l` indicate executables, a CREATE step, a shared library and preloading respectively.

### ext avail {#ext-avail}

Show package versions by operating system, CPU architecture and PostgreSQL major. The matrix covers el8, el9, el10, d12, d13, u22, u24, u26 on x86_64 and aarch64, for PG 14–18. Without names it summarizes the current platform. The aliases are `av`, `m` and `matrix`.

```bash
pig ext avail vector             # read package versions for pgvector
pig ext matrix postgis pg_duckdb # compare two extensions
```

## Install and remove {#install-and-remove}

### ext add {#ext-add}

Give one or more extension names or PostgreSQL package aliases. `a`, `install` and `ins` are short forms of `add`. To pin a package, append `=VERSION` to a name and choose a version in the configured repository.

```bash
pig e a vector -v 18             # short form of ext add
pig ext add postgis vector -v 18 # resolve both extensions
pig ext add vector=0.8.7 -v 18   # request this package version
```

On APT the pin becomes `postgresql-18-pgvector=0.8.7*`, allowing a distribution revision suffix. On EL the version is appended to the RPM package pattern.

```bash
pig ext add vector -v 18 --plan  # see the native package transaction before installing
```

#### Package aliases {#package-aliases}

`pg18` selects the server, client, contrib and procedural languages. `pg18-client` selects client tools, `pg18-devel` selects build headers, and `pg18-full` adds developer packages. Use `pgsql-common` for tools including Patroni, pgBouncer and pgBackRest.

```bash
pig ext add pg18-client          # install the client for this major
pig ext add pg18-full            # install the packages for a build host
```

#### Category aliases {#category-aliases}

A category alias expands to the available leading extension packages in that category. Bundled contrib modules are excluded. Preview a category before installing it.

```bash
pig ext add pg18-gis --plan      # preview GIS packages for PG 18
```

`pg14-gis` and `pgsql-gis -v 14` select the same PG 14 matrix on this OS and architecture. A numbered alias selects its own major. A missing stable matrix cell is unavailable. For PG 19 beta, PIG uses PGDG entries from the latest stable matrix.

### ext rm {#ext-rm}

`pig ext rm vector -v 18` removes the package from the host. Use `rm` or `remove` to spell out the operation. Drop the extension or migrate its dependents in every affected database before removing its files.

```bash
pig ext rm vector -v 18 --plan   # inspect the package selection
```

> [!WARNING]
> An extension name can resolve to the server package itself. In a Debian PG 17 transaction, `rm pg_trgm -v 17` selects `postgresql-17`. Keep bundled extensions installed at the OS level when the server must stay. Review the native package list before confirming.

### ext update {#ext-update}

Update one or more named packages from the configured repositories. `u` and `upd` are aliases. Run `ALTER EXTENSION ... UPDATE` in each database afterwards as the extension’s upgrade instructions require.

```bash
pig ext update vector -v 18      # upgrade the package for this major
pig ext update pg_duckdb -m      # refresh the catalog from the China mirror first
```

## Inspect the host {#inspect-the-host}

### ext status {#ext-status}

List the extensions installed for the target PostgreSQL on this host.

```bash
pig ext status                   # the active installation
pig ext status -v 16             # PostgreSQL 16
pig ext status -c                # include contrib modules
```

This reads the installation's files and does not connect to any database. To see what a database
has enabled, run `\dx` in `psql`.

### ext scan {#ext-scan}

Scan the target installation's extension directories and match control files and shared libraries
against the catalog.

```bash
pig ext scan -v 18
```

Because it also matches shared libraries, `scan` can report modules that have no control file, such
as preload-only libraries. Being listed does not mean `CREATE EXTENSION` works for it.

## Offline packages and the environment {#catalog-and-environment}

### ext import {#ext-import}

Download packages and dependencies on a host with the same OS release and architecture as the offline target. The alias is `get`. Debian and Ubuntu use APT for dependency lookup and downloads. EL 8 and later use `dnf download --resolve --alldeps`, and EL 7 uses `repotrack`.

```bash
pig ext import vector -v 18      # download into /www/pigsty
pig ext import -d /srv/repo postgis # use a different repository directory
```

A mixed request can download the resolved packages and still fail for the others. A failed native download can leave partial files. On APT, virtual dependency markers are skipped.

Index and package the downloaded files using the [offline repository workflow](/repo/#offline-repository).

### ext link {#ext-link}

`pig ext link 18` (alias `ln`) points `/usr/pgsql` at that installation and writes `/etc/profile.d/pgsql.sh`. Use the installation directory as an argument for a nonstandard layout. Load the profile in the current shell to put the selected binaries on `PATH`.

```bash
pig ext link 18                  # select the installed major
. /etc/profile.d/pgsql.sh
pig ext link none                # remove the link and profile when finished
```

### ext reload {#ext-reload}

`pig ext reload` (`rl`) downloads the current extension catalog to `~/.pig/extension.csv`. Extension lookups prefer a valid local catalog. Move that file aside to return to the embedded release snapshot. Refreshing the catalog changes metadata only.

## Design records {#design-records}

- [One Catalog Entry Count for the Website and CLI](https://pig.pgsty.com/design/catalog-entry-count/)
- [Target PostgreSQL Versions for Category Aliases](https://pig.pgsty.com/design/category-alias-target-version/)

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/ext.md)
