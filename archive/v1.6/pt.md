---
title: "pig patroni"
description: "Run patronictl against a selected cluster, change dynamic settings, and manage the local Patroni service."
weight: 170
icon: fas fa-infinity
categories: [Reference]
tags: [patroni]
---

Use `pig patroni` (alias `pig pt`) to run the installed `patronictl` on a Patroni-managed cluster. PIG selects the configuration file and OS user. It also provides local commands for changing settings, managing the Patroni service, and reading its logs. For a standalone PostgreSQL instance, use [pig pg](/pg/).

## Common tasks {#quick-start}

Run these on a configured node. Replace `pg-meta` with your cluster name.

```bash
pig pt list pg-meta         # members, roles, timelines, and replication lag
pig pt show-config pg-meta  # current dynamic configuration in the DCS
pig pt status               # local service, processes, and cluster members
```

## Cluster commands {#command-overview}

For these commands the installed `patronictl` defines the arguments. Put the cluster before the member when both are required.

| Command | Result |
|:---|:---|
| `pig pt list [CLUSTER]` | List members. Use `--format json` for machine-readable output. |
| `pig pt restart CLUSTER [MEMBER]` | Restart PostgreSQL on the selected members. `--pending` selects members with pending changes. |
| `pig pt reload CLUSTER` | Reload configuration on cluster members. |
| `pig pt reinit CLUSTER MEMBER` | Rebuild a replica. |
| `pig pt switchover CLUSTER` | Transfer leadership for planned maintenance. Use `--candidate MEMBER` to select a successor. |
| `pig pt failover CLUSTER --candidate MEMBER` | Promote the named candidate after a primary failure. |
| `pig pt pause CLUSTER` / `pig pt resume CLUSTER` | Suspend or resume automatic failover. |
| `pig pt show-config CLUSTER` / `pig pt edit-config CLUSTER` | Display or edit cluster-wide dynamic configuration. |
{.full-width}

> [!WARNING]
> Reinitializing a replica replaces its data. A failover can lose transactions that have not reached the candidate. Check the cluster, the roles, and the candidate's replication lag with `pig pt list CLUSTER` before proceeding.

## PIG options {#pig-options}

Place PIG options before the native command name. In these two positions, `-c` selects a different input.

```bash
pig pt -c /etc/patroni/patroni.yml list pg-meta  # select the configuration file
pig pt query -c 'select 1'                       # pass the SQL text to patronictl query
```

| Option | Meaning |
|:---|:---|
| `-c`, `--config-file FILE` | Select the Patroni or patronictl configuration. |
| `--dbsu USER` | Run patronictl as this OS user. Defaults to `$PIG_DBSU`, then `postgres`. |
| `-d`, `--dcs-url URL`, `--dcs URL` | Override the DCS endpoint. |
| `-k`, `--insecure` | Allow TLS without certificate verification. |
{.full-width}

## Configuration file {#config-file-resolution}

PIG uses the first applicable source. An explicit or environment path is made absolute before switching OS users.

1. `-c FILE` or `--config-file FILE`.
2. Nonempty `PATRONICTL_CONFIG_FILE`.
3. `/etc/patroni/patroni.yml` if readable by the database OS user.
4. `/infra/conf/patronictl.yml` if readable by that user.
5. `/etc/patroni/patroni.yml` as the fallback path passed to patronictl.

A missing explicit or environment file stays selected. Native help and local systemd operations can run before you configure a cluster.

## Command dispatch and output {#command-dispatch-and-output}

PIG handles `set`, `status` (`st`), `service` (`svc`), `start` (`up`), `stop` (`dn`), and `log` (`l`). Every other command token and everything after it goes to patronictl. Use `pig pt -- COMMAND ...` to send a name that collides with a local helper to the native program.

| Invocation | Who handles it and what you get |
|:---|:---|
| `pig pt` or `pig pt --help` | PIG prints its help. |
| `pig pt list --help` or `pig pt -- --help` | Patronictl prints command or root help, with no config options injected. |
| `pig -o json pt list pg-meta` | PIG rejects structured forwarding and exits 2 before starting patronictl. The same applies to PIG's `-o yaml`. |
| `pig pt list pg-meta -o json` | Patronictl receives `-o json` literally and decides whether to accept it. |
| `pig pt list pg-meta --format json` | Patronictl writes its native array of members. |
{.full-width}

With `jq` installed, extract the member names from that array. For a cluster with two members named `pg-meta-1` and `pg-meta-2`, this prints `pg-meta-1, pg-meta-2`.

```bash
pig pt list pg-meta --format json | jq -r 'map(.Member) | join(", ")'
```

Prompts, editor sessions, watch output, diagnostics, and exit status come directly from patronictl. It also handles confirmation for restarts and role changes. Check `pig pt COMMAND --help` for the options your installation supports.

