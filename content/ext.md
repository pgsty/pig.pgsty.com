---
title: "pig ext"
description: "Find a PostgreSQL extension and install the right package for your OS, architecture, and PostgreSQL version"
weight: 120
icon: fas fa-puzzle-piece
categories: [Reference]
tags: [ext, catalog]
---

PostgreSQL extensions come from several places: the PGDG repositories, the Pigsty repository,
and vendors such as TimescaleDB and Citus. The same extension also has a different package name
on every platform. pgvector for PostgreSQL 18 is `pgvector_18` on EL and `postgresql-18-pgvector`
on Debian and Ubuntu, and it may not exist at all for another architecture or major version.

`pig ext` keeps a catalog of {{< param pgext_count >}} entries that records which package provides each
extension on each OS, architecture, and PostgreSQL major. You name the extension; PIG resolves the
package and hands it to `dnf` or `apt`, which still resolve dependencies and install the files.

Configure the repositories first with [`pig repo`](/repo/). To install ordinary OS packages
alongside extensions, use [`pig install`](/cmd/#pig-install).

## Quick start {#quick-start}

Find an extension, check what it needs, and install it for PostgreSQL 18:

```bash
pig repo add pgsql -u            # once per host: PGDG and Pigsty repositories
pig ext list vector              # search the catalog
pig ext info vector              # packages, preload, CREATE EXTENSION
pig ext add vector -v 18         # install the package for PostgreSQL 18
```

Then enable it in each database that needs it:

```sql
CREATE EXTENSION vector;
```

Commands that change packages run the package manager through `sudo` when you are not root.
Without `-y`, the package manager shows its transaction and asks you to confirm.
Use `ext add --plan` or `ext rm --plan` to preview a change. For `add`, `rm`, and `update`,
an extension name starting with `-` stops the whole request before any package changes, even after `--`.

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

`pig ext info NAME` shows which database steps apply. In its attribute string, `l` means the
extension must be preloaded, `d` means it needs `CREATE EXTENSION`, and `b` means it ships
executables.

### When an installed extension cannot be enabled {#troubleshoot-extension-loading}

For pgvector, the SQL name is `vector`, the package alias is `pgvector`, and the PostgreSQL 18
packages are `pgvector_18` on EL and `postgresql-18-pgvector` on Debian and Ubuntu. In the
database where `CREATE EXTENSION vector` failed, check what that server can see:

```sql
SELECT version, installed FROM pg_available_extension_versions WHERE name = 'vector';
```

- **No rows.** Check the server major with `SHOW server_version` and compare it with `pig ext info vector` and the version used for `pig ext add`. Install the matching package on the host running that server.
- **A prerequisite is missing.** Enable it in the same database first. For example, run `CREATE EXTENSION postgis` before `CREATE EXTENSION postgis_topology`.
- **PostgreSQL fails to start after a preload change.** Check the server log for the library that failed to load. Correct the new entry in `shared_preload_libraries` or install its matching library before restarting.

For a Pigsty-managed cluster, declare packages and preload settings for all its nodes in the [cluster extension guide](https://pigsty.io/docs/pgsql/admin/ext/).

## Select a PostgreSQL installation {#select-a-postgresql-installation}

Package operations use the PostgreSQL major to resolve package names. You can select it explicitly.

| Option | Target |
|:---|:---|
| `-v, --version 18` | PostgreSQL 18 |
| `-p, --path /usr/pgsql-18/bin/pg_config` | The installation that owns this `pg_config` |
{.full-width}

Use one or the other. `ext status` and `ext scan` need an installed PostgreSQL. `ext avail` can show the catalog matrix across majors. Without an explicit target, PIG checks `pg_config` on `PATH`, the `/usr/pgsql` link and installed versions. On a fresh host, generic packages default to PG 19.

- On EL 8, automatic selection stops at PG 18, even if PIG detects PG 19. An explicit `-v 19` stays at 19. PGDG packages for that major are unavailable on EL 8.
- `babelfish`, `babelfishpg` and bundled extensions such as `babelfishpg_tsql` default to PG 18 on a fresh host. An existing PG 17 installation stays on 17. With PG 19 active, `pig install babelfish vector` selects 18 for both packages. Use `-v 19` or point `-p` at a PG 19 installation to select the alpha on a supported host.
- If either limit would change the detected major, `ext update` and `ext rm` stop before calling the package manager. Specify the intended installation with `-v` or `-p`.

After installing PG 19, use `pig ext add vector -v 19` until its `pg_config` is on `PATH`. To make PG 19 active for subsequent commands, follow [ext link](#ext-link).

A request containing `pgtde` or `pg_tde` selects one major for all unversioned operands. An explicit `-v` or `-p` takes precedence over the active installation. With neither, PGTDE defaults to 19 on EL 9/10, Debian 12/13 and Ubuntu 22.04/24.04/26.04, and to 18 on EL 8. Both majors are available on the listed PG 19 platforms. Debian 11 has no PGTDE package in this catalog. Pass `-v` in scripts to fix the target.

PGDG installs `pg_config` at `/usr/pgsql-18/bin/pg_config` on EL and
`/usr/lib/postgresql/18/bin/pg_config` on Debian and Ubuntu.

## Find extensions {#find-extensions}

### ext list {#ext-list}

Search the catalog by name, package, or description, or list one category:

```bash
pig ext list                     # the whole catalog
pig ext list duck                # fuzzy search: pg_duckdb, duckdb_fdw, ...
pig ext list gis -v 16           # GIS category, availability for PG 16
pig ext list --pkg               # show only catalog entries marked as package leads
```

The status column says whether each extension is installed, available, or unavailable for the
target PostgreSQL on this OS and architecture. Unavailable entries stay in the list. On macOS,
availability only reflects which PostgreSQL versions an extension supports; there are no packages to
install there.

Categories: `time` (time series), `gis`, `rag` (vectors and AI), `fts` (full-text search), `olap`,
`feat` (features), `lang` (procedural languages), `type` (data types), `util`, `func`, `admin`,
`stat` (monitoring), `sec` (security), `fdw` (foreign data wrappers), `sim` (compatibility with
other databases), and `etl` (replication and ETL).

#### Catalog count {#catalog-count}

PIG reads the catalog on demand. Commands such as `pig inv desc` and `pig sty template` can start without parsing the bundled CSV.
Extension commands still load the selected catalog after reading configuration and use the embedded copy when the local cache is missing or invalid.

The bundled catalog has {{< param pgext_count >}} entries, including extensions, packaged SQL utilities such as
`pg_relation_sql`, and retained records for removed extensions. Not every entry supports
`CREATE EXTENSION`, and not every entry has a package on every platform.

The entries map to 530 distinct package names. 565 entries declare PostgreSQL 19 support. The full `pig ext avail` table covers 467 non-contrib package families. Availability depends on the OS, architecture and PostgreSQL major.

The website counts all records in [the bundled catalog](https://github.com/pgsty/pig/blob/v{{< param source_version >}}/cli/ext/assets/extension.csv).
The CLI uses the [same counting rule](/design/catalog-entry-count/) on the catalog it loads, so the total can
vary with your PIG release or [cached catalog](#ext-reload). You can download the catalog from
[repo.pigsty.io/ext/data/extension.csv](https://repo.pigsty.io/ext/data/extension.csv).

In `pig ext list -o json`, `data.count` counts the rows returned. A search counts its matches,
and `--pkg` counts only rows marked as package leads. `pig ext reload -o json` reports
the number of records in the downloaded catalog as `data.extension_count`.

### ext info {#ext-info}

Show everything the catalog knows about an extension: description, license, RPM and DEB package
names, supported PostgreSQL versions, dependencies, and the commands to install and enable it.

```bash
pig ext info postgis
pig ext info vector timescaledb
pig ext info pg_statecharts_dev   # install the dev package, build from pg_statecharts
```

For one extension, `pig ext info postgis -o json` returns the install, configuration, SQL, and
build commands in `data.operations`. The text table shows those same commands. Optional steps
appear only when the extension requires them. When packages share an extension name, querying
by package alias shows the version selected for that package.

### ext avail {#ext-avail}

Show where an extension has packages, as a matrix of OS, architecture, and PostgreSQL version.
Alias: `matrix`.

```bash
pig ext avail timescaledb        # one extension across all platforms
pig ext avail postgis pg_duckdb  # several extensions
pig ext avail                    # all extensions for this OS and arch
```

The matrix covers EL 8/9/10, Debian 12/13, and Ubuntu 22.04/24.04/26.04 on x86_64 and aarch64, for
PostgreSQL 15–19. In a single-extension matrix, `n/a` marks an unsupported combination and an empty cell means that no package is available. On EL 8 the global table includes a PG 19 column when the catalog lists IvorySQL 19 for the selected architecture. IvorySQL 6.0 provides PG 19 on both EL 8 architectures. PGDG packages on EL 8 stop at PG 18.

When upgrading from v1.11.0, PG 14 leaves the embedded matrix and PG 19 enters the stable window. PG 20 is an opt-in testing target.

`clickhouse` is a native package name. With `pig install clickhouse`, the host package manager looks it up in the enabled repositories.

## Install and remove {#install-and-remove}

### ext add {#ext-add}

Install extension packages. Aliases: `install`, `ins`, `a`.

```bash
pig ext add pg_duckdb -v 18      # one extension for PostgreSQL 18
pig ext add vector postgis       # several at once
pig ext add postgis --plan       # show the resolved packages without installing
pig ext add pg_duckdb -y         # let the package manager proceed without asking
pig ext add postgis=3.5 -v 18    # pin a version the repository provides
```

| Option | Description |
|:---|:---|
| `-v, --version` | Target PostgreSQL major |
| `-y, --yes` | Confirm the package manager's transaction automatically |
| `--plan` | Show the native install command and the PostgreSQL services that may need a restart |
{.full-width}

`--plan` reports unknown names. When a request mixes known and unknown names, `ext add` can install the resolved packages and still return failure for the unknown names. `pig install` accepts the same names and also
passes unknown names through as ordinary OS packages.

The plan's `command` keeps an explicit `-p` or `-v` and includes `-y` if you supplied it.

A successful install only makes the files available. Finish with the database steps in
[Packages and databases](#package-layer-vs-database-layer).

#### Package aliases {#package-aliases}

Aliases install PostgreSQL itself and common groups of packages. Replace `18` with the major you
need; `pgsql-…` with `-v 18` means the same as `pg18-…`.

| Alias | Installs | Typical use |
|:---|:---|:---|
| `pg18` | Server, client, contrib, PL/Perl, PL/Python, PL/Tcl | A normal PostgreSQL install |
| `pg18-mini` | Server, client, and contrib | A minimal server |
| `pg18-main` | `pg18` plus pg_repack, wal2json, and pgvector | Pigsty's default node set |
| `pg18-full` | `pg18` plus development files (EL also adds JIT and test packages) | Build hosts |
| `pg18-server` | Server and contrib | Server without extra languages |
| `pg18-client` | Client tools such as `psql` and `pg_dump` | Application or jump hosts |
| `pg18-devel` | Headers and `pg_config` | Building extensions |
| `pg18-contrib` | The contrib bundle (EL only; Debian and Ubuntu ship contrib in the server package) | |
| `pg18-basic` | pg_repack, wal2json, and pgvector | Adding the basics to an existing server |
| `pg18-gis`, `pgsql-gis` | Default packages in one catalog category | See [category aliases](#category-aliases) |
| `pgsql-common` | Patroni, pgBouncer, pgBackRest, pg_exporter, pgbackrest_exporter, vip-manager | The HA and backup stack |
{.full-width}

A numbered PostgreSQL alias selects only its own major. For example, `pig install pg18 vector` selects PostgreSQL 18 for the server. On a fresh Debian 13 host, `vector` still targets PG 19. Use `pig install pg18 vector -v 18` to install both for PG 18.

On a fresh host, `agensgraph` (`agens`) and `orioledb` (`orioledb-server`) select PG 18. `polardb` (`polar`) selects PG 17. If the detected or requested major exceeds the kernel’s limit, PIG stops before calling the package manager. Select a supported version with `-v` or `-p`.

PostgreSQL forks have their own aliases, such as `orioledb-server`, `pgedge`, `ivorysql`,
`babelfish`, `polardb`, and `percona-core`. `openhalo` installs OpenHalo, which is built on
PostgreSQL 19 only: an explicit `-v` must be `19`, and packages exist for EL 9/10, Debian 12/13, and
Ubuntu 22.04/24.04/26.04. Select the installed kernel with `-p /usr/halo-19/bin/pg_config`.

`pig install ivorysql -v 19` installs `ivorysql-19` and `ivorysql-19-contrib` except on EL 8, where it installs only `ivorysql-19`. On EL 8, `pig install ivorysql` defaults to PG 18 on a fresh host. Use `-v 18` for the PG 18 kernel and contrib on all supported platforms. PG 15–17 select only the kernel.

Replace `ivorysql18`, `ivorysql5` or `ivorysql-5` with `ivorysql -v 18`, and `ivorysql19` with `ivorysql -v 19`. Replace `openhalo19` or `openhalo-19` with `openhalo`. PIG rejects these retired aliases before any package action. `pig install -n` passes native names through unchanged.

`node` installs Pigsty's default node packages. To populate an offline repository, use groups such as `pig ext import pgsql-utility infra-package infra-addons extra-modules`. The node download groups are `node-package1`, `node-package2`, and `node-package3`. EL 7 uses the first two.

#### Mimus 19 {#mimus}

| Alias | Packages installed under `/usr/mimus-19` |
|:---|:---|
| `mimus` | `mimus-19`, `mimus-19-contrib` |
| `mimus-extra` | All 17 extensions (each prefixed with `mimus-19-`) — `pgtde`, `mysql`, `babelfish`, `spock`, `documentdb`, `postgis`, `anon`, `vchord`, `vector`, `wal2json`, `cron`, `lolor`, `snowflake`, `pgaudit`, `pg-stat-monitor`, `set-user`, `credcheck` |

```bash
pig install mimus mimus-extra --plan        # preview all 19 runtime packages
pig install mimus mimus-extra               # install both groups
pig ext import mimus mimus-extra            # download both groups for an offline repository
```

These groups target PG 19 on EL 9/10, Debian 12/13 and Ubuntu 22.04/24.04/26.04 on x86_64 and aarch64. For a full install, the enabled APT or YUM repositories must collectively provide all 17 extensions built for the installed kernel version. To install pgvector for Mimus, use `mimus-19-vector`. The generic `vector` alias selects the standard PostgreSQL package for the chosen major. Configure preloads per instance and create SQL extensions in the databases that need them.

When there is no explicit selector or active `pg_config`, either Mimus alias or any of the 19 runtime package names selects PG 19 for unversioned operands in the same command.

If Mimus and standard PostgreSQL 19 share a host, the text output of `pig status` lists both installation paths. Use `pig ext scan -p /usr/mimus-19/bin/pg_config` to inspect the Mimus installation.

When every operand targets Mimus or OpenHalo on PG 19, `ext add`, `rm`, `update` and `import` report PG 19. Explicitly selecting PG 18 fails. With PG 18 active, `mimus vector` still selects both Mimus 19 and the standard PG 18 vector extension. Preview and remove each major separately. The pinned command in such a mixed plan cannot be replayed as written.

#### Category aliases {#category-aliases}

A category alias selects packages in that category for the target PostgreSQL major, OS, and
architecture. It skips unavailable packages, packages marked `hide`, and contrib modules provided
by the server. To install an optional package such as `pgrouting`, request it by name.
For a named extension on PG 15–19, PIG checks the majors its catalog entry declares for RPM or DEB, when present. Apache AGE supports PG 17 and 18 in this catalog. The contrib module `pg_plan_advice` requires PG 19.

After a catalog refresh, run `--plan` again to see the packages in the updated category.

```bash
pig ext add pg17-gis --plan         # default GIS packages for PostgreSQL 17
pig ext add pgrouting -v 17 --plan  # request pgRouting explicitly
pig ext add pgsql-olap -v 18        # select the PostgreSQL major with -v
pig install pg18-rag --plan         # pig install accepts category aliases too
```

Without a number or `-v`, `pgsql-<category>` uses the installation chosen as described in
[Select a PostgreSQL installation](#select-a-postgresql-installation). Check the list with `--plan`
first: a category can hold dozens of packages.

Two kinds of target resolve differently. Retired majors (`pg10`–`pg14`) resolve category aliases
only when a cached or custom catalog still records declarations for them (the embedded PG 15–19
catalog drops PG 10–14 declarations), and some of those packages may no longer be in the
repositories. The beta major (`pg20`) includes only PGDG packages, because Pigsty does not build
extensions for PostgreSQL betas. The [design record](/design/category-alias-target-version/)
explains this choice.

### ext rm {#ext-rm}

Remove extension packages from the host. Aliases: `remove`, `r`.

```bash
pig ext rm pg_duckdb -v 18       # remove one extension package
pig ext rm vector --plan         # see which packages and extensions would go
pig ext rm plpython3u -v 18      # language packages can be removed by name
pig ext rm pg18-contrib --plan   # remove the whole contrib bundle (EL only)
```

The `pgtde` group installs or imports `pgtde-N` and `pgtde-N-contrib`. The extension name `pg_tde` selects only the kernel package. To remove the group, preview `pig ext rm pgtde -v 19 --plan` (or use `-v 18`). A removal request containing `pg_tde` is blocked.

PIG checks a bundled extension's owning package even if that extension has no build for the selected major. For example, `pig ext rm ivorysql_ora ivorysql -v 15 --plan` exits 2 with no actions. Reversing the order, substituting `vector` for `ivorysql` or adding `-y` leaves the entire request blocked.

For a legacy `openhalodb-14` installation, preview removal of that exact package with the native package manager and check its dependent packages. The current OpenHalo aliases target PG 19.

For Mimus, use `pig ext rm mimus -v 19 --plan` to preview removal of the kernel and contrib. Naming either physical package directly triggers removal protection. `pig ext rm mimus-extra --plan` selects the extension packages.

OpenHalo accepts the physical name `openhalodb-19` for installation and import. Removing its kernel requires `openhalo` or `openhalodb`. Including `openhalodb-19` or `aux_mysql` blocks the whole removal, even with `--yes`.

The plan records the selected PostgreSQL major as `-v N`, including when you selected the
installation by its `pg_config` path. Requests containing OpenHalo record `-v 19` whenever PG 19
produces the exact same ordered package list, missing/unavailable items, and removal-safety
outcome. If an implicit request mixes OpenHalo with packages whose resolution or safety guidance
depends on another major, preview each major separately. `ext rm` does not accept `=VERSION`
specifiers.

> [!WARNING]
> `ext rm` removes files, not database objects. Drop or migrate the extension in every database
> that uses it first; a database that still references a removed library fails when it loads it.

Some extensions ship inside a package you almost never want to remove: `pg_trgm` and
`earthdistance` come with contrib, `plpgsql` with the server, and `spock` or `aux_mysql` with a
replacement kernel. Removing "the package that provides `pg_trgm`" would take PostgreSQL with it.
So an extension name or category alias never removes a server, contrib bundle, or kernel package.
To remove one of those, name the group itself:

| To remove | Use |
|:---|:---|
| The PostgreSQL server | `pg18-server` (on EL this includes libs and contrib) |
| A whole PostgreSQL install | `pg18`, `pg18-mini`, `pg18-core`, `pg18-full`, or `pg18-main` |
| The contrib bundle | `pg18-contrib` (EL only) |
| A replacement kernel | `orioledb-server`, `pgedge`, `ivorysql`, `babelfish`, or `openhalo`, with `-v` |
{.full-width}

If any name in a request is blocked, PIG rejects the whole request before running anything, and
`--yes` does not override that. The plan lists the packages and every catalog extension they
provide, but not other packages the package manager may remove as dependents; review its
transaction as well. The [design record](/design/protected-package-removal/) has the full rules.

### ext update {#ext-update}

Upgrade the named extension packages to the newest version in the configured repositories.

```bash
pig ext update pg_duckdb         # one extension
pig ext update postgis timescaledb -y
pig ext update pg_duckdb -m      # refresh catalog from pigsty.cc first
```

Supply names without `=VERSION`. Version pins are rejected, and calling `pig ext update` with no names performs no update. Only packages are updated; run `ALTER EXTENSION ... UPDATE` in
each database afterwards, following the extension's release notes.

| Option | Description |
|:---|:---|
| `-v, --version` | Target PostgreSQL major |
| `-y, --yes` | Confirm the package manager's transaction automatically |
| `-m, --mirror` | Refresh the catalog from `pigsty.cc` first; packages still come from your repositories |
{.full-width}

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

Download extension packages and their dependencies into a local directory, for an offline
repository. Alias: `get`.

```bash
pig ext import postgis timescaledb pg_cron   # into /www/pigsty
pig ext import pg18 pgsql-common             # aliases work too
pig ext import -d /srv/repo postgis          # into another directory
```

When several names resolve to the same package, PIG counts and requests it once.
Run it on the same OS release and architecture as the hosts that will install the packages. Then
index and pack the directory as described in [Offline repository](/repo/#offline-repository).

PIG resolves the full request before creating the destination directory or starting a package
download. PIG exits 2 if a package name is invalid or a catalog entry expands to separators alone.
If none of the requested names resolve to a package for this platform, PIG exits 6. PIG checks PGTDE, OpenHalo, and Mimus before downloading any packages. If the platform lacks the selected kernel, the whole import exits 6. Explicitly requesting a major the kernel does not support exits 2.

Once these checks pass, if only some names are unknown or unavailable, PIG downloads the available packages, lists the
downloads and failed names, and exits 1. A failed download can leave partial files behind.

| Option | Description |
|:---|:---|
| `-d, --repo` | Destination directory (default `/www/pigsty`) |
{.full-width}

### ext link {#ext-link}

Make one PostgreSQL installation the default on this host. PIG points `/usr/pgsql` at it and writes
`/etc/profile.d/pgsql.sh` to put its `bin` directory on `PATH`. From then on, `psql` and
`pg_config` resolve to that version, and PIG and build tools treat it as the active installation.

```bash
pig ext link 18                  # /usr/pgsql-18 or /usr/lib/postgresql/18
pig ext link /usr/pgsql-16       # an explicit installation directory
pig ext link polar               # PolarDB for PostgreSQL
pig ext link mimus               # /usr/mimus-19
pig ext link none                # remove the link and the profile script
```

Load the profile in your current shell:

```bash
. /etc/profile.d/pgsql.sh
```

### ext reload {#ext-reload}

PIG requests the catalog from repo.pigsty.io and repo.pigsty.cc in parallel. The first response that passes validation replaces `~/.pig/extension.csv`. A response with only a CSV header fails validation. If neither mirror qualifies, the command fails and leaves the existing file intact.

```bash
pig ext reload
```

PIG recognizes unmodified official snapshots from v1.11.0 through v1.14.1 by SHA-256. It skips those snapshots when reading the default cache or validating a mirror response. If the default cache is stale, PIG reads its embedded catalog without rewriting the file.

A customized cache still takes precedence. Back it up before running `pig ext reload` as the account that uses it. A successful reload replaces local edits. Delete the file to return to the embedded catalog. Reloading leaves installed packages unchanged.

When upgrading from an older PIG release, PIG recognizes cached `pg_tde` entries that point to Percona system packages or the old PG 18 source bundle. It uses the bundled PGTDE metadata when loading those entries.

## Design records {#design-records}

- [One Catalog Entry Count for the Website and CLI](/design/catalog-entry-count/)
- [Target PostgreSQL Versions for Category Aliases](/design/category-alias-target-version/)
- [Require Explicit Kernel Aliases for Protected Package Removal](/design/protected-package-removal/)
