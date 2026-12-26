---
title: "PostgreSQL 19 Lifecycle Window and Default Major Decoupling"
linkTitle: "PostgreSQL 19 Lifecycle"
date: 2026-11-21
lastmod: 2026-12-26
description: "How PostgreSQL 19 entered the active window and later became the default while older majors remained explicitly selectable."
tags: [ext, repo, build, sty]
weight: 98
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-11-21<br>
> **Status:** Released in [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0). Mimus package aliases and same-major instance control shipped in [v1.13.0](https://github.com/pgsty/pig/releases/tag/v1.13.0).<br>
> **Preserving TimescaleDB in PG 19 templates:** Released in [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0).<br>
> **Platform defaults, kernel selection and stale catalog handling** Released in [v1.15.0](/release/pig-1.15.0/) on 2026-12-26.<br>
> **Current reference:** [`pig ext`](/ext/), [`pig repo`](/repo/), [`pig build`](/build/), [`pig sty`](/sty/), [`pig pg tune`](/pg/#pg-tune)<br>
> **Scope:** Active PostgreSQL major window, default major selection, legacy explicit version operations, repository modules, build toolsets, Pigsty template mutations, and version-gated tuning parameters.

## Decision {#decision}

Promote PostgreSQL 19 from Beta to the active support window (`19, 18, 17, 16, 15`) and retire
end-of-life PostgreSQL 14 from active lifecycle defaults, availability matrices, repository
bundles, build toolsets, and Pigsty template configuration.

Select the recommended default independently of the newest active major. The [initial release](https://github.com/pgsty/pig/commit/f58d22004af8f220b01a92d18604031134f2787f) kept 18 as the default when 19 entered the window.
The general default is now 19, following [Pigsty's change](https://github.com/pgsty/pigsty/commit/fa669f2d6f2023b57bf404e8776375ed0d57ddfb). EL 8 lacks PGDG 19 packages and the Babelfish 19 build is an alpha. Both therefore default to 18.

Retain retired majors (`10–14`) as explicitly addressable legacy versions for package installation,
extension management, local installation discovery and protected kernel removal. Dynamic category
aliases for a retired major require rows in a custom or historical catalog. The bundled EL
definitions have retired the `pgdg14` repository.

## Context {#context}

In [`v1.11.0`](https://github.com/pgsty/pig/releases/tag/v1.11.0) (commit
[`365bf12`](https://github.com/pgsty/pig/commit/365bf1282fdb)), PIG modeled `18, 17, 16, 15, 14` as
active stable majors and `19` as a Beta target. Multiple subsystems coupled implicit default
selection directly to `PostgresLatestMajorVersion()`:

- `pig install`, `pig ext add/rm/update/import`, and unversioned `pgsql-<category>` aliases defaulted
  to the highest active version (`18`) only because `19` was still outside the active slice.
- `pig sty conf -v 19` injected the `beta` repository module and emitted Beta warnings.
- `cli/repo/assets/repo.yml` pointed PG 19 at `testing` repositories and included EOL `pgdg14` and
  `pgdg14-nonfree`, while upstream PGDG published GA `yum/19` repositories for RHEL 9 and 10 only
  (dropping RHEL 8 and Debian 11 for PostgreSQL 19).
- `pig pg tune` emitted `io_workers` for every `pgVersion >= 18`, even though PostgreSQL 19 removed
  static `io_workers` in favor of `io_min_workers` and `io_max_workers`.

Advancing the active list to include `19` without decoupling the default major or gating `el8` and
`io_workers` would silently switch unpinned installs to PostgreSQL 19, break `pig build tool` on
EL 8, and emit invalid PostgreSQL 19 configuration lines.

## Alternatives considered {#alternatives}

- **Advance the default major immediately to PostgreSQL 19.** Rejected because third-party extension
  coverage and Pigsty configuration templates still target PostgreSQL 18 by default during early
  PostgreSQL 19 adoption.
- **Keep PostgreSQL 14 in the active window and `pgdg` repository module.** Rejected because
  PostgreSQL 14 has reached upstream end of life; keeping it in `pgdg` and `build tool` adds
  unneeded repository metadata and build dependencies on every fresh host.
- **Drop `10–14` from alias generation and `-v` resolution completely.** Rejected because operators
  managing existing PostgreSQL 14 (or older) hosts still need `pig ext`, `pig pg`, `pg14*` aliases,
  and kernel removal safeguards to work when compatible repositories or local installations exist.
- **Remove the `beta` repository module and `--beta` flags outright, or leave `beta` empty until
  PG 20 Beta1.** Rejected because PGDG already publishes PostgreSQL 20 testing repositories for
  EL 9/10 (`yum/testing/20`) and exposes component `20` in `pgdg-testing` for Debian 12/13 and
  Ubuntu 22/24/26; advancing the opt-in Beta target directly to PostgreSQL 20 keeps `beta`,
  `--beta`, `pg20*` aliases, and `pig sty conf -v 20` immediately usable for PG 20 testing while
  leaving `beta` safely empty on unsupported `el8` and `d11`.

## Contract {#contract}

On the EL 9 and 10 families, PGDG packages require at least EL 9.7 and 10.1 respectively (OpenSSL 3.5). Within the active PostgreSQL window, PIG checks a contrib module’s declared majors before selecting its shared server or contrib package. The [original cache rule](https://github.com/pgsty/pig/commit/cf56d6ca971835b78b2bbcc45bb311270ccbbc74) covered v1.11.0. PIG now compares SHA-256 digests against official snapshots from v1.11.0 through v1.14.1. It skips exact matches in the default cache and during concurrent mirror validation. File age and row counts cannot distinguish an old snapshot from a local edit. An explicit path or customized cache keeps precedence. If every response fails validation, the cache stays intact.

- **Version tiers & platform bounds (`internal/pgver`, consolidated from `cli/ext` in `4f163cf3c276d2c3f65ebd253c4b36931c0f00f1`):**
  - `ActiveMajors` is `[19, 18, 17, 16, 15]`.
  - `DefaultMajor` is `19`. `BetaMajor` is `20` (PG 20 testing/devel).
  - `LegacyMajors` is `[14, 13, 12, 11, 10]`.
  - `SupportsOS(osCode, ver)` centralizes the OS × PostgreSQL compatibility boundary (`el8` and
    `d11` stop at PG 18; `el7` stops at PG 15) across `cli/ext`, `cli/build`, and `cli/sty`.
- **Implicit defaults vs. explicit targets:**
  - On a fresh host, generic packages, PGTDE, unversioned `pgsql-<category>` aliases and `pig pg tune` normally fall back to 19. EL 8 uses 18. Tuning preserves a detected instance's major.
  - EL 8 and requests for Babelfish or its bundled extensions cap the implicit package target at 18. Unversioned operands in a batch share one major. Explicit `-v` or `-p` selections remain subject to package availability. If the cap would change the detected major, `ext rm` and `ext update` require an explicit selection.
  - Local `DetectPostgres()` installation discovery prefers the highest installed major (for example,
    an installed PostgreSQL 19 instance takes precedence when multiple versions exist and none is on
    `PATH`) while still discovering `10–14` installations.
  - Numbered static aliases (`pg10*`–`pg20*`), dynamic category aliases (`pg10-<cate>`–`pg20-<cate>`),
    and protected removal checks cover all known majors (`10–20`), with Beta `pg20-<cate>` borrowing
    the PG 19 PGDG-origin matrix.
- **Catalog & availability matrices (`cli/ext`):**
  - Embedded `extension.csv` was refreshed to the `2026-11-24` 627-entry snapshot (adding
    PostgreSQL 19 contrib entries `pg_plan_advice` and `pg_stash_advice`), and further updated in
    `8237d8974a9aff97092fe670b00d0ca92ab30a2b` to **632 entries** (`525` distinct
    packages, `462` non-contrib matrix families) with live native PostgreSQL 15–19 availability
    matrices (`33,475` available, `0` missing, and `3,485` not-applicable cells).
  - `pig ext avail` text and structured outputs filter matrix summaries and entries to the active
    `15–19` window (`80` cells across 8 OS releases × 2 architectures × 5 active majors). Single-extension
    tables render `PkgNA` (`N`) cells as dimmed `n/a` (distinct from blank `M` missing cells), while
    global `pig ext avail` includes the active majors supported by the OS and any private kernel available for that architecture. On EL 8, IvorySQL 6.0 adds a PG 19 column.
  - Active majors (`15–19`) use exact native matrix cells for each package, OS and architecture. Retired majors (`10–14`) remain explicitly operable for direct extension packages,
    static aliases (`pg14*`), and removal safeguards; dynamic category aliases fall back to non-fork
    `rpm_pg`/`deb_pg` declarations when present in a catalog (the refreshed PG 15–19 catalog no longer
    declares PG 14 entries).
- **Repositories (`cli/repo`):**
  - Add `pgdg19` for EL 9 and EL 10 (`x86_64`, `aarch64`) across `default`, `china`, and `europe`
    mirrors; filter module memberships per OS/arch so EL 9/10 `pgdg` contains `pgdg-common` plus
    `pgdg19`–`pgdg15`, EL 8 `pgdg` omits `pgdg19`, and EL 7 `pgdg` contains `pgdg-common` and `pgdg15`.
  - Remove `pgdg14`, `pgdg14-nonfree`, and `pgdg19-beta`; align `pgdg15-nonfree` through
    `pgdg18-nonfree` on `skip_if_unavailable=1`.
  - Advance the `beta` module to PostgreSQL 20 testing: `pgdg20-beta` (`yum/testing/20`, EL 9/10,
    `x86_64`/`aarch64`, `module_hotfixes=1`) and `pgdg-beta` (`${distro_codename}-pgdg-testing main 20`,
    Debian 12/13 and Ubuntu 22/24/26, `x86_64`/`aarch64`). On `el8`, `el7`, and `d11` where PG 20
    testing is unavailable, `beta` remains an empty compatibility module (`[]`) that writes no
    repository file, omits `file_path` in structured results, returns a clean empty result from
    `pig repo info beta`, does not interfere with replacement rollback, and fails closed before
    backing up active repositories when `pig repo set` selects only empty modules.
- **Build & Pigsty configuration (`cli/build`, `cli/sty`, `cmd`):**
  - `pig build tool` installs server/devel packages for `15–19` on EL 9/10 and `15–18` on EL 8
    (plus `openssl-devel` across EL 8/9/10), and gates future Beta packages through `pgver.SupportsOS`.
  - `pig build pgrx` defaults to `cargo-pgrx 0.20.1`, resolves Cargo across `CARGO_HOME`,
    `~/.cargo/bin/cargo`, and `PATH`, validates OS-compatible `--pg` targets, and fails fast when
    requested or auto-detected Linux `pg_config` paths are absent.
  - `pig build dep`, `pig build ext`, and `pig build pkg` validate `--pg` against OS-supported
    installable majors, pick OS-compatible `rpm_pg`/`deb_pg` defaults (for example, PG 18 on `el8`),
    fail fast when an extension resolves to zero compatible targets, propagate explicit `--pg`
    environment variables (`PG_VERSIONS`, `PG_SUPPORTED_VERSIONS`, and single-major `PG_MAJOR` /
    `PG_CONFIG`) to Debian `make` builds, and update `libpgfeutils` sources to PG 15–19 (`15.20`–`19.0`).
  - OpenHalo uses the PG19 recipe for source download, dependency lookup, and Make.
    The installation aliases `openhalo` and `openhalodb` select `openhalodb-19`.
    The retired forms `openhalo19` and `openhalo-19` are rejected. Removal protection blocks `ext rm aux_mysql` because
    the kernel package contains that extension.
    [OpenHalo 19.0.0 upstream release](https://github.com/pgsty/openhalo/releases/tag/v19.0.0) ·
    [Build reference](/build/#openhalo) · [Removal contract](/ext/#ext-rm)
  - The Mimus 19 package contract was accepted on 2026-12-11. `mimus` selects the kernel and contrib. `mimus-extra` selects all 17 separately packaged Mimus extensions, including those an instance may never load. PIG installation, offline import and the Pigsty template use the same two groups. This keeps a complete installation reproducible across both package families. [Mimus package aliases](/ext/#mimus)
  - On a host with two kernels of the same major, `PG_VERSION` identifies only the major. Match the server path in the instance's `postmaster.opts` to a discovered installation before invoking its server tools. If the path cannot be matched, leave the choice to the operator. [Instance control](/pg/#service-control-commands)
  - `pig build repo --beta`, `pig build tool --beta`, and `pig build pgrx --beta` target PostgreSQL 20
    testing/beta on supported platforms (EL 9/10, Debian 12/13, Ubuntu 22/24/26; safely skipped on
    `el8` and `d11`).
  - `pig sty conf` keeps the local template's declared major unless explicitly overridden. `--pg 19` needs no beta repository. `--pg 20` adds `beta` and emits a warning on templates that allow it. EL 8 warns on unsupported selections because the target OS may differ from the controller's. `app/discourse` requires 18. `app/insforge` and `app/keycloak` stop at 18. A single `pg-meta` pin in `demo/wool` is changed in place.
  - The [earlier Citus change](https://github.com/pgsty/pig/commit/091fd715294251721640a411213a69324051c679) kept a temporary exception for TimescaleDB. Pigsty's [RPM](https://github.com/pgsty/pigsty/blob/02fb386dbc8a918d16ceb3948a23cb08de93edac/roles/node_id/vars/el9.x86_64.yml) and [DEB](https://github.com/pgsty/pigsty/blob/02fb386dbc8a918d16ceb3948a23cb08de93edac/roles/node_id/vars/d12.x86_64.yml) package maps now include both extensions for PG 19. When selecting 19, [PIG keeps](https://github.com/pgsty/pig/commit/faa8d09393025028043b86f5a2d917791647548a) the package declarations, preload lists and database extensions from the template. Leave generic aliases such as `pgsql-time` and `pgsql-olap` intact. Apply the usual version rewrite to explicit aliases such as `pg18-time`. The [template constraints](/sty/#structural-mutations) still apply, including the Apache AGE dependency in `vibe`. Template defaults stay unchanged.
  - The [earlier mapping](https://github.com/pgsty/pig/commit/daee3b2d44fd52f43e4e531ef8c8123324123c15) selected just the kernel for IvorySQL 19. The [RPM](https://github.com/pgsty/rpm/blob/0441a381d9f139c607150d25ec3d3d15807efa66/rpmbuild/SPECS/ivorysql-contrib.spec) and [DEB](https://github.com/pgsty/deb/blob/99f3b7105a76ab1caa7bdcf202c8ebcd9889b664/debbuild/ivorysql-contrib/versions.mk) recipes now package contrib separately for 18 and 19. Use `ivorysql-<major>-contrib` for the package, source bundle prefix and Make target so all three select the same major. The [build](/build/#versioned-kernels) defaults to 19, or 18 on EL 8. EL 8 has only the core package for IvorySQL 19, so `ivorysql -v 19` there selects just the kernel. Babelfish defaults to 18 for source downloads, dependencies and builds. [pgEdge and Babelfish](https://github.com/pgsty/pig/commit/a20f0e42ba956c6f9584cd5e257cfeb2e160eaca) accept explicit PG 19 targets.

- **Parameter tuning (`cli/postgres`):**
  - `pig pg tune` emits `io_workers` only when `pgVersion == 18`, omitting it on PostgreSQL 19+.

## Consequences {#impact}

PostgreSQL 19 packages, extensions, build environments, and Pigsty configurations work out of the
box on EL 9/10, Debian 12/13, and Ubuntu 22.04/24.04/26.04 without Beta flags. Existing Pigsty projects can pin a different major. For an EL 8 deployment, select `--pg 18` when the Pigsty template defaults to 19. The controller OS does not determine the inventory's target. Existing
PostgreSQL 14 environments retain explicit CLI operability when their repositories remain configured
on the host, while new hosts no longer pull EOL PostgreSQL 14 repository definitions.

The mirrors must publish matching catalogs for `pig repo reload` and `pig ext reload`. A successful reload replaces local edits. When a released Pigsty catalog still points `pg_tde` to the old Percona system packages or the PG 18-only 2.2.x source bundle, PIG loads the embedded provider, matrix, and sources together. The cache on disk keeps its original contents.

## Verification and evolution {#verification}

On 2026-12-26, package headers confirmed `ivorysql-19-contrib` on 14 OS and architecture combinations and `ivorysql-18-contrib` on all 16. EL 8 supplied only the PG 19 kernel for that major. On Debian 13 and EL 9 (arm64), tests used cached sources and recorded the dependency and Make commands for both majors.

The lifecycle and catalog changes through 2026-11-24 were implemented in PIG commits
[`b36d683`](https://github.com/pgsty/pig/commit/b36d683585c3),
[`461339c`](https://github.com/pgsty/pig/commit/461339ceb7a6),
[`a7061b1`](https://github.com/pgsty/pig/commit/a7061b14ef0e),
[`52847f4`](https://github.com/pgsty/pig/commit/52847f47155b),
[`ba77eac`](https://github.com/pgsty/pig/commit/ba77eacc1f3e),
[`9d16584`](https://github.com/pgsty/pig/commit/9d16584eda9f), and
[`9bf3093`](https://github.com/pgsty/pig/commit/9bf3093f8e10)
and verified locally with:

- `git diff --check`, `go vet ./...`, `go mod verify`, `make gr-check`, `actionlint`, and `govulncheck ./...`
- `go test -shuffle=on -count=1 ./...` (26/26 packages)
- `go test -race -shuffle=on -count=1 ./cli/ext ./cli/repo ./cli/build ./cli/sty ./cli/postgres`
  and CI `./cmd` race regressions (`-count=3` on both CI shuffle seeds)
- `staticcheck ./...`, `golangci-lint run --enable-only gocognit,gocyclo --tests=false`, and `deadcode ./...`
- `make docs-check` (Hugo build, `bin/check_markdown.py`, `bin/check_design.py`, and `bin/check_internal_links.py`)

On 2026-11-25, `go test ./cli/build ./cli/ext -run 'OpenHalo|RemovalSafety'` passed for
PIG commit `e85d512d97dc244f846a18266bc4cd62c07233f0`.
EL 9 and Debian 12 container checks unpacked the local recipe bundles with `pig build spec`.
They verified the PG19 Make target with `make -n` and checked that the retired goals fail.

Generate separate candidates with `pig sty conf rich -s -O rich-default.yml` and `pig sty conf rich --pg 19 -s -O rich-19.yml`. Check for PG 18 and 19 respectively. Both inventories should declare the TimescaleDB package, preload library and database extension. Repeat with `ha/citus` for Citus. For `demo/kernel`, omit `--pg` and check the PG 19 cluster's Citus declarations.

Running `-v 19` on all 54 templates at
Pigsty `d71d9de` produced 46 inventories accepted by Ansible. The eight unsupported kernel
templates exited with code 2. The PIG implementation and tests are in local revision `7e83badf515b`. [Pigsty templates](https://github.com/pgsty/pigsty/tree/d71d9de86bf63aa4aa2886baeb542af66dbdfba6/conf)

When PostgreSQL 20 reaches GA, advance `pgver.ActiveMajors` to `[20, 19, 18, 17, 16]` and
retarget `pgver.BetaMajor` and `beta` repositories to PostgreSQL 21 testing.

On 2026-12-03, PIG snapshot `c566ce921107` built both PGTDE majors from source on Debian 12 and Rocky Linux 9 (arm64). The drill fetched the recipes with `pig build spec -f`, then ran `pig build get pgtde-N` and `pig build pkg pgtde --pg N` for each major `N` (18 or 19). The DEB recipe matched revision `0d776c31` and the RPM recipe matched `268341b7`. All SHA-256 checks passed on both platforms (12 source files for PG 18 and 14 for PG 19). [Build reference](/build/#versioned-kernels)

For arm64, the drill indexed each build in a local package repository. For x86_64, it installed the packages directly from the public Pigsty repositories on the same two distributions. In all eight cases, the plan and execution of `pig install -v N pgtde` selected the kernel and contrib, and `CREATE EXTENSION pg_tde` succeeded. Percona Server 18.7.1 reported extension version 2.2, and 19.0.1 reported 2.3. After a checkpoint and server restart, `pg_tde_is_encrypted` returned true for both the table and its primary-key index, and a query read back the value inserted before restart.

A Debian 12 arm64 container ran local revision `91aafbff3888` offline with the original catalogs from PIG v0.7.0, v1.0.0, v1.4.0, v1.6.0, and v1.11.0. For each catalog, `pig ext add pg_tde --plan` selected the requested 18 or 19 kernel, `pig install pgtde --plan` included its contrib package, and `pig ext rm pg_tde --plan` reported the protected kernel. `pig build get pgtde-18` and `pig build get pgtde-19` selected their respective cached manifests and source files.

On 2026-12-11 both public PGSTY PGSQL mirrors listed the kernel, contrib and all 17 Mimus extensions for each of the 14 supported OS and architecture combinations. Debian 13 arm64 installed all 19 runtime packages from the public repository. [PIG implementation](https://github.com/pgsty/pig/commit/ce71a981f6e7e20be65543e6d15fa4dbb3ade166) · [RPM recipes](https://github.com/pgsty/rpm/blob/a0ffc0054b7edf87783b699dba71f5b443c59041/rpmbuild/SPECS/mimus/README.md) · [DEB recipes](https://github.com/pgsty/deb/tree/21bb02e3c654bc0022038226894c2ef93dd6cfef/debbuild/mimus/components)

## Current status {#status}

On 2026-12-26, tests on EL 8, EL 9 and Debian 13 (amd64 and arm64) loaded the v1.14.1 cache and refreshed it from the two mirrors. The embedded and refreshed catalogs both resolved `kyber`. The new defaults and cache checks shipped in [v1.15.0](/release/pig-1.15.0/).

PIG v1.12.0 embeds 632 catalog entries and supports PG 15–19 as active majors. The v1.11.0 catalog contained 625 entries. [v1.12.0 source](https://github.com/pgsty/pig/commit/f58d22004af8f220b01a92d18604031134f2787f) · [v1.11.0 release](https://github.com/pgsty/pig/releases/tag/v1.11.0)

On 2026-12-03, each catalog CSV was downloaded, counted without its header, and hashed as raw bytes. The China mirror returned 632 entries and matched the embedded snapshot at `1b81ee63a58a002c432fe51bf1224ab7b546b3d2` (SHA-256 `a49820db750156c1c8e7ad7882e2025e8d6f23219c111e03f5a6c620d212bd2d`). Its matrix contained 33,475 available, 20 missing and 3,465 not-applicable cells. The global mirror returned 628 entries (SHA-256 `8637a92514925dc20c7996265acfc2c8f73ab39fd587900d3abec81c65132996`). [China mirror catalog](https://repo.pigsty.cc/ext/data/extension.csv) · [Global mirror catalog](https://repo.pigsty.io/ext/data/extension.csv)
