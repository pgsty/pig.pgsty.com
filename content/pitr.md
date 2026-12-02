---
title: "pig pitr"
description: "Roll a PostgreSQL instance back to a point in time from pgBackRest backups, including the service stop and restart"
weight: 185
icon: fas fa-clock-rotate-left
categories: [Reference]
tags: [pitr, pgbackrest]
---

Someone ran a `DELETE` without a `WHERE`, or a bad migration shipped at 09:30. With a pgBackRest
backup and continuous WAL archiving, PostgreSQL can be rebuilt as it was at any moment those
cover. For an in-place restore, stop local Patroni if it manages the instance, stop
PostgreSQL, run `pgbackrest restore` with the right recovery
settings, start PostgreSQL, and check the data before making it writable again.

`pig pitr` validates the target arguments, checks the stanza and available backups, and asks for
confirmation. After an in-place restore it starts PostgreSQL by default. You verify the recovered
data and decide when to promote the instance or restart Patroni.

## Before recovery {#before-recovery}

You need:

- pgBackRest installed and configured, with a healthy stanza and at least one backup.
  Choose a backup from which PostgreSQL can replay continuously to the target. `pig pb info` reports the first and last archived WAL segments. Preflight checks the stanza and backup set. A recovery drill verifies that the required WAL is readable all the way to the target.
