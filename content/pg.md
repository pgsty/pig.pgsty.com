---
title: "pig postgres"
description: "Start, stop, connect to, maintain, tune, and fork the PostgreSQL instance on this host without memorizing paths, ports, or user switches"
weight: 160
icon: fas fa-database
categories: [Reference]
tags: [postgres]
---

`pig postgres` (alias `pig pg`) operates the PostgreSQL instance on the local host. Doing this by
hand means remembering where each major version's binaries live, which data directory and port an
instance uses, and switching to the `postgres` user for every command. `pig pg` fills those in from
Pigsty's conventions (`/pg/data`, the `postgres` OS user, the installed major version) and wraps
`initdb`, `pg_ctl`, `psql`, and `pg_repack`, so starting an instance, vacuuming a database, or
killing a stuck session is one short command. Commands that destroy data or interrupt service show
a plan and ask before they act.

It also does something the native tools do not: [`pig pg fork`](#pg-fork) makes a complete,
writable copy of a running instance for testing a migration, reproducing a bug, or checking a
restore, without touching the original. On a copy-on-write filesystem the copy shares blocks with
the source, so it is fast and takes almost no extra space until the two diverge.

Use [`pig pt`](/pt/) when Patroni manages the instance, and [`pig pitr`](/pitr/) to recover from
pgBackRest backups.

## Common tasks {#quick-start}

These examples use Pigsty's default layout: data in `/pg/data`, logs in `/pg/log/postgres`.
Add `-D DIR` to work on another data directory.

```bash
# What is running here?
pig pg status                                   # process, control data, services
pig pg role                                     # primary, replica, or unknown

# Open psql as the database superuser
pig pg psql                                     # interactive session
pig pg psql app -c 'SELECT count(*) FROM orders'

# Find and end stuck sessions
pig pg ps -d app                                # sessions on database app
pig pg kill -d app -s 'idle in transaction'     # dry run: list targets only
pig pg kill -d app -s 'idle in transaction' -x  # terminate them

# Routine maintenance
pig pg vacuum app                               # VACUUM one database
pig pg analyze -a                               # ANALYZE every database

# Starting values for postgresql.conf on this hardware
pig pg tune -p olap

# A disposable copy of the whole instance, started on a free port
pig pg fork dev --start
```

To install PostgreSQL and create a first instance, follow [Getting Started](/start/).

## Command overview {#command-overview}

| Command | Aliases | Purpose |
|:---|:---|:---|
| [`init`](#pg-init) | `initdb`, `i` | Create a data directory with `initdb` |
| [`start`](#pg-start) | `boot`, `up` | Start the instance with `pg_ctl` |
| [`stop`](#pg-stop) | `halt`, `down` | Stop the instance |
| [`restart`](#pg-restart) | `reboot` | Restart the instance |
| [`reload`](#pg-reload) | `hup` | Reload configuration files |
| [`status`](#pg-status) | `st`, `stat` | Show instance state and related services |
| [`promote`](#pg-promote) | `pro` | Promote a standby to a writable primary |
| [`role`](#pg-role) | `r` | Report primary, replica, or unknown |
| [`psql`](#pg-psql) | `sql`, `connect` | Open psql or run SQL |
| [`ps`](#pg-ps) | `activity`, `act` | List sessions from `pg_stat_activity` |
| [`kill`](#pg-kill) | `k` | Cancel or terminate sessions (dry run by default) |
| [`clone`](#pg-clone) | | Copy one database inside the instance |
| [`vacuum`](#pg-vacuum) | `vac`, `vc` | Run `VACUUM`, optionally `VACUUM FULL` |
| [`analyze`](#pg-analyze) | `ana`, `az` | Refresh planner statistics |
| [`freeze`](#pg-freeze) | | Run `VACUUM (FREEZE)` |
| [`repack`](#pg-repack) | `rp` | Rebuild bloated tables online with `pg_repack` |
| [`tune`](#pg-tune) | `tuning` | Print tuned parameters for this hardware |
| [`fork`](#pg-fork) | | Create, list, start, stop, and remove instance copies |
| [`log`](#pg-log) | `l` | Read PostgreSQL log files |
| [`svc`](#pg-svc) | `service`, `s` | Control the `postgres` systemd unit |
{.full-width .wide .expand}

Some operations destroy data or interrupt clients, so PIG checks with you first. `init --force`,
`promote`, `clone`, and `vacuum --full` prompt for confirmation. `fork rm`, and `fork init` when it
has to fall back to a full copy, pause five seconds so you can cancel. With structured output,
pass `--yes` to confirm these operations. For `fork rm` and `fork init`, `--force` also confirms
execution. On `fork init` it authorizes replacing an existing stopped fork. See
[Plans and confirmation](/cmd/#plan-and-confirm). `kill` is different: it only lists its targets
until you add `-x`.

## Select the instance {#global-options}

Every `pig pg` subcommand accepts these options:

| Option | Short | Default | Description |
|:---|:---|:---|:---|
| `--version` | `-v` | detected | PostgreSQL major version |
| `--data` | `-D` | `/pg/data` | Data directory |
| `--dbsu` | `-U` | `$PIG_DBSU`, then `postgres` | Database OS user that runs the PostgreSQL tools |
{.full-width .wide .expand}

How the target is chosen:

- Instance commands (`init`, `start`, `stop`, `restart`, `reload`, `status`, `promote`, `role`)
  act on `-D`, which defaults to `/pg/data`.
- SQL commands (`psql`, `ps`, `kill`, `vacuum`, `analyze`, `freeze`, `repack`) use a data directory
  only when you pass `-D`. PIG then reads that instance's `postmaster.pid`, checks that it is
  running, and connects to its port and socket. If the target is ambiguous, the command fails.
  After switching to the database OS user, PIG clears `PGHOSTADDR`, `PGSERVICE` and
  `PGSERVICEFILE` for that client. Without `-D`, the normal libpq connection defaults apply.
- If the preferred installation lacks an executable `psql`, PIG looks for one the database OS user can run in another installation of the same major. This preserves the server tool selection.
- `clone` selects the server with `--port`. `fork` uses `--src-data` and `--src-port`; `-D` also
  sets the fork source.
- Commands such as `start` and `stop` read `PG_VERSION` to select the binaries when `-v` is omitted.
  `init` uses the detected default installation even when replacing an existing cluster. Pass `-v` to select the new cluster's major.
- `PG_VERSION` determines the server major. Even a single installation must match the `postgres` path in `postmaster.opts`. Without that record, PIG can select a unique installation of the right major. If PGDG and Mimus coexist and ownership is unclear, verify the original installation and use its absolute `pg_ctl` path for the first start. PostgreSQL writes `postmaster.opts` on startup.
- For a running instance, `stop --plan` and `restart --plan` check `pg_ctl`. Restart also checks `postgres`. A failed check leaves the plan without a required execution step.

PIG runs the PostgreSQL tools as the database OS user and resolves relative paths from your current
directory before switching; see [Running as the database user](/cmd/#run-as-dbsu).

## Instance control {#service-control-commands}

An invalid `--mode` makes `stop` and `restart` exit 2, including with `--plan`.
Text mode streams `pg_ctl` output. Startup and restart honor the wait options passed to `pg_ctl` without polling the PID again.
On a stopped instance, `stop` succeeds and `restart` refuses to start the server. After confirmation, `pg_ctl` decides whether promotion can proceed.

With [structured output](/cmd/#automation), PIG also checks the instance state. On a stopped server, `restart`, `reload`,
and a confirmed `promote` exit before invoking `pg_ctl`. When waiting for completion, PIG verifies the PID after startup or restart and the role after promotion.

### pg init {#pg-init}

Create a new data directory with `initdb`. PIG picks the defaults:

- Data checksums are on. Use `-K` to turn them off.
- Encoding is `UTF8`. PostgreSQL 17 and later use the built-in `C.UTF-8` locale; earlier versions
  use the system `C.UTF-8` locale, or `C` when it is missing. For another locale or encoding, run
  `initdb` yourself.
- For a first initialization, the target must be empty or creatable by the database OS user. Create it in advance when its
  parent is not writable by that user, for example
  `sudo install -d -m 700 -o postgres -g postgres /pg/data-demo`.

```bash
pig pg init                      # initialize /pg/data
pig pg init -v 18 -D /data/pg18  # PostgreSQL 18 in another directory
pig pg init -K                   # without data checksums
pig pg init -- --waldir=/wal     # use a prepared, empty WAL directory
pig pg init -v 18 -D /data/pg18 --force  # replace this stopped cluster with PG 18
```

| Option | Short | Description |
|:---|:---|:---|
| `--no-data-checksums` | `-K` | Disable data checksums |
| `--force` | `-f` | Replace a stopped cluster whose data directory contains `PG_VERSION` |
| `--yes` | `-y` | Skip the confirmation for `--force` |
{.full-width}

PIG reserves initdb’s data directory, encoding, locale and checksum options. It also reserves `--show`, `--sync-only`, `--version` and `--help`. Supplying these after `--` fails before initialization.

> [!WARNING]
> Have a recoverable backup before using `--force`. The database OS user must be able to remove and recreate the data directory in its parent. If PGDATA is a mount point or its parent is unwritable, recursive removal can delete cluster files before it reports failure.
>
> After confirmation, PIG verifies that the instance is stopped and checks the supplied `initdb` options and server settings as the database OS user. Use an absolute external WAL path that this user can create, or an existing empty, writable directory. Keep `--pwfile` in a readable, nonempty regular file outside PGDATA so it survives removal. If initialization fails after deletion, restore from backup. When retrying with sensitive arguments such as `-c NAME=VALUE`, add `--yes` before `--` in the original command.

### pg start {#pg-start}

Start the instance with `pg_ctl start`. If it is already running, PIG prints the PID and succeeds.

```bash
pig pg start                # start /pg/data
pig pg start -D /data/pg18  # another data directory
pig pg start -O '-p 5433'   # pass options to postgres
pig pg start -l /pg/log/start.log # write startup output elsewhere
```

| Option | Short | Description |
|:---|:---|:---|
| `--options` | `-O` | Options passed to `postgres` |
| `--log` | `-l` | Startup output file; default `/tmp/pig-pg-start.log` |
| `--timeout` | `-t` | Seconds to wait; default `$PGCTLTIMEOUT`, then 60 |
| `--no-wait` | | Return without waiting for startup |
{.full-width}

If Patroni manages this data directory, start it with `pig pt start` instead. For a systemd-managed
instance, use [`pig pg svc start`](#pg-svc).

### pg stop {#pg-stop}

Stop the instance with `pg_ctl stop`.

```bash
pig pg stop               # fast shutdown
pig pg stop -m smart      # wait for clients to disconnect
pig pg stop -m immediate  # abort; crash recovery runs at next start
pig pg stop --plan        # show what would run
```

| Option | Short | Default | Description |
|:---|:---|:---|:---|
| `--mode` | `-m` | `fast` | `smart`, `fast`, or `immediate` |
| `--timeout` | `-t` | `$PGCTLTIMEOUT`, then 60 | Seconds to wait |
| `--no-wait` | | | Return without waiting |
| `--plan` | | | Show the plan without stopping |
{.full-width}

| Mode | Effect |
|:---|:---|
| `smart` | Waits for every client to disconnect |
| `fast` | Rolls back open transactions, disconnects clients, and shuts down cleanly |
| `immediate` | Kills all processes at once; the next start performs crash recovery |
{.full-width}

> [!WARNING]
> On a Patroni-managed instance, stopping PostgreSQL directly can make Patroni restart it or fail
> over to a replica. PIG warns when the Patroni service is active. Stop Patroni first with
> `pig pt svc stop`, or use `pig pt` for switchover and restarts.

### pg restart {#pg-restart}

Restart the instance with `pg_ctl restart`. It takes the same options as `stop`, plus `-O` to pass
new options to `postgres`.

Without `-O`, both the plan and the command check the saved options before stopping the server.
`postmaster.opts` must contain one readable, newline-terminated record of at most 1 MiB.
If the check fails, verify the original startup settings. Use `-O` only when you know the full
replacement options. PIG still checks the installation against any recorded executable.

```bash
pig pg restart               # fast restart
pig pg restart -m immediate  # immediate restart
pig pg restart -O '-p 5433'  # restart with different postgres options
pig pg restart --plan        # show what would run
```

### pg reload {#pg-reload}

Reload `postgresql.conf` and `pg_hba.conf` without a restart (`pg_ctl reload`, which sends
`SIGHUP`).

```bash
pig pg reload
pig pg reload -D /data/pg18
```

### pg status {#pg-status}

Show the selected instance's state: `pg_ctl status`, a summary of `pg_controldata`, processes owned
by the database OS user, and the state of `patroni`, `pgbouncer`, `vip-manager`, and `haproxy`.

```bash
pig pg status
pig pg status -D /data/pg18 -o json  # dir, version, PID, port, control data
```

Text and structured output use the same exit codes. A stopped instance returns a nonzero code,
as does a failed probe. A permission error returns exit `3` (`130201`). Invalid PID metadata or
an unverifiable process identity returns exit `1` (`130808`). When the state is `unknown`,
resolve the probe failure before forced initialization or PITR.

### pg promote {#pg-promote}

Promote a standby, or an instance paused at a recovery target, to a writable primary. PIG asks
for confirmation and waits until the instance leaves recovery.

```bash
pig pg promote --plan            # show what would happen
pig pg promote                   # promote /pg/data after confirmation
pig pg promote -D /data/pg18 -y  # another directory, no prompt
```

| Option | Short | Description |
|:---|:---|:---|
| `--timeout` | `-t` | Seconds to wait; default `$PGCTLTIMEOUT`, then 60 |
| `--no-wait` | | Return without waiting for promotion |
| `--plan` | | Show the plan without promoting |
| `--yes` | `-y` | Skip confirmation |
{.full-width}

In a Patroni cluster, use `pig pt switchover` or `pig pt failover` so the cluster agrees on the new
primary.

### pg role {#pg-role}

Print `primary`, `replica`, or `unknown`.

```bash
pig pg role     # one word, easy to use in scripts
pig pg role -V  # explain how the role was determined
```

PIG checks the selected instance's running postmaster first, then asks the server with
`pg_is_in_recovery()`, and finally looks for `standby.signal`, `recovery.signal`, or
`recovery.conf`. A stopped instance can still report its configured role from those files.

PIG can query the role and timeline over the instance’s local socket even with several installations of the same major. If SQL is unavailable and neither processes nor recovery files indicate a standby, a running instance reports `unknown`.

## Connect and query {#connection-and-query-commands}

Pass a database name to `pg psql` and plain database or role names to the filters on `pg ps` and `pg kill`. Use native `psql` for a connection string.

### pg psql {#pg-psql}

Open `psql` as the database superuser, or run SQL non-interactively.

```bash
pig pg psql                      # interactive session
pig pg psql mydb                 # connect to mydb
pig pg psql 'sales-2026 west'    # quote a database name containing spaces
pig pg psql mydb -c 'SELECT 1'   # run one statement
pig pg psql mydb -f migrate.sql  # run a script, stop at the first error
pig pg psql -D /pg/data-dev      # connect to the instance in that directory
```

| Option | Short | Description |
|:---|:---|:---|
| `--command` | `-c` | Run one SQL command |
| `--file` | `-f` | Run a script file; `-` reads stdin |
{.full-width}

`-f` sets `ON_ERROR_STOP=1`, so an error stops the script and the command fails. The script is not
wrapped in a transaction: statements that already committed stay committed. Structured output
(`-o json` or `-o yaml`) requires `-c` or `-f`. PIG omits the `-c` SQL text from command hints
and result metadata. The captured psql output includes query results and native diagnostics.

### pg ps {#pg-ps}

List current sessions from `pg_stat_activity`.

```bash
pig pg ps                   # client sessions
pig pg ps -a                # include background processes
pig pg ps -u admin -d mydb  # filter by user and database
```

| Option | Short | Description |
|:---|:---|:---|
| `--all` | `-a` | Include background processes |
| `--user` | `-u` | Filter by user |
| `--database` | `-d` | Filter by database |
{.full-width}

### pg kill {#pg-kill}

Terminate or cancel sessions. Without `-x`, the command only lists the sessions it would act on.

```bash
pig pg kill -d mydb               # dry run: sessions on mydb
pig pg kill -d mydb -x            # terminate them
pig pg kill --pid 12345 -x        # one backend
pig pg kill -s idle -x            # idle sessions
pig pg kill -q 'pg_sleep' -c -x   # cancel matching queries, keep the sessions
pig pg kill -s idle --watch 5 -x  # repeat every 5 seconds
```

| Option | Short | Description |
|:---|:---|:---|
| `--execute` | `-x` | Act on the matching sessions; without it, dry run |
| `--pid` | | Select one backend; overrides the other filters |
| `--user` | `-u` | Filter by user |
| `--database` | `-d` | Filter by database |
| `--state` | `-s` | Filter by state: `active`, `idle`, `idle in transaction`, and so on |
| `--query` | `-q` | Filter by query text, case-insensitive |
| `--all` | `-a` | Include non-client background processes |
| `--cancel` | `-c` | Cancel the running query instead of terminating the session |
| `--watch` | | Repeat every N seconds |
| `--plan` | | Show the plan without acting |
{.full-width .wide .expand}

With no filter, `kill` selects every other client session; `-x` then disconnects all of them.
Check the dry run first.

### pg clone {#pg-clone}

Copy one database inside the same instance with `CREATE DATABASE ... TEMPLATE`, for example to
give a developer a copy of production data on the same server. Cloning requires PostgreSQL 14
or later. On 15 and later PIG uses `STRATEGY FILE_COPY`. On 18 and later with
`file_copy_method = clone` and a copy-on-write
filesystem, the copy is a block-sharing clone. To copy the whole instance, use [`pg fork`](#pg-fork).

```bash
pig pg clone meta --plan    # show the plan
pig pg clone meta           # copy meta to meta_1 (or the next free suffix)
pig pg clone meta meta_dev  # copy to a chosen name
pig pg clone meta meta_dev --owner dev --port 5433
```

| Option | Short | Description |
|:---|:---|:---|
| `--port` | | Server port; default `$PG_PORT`, then `5432` |
| `--conn-db` | | Database to connect to; default `postgres`, or `template1` when cloning `postgres` |
| `--owner` | | Change the owner of the new database afterwards |
| `--conn-limit` | | Connection limit for the new database: `-1` unlimited, `0` none |
| `--plan` | | Show the plan without cloning |
| `--yes` | `-y` | Skip confirmation |
{.full-width}

Use plain database names for the source, destination and `--conn-db`. The CLI rejects connection URLs and names containing `=` before producing a plan.

PostgreSQL cannot copy a database that has open sessions, so PIG terminates the sessions on the
source database immediately before copying. Run it when that interruption is acceptable; PIG
shows the plan and asks for confirmation first.

## Maintenance {#database-maintenance-commands}

`vacuum`, `analyze`, `freeze`, and `repack` take an optional database name, defaulting to
`postgres`, or `-a` for every database. The operand is a plain database name, not a connection
string; use the native client tools for anything else. For a name that starts with `-`, put the
options first and the name after `--`, as in `pig pg vacuum --full -- -weird-db`.

Choose a database name or `--all`. For `vacuum`, `analyze` and `freeze`, `--all -t orders`
selects the table in each database. PostgreSQL folds unquoted names in the generated SQL
to lowercase, so `-t Orders` selects `orders`. For a case-sensitive table name, use the
native SQL command with a quoted identifier. With `analyze --schema` alone, the schema
name must match the catalog spelling exactly.

### pg vacuum {#pg-vacuum}

Run `VACUUM` to reclaim dead tuples.

```bash
pig pg vacuum                              # the postgres database
pig pg vacuum mydb                         # one database
pig pg vacuum -a                           # every database
pig pg vacuum mydb --schema app -t orders  # one table
pig pg vacuum mydb -t orders --full        # rewrite the table (exclusive lock)
```

| Option | Short | Description |
|:---|:---|:---|
| `--all` | `-a` | Every database |
| `--table` | `-t` | One table |
| `--schema` | | Schema of `--table` |
| `--verbose` | `-V` | Verbose output |
| `--full` | `-F` | Run `VACUUM FULL` |
| `--plan` | | Show the plan without running |
| `--yes` | `-y` | Skip the `VACUUM FULL` confirmation |
{.full-width}

`--schema` needs `--table`; to vacuum a whole schema, use `vacuumdb --schema`. `VACUUM FULL`
rewrites each table under an exclusive lock that blocks reads and writes until it finishes, so PIG
asks for confirmation. To shrink a table without blocking, use [`pg repack`](#pg-repack).

### pg analyze {#pg-analyze}

Run `ANALYZE` to refresh planner statistics, for example after a bulk load.

```bash
pig pg analyze                    # the postgres database
pig pg analyze mydb               # one database
pig pg analyze -a                 # every database
pig pg analyze mydb --schema app  # every table in a schema
pig pg analyze mydb -t orders     # one table
```

Options: `-a`, `--schema`, `-t`, and `-V`, as for `vacuum`. Here `--schema` also works alone.

### pg freeze {#pg-freeze}

Run `VACUUM (FREEZE)` to freeze old transaction IDs ahead of wraparound.

```bash
pig pg freeze mydb
pig pg freeze -a
```

Options: `-a`, `--schema`, `-t`, and `-V`, as for `vacuum`; `--schema` needs `--table`.

### pg repack {#pg-repack}

Rebuild bloated tables and indexes online with `pg_repack`, which holds an exclusive lock only
briefly at the start and end. Install the `pg_repack` package (`pig ext add pg_repack`) and run
`CREATE EXTENSION pg_repack` in each target database first.
Use `--all` on its own for the target. To restrict the operation to a schema or table,
select one database and omit `--all`.

```bash
pig pg repack mydb --plan        # list the tables without repacking
pig pg repack mydb               # every table in mydb
pig pg repack mydb -t orders     # one table
pig pg repack mydb --schema app  # every table in a schema
pig pg repack -a -j 4            # every database, 4 parallel jobs
```

| Option | Short | Description |
|:---|:---|:---|
| `--all` | `-a` | Every database |
| `--schema` | | Every table in a schema |
| `--table` | `-t` | One table |
| `--jobs` | `-j` | Parallel jobs; default 1 |
| `--verbose` | `-V` | Set `pg_repack` message level to `DEBUG` |
| `--plan` | | Show the tables without repacking |
{.full-width}

## Parameter tuning {#parameter-tuning-commands}

### pg tune {#pg-tune}

Print starting values for memory, parallelism, and WAL settings, computed from the CPU count,
memory, disk size, PostgreSQL version, and a workload profile. The formulas assume SSD storage.
The command only prints; it does not change any configuration file.

```bash
pig pg tune                       # detect hardware, oltp profile
pig pg tune -p olap               # analytics workload
pig pg tune -c 8 -m 32768 -d 500  # for another box: 8 cores, 32 GiB, 500 GB
pig pg tune -C 500 -R 0.3         # 500 conns, 30% of RAM to shared_buffers
pig pg tune -o json               # parameters under data.parameters
```

| Option | Short | Default | Description |
|:---|:---|:---|:---|
| `--profile` | `-p` | `oltp` | `oltp`, `olap`, `tiny`, or `crit` |
| `--cpu` | `-c` | detected | CPU cores |
| `--mem` | `-m` | detected | Memory in MB |
| `--disk` | `-d` | detected | Data disk size in GB |
| `--max-conn` | `-C` | 100 | `max_connections` |
| `--shmem-ratio` | `-R` | 0.25 | Share of memory for `shared_buffers`, from 0.1 to 0.4 |
{.full-width}

On Linux and macOS, PIG uses total host memory and the capacity of the filesystem containing the
data directory. If memory detection fails, PIG warns and estimates 2 GiB per CPU, using `--cpu`
when supplied. On shared hosts or in containers, set `--cpu`, `--mem`, and `--disk` to the resources
available to PostgreSQL. Detected CPU and memory values can exceed container limits.
Check the WAL sizes if PIG warns about disk capacity.

| Profile | For | Character |
|:---|:---|:---|
| `oltp` | Transactional workloads | Balanced connections, cache, and parallelism |
| `olap` | Analytics | More parallel workers and larger work memory |
| `tiny` | Small machines | Small memory footprint, minimal parallelism |
| `crit` | Latency-sensitive systems | No parallel gather, steadier response times |
{.full-width}

PIG emits only parameters available in the target version. When it finds no installation, it assumes PG 19 on most platforms and PG 18 on EL 8. For example, `io_workers` appears only for PostgreSQL 18, because
PostgreSQL 19 sizes I/O workers dynamically.

The text output includes a status line, so copy only the parameter lines into your configuration
rather than redirecting the whole output into a file. In scripts, read `data.parameters` from
`-o json`. Reload or restart PostgreSQL as each parameter requires.

## Instance forks {#instance-fork}

### pg fork {#pg-fork}

A fork is a full physical copy of a local instance in a new data directory, with its own port.
Use it when you need real data but must not touch the original: rehearse a migration or an
upgrade, reproduce a bug against production-sized tables, run a heavy analytical query, or check a
restored backup. Throw it away when you are done.

```bash
pig pg fork dev --plan       # show the copy method and target first
pig pg fork dev              # copy /pg/data to /pg/data-dev, leave it stopped
pig pg fork start dev        # start the copy on its assigned port
pig pg psql -D /pg/data-dev  # connect to the fork
pig pg fork list             # list forks with port, state, and age
pig pg fork rm dev --stop    # stop and delete it
```

How PIG makes the copy:

- If the source is running, PIG takes a consistent online copy through PostgreSQL's backup API
  (with a fast checkpoint). If the source is stopped, it copies the files directly.
- When source and target are on the same filesystem with copy-on-write support (XFS with
  `reflink=1`, Btrfs, bcachefs, or OCFS2), files are cloned instead of copied. Otherwise PIG makes
  a full copy, which needs as much free space as the source; it warns and waits five seconds so
  you can cancel with Ctrl+C.
- PIG rewrites the fork's configuration so it uses its own data directory and port, turns WAL
  archiving off, and clears restore commands and replication state. A fork therefore never writes
  into the source's backup repository or follows the source's primary.
- A fork is not registered with Pigsty, systemd, or Patroni. It runs only while you keep it
  running.

Forks created by name live in `/pg/data-<name>` and are managed: `fork list` shows them, and you
start, stop, and remove them by name. `--dst-data DIR` creates an unmanaged fork elsewhere; it does
not appear in `fork list`, and you address it with `--dst-data` in later commands. PIG writes a
`fork.json` into each fork and replaces or deletes only directories that carry it, or empty ones;
`fork rm NAME -f` also cleans up an orphaned `/pg/data-NAME`. It never replaces a running fork,
and the target cannot overlap the source data directory.

A fork can retain the source server path in `fork.json` as `target.server_path`. PIG checks local installations again for `--start`, a later start, or a port change. A copy alone can proceed without server tools. If an older fork has no path record and several installations match its major, start it once with the correct installation’s `pg_ctl`.

Create options (`pig pg fork <name>` is short for `pig pg fork init <name>`):

| Option | Short | Default | Description |
|:---|:---|:---|:---|
| `--src-data` | | `$PG_DATA`, then `/pg/data` | Source data directory; `-D` also sets it |
| `--src-port` | | `$PG_PORT`, then `5432` | Source port |
| `--dst-port` | | first free port from 15432 | Fork port |
| `--dst-data` | | `/pg/data-<name>` | Unmanaged target directory |
| `--start` | `-s` | | Start the fork after copying |
| `--timeout` | `-t` | 60 | Seconds to wait for startup |
| `--force` | `-f` | | Replace an existing stopped fork, skip the wait |
| `--yes` | `-y` | | Skip the confirmation wait |
| `--plan` | | | Show the plan without copying |
{.full-width .wide .expand}

Managing forks:

| Command | Options | Description |
|:---|:---|:---|
| `pig pg fork list` | `-o json` | List managed forks; `pig pg fork --list` takes no name |
| `pig pg fork start NAME` | `--dst-port`, `-t`, `--plan` | Start a fork, optionally on another port |
| `pig pg fork stop NAME` | `-m`, `-t`, `--plan` | Stop a fork |
| `pig pg fork rm NAME` | `--stop`, `-m`, `-t`, `-f`, `-y`, `--plan` | Delete a fork; a running fork needs `--stop` |
{.full-width .wide .expand}

For an unmanaged fork, replace `NAME` with `--dst-data DIR`. `fork rm` waits five seconds before
deleting unless you pass `-y` or `-f`.

`fork list` shows `NAME`, `PORT`, `STATE`, `PID`, `AGE`, `SOURCE`, `COPY`, and `DATA`. `STATE` is
`running`, `stopped`, `orphan` (a `/pg/data-*` directory whose fork metadata is missing or broken),
or `unknown`; start, stop, and remove refuse a fork in the `unknown` state. With `-o json`, the
records are in the `data` array and include source, target, copy method, and management commands.

## Logs {#log-commands}

The log commands read PostgreSQL's CSV logs in `/pg/log/postgres`. They share these options:

| Option | Short | Default | Description |
|:---|:---|:---|:---|
| `--log-dir` | | `/pg/log/postgres` | Log directory |
| `--lines` | `-n` | 50 | Lines to show |
| `--follow` | `-f` | | Follow the latest log (`pg log` and `pg log tail`) |
{.full-width}

If you cannot read the directory, PIG retries through `sudo`. `pg log -o json` and
`pg log show -o json` emit one JSON object per log record (JSONL). `pg log list` accepts JSON or YAML and returns a single result object. Following logs, `less`, and `grep` require text mode.

### pg log {#pg-log}

Show the end of the latest log, or follow it with `-f`.

```bash
pig pg log         # last 50 lines
pig pg log -n 200  # last 200 lines
pig pg log -f      # follow
```

### pg log list {#pg-log-list}

List the log files.

```bash
pig pg log list
pig pg log list --log-dir /var/log/postgresql
```

### pg log tail {#pg-log-tail}

Follow a log file, like `tail -f`. Aliases: `t`, `f`.

```bash
pig pg log tail  # latest CSV log
pig pg log tail postgresql-Mon.csv -n 100
```

### pg log show {#pg-log-show}

Print the end of a log file. Aliases: `cat`, `c`.

```bash
pig pg log show  # latest CSV log
pig pg log show postgresql-Mon.csv -n 100
```

### pg log less {#pg-log-less}

Open a log file in `less`, positioned at the end. Aliases: `vi`, `v`.

```bash
pig pg log less
pig pg log less postgresql-Mon.csv
```

### pg log grep {#pg-log-grep}

Search log files. Aliases: `g`, `search`.

```bash
pig pg log grep ERROR            # search the latest log
pig pg log grep -C 3 'deadlock'  # with 3 lines of context
pig pg log grep --ignore-case timeout postgresql-Mon.csv
```

| Option | Short | Description |
|:---|:---|:---|
| `--ignore-case` | | Case-insensitive match |
| `--context` | `-C` | Lines of context around each match |
{.full-width}

## systemd service {#pg-svc}

`pig pg svc` (also `service` or `s`) controls the `postgres` systemd unit that Pigsty installs,
through `systemctl`. Use it when systemd owns the instance; the `start`/`stop` commands above call
`pg_ctl` directly. For distribution units such as `postgresql-18` or `postgresql@18-main`, run
`systemctl` with the unit's real name.

| Command | Aliases |
|:---|:---|
| `pig pg svc start` | `boot`, `up` |
| `pig pg svc stop` | `halt`, `dn`, `down` |
| `pig pg svc restart` | `reboot`, `rt` |
| `pig pg svc reload` | `rl`, `hup` |
| `pig pg svc status` | `st`, `stat` |
{.full-width}

## Tools and privileges {#tools-and-privileges}

`pig pg` runs `initdb`, `pg_ctl`, `psql`, and `pg_repack` from the selected PostgreSQL
installation; use them directly for options that `pig pg` does not expose. They run as the database
OS user ([how PIG switches users](/cmd/#run-as-dbsu)). `pg svc` needs root and systemd. The
commands target Linux.

## Design records {#design-records}

- [The 70% Tuner: Defining the Boundary of pig pg tune](/design/pg-tune/)
- [PIG's Operations CLI Safety Contract](/design/ops-cli-safety/)
