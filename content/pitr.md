---
title: "pig pitr"
description: "Roll a PostgreSQL instance back to a point in time from pgBackRest backups, including the service stop and restart"
weight: 185
icon: fas fa-clock-rotate-left
categories: [Reference]
tags: [pitr, pgbackrest]
---

Someone ran a `DELETE` without a `WHERE`, or a bad migration shipped at 09:30. A pgBackRest backup and continuous WAL archiving let you recover PostgreSQL to any point they cover.

`pig pitr` checks the target, stanza and backups, then asks for confirmation. For an in-place restore it stops the local `patroni` systemd unit if active, stops PostgreSQL, restores the files and starts PostgreSQL by default. You verify the data and decide when to promote or restart Patroni.

## Before recovery {#before-recovery}

You need:

- pgBackRest installed and configured, with a healthy stanza and at least one backup.
  Choose a backup from which PostgreSQL can replay continuously to the target. `pig pb info` reports the first and last archived WAL segments. Preflight checks the stanza and backup set. A recovery drill verifies that the required WAL is readable all the way to the target.
- Root, or an account with `sudo`, on the host that holds the data directory. PIG stops and starts
  services, and runs PostgreSQL and pgBackRest as the [database OS user](/cmd/#run-as-dbsu).

Pick the command that matches how much you want PIG to do:

| Step | `pig pitr` | `pig pb restore` |
|:---|:---|:---|
| Local `patroni` systemd unit | Stops an active unit for an in-place restore | Refuses an in-place restore while the unit is active |
| Stop PostgreSQL | Stops it, with retries | Must already be stopped |
| Restore files with pgBackRest | Yes | Yes |
| Start PostgreSQL | Automatic unless `--no-restart` | You start it |
| Verify, promote, resume Patroni | You, with printed commands | You |
{.full-width}

Use [`pig pb restore`](/pb/#pb-restore) when a script or runbook already controls the services.

> [!WARNING]
> An in-place restore overwrites the target data directory. The recovered instance loses changes made after the target. PIG checks the local `patroni` unit without verifying which PGDATA it serves. Before confirming, make sure any active unit belongs to the target instance. Other cluster members keep running and may elect a new leader, so plan how this member will rejoin and where applications will connect. To inspect historical data on a running host, use a [side restore](#managed-directory-and-side-restore).

## Quick start {#quick-start}

Restore the `lab` stanza from repo1 to its managed directory. Set the Bash variables to match your configuration and pick a time covered by the backups and WAL.

```bash
cfg=/etc/pgbackrest/pgbackrest.conf
dbsu=postgres
data=/pg/data-lab
backup=(-c "$cfg" -s lab -r 1 -U "$dbsu")
target='2025-01-15 09:30:00+08'
pig pb info "${backup[@]}"
pig pitr "${backup[@]}" -D "$data" -t "$target" --plan -- --delta
```

Check that the plan shows the expected stanza, repository and directory for an in-place restore. Then run in the same shell.

```bash
pig pitr "${backup[@]}" -D "$data" -t "$target" -- --delta &&
  pig pg psql -U "$dbsu" -D "$data"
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
| `--xid` | | A decimal transaction ID from `1` to `4294967295` without leading zeros |
{.full-width}

Use `--xid 2000` for transaction 2000. If your PIG version accepts `02000`, PostgreSQL can read it as octal and stop at transaction 1024.
If you used a padded XID in a past restore, check the PostgreSQL recovery log and the restored rows to confirm where replay stopped.

### Backup and target options {#backup-and-target-options}

| Option | Short | Description |
|:---|:---|:---|
| `--set` | `-b` | Starting backup label from `pig pb info` for the selected stanza and repository. By default pgBackRest picks one. |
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
| `--stanza` | `-s` | A single stanza in the main config file. Specify one when it defines several. |
| `--config` | `-c` | `/etc/pgbackrest/pgbackrest.conf` |
| `--repo` | `-r` | Repository chosen by pgBackRest |
| `--dbsu` | `-U` | `$PIG_DBSU`, then `postgres` |
| `--data` | `-D` | The [managed directory](#managed-directory-and-side-restore), resolved from the main config, then `$PGDATA`, then `/pg/data` |
{.full-width .wide .expand}

Relative `-c` and `-D` paths are resolved from your current directory.

### Native restore options {#native-restore-options}

Pass native `pgbackrest restore` options after `--`. These alternative plans use the [quick-start variables](#quick-start).

```bash
pig pitr "${backup[@]}" -D "$data" -d --plan -- --delta
pig pitr "${backup[@]}" -D "$data" -d --plan -- --delta --tablespace-map=ts1=/data/ts1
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
Check the effective time in the plan before executing. When you supply only a clock time,
PIG fixes the date at the start of the operation. Use the full timestamp from the plan
when running the command later.

## Managed directory and side restore {#managed-directory-and-side-restore}

PIG reads only the main pgBackRest config to find the managed directory. It takes the first `pgN-path` or `pg-path` in the selected stanza, in file order. Put the local `pg1-path` first in that stanza in the main file. If the path is defined only in `conf.d`, PIG can fall back to `$PGDATA` and then `/pg/data` even with an explicit `-s`.

`-D` sets the actual destination. If it resolves to the managed directory, including through a symlink, PIG treats the restore as in-place. This directory must contain an initialized instance or be empty and owned by the database OS user. Verify the directory and restore mode in the plan.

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
dbsu=postgres
backup=(-c /etc/pgbackrest/pgbackrest.conf -s lab -r 1 -U "$dbsu")
target='2025-01-15 09:30:00+08'
drill=$(sudo -u "$dbsu" mktemp -d /tmp/pg-restore.XXXXXX)
side="${drill:?}/data"
sudo -u "$dbsu" mkdir -m 700 "$side" "$drill/tablespaces"
pig pitr "${backup[@]}" -D "$side" -t "$target" --no-restart --plan -- \
  --tablespace-map-all="$drill/tablespaces" --archive-mode=off
```

Confirm the plan identifies `$side` as a side restore before running it.

```bash
pig pitr "${backup[@]}" -D "$side" -t "$target" --no-restart -- \
  --tablespace-map-all="$drill/tablespaces" --archive-mode=off
```

Before startup, check that the copy has its own `postgresql.conf` and `postgresql.auto.conf`.
If the source kept its configuration elsewhere, copy it and review its includes and absolute paths.
A configured `data_directory` takes precedence over `-D`. Set it in the copy's main configuration,
then append the local settings below to preserve the recovery target and `restore_command` written
by pgBackRest. This example uses port 5433 and a private Unix socket.
[PostgreSQL file locations](https://www.postgresql.org/docs/current/runtime-config-file-locations.html)

```bash
printf "\ndata_directory = '%s'\n" "$side" | sudo -u "$dbsu" tee -a "$side/postgresql.conf" >/dev/null
sudo -u "$dbsu" tee -a "$side/postgresql.auto.conf" >/dev/null <<EOF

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
pig pg start -U "$dbsu" -D "$side" &&
  pig pg psql -U "$dbsu" -D "$side"
```

Wait for `pg_get_wal_replay_pause_state()` to return `paused` before copying data from a pause target. When finished, stop the copy with `pig pg stop -U "$dbsu" -D "$side"`.

## Execution flow {#execution-flow}

For automatic startup, PIG checks the backup major, target directory and server tools before stopping services or writing data. Use `--set` when backups span major versions. After restore, PIG checks `PG_VERSION` and the selected installation again even if `postmaster.opts` disappeared. If the installation cannot be identified, stop the target manually, restore with `--no-restart` and verify the startup path yourself. When PIG must stop a running instance, it still checks `pg_ctl`. A tool selection failure prevents escalation even with `--force-stop`.

When `--default` or `--target-action=promote` requires waiting for recovery, PIG also checks for a usable `psql` before stopping services. Each recovery and LSN query returns the data directory in the same row. Only a response from the target directory can confirm completion. The bound client ignores `PGHOSTADDR`, `PGSERVICE` and `PGSERVICEFILE`.

1. Validate the options, configuration, target directory, stanza status, and backups, including
   the `--set` label if given.
2. Show the plan and ask for confirmation, unless `--yes` is given.
3. For an in-place restore, stop the local `patroni` systemd unit if it is active. A side restore leaves it running.
4. After stopping Patroni, give PostgreSQL time to exit. If PostgreSQL is still running in the
   target directory, request fast shutdown and retry on failure. With
   `--force-stop`, fall back to immediate shutdown and finally `kill -9`.
5. Run `pgbackrest restore`.
6. Start PostgreSQL unless `--no-restart` is given. For `--default` or `--target-action=promote`,
   wait for `pg_is_in_recovery()` to return `false`. With a pause target, PIG checks that the
   server started. Connect and check the replay pause state to confirm it reached the target.
7. Print the commands for the next steps.

Declining the prompt leaves the instance untouched. An early failure can return only an error.

- If stopping Patroni or PostgreSQL fails, the restore has not started. For an in-place restore, check `systemctl is-active patroni` and `pig pg status -U "$dbsu" -D "$data"` on the host. For a side restore, check the copy with `pig pg status -U "$dbsu" -D "$side"`.
- If the restore fails, files may be partly restored. Inspect the local pgBackRest log for this stanza, fix the cause and preview the restore again with the same arguments.
- If startup fails or times out, the restored files stay in place. Inspect the local PostgreSQL log.

PIG leaves a Patroni unit it stopped offline. Restart it according to the [cluster rejoin step](#post-recovery-actions).

## More examples {#more-examples}

Each example previews a different restore using the [quick-start variables](#quick-start).

```bash
# Recover to the end of the archived WAL
pig pitr "${backup[@]}" -D "$data" -d --plan -- --delta

# Stop when the selected backup becomes consistent
pig pitr "${backup[@]}" -D "$data" -I --plan -- --delta

# Start from a specific backup (replace the label with one from this repository)
label=20250101-120000F
pig pitr "${backup[@]}" -D "$data" -d -b "$label" --plan -- --delta

# Leave the restored instance stopped
pig pitr "${backup[@]}" -D "$data" -d --no-restart --plan -- --delta

# Promote when replay reaches the timestamp
pig pitr "${backup[@]}" -D "$data" -t "$target" --target-action=promote --plan -- --delta
```

## Verify a named restore point {#verify-a-restore-point}

Use a disposable standalone instance on an isolated host with `hot_standby=on`. Set `pg1-path=/pg/data-lab` in the `lab` stanza of the main config. In Bash, finish a full backup to repo1 and open the `postgres` database on that instance.

```bash
cfg=/etc/pgbackrest/pgbackrest.conf
dbsu=postgres
data=/pg/data-lab
backup=(-c "$cfg" -s lab -r 1 -U "$dbsu")
pig pb backup full "${backup[@]}" &&
  pig pg psql -U "$dbsu" -D "$data" postgres
```

Create the markers and switch WAL in this session.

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

The query should return both `after` and `before`. After switching WAL, leave `psql` with `\q`, check archiving and preview the restore. Use a fresh instance and restore-point name when repeating the drill.

```bash
pig pb check -c "$cfg" -s lab -U "$dbsu" &&
  pig pitr "${backup[@]}" -D "$data" --name pig_drill_cut --target-action=pause --plan -- --delta
```

Confirm that the plan targets `/pg/data-lab` on the isolated host. Restore and reconnect to the same database.

```bash
pig pitr "${backup[@]}" -D "$data" --name pig_drill_cut --target-action=pause -- --delta &&
  pig pg psql -U "$dbsu" -D "$data" postgres
```

Wait for `pg_get_wal_replay_pause_state()` to return `paused`.
`SELECT marker FROM pitr_drill ORDER BY marker;` should return exactly one row, `before`. The
later committed row, `after`, must be absent. For a multi-node Pigsty cluster, follow the
[cluster recovery procedure](https://pigsty.io/docs/pgsql/backup/restore/).

## Post-recovery actions {#post-recovery-actions}

For an in-place restore, use the actual data directory, database OS user and backup options from the [recovery plan](#quick-start). For a [side restore](#managed-directory-and-side-restore), use the copy's isolated startup procedure.

1. Connect to the restored instance. If you used `--no-restart`, start it with `pig pg start -U "$dbsu" -D "$data"` when you are ready for replay.

   ```bash
   pig pg psql -U "$dbsu" -D "$data"
   ```

2. For a pause target, wait for `replay_state` to read `paused`, then check the tables and rows you care about.

   ```sql
   SELECT pg_is_in_recovery() AS recovering,
          CASE WHEN pg_is_in_recovery() THEN pg_get_wal_replay_pause_state() END AS replay_state;
   ```

3. Promote a verified, paused instance only when it should become writable. Promotion ends recovery and starts a new timeline. A completed `--default` or `--target-action=promote` recovery is already writable.

   ```bash
   pig pg promote -U "$dbsu" -D "$data"
   ```

4. If the local `patroni` unit manages this instance, start it with `pig pt start` only when the cluster rejoin plan calls for it.

5. On the recovered writable primary, verify that the stanza's local `pg1-path` matches `$data`. Take a new full backup to the same repository and confirm its label.

   ```bash
   pig pb backup full "${backup[@]}" &&
     pig pb info "${backup[@]}"
   ```

## Structured output {#structured-output}

Preview the restore as JSON using the [quick-start variables](#quick-start).

```bash
pig pitr "${backup[@]}" -D "$data" -t "$target" --plan -o json -- --delta
```

Execution with `-o json` or `-o yaml` requires `--yes`. A successful result gives the requested and effective directories, whether this was a side restore, and follow-up commands in `next_actions`. Before using those commands, supply the restored directory and database OS user for verification or promotion, and the original config, stanza, repository and database OS user for backups. [Automation](/cmd/#automation)

## Design record {#design-record}

[PIG's Operations CLI Safety Contract](/design/ops-cli-safety/) explains why `pig pb restore` and
`pig pitr` stay separate commands with different responsibilities.