- Root, or an account with `sudo`, on the host that holds the data directory. PIG stops and starts
  services, and runs PostgreSQL and pgBackRest as the [database OS user](/cmd/#run-as-dbsu).

Pick the command that matches how much you want PIG to do:

| Step | `pig pitr` | `pig pb restore` |
|:---|:---|:---|
| Stop Patroni on the target directory | Automatic if it is active | Refuses while Patroni is active there |
| Stop PostgreSQL | Stops it, with retries | Must already be stopped |
| Restore files with pgBackRest | Yes | Yes |
| Start PostgreSQL | Automatic unless `--no-restart` | You start it |
| Verify, promote, resume Patroni | You, with printed commands | You |
{.full-width}

Use [`pig pb restore`](/pb/#pb-restore) when a script or runbook already controls the services.

> [!WARNING]
> Recovery overwrites the target data directory, and every change made after the recovery target
> is lost on that instance. `pig pitr` stops only the local Patroni service. In a cluster, the
> other members keep running and may elect a new leader while this instance is offline, so decide
> how the recovered instance will rejoin the cluster and where applications will connect before
> you start. To inspect old data without touching the running instance, use a
> [side restore](#managed-directory-and-side-restore).

## Quick start {#quick-start}

Restore the managed data directory to a point in time. Replace the timestamp with your target:

```bash
pig pb info                                             # backups and WAL range
pig pitr -t "2025-01-15 09:30:00+08" --plan -- --delta  # review the plan
pig pitr -t "2025-01-15 09:30:00+08" -- --delta         # restore, then start
pig pg psql -D /pg/data                                 # inspect the recovered data
```

`--delta` tells pgBackRest to keep files in the existing directory whose checksums already match
the backup. This reduces the amount of data to copy. PIG asks you to type `y`
or `yes` before it changes anything; `--yes` skips the prompt.

With a time, name, LSN, transaction ID, or `--immediate` target, the default target action is `pause`.
With `hot_standby=on`, wait for replay to pause, inspect the data through a read-only connection,
then promote the instance when ready. With `hot_standby=off`, PostgreSQL shuts down at the target.
[Post-recovery actions](#post-recovery-actions) · [PostgreSQL recovery target settings](https://www.postgresql.org/docs/current/runtime-config-wal.html#RUNTIME-CONFIG-WAL-RECOVERY-TARGET)

## Parameters {#parameters}

### Recovery target {#recovery-target}

Choose exactly one. Without a target, text mode prints help. JSON and YAML modes return an argument error (exit 2).

| Option | Short | Recover to |
|:---|:---|:---|
| `--default` | `-d` | The end of the archived WAL: the latest state the backups can reach |
| `--immediate` | `-I` | The point where the chosen backup becomes consistent |
| `--time` | `-t` | A timestamp; see [time format](#time-format) |
| `--name` | | A restore point created with `pg_create_restore_point()` |
| `--lsn` | | A WAL position, such as `0/7C82CB8` |
| `--xid` | | A transaction ID |
{.full-width}

### Backup and target options {#backup-and-target-options}

| Option | Short | Description |
|:---|:---|:---|
| `--set` | `-b` | Backup label from `pig pb info` to start from; by default pgBackRest picks one |
| `--target-action` | | At the target: `pause` (pgBackRest default), `promote`, or `shutdown` |
| `--target-timeline` | `-T` | Timeline to follow: `latest`, `current`, a number, or `0xHEX` |
| `--exclusive` | `-X` | Stop just before the target instead of after it |
{.full-width}

`--set` chooses where replay starts, not where it stops, so it always needs a recovery target.
The options also combine under these rules:

- `--target-action` cannot be combined with `--default`, which replays all WAL and then promotes.
- `--exclusive` needs `--time`, `--lsn`, or `--xid`.
- `--target-action=shutdown` needs `--no-restart`, because PostgreSQL exits as soon as it reaches
  the target. Start it yourself when you are ready to replay.

### Flow control {#flow-control}

| Option | Short | Default | Description |
|:---|:---|:---|:---|
| `--plan` | | false | Run the checks and show the plan; change nothing |
| `--yes` | `-y` | false | Skip the confirmation prompt |
| `--no-restart` | | false | Leave PostgreSQL stopped after restoring files |
| `--timeout` | | 120 | Seconds to wait for startup and recovery |
| `--force-stop` | | false | If fast shutdown fails, allow immediate shutdown and then `kill -9` |
{.full-width}

`--plan` needs read access to the configuration, data directory, and backup repository, but it
stops nothing and restores nothing. See [plans and confirmation](/cmd/#plan-and-confirm).

### Configuration {#configuration}

| Option | Short | Default |
|:---|:---|:---|
| `--stanza` | `-s` | First stanza in the config file; set it when there are several |
| `--config` | `-c` | `/etc/pgbackrest/pgbackrest.conf` |
| `--repo` | `-r` | Repository chosen by pgBackRest |
| `--dbsu` | `-U` | `$PIG_DBSU`, then `postgres` |
| `--data` | `-D` | `pg1-path` of the stanza, then `$PGDATA`, then `/pg/data` |
{.full-width .wide .expand}

Relative `-c` and `-D` paths are resolved from your current directory.

### Native restore options {#native-restore-options}

Put extra `pgbackrest restore` options after `--`:

```bash
pig pitr -d -- --delta
pig pitr -d -- --tablespace-map=ts1=/data/ts1
```

`--delta`, `--tablespace-map`, `--link-map`, `--link-all`, and other restore options pass through
unchanged. Options that would change what the plan describes are rejected: the target and backup
set (`--type`, `--target*`, `--set`, `--recovery-option`), the stanza and configuration
(`--stanza`, `--config*`), the repository (`--repo` and every `--repoN-*` option), and the data
path (`--pg1-path` and its variants), including their `--no-` and `--reset-` forms. Set these
with PIG's own options.

## Time format {#time-format}

Missing parts of a timestamp are filled from the local date and timezone:

| Input | Example | Means |
|:---|:---|:---|
| Full timestamp | `2025-01-01 12:00:00+08` | Exactly that moment |
| No timezone | `2025-01-01 12:00:00` | That time in the local timezone; `T` also works as the separator |
| Date only | `2025-01-01` | Midnight at the start of that day, local time |
| Time only | `12:00:00` | That time today, local time |
{.full-width}

Use a timestamp with an explicit timezone and whole seconds in scripts. PIG drops fractional
seconds from full timestamps. For example, `09:30:00.800+08` on a given date targets
`09:30:00+08` on that date, which can exclude transactions committed during the next 800 ms.
To distinguish changes within one second, use a named restore point or a known LSN.
Check the expanded time in the plan before executing.

## Managed directory and side restore {#managed-directory-and-side-restore}

By default `pig pitr` restores the managed data directory: the stanza's `pg1-path`, then `$PGDATA`,
then `/pg/data`. That directory must hold an initialized instance or be an empty directory owned
by the database OS user. A `-D` path that resolves to the same directory, through a symlink for
example, is still the managed directory.

A different `-D` selects a side restore. PIG requires `--no-restart` and leaves local Patroni
running. Use a fresh directory outside the source instance, owned by the database OS user.
The ownership check calls GNU `stat -c`. On macOS, the database OS user needs GNU `stat`
on its command path for this check.
By default pgBackRest restores tablespaces to their original paths and ordinary symlinks as
files or directories inside the copy. The example redirects the tablespaces in the backup and
disables WAL archiving on the copy. A tablespace created after the backup started is outside
that mapping. If the replay interval includes such a creation, select a backup taken after it
and before the target, or restore on a host with separate storage.
If your configuration enables `link-all` or defines link mappings,
give each restored link its own destination before running the restore.
[pgBackRest restore options](https://pgbackrest.org/command.html#command-restore)

```bash
drill=$(sudo -u postgres mktemp -d /tmp/pg-restore.XXXXXX)
side="$drill/data"
sudo -u postgres mkdir -m 700 "$side" "$drill/tablespaces"
pig pitr -t "2025-01-15 09:29:00+08" -D "$side" --no-restart --plan -- --tablespace-map-all="$drill/tablespaces" --archive-mode=off
pig pitr -t "2025-01-15 09:29:00+08" -D "$side" --no-restart -- --tablespace-map-all="$drill/tablespaces" --archive-mode=off
```

Before startup, check that the copy has its own `postgresql.conf` and `postgresql.auto.conf`.
If the source kept its configuration elsewhere, copy it and review its includes and absolute paths.
A configured `data_directory` takes precedence over `-D`. Set it in the copy's main configuration,
then append the local settings below to preserve the recovery target and `restore_command` written
by pgBackRest. This example uses port 5433 and a private Unix socket.
[PostgreSQL file locations](https://www.postgresql.org/docs/current/runtime-config-file-locations.html)

```bash
printf "\ndata_directory = '%s'\n" "$side" | sudo -u postgres tee -a "$side/postgresql.conf" >/dev/null
sudo -u postgres tee -a "$side/postgresql.auto.conf" >/dev/null <<EOF

port = 5433
hot_standby = on
listen_addresses = ''
unix_socket_directories = '$side'
external_pid_file = ''
log_directory = 'log'
archive_cleanup_command = ''
recovery_end_command = ''
EOF
```

As the database OS user, run the matching PostgreSQL major's `postgres -D "$side" -C data_directory`
and `postgres -D "$side" -C archive_mode`. Confirm the first path resolves to the copy and the
second value is `off` before starting it.

```bash
pig pg start -D "$side"
pig pg psql -D "$side"           # verify replay and inspect the rows
```

Wait for `pg_get_wal_replay_pause_state()` to return `paused` before copying data from a pause
target. When finished, stop this instance with `pig pg stop -D "$side"`.

## Execution flow {#execution-flow}

1. Validate the options, configuration, target directory, stanza status, and backups, including
   the `--set` label if given.
2. Show the plan and ask for confirmation, unless `--yes` is given.
3. For the managed directory, stop the local Patroni service if it is active.
4. After stopping Patroni, give PostgreSQL time to exit. If PostgreSQL is still running in the
   target directory, request fast shutdown and retry on failure. With
   `--force-stop`, fall back to immediate shutdown and finally `kill -9`.
5. Run `pgbackrest restore`.
6. Start PostgreSQL unless `--no-restart` is given. For `--default` or `--target-action=promote`,
   wait for `pg_is_in_recovery()` to return `false`. With a pause target, PIG checks that the
   server started. Connect and check the replay pause state to confirm it reached the target.
7. Print the commands for the next steps.

If you decline the prompt, nothing has changed. If a later step fails, PIG reports where it
stopped and what state it left behind:

- If stopping Patroni or PostgreSQL fails, the restore has not started. Check the local service
  and `pig pg status -D <target-directory>` before retrying.
- Restore failed: the data directory may be partly restored. Read `pig pb log`, fix the cause, and
  run `pig pitr` again.
- Startup failed or timed out: the restored files stay in place. Read the PostgreSQL log.

If PIG stopped Patroni, it stays stopped in every case, so it cannot start a half-restored
instance. Start it only after the data is verified.

## More examples {#more-examples}

```bash
# Latest state the backups can reach
pig pitr -d -- --delta

# Earliest consistent state of the newest backup
pig pitr -I -- --delta

# Start from a specific backup set
pig pitr -d -b 20251225-120000F -- --delta

# Restore files only, inspect them, then start PostgreSQL yourself
pig pitr -d --no-restart -- --delta

# Promote automatically once the target is reached
pig pitr -t "2025-01-15 09:30:00+08" --target-action=promote -- --delta
```

## Verify a named restore point {#verify-a-restore-point}

Use a disposable, standalone instance on an isolated host with its own pgBackRest stanza. Here the
stanza is `lab`, and its `pg1-path` is the test instance. Complete `pig pb backup full --stanza lab`
before creating the markers. In `psql` on the test database, run:

```sql
BEGIN;
CREATE TABLE pitr_drill (marker text PRIMARY KEY);
INSERT INTO pitr_drill VALUES ('before');
COMMIT;
SELECT pg_create_restore_point('pig_drill_cut');
BEGIN;
INSERT INTO pitr_drill VALUES ('after');
COMMIT;
SELECT marker FROM pitr_drill ORDER BY marker;
SELECT pg_switch_wal();
```

The query should return both `after` and `before`. Run `pig pb check --stanza lab` and confirm
archiving succeeded. Use a fresh test instance and restore-point name when repeating the drill.
On the isolated host, review the target data directory, then run the restore:

```bash
pig pitr --stanza lab --name pig_drill_cut --target-action=pause --plan -- --delta
pig pitr --stanza lab --name pig_drill_cut --target-action=pause -- --delta
```

Reconnect to the same database. Wait for `pg_get_wal_replay_pause_state()` to return `paused`.
`SELECT marker FROM pitr_drill ORDER BY marker;` should return exactly one row, `before`. The
later committed row, `after`, must be absent. For a multi-node Pigsty cluster, follow the
[cluster recovery procedure](https://pigsty.io/docs/pgsql/backup/restore/).

## Post-recovery actions {#post-recovery-actions}

Promotion ends recovery and starts a new timeline, after which the instance cannot replay any
further. Verify before you promote:

1. Connect to the restored instance:

   ```bash
   pig pg psql -D /pg/data
   ```

2. For a pause target, wait for `replay_state` to read `paused`, then check the tables and rows you care about.

   ```sql
   SELECT pg_is_in_recovery() AS recovering,
          CASE WHEN pg_is_in_recovery() THEN pg_get_wal_replay_pause_state() END AS replay_state;
   ```

3. If the data is right, promote it to a writable primary:

   ```bash
   pig pg promote -D /pg/data
   ```

4. In a Patroni cluster, bring this member back according to the plan you made before recovery,
   then start Patroni with `pig pt start`.

5. Take a new full backup with `pig pb backup full`, so future recoveries start from the recovered
   timeline.

## Structured output {#structured-output}

`pig pitr -d --plan -o json` returns the plan as JSON. Execution with `-o json` or `-o yaml` never
prompts and requires `--yes`; see [automation](/cmd/#automation). A successful result reports the
requested and effective data directory and whether it was a side restore, and lists the follow-up
commands in `next_actions`.

## Design record {#design-record}

[PIG's Operations CLI Safety Contract](/design/ops-cli-safety/) explains why `pig pb restore` and
`pig pitr` stay separate commands with different responsibilities.
