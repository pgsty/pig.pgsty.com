---
title: "Selecting server tools for a PostgreSQL data directory"
linkTitle: "Instance server tools"
date: 2026-12-12
lastmod: 2026-12-14
description: "How PIG identifies the installation that owns a data directory and keeps that choice across a restore or a physical fork."
tags: [postgres, pitr]
weight: 85
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-12-12<br>
> **Status:** Released in [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0). Implemented in [`40c1da1`](https://github.com/pgsty/pig/commit/40c1da1899bd4f6ec9af7364eaded52799c19807). The decision extends the same-major selection in [v1.13.0](https://github.com/pgsty/pig/releases/tag/v1.13.0).<br>
> **Current reference:** [PostgreSQL](/pg/) and [point-in-time recovery](/pitr/)<br>
> **Scope:** Local server tools, instance-bound SQL, physical forks and managed recovery.

## Decision {#decision}

Choose server tools from a discovered local installation that agrees with the data directory. Keep that choice across operations that can remove `postmaster.opts`. SQL clients can come from another installation of the same major when PIG can establish the connection target independently.

## Context {#context}

[The original selection rule](https://github.com/pgsty/pig/commit/ce71a981f6e7e20be65543e6d15fa4dbb3ade166) distinguished PGDG and Mimus on hosts with multiple installations. Discovery can miss an installation, for example when extension scanning fails. A delta restore can remove the options file, and fork configuration deliberately clears the source startup arguments. Discovering an ambiguity after stopping a service makes recovery harder.

## Alternatives {#alternatives}

The active `pg_config` selects convenient client tools but can change independently of the instance. Copying all startup options can carry the source port and data directory into a fork. Executing the path in an options or metadata file would give that file control over which program runs.

## Contract {#contract}

- Match `PG_VERSION` and any recorded executable against local discoveries, including when only one candidate remains. Accept equivalent symlinks. An absent record permits an unambiguous match. An unreadable or contradictory record blocks selection.
- Check the tools needed by stop and restart in both plan and execution. A blocked plan has no actions and no required execution step. Without `-O`, restart must verify a complete, readable, single-line options record before stopping. Require the final newline and bound the read to 1 MiB plus one byte to detect truncation. A plain start or stop does not need that record.
- Before automatic recovery, match backup database ID and repository key, verify the major and retain the installation before stopping services. Check it again after restore. Failure to select tools cannot trigger forced shutdown. A stopped target with `--no-restart` needs no startup tools.
- A physical fork can store `target.server_path` in `fork.json`. Treat it as matching evidence only. Check it before starting or changing the port. Older copies can acquire the field from their own startup record.
- Check that the database OS user can run `psql`, with fallback within the selected major. Check before stopping services when automatic recovery requires SQL confirmation.
- Bind SQL to a verified local postmaster, port and socket. Remove `PGHOSTADDR`, `PGSERVICE` and `PGSERVICEFILE` after switching users. Verify the data directory in each recovery and LSN result. Without positive evidence of recovery or a successful SQL query, report a running instance’s role as `unknown`.

## Impact {#impact}

An operator may need to select a backup set or start an older fork once using the correct installation. Copy-only workflows remain available without local server tools. [File restore](/pb/) retains its own scope.

## Verification {#verification}

Exercise same-port standby and primary instances with conflicting libpq defaults. Check that an invalid restart leaves the original PID running. Exercise a single conflicting installation, two candidates, missing extension directories and symlinks. Simulate removal of the options file during restore. Check early refusal before any service change, cold and hot fork prechecks, later port changes, bound SQL, and agreement between plans and execution.

## Current status {#status}

Implemented on 2026-12-12. The [v1.13.0 source](https://github.com/pgsty/pig/tree/bc3ebbdb2bd60e7e7cde4b9cfea8421a890a3908) is the baseline. These refinements shipped in [PIG v1.14.0](/release/pig-1.14.0/).
