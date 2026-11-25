---
title: "pig ext"
description: "Search the extension catalog and manage PostgreSQL extension packages with pig ext"
weight: 120
icon: fas fa-puzzle-piece
categories: [Reference]
tags: [ext, catalog]
---

`pig ext` searches the extension catalog and installs, updates, or removes PostgreSQL extension packages on the host. It also supports PostgreSQL server packages. After installing a package, apply the SQL and configuration required by the extension.

| Command | Description | Notes |
|:---|:---|:---|
| `ext list` | Search extensions | |
| `ext info` | Show extension details | |
| `ext avail` | Show extension availability matrix | |
| `ext status` | Show host-visible extension files/packages | Does not query every database |
| `ext scan` | Scan installed control/library files | Does not query every database |
| `ext add` | Install extensions | Requires sudo or root |
| `ext rm` | Remove extensions | Requires sudo or root |
| `ext update` | Update extensions | Requires sudo or root |
| `ext import` | Download extensions for offline use | Requires sudo or root |
| `ext link` | Link a PG version into PATH | Requires sudo or root |
| `ext reload` | Refresh extension catalog | |
{.full-width .wide .expand}

## Quick Start {#quick-start}

This example uses a running PostgreSQL 18 instance. To install and start one, follow [Getting Started](/start/).

Add the PostgreSQL repositories, inspect the extension, then install its package:

```bash
pig repo add pgsql -u
pig ext list vector
pig ext info vector
pig ext add vector -v 18
```

Enable the extension in the target database. For example:

```sql
CREATE EXTENSION vector;
```

