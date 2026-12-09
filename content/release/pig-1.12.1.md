---
title: "pig v1.12.1"
linkTitle: "v1.12.1"
date: 2026-12-08
description: "30 extension version updates and packages for all 26 PostgreSQL 19 gaps in the previous catalog."
tags: [ext, catalog]
weight: -3
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.12.1
---

PIG v1.12.1 refreshes the bundled extension catalog. All 632 entries keep their names and IDs. The December 8 snapshot updates 161 records, including 30 extension version changes. [Changes since v1.12.0](https://github.com/pgsty/pig/compare/v1.12.0...v1.12.1)

## PostgreSQL 19 packages {#packages}

The previous catalog listed 26 missing PostgreSQL 19 packages across five package families. The new matrix has packages for all 26 combinations, on both x86_64 and aarch64.

| Platforms | Newly available for PG 19 |
|:---|:---|
| Debian 12/13 and Ubuntu 22.04/24.04/26.04 | `pg_variables` |
| EL 9/10 | `jsquery`, `pg_failover_slots`, `pllua`, `plprofiler` |

Across 462 non-contrib package families, 16 platform/architecture combinations, and PostgreSQL 15–19, the matrix records **33,707 available** combinations and **3,253 inapplicable** combinations. Check individual packages with `pig ext avail <name>`. [Availability reference](/ext/#ext-avail)

## Changes that affect upgrades {#upgrades}

- Citus packages are 15.0.0 for PG 17–19, 14.4.1 for PG 16, and 13.6.0 for PG 15. For `citus` and `citus_columnar`, upstream supplies no direct SQL upgrade script from 14.3-1 to 15.0-1. Check the migration path before changing packages.
- IvorySQL 6.0 supplies its own PG 19 kernel on EL 8 for both architectures. The PG 19 Babelfish packages use the 7.0.0-alpha1 development port.
- MobilityDB 1.3.3 includes `mobilitydb_datagen`. Databases using that component have no upstream SQL upgrade script from 1.3.2 to 1.3.3. Existing `anon` installations need the PostgreSQL Anonymizer 3.4 extension recreation procedure. [Packaging notes](https://github.com/pgsty/pgext/blob/3f78bffee4a19a1903a32f6da016b1f18f310d17/db/changelog.csv)

When generating a Pigsty Inventory, `pig sty conf` keeps the Citus template’s original major for PG 19 or 20 requests. The Babelfish template accepts PG 17 and 18. [Inventory template behavior](/sty/#structural-mutations)

A fresh installation reads the bundled snapshot. If you use a cached v1.12.0 catalog, back up any edits to `~/.pig/extension.csv`, then run `pig ext reload` as the account that uses it. [Install or update PIG](/install/) · [Catalog refresh](/ext/#ext-reload)

## Extension versions {#versions}

The bundled CSV is the December 8 export of the `pgext.pig` view. The table compares its `version` column with v1.12.0. [PGEXT export command and input revision](https://github.com/pgsty/pgext/blob/3f78bffee4a19a1903a32f6da016b1f18f310d17/Makefile#L64) · [Bundled CSV](https://github.com/pgsty/pig/blob/v1.12.1/cli/ext/assets/extension.csv)

| Extension | v1.12.0 catalog | v1.12.1 catalog |
|:---|:---|:---|
| `anon` | `3.3.2` | `3.4.0` |
| `babelfishpg_common` | `6.2.0` | `7.0.0` |
| `babelfishpg_tsql` | `6.2.0` | `7.0.0` |
| `citus` | `14.3.0` | `15.0.0` |
| `citus_columnar` | `14.3.0` | `15.0.0` |
| `fsm_core` | `1.2.0` | `1.4.0` |
| `ivorysql_ora` | `1.0` | `1.1` |
| `mobilitydb` | `1.3.2` | `1.3.3` |
| `mobilitydb_datagen` | `1.3.2` | `1.3.3` |
| `pg_agent_gate` | `0.4.4` | `0.4.5` |
| `pg_cardano` | `1.2.1` | `1.2.3` |
| `pg_dbms_job` | `2.0` | `2.1.0` |
| `pg_fts` | `1.18.1` | `1.18.6` |
| `pg_grammar_guard` | `0.4.10` | `0.5.0` |
| `pg_kpart` | `1.0` | `2.0` |
| `pg_living_assertions` | `0.5.11` | `0.5.12` |
| `pg_local_cache` | `3.1.0` | `3.1.1` |
| `pg_pinyin` | `0.0.9` | `0.0.10` |
| `pg_plan_guard` | `1.1.12` | `1.2.0` |
| `pg_promise_guard` | `0.2.11` | `0.2.12` |
| `pg_stat_ch` | `0.4.2` | `0.4.3` |
| `pg_textsearch` | `1.6.0` | `1.6.1` |
| `pg_tre` | `4.6.6` | `4.6.7` |
| `pg_turbovec` | `2.16.4` | `2.17.0` |
| `pgx_ulid` | `0.3.0` | `0.3.1` |
| `pljs` | `1.0.5` | `1.0.6` |
| `provsql` | `1.14.0` | `1.14.1` |
| `tds_fdw` | `2.0.5` | `2.0.6` |
| `timescaledb` | `2.32.1` | `2.32.2` |
| `timescaledb_toolkit` | `1.29.0` | `1.30.0` |

## SHA-256 checksums {#checksums}

```checksums
bd8415400db303603a2f61fd0f8c742e41b49746b649231f5bdca759a8d9b5b9  pig-1.12.1-1.aarch64.rpm
4ee47cab985f5e1e4195d19d454bf7bfa200605add3ab30d60a03e9e0b60e583  pig-1.12.1-1.x86_64.rpm
e5eb8b3f09ceb7c71d6260baa75a5abdfca52e2fee514418d19781bae9fe03a2  pig-v1.12.1.darwin-amd64.tar.gz
453a4173ce6a70df2085be678ab214966d6892aedba39cc7ddc9f2cc6c51040d  pig-v1.12.1.darwin-arm64.tar.gz
046ce28b0ccd5cdec82fb693023543d57b07c441325b1f9fceb8e0c2af3515d0  pig-v1.12.1.linux-amd64.tar.gz
407d221c7057758e22b2ca1e70477e60cd12ef9e98b9d4cfa4ff954cf065866d  pig-v1.12.1.linux-arm64.tar.gz
2d69072511b704025d1c02bfde93296ddd2a2bb609687645c788a2173f14693c  pig_1.12.1-1_amd64.deb
168a045c46d0daf87438415d150e348c1f7573f7e3224d30aebfe6bea1eb5b71  pig_1.12.1-1_arm64.deb
```

[Download the SHA-256 manifest](https://github.com/pgsty/pig/releases/download/v1.12.1/checksums.txt)

{{< release-card >}}
