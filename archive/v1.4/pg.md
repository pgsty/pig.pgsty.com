---
title: "pig postgres"
description: "Initialize, start, inspect and maintain PostgreSQL on the local host."
weight: 160
icon: fas fa-database
categories: [Reference]
tags: [postgres]
---

`pig postgres` (alias `pig pg`) runs the local PostgreSQL tools as the database OS user. Use it for a standalone instance. For a cluster managed by Patroni, use [pig pt](/pt/). To recover an instance from backups, use [pig pitr](/pitr/).

## Common tasks {#quick-start}

```bash
pig pg status  # inspect the local instance and services
pig pg psql postgres -c 'SHOW data_directory'  # check which server accepts SQL
pig pg ps -d app  # list sessions connected to app
pig pg vacuum app -t orders  # vacuum the orders table
pig pg log list  # list log filenames, sizes and modification times
```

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
| [`vacuum`](#pg-vacuum) | `vac`, `vc` | Run `VACUUM`, optionally `VACUUM FULL` |
| [`analyze`](#pg-analyze) | `ana`, `az` | Refresh planner statistics |
| [`freeze`](#pg-freeze) | | Run `VACUUM (FREEZE)` |
| [`repack`](#pg-repack) | `rp` | Rebuild bloated tables online with `pg_repack` |
| [`tune`](#pg-tune) | `tuning` | Print tuned parameters for this hardware |
| [`log`](#pg-log) | `l` | Read PostgreSQL log files |
| [`svc`](#pg-svc) | `service`, `s` | Control the `postgres` systemd unit |
{.full-width}

## Select the instance {#global-options}

`-D DIR` selects the data directory for `pg_ctl` and `initdb`. The default is `/pg/data`. Use `-v 17` to select PostgreSQL 17 and `-U USER` (`--dbsu`) for the OS account. PIG otherwise uses `$PIG_DBSU`, then `postgres`. The selected user must own the data and have access to the binaries.

SQL commands use the connection defaults of the database OS user. On a host with several instances, set `PGHOST` and `PGPORT` in that account and run `SHOW data_directory` before maintenance. `-D` by itself does not select a SQL socket or port in this release.

## Instance control {#service-control-commands}

### pg init {#pg-init}

Initialize an empty directory using `initdb`. The wrapper supplies encoding `UTF8` and locale `C`. Use `-E` and `--locale` to override them. `-k` explicitly requests data checksums. Extra `initdb` arguments go after `--`.

```bash
pig pg init -v 17 -D /pg/data-demo -k  # create a PostgreSQL 17 instance with checksums
pig pg init -D /pg/data-demo -- --waldir=/pg/wal-demo  # place WAL on another volume at initialization
```

> [!WARNING]
> If the directory already contains an initialized instance, `--force` (`-f`) authorizes its removal and reinitialization. PIG checks whether PostgreSQL is running there. Verify the path, stop the instance and retain a backup before using this flag.

### pg start {#pg-start}

Use `pg_ctl start` on an initialized directory. `-l FILE` writes startup output to a file. `--timeout` (`-t`) takes seconds, defaulting to `PGCTLTIMEOUT` or 60. `--no-wait` (`-W`) returns before readiness. If a server is already running, PIG returns an error. `-y` asks pg_ctl to attempt startup anyway.

```bash
pig pg start -D /pg/data-demo -l /pg/data-demo/start.log -O '-p 5433'  # start on port 5433 and capture startup output
```

### pg stop {#pg-stop}

`pig pg stop` uses `pg_ctl stop` with fast shutdown. `-m smart` waits for clients to disconnect. `-m immediate` ends processes immediately and requires crash recovery on the next start. Use `-t SECONDS` or `-W` to change waiting. Stop Patroni first if it supervises this instance.

```bash
pig pg stop -D /pg/data-demo -m fast  # roll back open transactions and stop
```

```bash
pig pg stop -D /pg/data-demo --plan  # show the stop plan without stopping
```

### pg restart {#pg-restart}

Restart interrupts client connections. The shutdown modes and timeout are the same as for `stop`. Use `--options` to pass new server startup options.

```bash
pig pg restart -D /pg/data-demo -O '-p 5433'  # restart using port 5433
```

```bash
pig pg restart -D /pg/data-demo --plan  # review the restart
```

### pg reload {#pg-reload}

Reload `postgresql.conf` and `pg_hba.conf` without a restart (`pg_ctl reload`, which sends
`SIGHUP`).

```bash
pig pg reload
pig pg reload -D /data/pg18
```

### pg status {#pg-status}

`pig pg status -D /pg/data-demo` reports `pg_ctl status`, processes, and local service states. The text summary can return 0 even after the server stops. Read the status or check the expected port using `pg_isready`.

### pg promote {#pg-promote}

`pig pg promote -D /pg/data-demo` invokes `pg_ctl promote`. Promotion ends recovery and makes the standby writable. Check the recovered data first. `-t` controls the wait and `-W` returns without waiting. Use Patroni’s switchover or failover for a managed cluster.

### pg role {#pg-role}

`pig pg role` prints `primary`, `replica`, or `unknown`. Add `-V` to see the evidence. PIG considers host processes, SQL and recovery markers. On hosts with several instances, run `SELECT pg_is_in_recovery()` against the intended server to verify the answer.

## Connect and query {#connection-and-query-commands}

### pg psql {#pg-psql}

```bash
pig pg psql app  # open an interactive psql session
pig pg psql postgres -c 'SELECT 1'  # print 1
pig pg psql app -f /srv/sql/migrate.sql  # run a script readable by the database user
```

Use `\set ON_ERROR_STOP on` at the start of scripts that must stop on an SQL error. When no database name is supplied, the wrapper uses `postgres`.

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

Preview matching sessions first. Add `-x` to terminate them, or `-c -x` to cancel just their queries. `--pid` selects a single PID. Filters include `-u` user, `-d` database, `-s` state and `-q` query text. `-a` includes background processes. `--watch N` repeats every N seconds.

```bash
pig pg kill -d app -s idle  # list matching idle clients
pig pg kill -d app -s idle -x  # disconnect the selected sessions
```

Use a positive integer with `--pid`. Zero can fall through to the ordinary session filters. Run the same command without `-x` and check the selected PID before acting.

## Maintenance {#database-maintenance-commands}

The optional database name defaults to `postgres`. `-a` applies the operation across databases. Select one table with `--schema SCHEMA -t TABLE`. Use `-V` for verbose output.

With `-a`, this release runs `vacuum`, `analyze`, and `freeze` on whole databases even if `--schema` or `-t` is supplied. Name the database and table separately for each run that must stay scoped.

### pg vacuum {#pg-vacuum}

```bash
pig pg vacuum app --schema public -t orders  # vacuum dead tuples in public.orders
pig pg vacuum app -t orders --full  # rewrite the table under an exclusive lock
```

`--full` can block readers and writers for the duration of the rewrite. Schedule it in a maintenance window. Selecting it authorizes the rewrite directly.

With only `--schema`, this release loops over tables in a `DO` block. On a populated schema PostgreSQL rejects both `VACUUM` and `VACUUM (FREEZE)` there. Schema-wide `ANALYZE` works.

### pg analyze {#pg-analyze}

```bash
pig pg analyze app -t orders  # refresh planner statistics after a bulk load
pig pg analyze -a  # refresh statistics across databases
```

### pg freeze {#pg-freeze}

```bash
pig pg freeze app --schema public -t orders  # freeze old transaction IDs in the table
```

### pg repack {#pg-repack}

Install the `pg_repack` package and create its extension in each target database. A repack rebuilds tables and indexes online and needs a brief exclusive lock. Select tables or a schema, and use `-j N` to set parallel jobs (default 1).

```bash
pig pg repack app -t orders --plan  # preview the rebuild
pig pg repack app -t orders  # repack the chosen table
```

`--dry-run` is also accepted for the preview.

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

| Profile | For | Character |
|:---|:---|:---|
| `oltp` | Transactional workloads | Balanced connections, cache, and parallelism |
| `olap` | Analytics | More parallel workers and larger work memory |
| `tiny` | Small machines | Small memory footprint, minimal parallelism |
| `crit` | Latency-sensitive systems | No parallel gather, steadier response times |
{.full-width}

PIG uses the chosen PostgreSQL major version and falls back to 17 if detection fails. It includes `io_workers` for targets 18 and above. Check the generated settings against the server before applying them.

The text output includes a status line, so copy only the parameter lines into your configuration
rather than redirecting the whole output into a file. In scripts, read `data.parameters` from
`-o json`. Reload or restart PostgreSQL as each parameter requires.

## Logs {#log-commands}

The default CSV log directory is `/pg/log/postgres`. Override it with `--log-dir DIR`. Omit the filename to select the latest CSV file.

### pg log {#pg-log}

Choose a log action below. `pig pg log` alone displays the subcommand help.

### pg log list {#pg-log-list}

List the log files.

```bash
pig pg log list
pig pg log list --log-dir /var/log/postgresql
```

### pg log tail {#pg-log-tail}

```bash
pig pg log tail -n 25  # print the last 25 lines, then follow; default 50
```

### pg log cat {#pg-log-cat}

```bash
pig pg log cat postgresql-Mon.csv -n 20  # read the final 20 lines and exit; default 100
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

Install the PostgreSQL client and server tools on this Linux host. PIG executes them directly as the selected user, switches with `su` from root, or uses `sudo` from an ordinary account. The `pg svc` actions invoke `systemctl` for the unit named `postgres` and use sudo if invoked by a non-root user.

---

[PIG v1.4.2](https://github.com/pgsty/pig/tree/1fb1aa33e45e7baa00791197115513c5fd5cb36e) · [Original English command reference](https://github.com/pgsty/pigsty.io/blob/e97f47b21041c3b7fea75f5ab17390fd4d3a01e0/content/docs/pig/pg.md)

Revised against the commands and results in this release.
