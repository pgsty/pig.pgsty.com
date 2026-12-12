---
title: "pig v1.12.1"
linkTitle: "v1.12.1"
date: 2026-12-08
description: "更新 30 个扩展的版本，补齐上一版目录中 PostgreSQL 19 的全部 26 个缺包组合。"
tags: [ext, catalog]
weight: -3
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.12.1
---

PIG v1.12.1 更新了内置扩展目录。12 月 8 日的快照保留了原有 632 个条目的名称和 ID，更新了 161 条记录，其中 30 个扩展的版本号有变化。[与 v1.12.0 的差异](https://github.com/pgsty/pig/compare/v1.12.0...v1.12.1)

## PostgreSQL 19 软件包 {#packages}

上一版目录里，5 个包族在 PostgreSQL 19 上共有 26 个缺包组合。本版已全部补齐，覆盖 x86_64 和 aarch64 两种架构。

| 平台 | 新补齐的 PG 19 软件包 |
|:---|:---|
| Debian 12/13、Ubuntu 22.04/24.04/26.04 | `pg_variables` |
| EL 9/10 | `jsquery`、`pg_failover_slots`、`pllua`、`plprofiler` |

462 个非 contrib 包族、16 种系统与架构组合、PG 15–19 五个大版本，共有 33,707 个组合有包，3,253 个组合不适用。用 `pig ext avail <名称>` 可以查看单个软件包的情况。[可用性查询](/zh/ext/#ext-avail)

## 升级时留意 {#upgrades}

- Citus 按 PostgreSQL 大版本提供不同的软件包。PG 17–19 对应 15.0.0，PG 16 对应 14.4.1，PG 15 对应 13.6.0。上游没有为 `citus` 和 `citus_columnar` 提供从 14.3-1 直接升至 15.0-1 的 SQL 脚本，换包前请先确认迁移路径。
- IvorySQL 6.0 在 EL 8 的两种架构上都提供了自己的 PG 19 内核。Babelfish 的 PG 19 包采用 7.0.0-alpha1 开发版。
- MobilityDB 1.3.3 包含 `mobilitydb_datagen`，上游没有为这个组件提供从 1.3.2 升至 1.3.3 的 SQL 脚本。已安装 `anon` 的数据库需要按 PostgreSQL Anonymizer 3.4 的升级说明重建扩展。[打包记录](https://github.com/pgsty/pgext/blob/3f78bffee4a19a1903a32f6da016b1f18f310d17/db/changelog.csv)

用 `pig sty conf` 生成 Pigsty 配置时，如果为 Citus 集群指定 PG 19 或 20，PIG 会沿用模板原有的大版本。Babelfish 模板可选 PG 17、18。[配置模板的版本规则](/zh/sty/#structural-mutations)

全新安装会读取内置快照。如果用的是 v1.12.0 的目录缓存，请先备份对 `~/.pig/extension.csv` 的本地修改，再用实际运行 PIG 的账号执行 `pig ext reload`。[安装或更新 PIG](/zh/install/) · [刷新扩展目录](/zh/ext/#ext-reload)

## 扩展版本变化 {#versions}

内置 CSV 于 12 月 8 日从 `pgext.pig` 视图导出。下表按扩展名对比两版目录的 `version` 字段。[PGEXT 导出命令与数据版本](https://github.com/pgsty/pgext/blob/3f78bffee4a19a1903a32f6da016b1f18f310d17/Makefile#L64) · [内置 CSV](https://github.com/pgsty/pig/blob/v1.12.1/cli/ext/assets/extension.csv)

| 扩展 | v1.12.0 目录 | v1.12.1 目录 |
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

## SHA-256 校验和 {#checksums}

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

[下载 SHA-256 校验清单](https://github.com/pgsty/pig/releases/download/v1.12.1/checksums.txt)

{{< release-card >}}
