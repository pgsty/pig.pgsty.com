---
title: "pig v1.15.0"
linkTitle: "v1.15.0"
date: 2026-12-26T16:59:41+08:00
description: "New installations default to PostgreSQL 19. Check package aliases, Pigsty templates and the updated 638-entry catalog before upgrading."
tags: [catalog, ext, postgres, sty]
weight: -8
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.15.0
---

PIG v1.15.0 changes the default PostgreSQL major on a fresh host from **18 to 19**. To keep new installations on PG 18, pass `-v 18` to `pig install` or `--pg 18` when generating a Pigsty inventory. Upgrading PIG leaves existing PostgreSQL instances in place. [Changes since v1.14.1](https://github.com/pgsty/pig/compare/v1.14.1...v1.15.0)

## PostgreSQL 19 by default {#postgresql-19}

[Package selection](/ext/#select-a-postgresql-installation) honors `-v` or `-p` first. Otherwise PIG checks `pg_config` on `PATH`, the `/usr/pgsql` link and installed versions. On a fresh host, generic packages, category aliases and PGTDE default to PG 19. The supported range remains PG 15–19.

EL 8 and Babelfish cap automatic selection at PG 18, even with PG 19 active. EL 8 lacks PGDG 19 packages. Babelfish 19 is an alpha and requires an explicit selection on a supported platform. A numbered alias fixes only its own major. Use `-v` to select the major for other packages in the same command.

```bash
pig install pgsql-main timescaledb --plan  # PG 19 on a fresh Debian 13 host
pig install pg18 age -v 18 --plan           # PG 18 for both the server and Apache AGE
pig ext add babelfish --plan                # PG 18 on a fresh host
pig ext add babelfish -v 19 --plan          # opt in to the PG 19 alpha
```

## Kernel packages and builds {#kernels}

Update scripts that use [kernel aliases](/ext/#package-aliases) before upgrading.

| Previous spelling | Use instead |
|:---|:---|
| `ivorysql18`, `ivorysql5`, `ivorysql-5` | `ivorysql -v 18` |
| `ivorysql19` | `ivorysql -v 19` |
| `openhalo19`, `openhalo-19` | `openhalo` |

IvorySQL 19 now installs a separate contrib package, as IvorySQL 18 already did. EL 8 ships only the kernel for IvorySQL 19. On a fresh host, AgensGraph and OrioleDB select PG 18 and PolarDB selects PG 17. Higher detected or requested majors fail before installation.

[Build recipes](/build/#versioned-kernels) now include `ivorysql-18-contrib` and `ivorysql-19-contrib`. The Babelfish build default moves from 17 to 18 for source downloads, dependencies and Make targets.

## Extension catalog {#catalog}

The [bundled catalog](/ext/#catalog-count) grows from 637 to **638 entries**. It adds `kyber` 0.3.0 for streaming changes to query results and updates PostGIS to 3.7.1, pgRouting to 4.1.0 and `pg_strom` to 6.2. Of the 638 entries, 565 declare PG 19 support. Check individual platforms with `pig ext avail`.

PIG skips an unmodified official snapshot from v1.11.0 through v1.14.1 in the default cache and reads the embedded catalog without changing the file. Custom catalogs retain priority. [`pig ext reload`](/ext/#ext-reload) rejects those same snapshots and empty or header-only responses. If neither mirror passes validation, PIG keeps the existing cache.

## Package and backup checks {#safety}

- If the EL 8 or Babelfish limit would change the detected major, [`pig ext rm`](/ext/#ext-rm) and `pig ext update` stop. Select the intended installation with `-v` or `-p`.
- For named extensions, PIG checks the majors declared for RPM or DEB. Removal protection still checks the owning kernel when the extension has no package for that major. `pig install -n` continues to pass native package names through unchanged.
- When [`pig pgsql del-cls` or `del-ins`](/ops/#pgsql) removes local backups, PIG verifies the backup path using the inventory’s `pg_version` or the project’s `pg_remove` role default. A missing or invalid major stops preflight.
- The bundled [Kubernetes repository signing key](/repo/#repo-key) has been refreshed.

## Pigsty 4.7.1 templates {#sty}

PIG targets Pigsty v4.7.1. The `meta`, `rich` and `ha/citus` templates default to PG 19. Use `pig sty setup --pg 18` for EL 8 targets. In `sty setup`, `-v` selects the Pigsty release. Setup preserves an existing `pigsty.yml`.

[`pig sty conf`](/sty/#structural-mutations) respects cluster and host version overrides when rewriting package aliases. `vibe`, `app/insforge` and `app/keycloak` accept PG 15–18, `app/discourse` requires 18 and Babelfish accepts 17–18. [`pig sty template`](/sty/#sty-template) reports the effective major and template warnings.

## Hardware detection {#pg-tune}

[`pig pg tune`](/pg/#pg-tune) reads memory from `/proc/meminfo` on Linux and `hw.memsize` on macOS. It measures filesystem capacity at the data directory or its nearest existing parent. It preserves the detected PostgreSQL major and falls back to 19, or 18 on EL 8.

If detection fails, PIG estimates 2 GiB per CPU for memory and 40 GiB for disk. Filesystems smaller than 1 GiB count as 1 GiB. Override the estimates with `--mem` and `--disk`.

## Upgrade {#upgrade}

[Upgrade a Linux RPM or DEB installation](/install/#update) and verify the installed version.

```bash
sudo pig update -v 1.15.0
pig version
```

A successful `pig ext reload` replaces local catalog edits. Back up any changes before refreshing the catalog as the account that runs PIG.

## SHA-256 checksums {#checksums}

```checksums
1a3f963c7e3497ba8161ba183c854fd5dad05f49657fad901f74b826c7fad235  pig-1.15.0-1.aarch64.rpm
51de7055dfa6d5c72c424cf2f506c780a1f1bc36b64d28edd303cb4cae86e7ff  pig-1.15.0-1.x86_64.rpm
1f2327f396f4d75a0cd4fdba0b6d6c4bc5e597466d4ae024993f58a44be82ebe  pig-v1.15.0.darwin-amd64.tar.gz
64a83b03baf8170779dfd6744c6eb64ff1ebfe7b9adfc150aeae68efda00f148  pig-v1.15.0.darwin-arm64.tar.gz
4096c2a582b16e6890c8258bec9eaff788851bcc71b6a0b2756d2f627ec56ae7  pig-v1.15.0.linux-amd64.tar.gz
ad5bb50801ecbcc816aba2fbb6193cc722dab179f7bc1f38cc8a8f90f120f3c8  pig-v1.15.0.linux-arm64.tar.gz
78184cdd272f79f6f34c4d8718dd103fc7749515c16f916185b007d7730b8c9b  pig_1.15.0-1_amd64.deb
f926e944ef1b532f04ced791041ae96f16e147dc53bf8d15e9755f435da39a92  pig_1.15.0-1_arm64.deb
```

[Download the SHA-256 manifest](https://github.com/pgsty/pig/releases/download/v1.15.0/checksums.txt)

{{< release-card >}}