See the [extension list](https://pigsty.io/ext/list/) for other extensions.
If an extension requires preloading or other configuration, complete the steps from `pig ext info NAME` before enabling it.

### Select a PostgreSQL installation {#select-a-postgresql-installation}

- `-v, --version 18`: select a PostgreSQL major version.
- `-p, --path /path/to/pg_config`: select an installation by its `pg_config` path.
- Use one option at a time. When neither is supplied, PIG attempts local PostgreSQL detection. Set `-v` explicitly in automation.

The default PGDG paths are `/usr/pgsql-18/bin/pg_config` on EL and `/usr/lib/postgresql/18/bin/pg_config` on Debian/Ubuntu. The package manager resolves RPM/DEB dependencies. `-y` confirms package operations automatically.

## Package and database operations {#package-layer-vs-database-layer}

| Task | PIG operation | Database operation |
|:---|:---|:---|
| Install | `ext add NAME` | Configure preloading if required, then run `CREATE EXTENSION` |
| Upgrade | `ext update NAME` | Follow the extension's upgrade instructions and run `ALTER EXTENSION ... UPDATE` |
| Remove | `ext rm NAME` | Remove or migrate dependencies in affected databases before uninstalling the package |
| Inspect | `ext status` / `ext scan` inspect host files | Query `pg_extension` for enabled database extensions |
| Refresh catalog | `ext reload` updates extension metadata | None |
{.wide .expand}

`pg_available_extensions` lists extensions available to the server. `pg_extension` lists extensions enabled in the current database.

## ext list {#ext-list}

List or search extensions in the extension catalog.

```bash
pig ext list                     # list all extensions
pig ext list duck                # search extensions containing "duck"
pig ext list -v 18               # evaluate availability for PG 18
pig ext ls olap                  # list OLAP category extensions
pig ext ls gis -v 16             # list GIS entries with PG 16 availability
pig ext ls rag                   # list RAG category extensions
```

Category filtering is done by passing the category name as the query. Supported categories include: `time`, `gis`, `rag`, `fts`, `olap`, `feat`, `lang`, `type`, `func`, `util`, `admin`, `stat`, `sec`, `fdw`, `sim`, and `etl`.

| Option | Description |
|:---|:---|
| `-v, --version` | Select the PG version used to evaluate availability; unavailable entries remain in the list |
| `--pkg` | Show package names instead of extension names, listing only leading extensions |
{.full-width}

Status column values:

- `installed`: extension is installed
- `available`: extension is available but not installed
- `not avail`: extension is not available on the current system

Availability and text/JSON/YAML summaries use the same platform, architecture, and PostgreSQL
version. For platforms covered by a package matrix, that matrix takes precedence; a missing cell
is unavailable. Catalog entries without a matrix retain RPM/DEB metadata and platform-exception
fallbacks. `amd64`/`x86_64` and `arm64`/`aarch64` are equivalent. On macOS, this status describes
declared PostgreSQL version support, not the availability of an RPM/DEB package.

### Catalog count {#catalog-count}

The website and CLI count every catalog record, including packaged SQL utilities such as `pg_relation_sql` and retained records for removed extensions. The bundled catalog currently contains {{< param pgext_count >}} entries. This total does not mean that every entry supports `CREATE EXTENSION` or is available on every platform.

The unfiltered list includes every record. Its text row count and JSON/YAML `data.count` describe the rows returned; a search counts its matches, and `--pkg` counts leading package records. The global `ext avail` text summary uses the full catalog total. `ext reload` reports the number of records in the downloaded catalog through `data.extension_count`.

The [counting decision](/design/catalog-entry-count/) explains this shared definition. The default extension catalog is defined in [**`cli/ext/assets/extension.csv`**](https://github.com/pgsty/pig/blob/main/cli/ext/assets/extension.csv).

Use `pig ext reload` to refresh to the latest catalog. The downloaded catalog is stored at `~/.pig/extension.csv`; the latest online catalog is also published at [**repo.pigsty.io/ext/data/extension.csv**](https://repo.pigsty.io/ext/data/extension.csv).

## ext info {#ext-info}

Show detailed information for selected extensions.

```bash
pig ext info postgis        # show PostGIS details
pig ext info timescaledb    # show TimescaleDB details
pig ext info vector postgis # show multiple extensions
```

## ext avail {#ext-avail}

Show the extension availability matrix across operating systems, architectures, and PostgreSQL versions.

```bash
pig ext avail                     # show package availability on current system
pig ext avail timescaledb         # show timescaledb availability matrix
pig ext avail postgis pg_duckdb   # show multiple extensions
pig ext av pgvector               # show pgvector availability
pig ext matrix citus              # alias for avail
```

The matrix shows availability across operating systems (EL8/9/10, Debian 12/13, Ubuntu 22/24/26), architectures (x86_64/aarch64), and active PostgreSQL versions (15-19). In single-extension tables, not-applicable platform/version cells (such as `el8` × PG 19 or unsupported majors) render as `n/a` to distinguish them from blank missing cells; in global `pig ext avail` mode, columns are filtered to the active PostgreSQL majors supported by the current OS (`15–18` on `el8`, `15–19` on EL 9/10 and Debian/Ubuntu).

## ext status {#ext-status}

Show extension files/packages visible to the selected PostgreSQL installation on this host.

```bash
pig ext status              # show installed extensions
pig ext status -c           # include contrib extensions
pig ext status -v 16        # show installed extensions for PG 16
```

| Option | Description |
|:---|:---|
| `-c, --contrib` | Include contrib extensions in the result |
{.full-width}

## ext scan {#ext-scan}

Scan the selected PostgreSQL installation's extension directories.

```bash
pig ext scan [-v version]
```

The command reads control files and related installation paths for the selected PostgreSQL installation.
It also matches shared-library names against catalog metadata, so a catalog entry without a
control file can still be reported as installed. This does not imply `CREATE EXTENSION` support.

## ext add {#ext-add}

Install one or more PostgreSQL extensions. Aliases for `pig ext add` include `pig ext install`, `pig ext ins`, and `pig ext a`. The top-level [`pig install`](/cmd/#pig-install) command also accepts extension aliases and general OS packages.

```bash
pig ext add pg_duckdb            # install pg_duckdb
pig ext add pg_duckdb -v 18      # install for PG 18
pig ext add pg_duckdb -y         # auto-confirm installation
pig ext add vector postgis       # install multiple extensions
pig ext add postgis --plan       # preview install plan without executing

# Top-level package installer
pig install pg_duckdb
pig install pg_duckdb -v 18 -y

# Install PostgreSQL packages
pig ext add pg18                 # install PostgreSQL 18
pig ext add pg18-client          # install client tools only
```

Use these aliases to select a PostgreSQL package group:

| Alias | Packages |
|:---|:---|
| `pg18` | Server, client, contrib modules, and procedural languages |
| `pg18-server` | Server and contrib modules |
| `pg18-contrib` | Separate contrib bundle on EL; unavailable on Debian/Ubuntu |
| `pg18-client` | Client tools |
| `pg18-devel` | Development files |
| `pg18-basic` | pg_repack, wal2json, and pgvector |
| `pgsql-common` | patroni, pgbouncer, pgbackrest, pg-exporter, pgbackrest-exporter, vip-manager, and patroni-etcd (EL) or python3-etcd (Debian/Ubuntu) |
{.full-width}

Replace `18` with the required major version. You can also use `pgsql` with `-v 18`.
To select a specific package version, use `NAME=VERSION` with a version available in the configured repository.

`pig install openhalo-19` installs `openhalodb-19` with the `aux_mysql` 2.0
extension. The aliases `openhalo`, `openhalodb`, and `openhalo19` select the same
package even when the host defaults to another PostgreSQL major. An explicit `-v` must select 19. It is available on EL 9/10, Debian 12/13, and Ubuntu 22.04/24.04/26.04 on
x86-64 and ARM64. Use `-p /usr/halo-19/bin/pg_config` to select this installation by path.

### Category aliases {#category-aliases}

Category aliases select packages from the current platform and PostgreSQL-major matrix. The
numbered form takes its target major from the alias; `pgsql-<category> -v N` uses the same target
major as `pgN-<category>`.

```bash
pig ext add pg14-gis --plan
pig ext add pgsql-gis -v 14 --plan
pig install pg14-gis --plan
```

When `pgsql-<category>` has no explicit version, the existing command version probing and default
selection apply; the resolver uses the resulting target (PostgreSQL 18 when no installation or
explicit target is supplied). Active targets (15–19) use their exact matrix row for the selected OS
and architecture. Missing cells on a known OS remain unavailable, and visible leading non-contrib
entries that resolve to the same package are deduplicated. Retired majors (`pg10`–`pg14`) remain
explicitly addressable: they use existing matrix cells when present, or fall back to non-fork
catalog `rpm_pg`/`deb_pg` declarations once their matrix cells are pruned. The current Beta
PostgreSQL target (`pg20`) retains the compatibility behavior of borrowing the latest stable (`19`)
matrix and keeping PGDG-origin entries only.

The package name comes from the catalog for the requested major. For example, EL PG14/15 pgaudit
resolves through `pgaudit_14`/`pgaudit_15`, while the PostGIS 3.7 family resolves through
`postgis37_N`; its address-standardizer and PG16+ Tiger Geocoder packages have their own catalog
entries. The configured repository must provide the selected package.

| Option | Description |
|:---|:---|
| `-v, --version` | Specify PG major version |
| `-y, --yes` | Auto-confirm installation |
| `--plan` | Preview the install plan without running package-manager commands |
{.full-width}

Successful installation only makes the extension files available on the host. Follow the extension's `ext info` hints for preload, restart, and `CREATE EXTENSION` steps.

## ext rm {#ext-rm}

Remove OS packages selected by extension names or explicit package-group aliases.

```bash
pig ext rm pg_duckdb             # remove pg_duckdb
pig ext rm pg_duckdb -v 18       # remove PG 18 package
pig ext rm pgvector -y           # auto-confirm removal
pig ext rm pgvector --plan       # preview remove plan without executing
pig ext rm plpython3u -v 18      # remove an independent language package
pig ext rm pg18-contrib --plan   # preview the whole contrib bundle (EL only)
pig ext rm pg18-server --plan    # preview the explicit server package group
pig ext rm orioledb-server -v 18 --plan  # preview the OrioleDB kernel
```

| Option | Description |
|:---|:---|
| `-v, --version` | Specify PG major version |
| `-y, --yes` | Auto-confirm removal |
| `--plan` | Preview the remove plan without running package-manager commands |
{.full-width}

This removes an OS package, not database objects. Drop or migrate dependent extensions in every affected database before removing the shared files.

Server, contrib-bundle, and supported replacement-kernel packages are protected. An extension
name such as `pg_trgm`, `earthdistance`, `tablefunc`, or `plpgsql` cannot remove the server or
contrib package that provides it. Use an explicit package-group alias only when removing that
whole group is intended:

| Selection | Removal rule |
|:---|:---|
| `pg18-server`, `pgsql-server -v 18` | Allow the explicit server group; on EL it also includes libraries and contrib |
| `pg18`, `pg18-mini`, `pg18-core`, `pg18-full`, `pg18-main`, `postgresql -v 18` | Allow the selected PostgreSQL package group |
| `pg18-contrib`, `pgsql-contrib -v 18` | Allow on EL; reject on Debian/Ubuntu, where this mapping has no separate contrib package |
| `plpython3u`, `pltcl`, `pltclu`, `plperl`, `plperlu` | Allow independent language packages, including trusted/untrusted variants sharing a package |
| `spock`, `snowflake`, `lolor`, `orioledb`, `pg_tde`, `aux_mysql` | Reject extension operands that resolve to a kernel |
| `pgedge -v 18`, `orioledb-server -v 18`, `ivorysql -v 18`, `babelfish -v 18`, `openhalo -v 19`, `openhalo-19`, `openhalo19` | Allow the explicitly selected kernel package group |
{.full-width}

The numbered alias selects its own major: `pg18-server -v 17` still selects PostgreSQL 18.
Existing fixed-version aliases such as `pgtde`, `percona-core`, and `percona-main` select PG 18.
`orioledb` retains its extension meaning; use `orioledb-server` to select the kernel explicitly.
Category aliases and normalized extension package names do not authorize kernel removal.

Each operand is checked before package deduplication. If any operand violates protection, the
entire request is rejected before sudo or the package manager runs. Adding `pg18-server` to a
request containing `pg_trgm` does not authorize the latter; argument order and `--yes` do not
change the decision. Runtime returns error code `100102` and exit status `2`. A blocked
`--plan` also exits `2`, with failed preconditions and no removal actions; structured stdout
still contains exactly one plan.

Allowed plans list the OS packages and the catalog extensions they provide, including other
extensions sharing the same package. They do not simulate additional APT/DNF dependency
removals. The [design record](/design/protected-package-removal/) explains this boundary.

## ext update {#ext-update}

Update the named packages to the versions available from the configured repositories. With no arguments, the command makes no changes.

```bash
pig ext update                   # no-op: explicit targets are required
pig ext update pg_duckdb         # update one extension
pig ext update postgis timescaledb  # update multiple extensions
pig ext update pg_duckdb -y      # auto-confirm update
pig ext update pg_duckdb -m      # refresh the catalog from the China mirror first
```

| Option | Description |
|:---|:---|
| `-v, --version` | Specify PG major version |
| `-y, --yes` | Auto-confirm update |
| `-m, --mirror` | Refresh the extension catalog from the `pigsty.cc` mirror before updating packages; package downloads still use the configured OS repositories |
{.full-width}

The command does not run SQL migrations. After the package upgrade, follow the extension's release notes and run `ALTER EXTENSION ... UPDATE` in each database where appropriate.

## ext import {#ext-import}

Download extension packages into a local repository for offline installation.

```bash
pig ext import postgis                # import PostGIS packages
pig ext import timescaledb pg_cron    # import multiple extension packages
pig ext import pg16                   # import PostgreSQL 16 packages
pig ext import pgsql-common           # import common utility packages
pig ext import -d /www/pigsty postgis # import to a selected path
```

| Option | Description |
|:---|:---|
| `-d, --repo` | Local repository directory (default: `/www/pigsty`) |
{.full-width}

If some names cannot be resolved, successfully resolved packages are still downloaded, but the
command exits with failure. Structured output preserves `requested`, resolved `packages`,
confirmed `downloaded` packages, and unresolved `failed` names. A native download failure can
also leave files in the destination; it does not imply rollback or a complete download.

On Debian/Ubuntu, virtual dependency markers such as `<virtual-package>` are excluded from
the package download list; real package dependencies remain eligible.

JSON/YAML output and `PIG_NON_INTERACTIVE=1` use non-interactive sudo. If privilege escalation
requires a password, the command fails instead of waiting for input; configure suitable sudo access first.

## ext link {#ext-link}

Link a selected PG version into the system PATH.

```bash
pig ext link 18                  # link PG 18 to PATH
pig ext link pg17                # strip the pg prefix and link PG 17
pig ext link 16                  # link PG 16 to /usr/pgsql
pig ext link /usr/pgsql-16       # link from a selected path to /usr/pgsql
pig ext link polar               # link PolarDB / PolarPG installation
pig ext link /usr/polar-17       # link from a selected PolarDB path
pig ext link null                # remove current PostgreSQL link
pig ext link none                # null / none / nil / nop / no all remove the link
```

Relative installation paths resolve from the caller's working directory. Empty paths, system
roots such as `/usr/`, and paths containing shell expansion characters or line breaks are rejected
before changing the link or profile.

This command creates the `/usr/pgsql` symlink and writes `/etc/profile.d/pgsql.sh`. Load the profile in your current shell:

```bash
. /etc/profile.d/pgsql.sh
```

## ext reload {#ext-reload}

Refresh extension metadata.

```bash
pig ext reload                   # refresh extension catalog
```

The updated catalog is stored at `~/.pig/extension.csv`.
