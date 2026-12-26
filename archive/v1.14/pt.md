---
title: "pig patroni"
description: "Run patronictl unchanged on a Pigsty node, plus helpers for parameter changes and the local Patroni service"
weight: 170
icon: fas fa-infinity
categories: [Reference]
tags: [patroni]
---

`pig patroni` (alias `pig pt`) is a thin front end for `patronictl`. Every patronictl command, such
as `list`, `switchover`, `edit-config`, or `restart`, passes through with its arguments, prompts,
output, and exit codes unchanged, so the
[patronictl documentation](https://patroni.readthedocs.io/en/latest/patronictl.html) applies as
written. PIG adds only what patronictl leaves to you on a node: finding the configuration file,
running as the database user, a `pt set` shortcut for changing parameters, and commands for the local
Patroni service, status, and logs.

Use `pig pt` for cluster operations on a Patroni-managed node. To control a standalone PostgreSQL
instance directly, use [`pig pg`](/pg/).

## Common tasks {#quick-start}

On a node where Patroni is installed and configured, replace `pg-meta` with your cluster name:

```bash
pig pt list pg-meta                    # members, roles, timelines, and lag
pig pt show-config pg-meta             # cluster dynamic configuration
pig pt set max_connections=500 --plan  # preview a parameter change
pig pt set max_connections=500         # apply; patronictl shows a diff, asks
pig pt switchover pg-meta              # planned switchover; prompts for details
pig pt status                          # local service, process, and cluster view
pig pt log -f                          # follow the local Patroni log
```

Native help comes from patronictl: `pig pt list --help` for one command, `pig pt -- --help` for its
root help. `pig pt` alone shows PIG's help.

## Command Overview {#command-overview}

Forwarded to `patronictl`:

| Example | Description |
|:---|:---|
| `pig pt list [CLUSTER]` | List cluster members; add `--format json` for JSON |
| `pig pt restart CLUSTER [MEMBER]` | Restart PostgreSQL on the cluster or one member |
| `pig pt reload CLUSTER` | Reload PostgreSQL configuration |
| `pig pt reinit CLUSTER MEMBER` | Rebuild a member from the primary |
| `pig pt switchover CLUSTER [--candidate X]` | Planned switchover |
| `pig pt failover CLUSTER --candidate MEMBER` | Manual failover |
| `pig pt pause CLUSTER` / `pig pt resume CLUSTER` | Enter or leave maintenance mode |
| `pig pt show-config CLUSTER` / `pig pt edit-config CLUSTER` | Show or edit the dynamic configuration |
| `pig pt query -c 'select 1'` | Run a query; here `-c` is the query's own SQL option |
{.full-width}

The cluster name comes before member names, as in patronictl.

Implemented by PIG:

| Command | Alias | Description |
|:---|:---|:---|
| `pt set` | | Change PostgreSQL parameters or scalar Patroni settings |
| `pt status` | `st` | Local systemd state, Patroni process, and cluster members |
| `pt service` | `svc` | Manage the local `patroni` systemd service |
| `pt start` / `pt stop` | `up` / `dn` | Shortcuts for `pt svc start` / `pt svc stop` |
| `pt log` | `l` | Show, follow, or search local Patroni logs |
{.full-width}

`pig pt restart CLUSTER` restarts PostgreSQL through Patroni. `pig pt svc restart` restarts the
local Patroni daemon itself.

## PIG options {#pig-options}

PIG options must come before the native command. Once the native command name appears, every
remaining argument belongs to patronictl.

| Option | Short | Description |
|:---|:---|:---|
| `--config-file` | `-c` | Patroni or patronictl configuration file |
| `--dbsu` | | OS user that runs patronictl (default `$PIG_DBSU`, then `postgres`); there is no `-U` |
| `--dcs-url` | `-d` | Override the DCS URL (`--dcs` is an alias). An explicitly empty value is rejected |
| `--insecure` | `-k` | Allow TLS without certificate verification |
{.full-width}

The position decides what `-c` means:

```bash
pig pt -c /path/patroni.yml list pg-meta  # before the command: PIG's config file
pig pt query -c 'select 1'                # after: patronictl query's SQL
```

## Config-File Resolution {#config-file-resolution}

PIG passes patronictl the first configuration file found in this order:

1. `-c` / `--config-file` given before the command;
1. `PATRONICTL_CONFIG_FILE`, if set and non-empty;
1. `/etc/patroni/patroni.yml`, if the database user can read it;
1. `/infra/conf/patronictl.yml`, if the database user can read it;
1. otherwise `/etc/patroni/patroni.yml`, and patronictl reports that it is missing.

PIG resolves a relative `-c` or environment path from the caller's working directory before switching users. That selection takes precedence even if the file is missing. Service commands and native help do not need a configuration file.

Each invocation selects its own configuration. `pig context -m patroni` uses its own defaults. DCS and TLS options supplied to `pig pt` apply to that command.

## Command dispatch and output {#command-dispatch-and-output}

PIG handles `set`, `status`, `service`, `start`, `stop`, and `log` itself and forwards anything else.
To reach a patronictl command whose name collides with a local one, put `--` before it:
`pig pt -- COMMAND ...`.

Forwarded commands keep patronictl's prompts, editor sessions, streaming output, and exit codes.
For JSON, use patronictl's own `--format json`. Before a native command,
PIG's `-o json`, `-o json-pretty`, or `-o yaml` exits 2 before configuration lookup or execution. The local `set`, `status`, and
`service` commands support PIG's [structured output](/cmd/#automation); log output is described
under [pt log](#pt-log).

## pt set {#pt-set}

`pt set` changes the dynamic configuration of the cluster selected by the configuration file,
without writing patronictl's `--set` and `--pg` paths by hand:

```bash
pig pt set KEY=VALUE [KEY=VALUE ...] [--plan] [--yes]
```

PIG sorts each key into one of three groups:

- These scalar Patroni settings become native `--set`: `loop_wait`, `ttl`, `retry_timeout`,
  `primary_race_backoff`, `maximum_lag_on_failover`, `maximum_lag_on_syncnode`,
  `max_timelines_history`, `primary_start_timeout`, `primary_stop_timeout`, `synchronous_mode`,
  `synchronous_mode_strict`, `synchronous_node_count`, `failsafe_mode`, `check_timeline`, and
  `member_slots_ttl`. `pause` is not among them; use native `pause` and `resume`.
- Keys starting with `postgresql.`, `standby_cluster.`, `slots.`, or `ignore_slots.` are rejected.
  Change these structures with `pig pt edit-config`.
- Every other key is a PostgreSQL parameter and becomes native `--pg`, including dotted custom
  settings such as `timescaledb.telemetry_level`.

All pairs go into a single `edit-config` call, so you review one diff and confirm once:

```bash
pig pt set ttl=60 max_connections=200 synchronous_mode=on
# runs: patronictl -c <config> edit-config \
#   --set ttl=60 --pg max_connections=200 --set synchronous_mode=on
```

- Keys starting with `-` are rejected.
- Values are parsed as YAML. `KEY=null` and `KEY=` both remove the key.
- Without `--yes`, patronictl shows the diff and asks for confirmation. `--yes` passes native
  `--force`. With JSON or YAML output, `--yes` is required, as described in
  [Plans and confirmation](/cmd/#plan-and-confirm).
- `--plan` previews the selected configuration file and the ordered native arguments without
  changing the cluster or `~/.pig/config.yml`. It shows key removals and recognized scalar settings
  such as `ttl=60` and `shared_buffers=4GB`. Other values, including connection strings and custom
  GUC values, appear as `<redacted>`. To apply a change with a masked value, rerun your original
  command with `--yes`.
- Plan follow-ups and execution hints carry the selected absolute configuration path and effective
  `--dbsu`, including selections from the environment. They also retain a safe `--dcs-url` and
  `--insecure`. PIG masks credentials, query strings, and fragments in DCS URLs, and hides
  ambiguous endpoints. When the target is masked, supply the original target options for every
  follow-up. When only a setting value is masked, the cluster verification command is still available.
- If a PostgreSQL parameter needs a restart, check `pig pt list` for pending members before running
  `pig pt restart CLUSTER --pending` on the same target.

## Service Management {#service-management}

`pt service` (alias `pt svc`) manages the local `patroni` systemd unit:

| Command | Alias | Description |
|:---|:---|:---|
| `pt service start` | `pt svc up` | Start Patroni |
| `pt service stop` | `pt svc dn` | Stop Patroni |
| `pt service restart` | `pt svc rs` | Restart Patroni |
| `pt service reload` | `pt svc rl` | Reload Patroni |
| `pt service status` | `pt svc st` | Show the service status |
{.full-width}

`pt start` and `pt stop` are shortcuts for the first two.

> [!WARNING]
> Depending on its configuration, stopping Patroni can also stop PostgreSQL on this node. If the node
> is the primary, check how the cluster will react before stopping it.

### pt status {#pt-status}

Show the systemd service state, the Patroni process, and the cluster members from patronictl.

```bash
pig pt status
pig pt st -o json  # structured output
```

### pt log {#pt-log}

View the local Patroni log. The directory is `log.dir` from the selected configuration file, then
`/pg/log/patroni`; `--log-dir` overrides both.

```bash
pig pt log               # last 50 lines
pig pt log -f            # follow
pig pt log -n 100        # last 100 lines
pig pt log show -o json  # JSONL snapshot
pig pt log tail -n 100   # last 100 lines, then follow
pig pt log grep ERROR    # search the log
```

| Subcommand | Aliases | Description |
|:---|:---|:---|
| `show` | `cat, c, s` | Print recent lines |
| `tail` | `t, f, follow` | Follow the log |
| `grep` | `g, search` | Search the log |
{.full-width}

| Option | Short | Default | Description |
|:---|:---|:---|:---|
| `--follow` | `-f` | false | Follow the log |
| `--lines` | `-n` | 50 | Lines for `show` and `tail`; `grep` searches the whole file unless `-n` is set |
| `--log-dir` | | auto | Log directory |
{.full-width}

`pt log` and `pt log show` accept `-o json` and print JSON Lines. Following and `grep` print text only. PIG checks the output mode and line count before resolving Patroni configuration. An explicit `-n` must be positive.

## Requirements and privileges {#requirements-and-privileges}

PIG runs patronictl and reads logs as the database user, as described in
[Running as the database user](/cmd/#run-as-dbsu). Service commands need systemd and root
privileges.

## Design record {#design-record}

[Let Patronictl Speak for Itself](/design/patronictl-passthrough/) records why PIG stopped
mirroring the upstream command tree and which local responsibilities remain.

## Migrating from v1.5.x {#migrating-from-v15x}

v1.6.0 replaced PIG's own Patroni subcommands with native patronictl syntax. Update scripts written
for v1.5.x as follows:

| v1.5.x usage | v1.6.0 and later |
|:---|:---|
| `pig pt failover <candidate>` | `pig pt failover CLUSTER --candidate MEMBER` (the positional argument is now the cluster) |
| `pig pt restart [member]` (cluster inferred) | `pig pt restart CLUSTER [MEMBER]` (cluster required) |
| `pig pt list -o json` | `pig pt list --format json` (native JSON, different schema) |
| `pig pt config show` | `pig pt show-config` |
| `pig pt config edit` | `pig pt edit-config` |
| `pig pt config set K=V` / `pg K=V` | `pig pt set K=V` |
| `pig pt restart -y` (PIG confirmation) | Native patronictl confirmation; `pt set -y` still works |
| `pig pt list -W` / `-w 5` | `pig pt list --watch` (patronictl semantics) |
| Aliases `ls/rs/rl/ri/so/fo/p/r/c` | Removed; use the full native command names |
| `--dbsu` / `-U` | `--dbsu` only |
{.full-width .wide .expand}
