---
title: "pig pgbackrest"
description: "Take, inspect, and expire pgBackRest backups without repeating the stanza, config path, or database user"
weight: 180
icon: fas fa-database
categories: [Reference]
tags: [pgbackrest]
---

`pig pgbackrest` (alias `pig pb`) runs the local pgBackRest executable as the database OS user. Use it to configure a stanza, take a physical backup, and restore files into a stopped directory. To stop PostgreSQL and restart it as part of recovery, use [pig pitr](/pitr/).

## Take the first backup {#quick-start}

pgBackRest needs three things before the first backup: a repository, a stanza in
`pgbackrest.conf` that points at the data directory, and PostgreSQL archiving WAL through
pgBackRest. Pigsty configures all three. On a hand-built host, a minimal setup looks like this:

```ini
# /etc/pgbackrest/pgbackrest.conf
[global]
repo1-path=/pg/backup
repo1-retention-full=2

[pg-meta]
pg1-path=/pg/data
```

```ini
# postgresql.conf (changing archive_mode needs a restart)
archive_mode = on
archive_command = 'pgbackrest --stanza=pg-meta archive-push %p'
```

See the [pgBackRest user guide](https://pgbackrest.org/user-guide.html) for repository types
and other settings. Then create the stanza, check that archiving works, and take a full backup:

```bash
pig pb create       # initialize the stanza in the repository
pig pb check        # confirm WAL archiving and repository access
pig pb backup full  # first full backup
pig pb info         # list backups and the archived WAL range
```

## Command overview {#command-overview}

| Command | Aliases | Purpose |
|:---|:---|:---|
| `info` | `i` | Inspect backups and archived WAL |
| `ls` | `list`, `l` | List backups, repositories, or stanzas |
| `backup` | `bk`, `b` | Take a full, differential or incremental backup |
| `expire` | `ex`, `e` | Apply retention or expire a named backup set |
| `restore` | `rt`, `r`, `pitr` | Restore files and write recovery settings |
| `create` / `upgrade` | `cr` / `up` | Create a stanza or upgrade its database history |
| `delete` | `del`, `rm` | Delete a stanza and all its backups |
| `check` | `ck` | Check repository and archiving |
| `start` / `stop` | `on` / `off` | Enable or suspend pgBackRest operations |
| `log` | `lg` | List or read files in the backup log directory |
{.full-width}

## Global options {#global-options}

Use `-c FILE` for the configuration (default `/etc/pgbackrest/pgbackrest.conf`), `-s STANZA` to choose the cluster, `-r N` for the repository and `-U USER` to select the OS account. The default user is `$PIG_DBSU` or `postgres`. Without `-s` PIG selects the first non-global stanza. Specify the stanza explicitly on multi-cluster hosts.

## Information commands {#information-commands}

### pb info {#pb-info}

```bash
pig pb info -s pg-meta  # show backup labels, times and WAL coverage
pig pb info --raw --raw-output json  # request native pgBackRest JSON
```

Use `--set LABEL` for one backup set. Copy the entire label, including any differential or incremental suffix.

`pig pb info -o json` produces the PIG result. Use `--raw` to retrieve the native format.

### pb list {#pb-ls}

List backups (the default), configured repositories, or stanzas.

```bash
pig pb ls         # backup sets, from pgbackrest info
pig pb ls repo    # repositories defined in pgbackrest.conf
pig pb ls stanza  # stanzas defined in pgbackrest.conf
```

## Backup commands {#backup-commands}

### pb backup {#pb-backup}

PIG checks the detected role on the local host. With multiple instances, confirm the intended server is primary through its own SQL connection. `--force` skips PIG’s role check. pgBackRest still checks the configured stanza and repository.

```bash
pig pb backup full  # start a new backup chain
pig pb backup diff  # changes since its full backup
pig pb backup incr  # changes since the preceding backup
```

Without a type, pgBackRest uses its default incremental backup. The first backup in an empty repository becomes a full backup. Verify the new label with `pig pb info`.

### pb expire {#pb-expire}

Retention is configured in `pgbackrest.conf`. For example, set `repo1-retention-full=2` on its own line in `[global]` to keep the two newest full backups. Put comments on separate lines.

```bash
pig pb expire --plan  # preview what pgBackRest would remove
pig pb expire  # apply the configured retention policy
```

`--set LABEL` expires that backup and its dependants. For a full → differential → incremental chain, expiring the differential deletes both it and the dependent incremental. The full survives. Applying `--set` runs immediately in this release. Preview the same label before applying.

`--dry-run` is an alias for `--plan`.

## Restore commands {#restore-commands}

### pb restore {#pb-restore}

Choose one recovery target. `-d` replays to the end of available WAL, `-I` to the consistency point of the backup, `-t TIME` to a timestamp, `-n NAME` to a named restore point, `-l LSN` to a WAL location and `-x XID` to a transaction. `-b LABEL` selects the starting backup and still needs a target. `-X` requests exclusive replay for a time, XID or LSN. `-P` requests promotion at a selected target.

`-D` selects the directory pgBackRest writes. If omitted, PIG uses the stanza’s `pg1-path`, then `$PGDATA`, then `/pg/data`. Stop PostgreSQL in that directory and prevent Patroni from restarting it. In text mode the command displays the operation and counts down five seconds. It proceeds unless interrupted. `-y` skips the countdown. To restore over existing files, configure `delta=y` in `[global:restore]` when appropriate. This wrapper builds the restore arguments itself.

Structured `pb restore` runs immediately after its checks, without the text countdown or an explicit `--yes`. Selecting JSON output executes the restore.

```bash
sudo install -d -m 700 -o postgres -g postgres /pg/restore-test  # prepare an empty secondary directory
pig pb restore -s pg-meta -I -P -D /pg/restore-test  # restore to the backup consistency point and leave the copy stopped
```

When starting this copy, choose a spare port and review tablespace and link destinations first. The serving instance can remain online when restoring to a separate directory with independent storage. In a full backup containing only row `base`, such a copy returns only `base` when started. The restore primitive does not start either service. [Time formats and instance recovery](/pitr/#time-format)

## Stanza management commands {#stanza-management-commands}

### pb create {#pb-create}

Initialize the stanza in the repository. Run it once before the first backup.

```bash
pig pb create              # PostgreSQL is running (normal case)
pig pb create --no-online  # PostgreSQL is not running
```

| Option | Short | Description |
|:---|:---|:---|
| `--no-online` | | Create the stanza without connecting to PostgreSQL |
| `--force` | `-f` | Pass `--force` to `stanza-create` |
{.full-width}

### pb upgrade {#pb-upgrade}

After a PostgreSQL major upgrade, for example from 17 to 18, update the stanza so it accepts
backups and WAL from the new version. Backups taken before the upgrade stay in the repository.

```bash
pig pb upgrade
pig pb upgrade --no-online  # PostgreSQL is not running
```

### pb delete {#pb-delete}

> [!WARNING]
> Retire the stanza, disconnect WAL archiving to it, and copy out any backups you still need. PostgreSQL stays online after `pig pb stop`. Once you authorize deletion, PIG calls `pgbackrest --force stanza-delete`, which can remove the last full backup and archived WAL of a database still serving queries.

```bash
pig pb stop -s pg-old  # block pgBackRest operations on the retired stanza
pig pb delete -s pg-old --force  # authorize irreversible deletion after the countdown
```

In text mode `--force` is required and `--yes` skips the five-second countdown. Using `--yes` alone fails.

With JSON or YAML output `--force` authorizes deletion immediately.

## Control commands {#control-commands}

### pb check {#pb-check}

Verify that the stanza is configured correctly, the repository is reachable, and PostgreSQL can
archive WAL through pgBackRest. Run it after any configuration change.

```bash
pig pb check
```

`check` does not read backup files. To verify the checksums of stored backups and WAL, run
pgBackRest's [`verify`](https://pgbackrest.org/command.html#command-verify) command directly.

### pb start {#pb-start}

Allow pgBackRest operations again after `pb stop`.

```bash
pig pb start
```

### pb stop {#pb-stop}

Block new pgBackRest processes on this host, for example during maintenance.

```bash
pig pb stop          # let running operations finish
pig pb stop --force  # also terminate running operations
```

While pgBackRest is stopped, `archive-push` fails too, so WAL accumulates in `pg_wal` until you
run `pig pb start`.

## Log commands {#log-commands}

### pb log {#pb-log}

This release reads `/pg/log/pgbackrest`. The word after `log` selects a mode. With no argument it lists filenames. Use the actual configured log path with the native tools if your files live elsewhere.

```bash
pig pb log list  # list backup log files
pig pb log cat pg-meta-backup.log -n 30  # last 30 lines of this file
pig pb log tail -n 30  # follow the latest log
```

## Defaults and privileges {#paths-and-privileges}

Use absolute paths accessible to the selected OS user. When the caller is the database user PIG executes directly. Root uses `su`, and an ordinary account needs permission to use `sudo`. Use `pgbackrest` itself for native operations outside the command table.

---

[PIG v1.4.2](https://github.com/pgsty/pig/tree/1fb1aa33e45e7baa00791197115513c5fd5cb36e) · [Original English command reference](https://github.com/pgsty/pigsty.io/blob/e97f47b21041c3b7fea75f5ab17390fd4d3a01e0/content/docs/pig/pb.md)

Revised against the commands and results in this release.
