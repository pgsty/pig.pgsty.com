---
title: "pig pgbackrest"
description: "Take, inspect, and expire pgBackRest backups without repeating the stanza, config path, or database user"
weight: 180
icon: fas fa-database
categories: [Reference]
tags: [pgbackrest]
---

[pgBackRest](https://pgbackrest.org/) is the backup tool behind Pigsty's PostgreSQL backups.
Running it by hand means switching to the `postgres` user and passing `--stanza` and `--config`
on every call. `pig pgbackrest` (alias `pig pb`) does that for you: it runs pgBackRest as the
[database OS user](/cmd/#run-as-dbsu), reads the stanza from `pgbackrest.conf`, and turns the
everyday tasks (back up, inspect, expire, manage stanzas, read logs) into one short command each.

`pig pb restore` only restores files and expects you to stop and start PostgreSQL yourself.
To roll a running instance or Patroni member back to a point in time, use [`pig pitr`](/pitr/),
which also handles the services.

## Command overview {#command-overview}

| Command | Alias | Runs | Purpose |
|:---|:---|:---|:---|
| `pb info` | `i` | `info` | Show backups and the archived WAL range |
| `pb list` | `ls` | `info`, config | List backups, repositories, or stanzas |
| `pb backup` | `b` | `backup` | Take a full, differential, or incremental backup |
| `pb expire` | `e` | `expire` | Delete backups by retention policy or by label |
| `pb restore` | `r` | `restore` | Restore files into a stopped data directory |
| `pb create` | `c` | `stanza-create` | Initialize a stanza before the first backup |
| `pb upgrade` | `u` | `stanza-upgrade` | Update a stanza after a PostgreSQL major upgrade |
| `pb delete` | `d` | `stanza-delete` | Delete a stanza and all of its backups |
| `pb check` | `ck` | `check` | Verify configuration, repository access, and WAL archiving |
| `pb start` | `up` | `start` | Allow pgBackRest operations again |
| `pb stop` | `dw` | `stop` | Block new pgBackRest operations for maintenance |
| `pb log` | `l` | | Show, list, or follow pgBackRest logs |
{.full-width}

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

## Global options {#global-options}

These options apply to every `pig pb` subcommand:

| Option | Short | Description |
|:---|:---|:---|
| `--stanza` | `-s` | Stanza name; detected from the config file when omitted |
| `--config` | `-c` | Config file; default `/etc/pgbackrest/pgbackrest.conf` |
| `--repo` | `-r` | Repository number (`1`, `2`, …) when several are configured |
| `--dbsu` | `-U` | Database OS user; default `$PIG_DBSU`, then `postgres` |
{.full-width}

Without `-s`, PIG uses the first section of the config file whose name does not start with
`global`. If the file defines several stanzas, PIG warns and still uses the first one, so pass
`-s` explicitly. `pb delete` never guesses: with several stanzas it requires `-s`.

With more than one repository, `-r` selects where to back up or what to inspect:

```bash
pig pb backup -r 2  # back up to repo2
pig pb info -r 2    # show repo2 only
```

## Information commands {#information-commands}

### pb info {#pb-info}

Show every backup set with its type, time, and size, plus the archived WAL range. The WAL range
tells you how far forward a recovery can go.

```bash
pig pb info                          # formatted summary
pig pb info --set 20250101-120000F   # details for one backup set
pig pb info --raw --raw-output json  # pgBackRest's native JSON
```

| Option | Short | Description |
|:---|:---|:---|
| `--set` | | Show one backup set |
| `--raw` | `-R` | Print pgBackRest's own output unchanged |
| `--raw-output` | | Raw format with `--raw`: `text` or `json` |
{.full-width}

### pb list {#pb-ls}

List backups (the default), configured repositories, or stanzas.

```bash
pig pb ls         # backup sets, from pgbackrest info
pig pb ls repo    # repositories defined in pgbackrest.conf
pig pb ls stanza  # stanzas defined in pgbackrest.conf
```

## Backup commands {#backup-commands}

### pb backup {#pb-backup}

Take a physical backup. pgBackRest backs up the primary, so PIG checks the local instance's role
first and stops if it is a replica, is not running, or cannot be identified.

```bash
pig pb backup       # pgBackRest default: incremental, or full if none exists yet
pig pb backup full  # copy everything
pig pb backup diff  # changes since the last full backup
pig pb backup incr  # changes since the last backup of any type
```

A full backup is the slowest to take and the simplest to restore. An incremental backup is the
cheapest, but restoring it needs every backup back to the last full one. A common schedule is a
weekly full backup with daily incrementals.

| Option | Short | Description |
|:---|:---|:---|
| `--force` | `-f` | Skip PIG's primary check; pgBackRest still applies its own checks |
{.full-width}

Use `--force` only when your pgBackRest configuration handles the role question itself.

A full backup label ends in `F`. Differential and incremental labels include a second timestamp ending in `D` or `I`. Copy the complete label from `pig pb info` when specifying `--set`. This release can truncate a composite label when reading it from backup output.

The primary check can use process information from the whole host. Where several instances share the host, connect to the stanza’s port and verify that `SELECT pg_is_in_recovery()` returns `false`.

### pb expire {#pb-expire}

Delete backups and archived WAL that the retention policy no longer needs. The policy lives in
`pgbackrest.conf`:

```ini
[global]
# keep the two newest full backups and their dependents
repo1-retention-full=2
# retain four full or differential backups in the differential count
repo1-retention-diff=4
```

```bash
pig pb expire --plan                     # dry run: what would be removed
pig pb expire                            # apply the retention policy
pig pb expire --set 20250101-120000F -y  # delete one backup set
```

| Option | Short | Description |
|:---|:---|:---|
| `--plan` | | Run pgBackRest's dry run and show what would be removed |
| `--set` | | Delete this backup set, plus every backup that depends on it |
| `--yes` | `-y` | Skip the confirmation that `--set` requires |
{.full-width}

`--set` asks for confirmation because it also deletes the incremental and differential backups
built on that set. WAL retention still applies. See
[`pgbackrest expire`](https://pgbackrest.org/command.html#command-expire) for the exact rules.

For a chain consisting of a full backup, a differential and then an incremental, `pig pb expire --set LABEL --plan` with the differential label leaves all three in the repository. After you confirm expiration, the differential and its dependent incremental are gone. The full backup remains.

## Restore commands {#restore-commands}

### pb restore {#pb-restore}

Restore backup files into a data directory and write the recovery settings. PostgreSQL must
already be stopped, and you start it afterwards. Choose between the two restore commands by how
much you want PIG to do:

| Step | `pig pitr` | `pig pb restore` |
|:---|:---|:---|
| Stop Patroni on the target directory | Automatic if it is active | Refuses while Patroni is active there |
| Stop PostgreSQL | Stops it, with retries | Must already be stopped |
| Restore files with pgBackRest | Yes | Yes |
| Start PostgreSQL | Automatic unless `--no-restart` | You start it |
| Verify, promote, resume Patroni | You, with printed commands | You |
{.full-width}

Use `pb restore` when you control the service lifecycle yourself, such as in a script or on a
standalone instance. Otherwise use [`pig pitr`](/pitr/).

```bash
pig pb restore -d                           # latest: replay all archived WAL
pig pb restore -t "2025-01-01 12:00:00+08"  # stop at a point in time
pig pb restore -I                           # stop once the backup is consistent
pig pb restore -b 20251225-120000F -d       # start from a specific backup set
pig pb restore -d --plan                    # show the plan, change nothing
pig pb restore -d -- --delta                # reuse matching files in place
```

| Option | Short | Description |
|:---|:---|:---|
| `--default` | `-d` | Recover to the end of the archived WAL |
| `--immediate` | `-I` | Recover to the backup's consistency point |
| `--time` | `-t` | Recover to a timestamp |
| `--name` | | Recover to a named restore point |
| `--lsn` | | Recover to an LSN |
| `--xid` | | Recover to a transaction ID |
| `--set` | `-b` | Backup set to start from; combine with a target |
| `--data` | `-D` | Target data directory; default `pg1-path`, then `$PGDATA`, then `/pg/data` |
| `--exclusive` | `-X` | Stop just before the target instead of after it |
| `--target-action` | | At the target: `pause`, `promote`, or `shutdown` |
| `--target-timeline` | `-T` | Timeline: `latest`, `current`, a number, or `0xHEX` |
| `--plan` | | Show the plan without restoring |
| `--yes` | `-y` | Skip the confirmation prompt |
{.full-width .wide .expand}

Exactly one recovery target is required; without one, the command prints help and exits.
Target rules, time formats, and the pgBackRest options you may add after `--` are the same as for
`pig pitr`: see [recovery target](/pitr/#recovery-target), [time format](/pitr/#time-format), and
[native restore options](/pitr/#native-restore-options). Restore
[asks for confirmation](/cmd/#plan-and-confirm) because it overwrites the target directory.

A complete manual restore of a standalone instance at `/pg/data`:

```bash
pig pg stop -D /pg/data
pig pb restore -D /pg/data -t "2025-01-01 12:00:00+08" --plan    # review first
pig pb restore -D /pg/data -t "2025-01-01 12:00:00+08" -- --delta
pig pg start -D /pg/data
pig pg psql -D /pg/data       # check the data; replay pauses at the target
pig pg promote -D /pg/data    # make it writable once the data is right
```

With `-I` and an empty secondary directory, the command returns with restored files on disk and the copy stopped. After starting it on another port, the copy contains the data present at the backup consistency point.

## Stanza management commands {#stanza-management-commands}

A stanza is pgBackRest's name for one PostgreSQL cluster's backup configuration and the backups
stored for it.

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

Delete a stanza together with all of its backups and archived WAL.

> [!WARNING]
> Retire the stanza, disconnect WAL archiving to it, and copy out any backups you still need. PostgreSQL stays online after `pig pb stop`. Once you authorize deletion, PIG calls `pgbackrest --force stanza-delete`, which can remove the last full backup and archived WAL of a database still serving queries.

```bash
pig pb stop -s pg-old           # pgBackRest requires the stanza to be stopped first
pig pb delete -s pg-old --plan  # show what will be deleted
pig pb delete -s pg-old         # asks you to type y or yes
```

| Option | Short | Description |
|:---|:---|:---|
| `--plan` | | Show the deletion plan without deleting |
| `--yes` | `-y` | Skip the confirmation prompt |
{.full-width}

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

Read pgBackRest logs from `log-path` in the config file, or `/pg/log/pgbackrest` when it is not
set. If your account cannot read the directory, PIG reads it as the database OS user.

```bash
pig pb log         # last 50 lines of the newest log
pig pb log -n 200  # last 200 lines
pig pb log -f      # follow the newest log
pig pb log list    # list log files, newest first
pig pb log show    # same as pig pb log (alias: cat)
pig pb log tail    # follow (aliases: t, f, follow)
```

| Option | Short | Default | Description |
|:---|:---|:---|:---|
| `--lines` | `-n` | 50 | Number of lines to show |
| `--follow` | `-f` | false | Follow the log; `tail` always follows |
{.full-width}

`pb log` and `pb log show` can emit JSON Lines with `-o json`. Following is text only.

Both `show` and `tail` select the newest log. For an older file, find its name with `pig pb log list` and open it with `less` in the log directory.

## Defaults and privileges {#paths-and-privileges}

| Setting | Default |
|:---|:---|
| Config file | `/etc/pgbackrest/pgbackrest.conf` |
| Stanza | First non-`global` section of the config file |
| Log directory | `log-path`, then `/pg/log/pgbackrest` |
| Restore data directory | `--data`, then `pg1-path`, `$PGDATA`, `/pg/data` |
{.full-width}

pgBackRest runs as the [database OS user](/cmd/#run-as-dbsu), which must be able to read the
config file and reach the data directory and repository. Use absolute paths for `-c` and `-D` when switching OS users. For pgBackRest commands without a PIG wrapper, run
`pgbackrest` directly.

## Design record {#design-record}

[PIG's Operations CLI Safety Contract](/design/ops-cli-safety/) explains why the `pb restore`
primitive and the `pig pitr` workflow stay separate commands.

---

[PIG v1.5.1](https://github.com/pgsty/pig/tree/aa98bcad69adfe670858772e0f1e60d869f4cd70) · [Original English command reference](https://github.com/pgsty/pigsty.io/blob/2cdcc08a321141b997adf5ac725d9f756b502cb6/content/docs/pig/pb.md)

Revised against the commands and results in this release.
