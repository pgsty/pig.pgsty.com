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
{.full-width .wide .expand}

## Take the first backup {#quick-start}

pgBackRest needs three things before the first backup: a repository, a stanza in
`pgbackrest.conf` that points at the data directory, and PostgreSQL archiving WAL through
pgBackRest. Pigsty configures all three. On a hand-built host, a minimal setup looks like this:

```ini
# /etc/pgbackrest/pgbackrest.conf
[global]
repo1-path=/pg/backup
repo1-retention-full=2

[lab]
pg1-path=/pg/data-lab
```

```ini
# postgresql.conf (changing archive_mode needs a restart)
archive_mode = on
archive_command = 'pgbackrest --stanza=lab archive-push %p'
```

See the [pgBackRest user guide](https://pgbackrest.org/user-guide.html) for repository types
and other settings. Then create the stanza, check that archiving works, and take a full backup:

```bash
pig pb create -s lab            # initialize the stanza
pig pb check -s lab             # check WAL archiving
pig pb backup full -s lab -r 1  # take the first full backup in repo1
pig pb info -s lab -r 1         # inspect that backup and the WAL range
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

A single configured stanza is selected automatically. With several stanzas, pass `-s NAME` to `pb restore`, `pb expire`, and `pb delete`. If you omit it, a JSON or YAML preview exits 0 with a `blocked` stanza-selection precondition. Restore and expire give no execution command. Delete offers a preview for each stanza. Other commands that need one stanza warn and select the first.

With more than one repository, `-r` selects where to back up or what to inspect:

```bash
pig pb backup -r 2  # back up to repo2
pig pb info -r 2    # show repo2 only
```

## Information commands {#information-commands}

### pb info {#pb-info}

Show every backup set with its type, time, and size, plus the first and last archived WAL segment names. The text summary's `Recovery Window` spans the oldest backup's start through the newest backup's end. Recovery to a target requires a suitable backup and every intervening WAL segment.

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

Text mode shows the status of each stanza. A successful query can exit 0 even if a stanza is unhealthy. If PIG cannot parse the response, it prints a warning and omits the body. Use `--raw` to inspect it.
For automation, use [structured output](/cmd/#automation). Both `pb info` and `pb list backup` report failure for an empty result or a single unhealthy stanza. With multiple stanzas, check each status individually.

Use `--raw` to bypass these status checks and keep the upstream output. An explicit `--raw-output` takes precedence. Otherwise `-o json` and `-o json-pretty` select native JSON, and `-o yaml` is a usage error.

### pb list {#pb-ls}

List backups (the default), configured repositories, or stanzas.

```bash
pig pb ls         # backup sets, from pgbackrest info
pig pb ls repo    # repositories defined in pgbackrest.conf
pig pb ls stanza  # stanzas defined in pgbackrest.conf
```

`pb list backup` streams the native text from `pgbackrest info`. Use `pb info` for the summary formatted by PIG.
In machine output, the upstream array is under `data.backups` for `pb list backup` and under `data` for `pb info`.

## Backup commands {#backup-commands}

### pb backup {#pb-backup}

Take a physical backup. PIG checks that the local instance is running as the primary.
It stops if the instance is a standby, is down, or its role cannot be determined.

```bash
pig pb backup       # pgBackRest default: incremental, or full if none exists yet
pig pb backup full  # copy everything
pig pb backup diff  # changes since the last full backup
pig pb backup incr  # changes since the last backup of any type
```

With no type argument, PIG leaves the choice to pgBackRest. Without a usable prior backup, pgBackRest can switch a requested `diff` or `incr` to `full`. The backup label and `pb info` show which type it actually took. A full backup can be restored independently. An incremental backup copies changes since the previous backup. A restore needs its chain of prior backups back to a full backup. A common schedule is a
weekly full backup with daily incrementals.

| Option | Short | Description |
|:---|:---|:---|
| `--force` | `-f` | Skip PIG's primary check; pgBackRest still applies its own checks |
{.full-width}

If pgBackRest is configured to back up from a standby, `--force` bypasses PIG's role check.
pgBackRest still selects the backup source according to its configuration.

Text mode streams pgBackRest progress and returns the backup process exit status. Run `pig pb info` separately to check the record.
With structured output, PIG queries the selected stanza once after a successful backup to report the new label and actual backup type.

> [!WARNING]
> A failed result with `data.backup_completed=true` and `data.info_verified=false` means the backup process succeeded but PIG could not verify the record.
> Run the read-only `pig pb info` command in `next_actions` against the same stanza and repository before retrying. An automatic retry could create a second backup.

### pb expire {#pb-expire}

Delete backups and archived WAL that the retention policy no longer needs. The policy lives in
`pgbackrest.conf`:

```ini
[global]
# Keep the two newest full backups.
repo1-retention-full=2
# Count full backups toward the four-backup differential retention limit.
repo1-retention-diff=4
```

Without `-r`, the structured plan reports the repository as `auto`. pgBackRest can expire backups across multiple repositories. The [example config](#quick-start) uses repo1 at `/pg/backup` and stanza `lab` with `pg1-path=/pg/data-lab`. Use one Bash session and select that repository and stanza for inspection, preview and execution.

```bash
cfg=/etc/pgbackrest/pgbackrest.conf
dbsu=postgres
stanza=lab
repo=1
backup=(-c "$cfg" -s "$stanza" -r "$repo" -U "$dbsu")
pig pb info "${backup[@]}"
label=20250101-120000F  # replace with the label selected above
pig pb expire "${backup[@]}" --set "$label" --plan -o json
```

The structured plan lists recognized removals in `dry_run_output`. A `partial` dry-run status means warnings or unrecognized records were omitted. The text preview uses the configured console log level. For full details, repeat the native dry run as the same database OS user with the same config, stanza, repository and backup set. Inspect its diagnostics only in a local terminal. They can contain private paths and configuration values.

```bash
sudo -H -u "$dbsu" -- pgbackrest --config="$cfg" --stanza="$stanza" --repo="$repo" \
  --set="$label" --dry-run --log-level-console=info expire
```

After reviewing the removals, run the matching command and confirm at the prompt.

```bash
pig pb expire "${backup[@]}" --set "$label"
```

| Option | Short | Description |
|:---|:---|:---|
| `--plan` | | Run pgBackRest's dry run and show what would be removed |
| `--set` | | Delete this backup set, plus every backup that depends on it |
| `--yes` | `-y` | Skip the confirmation that `--set` requires |
{.full-width}

For retention-policy cleanup, remove `--set "$label"` from both PIG expiration commands and `--set="$label"` from the native dry run. Policy cleanup proceeds without a confirmation prompt. Expiring a specific set also removes its dependent backups, and WAL retention still applies. [pgBackRest expiration rules](https://pgbackrest.org/command.html#command-expire)

## Restore commands {#restore-commands}

### pb restore {#pb-restore}

Restore backup files into a data directory and write the recovery settings. PostgreSQL must
already be stopped, and you start it afterwards. Choose between the two restore commands by how
much you want PIG to do:

| Step | `pig pitr` | `pig pb restore` |
|:---|:---|:---|
| Local `patroni` systemd unit | Stops an active unit for an in-place restore | Refuses an in-place restore while the unit is active |
| Stop PostgreSQL | Stops it, with retries | Must already be stopped |
| Restore files with pgBackRest | Yes | Yes |
| Start PostgreSQL | Automatic unless `--no-restart` | You start it |
| Verify, promote, resume Patroni | You, with printed commands | You |
{.full-width}

Use `pb restore` when you control the service lifecycle yourself. For an in-place restore, check which instance the local `patroni` unit manages. PIG checks the unit's state without verifying which data directory it serves. [Patroni and PITR](/pitr/#before-recovery)

For the standalone `lab` instance above with `hot_standby=on`, choose a time covered by its backups and WAL. Verify the stanza, repository and data directory in the plan before stopping the instance.

```bash
cfg=/etc/pgbackrest/pgbackrest.conf
dbsu=postgres
data=/pg/data-lab
backup=(-c "$cfg" -s lab -r 1 -U "$dbsu")
target='2025-01-15 09:30:00+08'
pig pb info "${backup[@]}"
pig pb restore "${backup[@]}" -D "$data" -t "$target" --plan -- --delta
```

```bash
pig pg stop -U "$dbsu" -D "$data" &&
  pig pb restore "${backup[@]}" -D "$data" -t "$target" -- --delta &&
  pig pg start -U "$dbsu" -D "$data" &&
  pig pg psql -U "$dbsu" -D "$data"
```

For this pause target, wait for `pg_get_wal_replay_pause_state()` to return `paused` and check the recovered rows. When the instance should become writable, run `pig pg promote -U "$dbsu" -D "$data"`. [Post-recovery steps](/pitr/#post-recovery-actions)

| Option | Short | Description |
|:---|:---|:---|
| `--default` | `-d` | Recover to the end of the archived WAL |
| `--immediate` | `-I` | Recover to the backup's consistency point |
| `--time` | `-t` | Recover to a timestamp |
| `--name` | | Recover to a named restore point |
| `--lsn` | | Recover to an LSN |
| `--xid` | | Recover to a decimal transaction ID from `1` to `4294967295` without leading zeros |
| `--set` | `-b` | Backup set to start from; combine with a target |
| `--data` | `-D` | Target data directory. Defaults to the [directory resolved from the main config](#paths-and-privileges). |
| `--exclusive` | `-X` | Stop just before the target instead of after it |
| `--target-action` | | At the target: `pause`, `promote`, or `shutdown` |
| `--target-timeline` | `-T` | Timeline: `latest`, `current`, a number, or `0xHEX` |
| `--plan` | | Show the plan without restoring |
| `--yes` | `-y` | Skip the confirmation prompt |
{.full-width .wide .expand}

Choose exactly one [recovery target](/pitr/#recovery-target). `-X/--exclusive` works with
`--time`, `--lsn`, or `--xid`. An explicit `--target-action` requires a target other than `--default`.
With `--target-action=shutdown`, `pb restore` writes the recovery settings and leaves PostgreSQL
stopped. When you start it, PostgreSQL shuts down on reaching the target. The `--no-restart`
requirement applies to the [`pig pitr` workflow](/pitr/#backup-and-target-options).

PIG truncates full timestamps to whole seconds. Use a named restore point or an LSN for finer
control. See [time formats](/pitr/#time-format) and [pgBackRest options after `--`](/pitr/#native-restore-options).
Restore [asks for confirmation](/cmd/#plan-and-confirm) because it overwrites the target directory.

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
> This permanently removes every backup of the stanza. There is no undo, and without backups
> you cannot recover to any earlier point in time. Run `pig pb info` first and keep a copy of
> anything you still need.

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

## Defaults and privileges {#paths-and-privileges}

| Setting | Default |
|:---|:---|
| Config file | `/etc/pgbackrest/pgbackrest.conf` |
| Stanza | The single configured stanza. For restore, expire, and delete, specify `-s` when there are several. |
| Log directory | `log-path`, then `/pg/log/pgbackrest` |
| Restore data directory | `--data`, then the first PostgreSQL path in the selected stanza, then `$PGDATA`, then `/pg/data` |
{.full-width}

PIG reads only the main pgBackRest config for stanza and path discovery. In the selected stanza it takes the first `pgN-path` (or `pg-path`) in file order. `pig pb ls stanza` shows that path and the port for the same instance. Put the local `pg1-path` first in that stanza in the main file. A stanza supplied with `-s` whose path exists only in `conf.d` can fall back to `$PGDATA` or `/pg/data`. Pass the verified target with `-D` and check the plan before restoring.

pgBackRest runs as the [database OS user](/cmd/#run-as-dbsu), which must be able to read the
config file and reach the data directory and repository. Relative `-c` and `-D` paths are
resolved from your current directory. For pgBackRest commands without a PIG wrapper, run
`pgbackrest` directly.

## Design record {#design-record}

[PIG's Operations CLI Safety Contract](/design/ops-cli-safety/) explains why the `pb restore`
primitive and the `pig pitr` workflow stay separate commands.
