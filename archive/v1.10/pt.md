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
| `--dcs-url` | `-d` | Override the DCS URL (`--dcs` is an alias) |
| `--insecure` | `-k` | Allow TLS without certificate verification |
{.full-width}

The position decides what `-c` means:

```bash
pig pt -c /path/patroni.yml list pg-meta  # before the command: PIG's config file
pig pt query -c 'select 1'                # after: patronictl query's SQL
```

## Config-File Resolution {#config-file-resolution}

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

## pt set {#pt-set}

Use the local `set` helper to prepare one `edit-config` call for the cluster selected by your configuration file. Pairs stay in input order.

```bash
pig pt set ttl=60 max_connections=200 --plan  # preview --set ttl=60 --pg max_connections=200
pig pt set ttl=60 max_connections=200         # review one native diff and confirmation
```

PIG uses `--set` for the following Patroni settings. `loop_wait`, `ttl`, `retry_timeout`, `primary_race_backoff`, `maximum_lag_on_failover`, `maximum_lag_on_syncnode`, `max_timelines_history`, `primary_start_timeout`, `primary_stop_timeout`, `synchronous_mode`, `synchronous_mode_strict`, `synchronous_node_count`, `failsafe_mode`, `check_timeline`, and `member_slots_ttl`. Use the native `pause` and `resume` commands for maintenance mode.

For keys starting with `postgresql.`, `standby_cluster.`, `slots.`, or `ignore_slots.`, use `pig pt edit-config`. PIG sends other keys, including dotted extension parameters, as `--pg`. Patronictl interprets the values as YAML. `KEY=null` and `KEY=` remove a setting.

`--plan` shows the configuration path and supplied values without calling patronictl. Treat plans containing sensitive values as confidential. To apply against the same target, repeat your original target options. `--yes` (`-y`) appends `--force`. PIG requires `--yes` to execute `set` in JSON or YAML mode. After a restart-required change, check `pig pt list CLUSTER` before running `pig pt restart CLUSTER --pending`.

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

The top-level `pt start` (`up`) and `pt stop` (`dn`) shortcuts are hidden from help. Their listed forms are `pig pt service start` and `pig pt service stop`.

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

`pt log` and `pt log show` accept `-o json` and print JSON Lines. Following and `grep` print text only.

## Requirements and privileges {#requirements-and-privileges}

Install `patronictl` on the caller's `PATH`. Cluster commands and log reads run as the database OS user. If you already are that user, execution is direct. Root uses `su`, and other users need `sudo` rights to switch users. Changing the systemd unit requires root or sudo access. Its status can be read unprivileged.

When switching from an ordinary account, PIG uses `sudo -H -u USER --` and passes each native argument separately.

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

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [Original English command reference](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/pt.md)

Revised against the commands and results in this release.