## Change dynamic settings {#pt-set}

Use the local `set` helper to prepare one `edit-config` call for the cluster selected by your configuration file. Pairs stay in input order.

```bash
pig pt set ttl=60 max_connections=200 --plan  # preview --set ttl=60 --pg max_connections=200
pig pt set ttl=60 max_connections=200         # review one native diff and confirmation
```

PIG uses `--set` for the following Patroni settings. `loop_wait`, `ttl`, `retry_timeout`, `primary_race_backoff`, `maximum_lag_on_failover`, `maximum_lag_on_syncnode`, `max_timelines_history`, `primary_start_timeout`, `primary_stop_timeout`, `synchronous_mode`, `synchronous_mode_strict`, `synchronous_node_count`, `failsafe_mode`, `check_timeline`, and `member_slots_ttl`. Use the native `pause` and `resume` commands for maintenance mode.

For keys starting with `postgresql.`, `standby_cluster.`, `slots.`, or `ignore_slots.`, use `pig pt edit-config`. PIG sends other keys, including dotted extension parameters, as `--pg`. Patronictl interprets the values as YAML. `KEY=null` and `KEY=` remove a setting.

`--plan` shows the configuration path and supplied values without calling patronictl. Treat plans containing sensitive values as confidential. To apply against the same target, repeat your original target options. `--yes` (`-y`) appends `--force`. PIG requires `--yes` to execute `set` in JSON or YAML mode. After a restart-required change, check `pig pt list CLUSTER` before running `pig pt restart CLUSTER --pending`.

## Local service {#service-management}

`pig pt svc` (`service`) controls the local `patroni` systemd unit. Its actions are `start` (`up`), `stop` (`dn`), `restart` (`rs`), `reload` (`rl`), and `status` (`st`). `pig pt start` and `pig pt stop` are shortcuts. `pig pt svc restart` restarts the Patroni daemon. Stopping the daemon can also stop PostgreSQL on this node, depending on the configuration.

The top-level `pt start` (`up`) and `pt stop` (`dn`) shortcuts are hidden from help. Their listed forms are `pig pt service start` and `pig pt service stop`.

### Status {#pt-status}

`pig pt svc st` reports just the unit state. `pig pt st -o json` returns PIG's cluster summary, including the leader, member count, and local service state. If the configuration lacks `scope`, PIG can take the cluster name from the member list.

### Logs {#pt-log}

PIG reads `patroni.log` in the directory specified by `--log-dir`, then the selected configuration's `log.dir`, then `/pg/log/patroni`. Snapshots default to 50 lines. `show` (`cat`, `c`, `s`) supports JSON Lines. `tail` (`t`, `f`, `follow`) and `grep` (`g`, `search`) use text. `grep` searches the whole file unless you give `-n`.

```bash
pig pt log show -n 1 -o json  # one record with component and message
pig pt log -f                 # follow the local log
pig pt log grep ERROR         # print matching lines
```

## Requirements and privileges {#requirements-and-privileges}

Install `patronictl` on the caller's `PATH`. Cluster commands and log reads run as the database OS user. If you already are that user, execution is direct. Root uses `su`, and other users need `sudo` rights to switch users. Changing the systemd unit requires root or sudo access. Its status can be read unprivileged.

An ordinary account switches users through a login shell with `sudo -inu USER --`. For native arguments containing spaces, quotes, or shell metacharacters, run PIG from the database OS account to preserve the argument boundaries.

## Design record {#design-record}

The July 2026 decision explains why PIG delegates cluster operations to the installed client. [Let Patronictl Speak for Itself](https://pig.pgsty.com/design/patronictl-passthrough/)

## Migrating from v1.5.x {#migrating-from-v15x}

| Task | v1.5.x | This release |
|:---|:---|:---|
| Read member JSON | `pt ls -o json`, PIG envelope | `pt list --format json`, native array |
| Restart one member | `pt restart MEMBER` | `pt restart CLUSTER MEMBER` |
| Choose a failover candidate | `pt fo MEMBER` | `pt failover CLUSTER --candidate MEMBER` |
| Read or edit settings | `pt config show` / `pt config edit` | `pt show-config` / `pt edit-config` |
| Change settings | `pt config set K=V` or `pt config pg K=V` | `pt set K=V` |
| Choose the OS user | `pt -U USER` | `pt --dbsu USER` |
{.full-width}

Spell out native command names in scripts. Use the installed client's watch and confirmation options. PIG's `--plan` and `-y` on the old cluster commands have no special meaning after a native command name.

---

[PIG v1.6.2](https://github.com/pgsty/pig/tree/59b061c12403026d638884cd0555d94c1df528c9) · [Original English command reference](https://github.com/pgsty/pig.pgsty.com/blob/7057def809703288d1f9c342f2d4643c50518589/content/pt.md)

Revised against the commands and results in this release.
