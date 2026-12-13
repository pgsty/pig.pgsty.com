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
cover. Doing it by hand takes several steps in a fixed order: stop Patroni so it does not restart
the instance or fail it over, stop PostgreSQL, run `pgbackrest restore` with the right recovery
settings, start PostgreSQL, and check the data before making it writable again.

`pig pitr` runs that sequence as one command. It checks the backups and the target first, shows
the plan, and asks for confirmation. After the restore it starts PostgreSQL and prints the
commands to verify the data, promote the instance, and bring Patroni back. Patroni stays stopped
until you decide the recovered data is right.

## Before recovery {#before-recovery}

You need:

- pgBackRest installed and configured, with a healthy stanza and at least one backup.
  `pig pb info` lists the backups and the archived WAL range; the target must fall inside it.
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
the backup, which is much faster than restoring into an empty directory. PIG asks you to type `y`
or `yes` before it changes anything; `--yes` skips the prompt.

With a time, name, LSN, transaction ID, or `--immediate` target, PostgreSQL pauses when it reaches
the target and accepts read-only connections. Check the data, then promote it as described in
[post-recovery actions](#post-recovery-actions).

## Parameters {#parameters}

### Recovery target {#recovery-target}

Choose exactly one. Without a target, the command prints help and exits.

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

Use absolute paths for `-c` and `-D` when switching OS users.

### Native restore options {#native-restore-options}

Put extra `pgbackrest restore` options after `--`:

```bash
pig pitr -d -- --delta
pig pitr -d -- --tablespace-map=ts1=/data/ts1
```

Use `--delta` to reuse matching files and `--tablespace-map` or `--link-map` to relocate external paths. PIG rejects native overrides for the recovery target, backup set, stanza, configuration, repository, and data directory. Examples include `--target`, `--set`, `--config`, `--repo1-path`, and `--pg1-path`. The check misses some `--no-` and `--reset-` variants. Select the target and repository through PIG or the configuration file so that the restore follows the reviewed plan.

## Time format {#time-format}

Missing parts of a timestamp are filled from the local date and timezone:

| Input | Example | Means |
|:---|:---|:---|
| Full timestamp | `2025-01-01 12:00:00+08` | Exactly that moment |
| No timezone | `2025-01-01 12:00:00` | That time in the local timezone; `T` also works as the separator |
| Date only | `2025-01-01` | Midnight at the start of that day, local time |
| Time only | `12:00:00` | That time today, local time |
{.full-width}

Use a full timestamp with timezone in scripts. The plan and the printed follow-up commands show
the expanded timestamp, so rerunning them keeps the same target.

## Managed directory and side restore {#managed-directory-and-side-restore}

By default `pig pitr` restores the managed data directory: the stanza's `pg1-path`, then `$PGDATA`,
then `/pg/data`. That directory must hold an initialized instance or be an empty directory owned
by the database OS user. A `-D` path that resolves to the same directory, through a symlink for
example, is still the managed directory.

A `-D` path that resolves anywhere else is a side restore. It leaves Patroni and the running
instance alone, which makes it the safe way to answer "what did this table look like at 09:29?":
restore into a scratch directory, start it on a spare port, copy out the rows you need, and
production keeps serving the whole time.

A side restore requires:

- an existing directory owned by the database OS user (it may be empty);
- `--no-restart`, because the restored configuration still uses the original port;
- `--tablespace-map` or `--link-map` after `--` if the backup has tablespaces or links, since `-D`
  moves only the data directory.

```bash
sudo install -d -m 700 -o postgres -g postgres /tmp/pg-restore  # prepare the dir
pig pitr -t "2025-01-15 09:29:00+08" -D /tmp/pg-restore --no-restart
# Check the copy’s data directory, external paths, and archiving settings first
pig pg start -D /tmp/pg-restore -O "-p 5433"                    # on a free port
pig pg psql -D /tmp/pg-restore                                  # read the old data
```

When you are done, stop the side instance with `pig pg stop -D /tmp/pg-restore` and remove the
directory.

## Execution flow {#execution-flow}

1. Validate the options, configuration, target directory, stanza status, and backups, including
   the `--set` label if given.
2. Show the plan and ask for confirmation, unless `--yes` is given.
3. For the managed directory, stop the local Patroni service if it is active.
4. Wait for PostgreSQL to stop, then stop it with fast shutdown, retrying a few times. With
   `--force-stop`, fall back to immediate shutdown and finally `kill -9`.
5. Run `pgbackrest restore`.
6. Start PostgreSQL unless `--no-restart` is given. For `--default` or `--target-action=promote`,
   wait until recovery finishes and the instance is writable.
7. Print the commands for the next steps.

If you decline the prompt, nothing has changed. If a later step fails, PIG reports where it
stopped and what state it left behind:

- Stop failed: Patroni stays stopped and no files have been restored yet. Check the instance with
  `pig pg status` before retrying.
- Restore failed: the data directory may be partly restored. Read `pig pb log`, fix the cause, and
  run `pig pitr` again.
- Startup failed or timed out: the restored files stay in place. Read the PostgreSQL log.

If PIG stopped Patroni, it stays stopped in every case, so it cannot start a half-restored
instance. Start it only after the data is verified.

If PIG cannot establish the PID of a PostgreSQL instance that appears to be running, it stops the workflow before restoring. Verify the process identity on the target host.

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

## Post-recovery actions {#post-recovery-actions}

Promotion ends recovery and starts a new timeline, after which the instance cannot replay any
further. Verify before you promote:

1. Connect to the restored instance:

   ```bash
   pig pg psql -D /pg/data
   ```

2. Confirm it stopped where you expected, then check the tables and rows you care about:

   ```sql
   SELECT pg_is_in_recovery() AS recovering,
          CASE WHEN pg_is_in_recovery() THEN pg_is_wal_replay_paused() END AS paused;
   ```

3. If the data is right, promote it to a writable primary:

   ```bash
   pig pg promote -D /pg/data
   ```

4. In a Patroni cluster, bring this member back according to the plan you made before recovery,
   then start Patroni with `pig pt start`.

5. Take a new full backup with `pig pb backup full`, so future recoveries start from the recovered
   timeline.

For example, suppose a backup contains row `base`. You insert `keep`, create a named restore point, then insert `discard`. After recovering to that name and promoting, a query should return `base` and `keep`. The later `discard` row is absent.

## Structured output {#structured-output}

`pig pitr -d --plan -o json` returns the plan as JSON. Execution with `-o json` or `-o yaml` never
prompts and requires `--yes`; see [automation](/cmd/#automation). A successful result reports the
requested and effective data directory and whether it was a side restore, and lists the follow-up
commands in `next_actions`.

## Design record {#design-record}

[PIG's Operations CLI Safety Contract](/design/ops-cli-safety/) explains why `pig pb restore` and
`pig pitr` stay separate commands with different responsibilities.

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [Original English command reference](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/pitr.md)

Revised against the commands and results in this release.
