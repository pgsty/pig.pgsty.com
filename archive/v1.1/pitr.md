---
title: "pig pitr"
description: "Roll a PostgreSQL instance back to a point in time from pgBackRest backups, including the service stop and restart"
weight: 185
icon: fas fa-clock-rotate-left
categories: [Reference]
tags: [pitr, pgbackrest]
---

Use `pig pitr` to take a local PostgreSQL instance offline, restore a pgBackRest backup, and replay WAL to a chosen point. PIG can stop the local Patroni service and restart PostgreSQL. If you already control the services and only need to restore files, use [pig pb restore](/pb/#pb-restore).

## Before recovery {#before-recovery}

Check `pig pb info -s pg-meta` for a usable backup and archived WAL covering the target. Confirm the stanza, restore paths, tablespaces, database OS user and application cutover. On a cluster, other members may elect a new leader while this node is offline. Service management needs root or sudo and the selected user needs repository and data-directory access.

> [!WARNING]
> Recovery overwrites the target instance. Supply `-D` explicitly and match it to the stanza you intend to recover. Without `-D` the lifecycle checks use `/pg/data`, while the restore can resolve its path from the stanza or `$PGDATA`. A different directory does not automatically spare the local Patroni service. To inspect a backup alongside production, use a primitive restore to separate storage.

## Quick start {#quick-start}

For an existing target directory, configure pgBackRest for in-place restore as appropriate, for example `delta=y` under `[global:restore]`. Set the timestamp and stanza for your installation. These commands explicitly leave the restored instance stopped until its startup output can be logged.

```bash
pig pb info -s pg-meta  # check backup sets and WAL
pig pitr -s pg-meta -D /pg/data -t "2025-01-15 09:30:00+08" --plan  # inspect the planned stop, restore and start
pig pitr -s pg-meta -D /pg/data -t "2025-01-15 09:30:00+08" --no-restart  # restore files and leave PostgreSQL stopped
pig pg start -D /pg/data --log /pg/data/recovery-start.log  # start replay with a separate startup log
```

## Parameters {#parameters}

### Recovery target {#recovery-target}

| Target | Result |
|:---|:---|
| `-d, --default` | End of available archived WAL |
| `-I, --immediate` | Earliest consistent state of the selected backup |
| `-t, --time TIME` | Recovery timestamp |
| `-n, --name NAME` | A name created with pg_create_restore_point() |
| `-l, --lsn LSN` | WAL location, e.g. `0/7C82CB8` |
| `-x, --xid XID` | Transaction ID |
{.full-width}

Choose one target. Several targets fail validation. A bare invocation in text mode prints help. `--set` alone does not select a target.

### Backup and target options {#backup-and-target-options}

`-b, --set LABEL` picks the starting backup. `-X, --exclusive` stops before a time, LSN or transaction target. For a named, timed or immediate recovery, the normal target action is pause. `-P, --promote` requests automatic promotion on reaching the target. Verify the expected rows before promoting manually.

### Flow control {#flow-control}

Execution displays the steps, then counts down five seconds. Press Ctrl+C during the countdown to cancel. Silence allows recovery to proceed. `-y, --yes` skips the wait. `-S, --skip-patroni` omits the local service stop. `-N, --no-restart` restores files and keeps PostgreSQL stopped.

Use `--plan` or `--dry-run` to preview. For an unattended run, requesting `-o json` alone still runs the five-second countdown and executes the restore. Use the preview flag to inspect the operation.

### Configuration {#configuration}

Select `--config/-c FILE` (default `/etc/pgbackrest/pgbackrest.conf`), `--stanza/-s NAME` and optionally `--repo/-r N`. `--dbsu/-U USER` chooses the OS account, falling back to `$PIG_DBSU` and then `postgres`. The lifecycle target must already exist and contain `PG_VERSION`.

## Time format {#time-format}

Use a complete timestamp and UTC offset in scripts, e.g. `2025-01-15 09:30:00+08`. A date alone becomes midnight with the current local UTC offset. A time alone uses today’s local date and offset. A full timestamp without a zone passes through to pgBackRest. A preview does not establish that WAL for the requested time is available.

## Execution flow {#execution-flow}

1. Inspect the selected initialized data directory and local services.
2. Unless skipped, stop the local Patroni unit if it is active. Allow PostgreSQL time to stop with Patroni.
3. If PostgreSQL remains up, retry fast shutdown. If that fails, this release can escalate to immediate shutdown and SIGKILL automatically.
4. Call `pgbackrest restore` as the database OS user. A failure can leave the target partially restored.
5. Start PostgreSQL unless `--no-restart` was supplied and report follow-up steps. Patroni stays stopped. Check the data, WAL replay and role before deciding when the node can rejoin.

With the logging collector enabled, the recovered server can be accepting SQL while the PIG process is still waiting for inherited output streams. For a bounded run, use `--no-restart` followed by `pig pg start -D DIR --log FILE` as above. Check the database before attempting a second restore.

## Post-recovery actions {#post-recovery-actions}

Connect to the verified socket and port. Use `SELECT pg_is_in_recovery()` and check application rows at the target. If a backup contains `base`, you insert `keep`, create restore point `cutover` and then insert `discard`, recovery with `--name cutover --promote` should yield `base` and `keep`. `discard` must be absent. After validating the new timeline, coordinate the local Patroni service and take a fresh full backup.

---

[PIG v1.1.1](https://github.com/pgsty/pig/tree/b794137b48906461aa380980546a74f72bdf06b3) · [Original English command reference](https://github.com/pgsty/pigsty.io/blob/c095c48f6c591eda7158ccb2d3cea6e59ca50956/content/docs/pig/pitr.md)

Revised against the commands and results in this release.
