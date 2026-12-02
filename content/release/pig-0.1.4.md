---
title: "pig v0.1.4"
linkTitle: "v0.1.4"
date: 2025-02-12
description: "New DocumentDB and VectorChord-bm25 entries, plus Citus, TimescaleDB, PGroonga, and other updates."
tags: [catalog]
weight: 50
authors: [Vonng]
release_url: https://github.com/pgsty/pig/releases/tag/v0.1.4
---

## New extensions {#new-extensions}

The bundled catalog grew from 390 to 400 entries. [v0.1.4 catalog](https://github.com/pgsty/pig/blob/v0.1.4/cli/ext/assets/pigsty.csv)

- [documentdb_core](https://github.com/microsoft/documentdb) 0.100-0
- [VectorChord-bm25](https://github.com/tensorchord/VectorChord-bm25) (vchord_bm25) 0.1.0
- [pg_tracing](https://github.com/DataDog/pg_tracing) 0.1.0
- [pg_curl](https://github.com/RekGRpth/pg_curl) 2.4
- [xicor](https://github.com/Florents-Tselai/pgxicor) 0.1.0
- [sparql](https://github.com/lacanoid/pgsparql) 1.0
- [pgjq](https://github.com/Florents-Tselai/pgJQ) 0.1.0
- [hashtypes](https://github.com/adjust/hashtypes/) 0.1.5
- [db_migrator](https://github.com/cybertec-postgresql/db_migrator) 1.0.0
- [pg_cooldown](https://github.com/rbergm/pg_cooldown) 0.1

## Extension updates {#extension-updates}

- citus 13.0.0 -> 13.0.1
- timescaledb 2.17.2 -> 2.18.1
- supautils 2.5.0 -> 2.6.0
- VectorChord 0.1.0 -> 0.2.0
- pg_bulkload 3.1.22 (+pg17)
- pg_store_plans 1.8 (+pg17)
- pg_search 0.14.1 -> 0.15.1
- pg_analytics 0.3.0 -> 0.3.3
- pgroonga 3.2.5 -> 4.0.0
- zhparser 2.2 -> 2.3
- vectorize 0.20.0 -> 0.21.1

{{< release-card >}}
