---
title: "pig patroni"
description: "Inspect a Patroni cluster, restart members, change dynamic settings, and manage the local Patroni service."
weight: 170
icon: fas fa-infinity
categories: [Reference]
tags: [patroni]
---

Use `pig patroni` (alias `pig pt`) to inspect and operate a Patroni-managed cluster. PIG parses each command and builds the corresponding patronictl or systemctl invocation. For native tasks outside its command list, run `patronictl` directly. For a standalone PostgreSQL instance, use [pig pg](/pg/).

## Common tasks {#quick-start}

Run these on a configured node. Replace `pg-meta` with your cluster name.

```bash
pig pt list pg-meta         # members, roles, timelines, and replication lag
pig pt config show          # current dynamic configuration in the DCS
pig pt status               # local service, processes, and cluster members
```

## Cluster commands {#command-overview}

| Command | Alias | Result |
|:---|:---|:---|
| `pig pt list [CLUSTER]` | `ls` | List members. Omit the cluster to use the configured target. |
| `pig pt restart [MEMBER]` | `rs` | Restart PostgreSQL on one member or across the cluster. |
| `pig pt reload` | `rl` | Reload PostgreSQL configuration across the cluster. |
| `pig pt reinit MEMBER` | `ri` | Rebuild the named replica. Add `--wait` (`-w`) to wait for completion. |
| `pig pt switchover` | `so` | Transfer leadership for planned maintenance. |
| `pig pt failover MEMBER` | `fo` | Promote the named candidate after a primary failure. |
| `pig pt pause` / `pig pt resume` | `p` / `r` | Suspend or resume automatic failover. `--wait` (`-w`) waits for the members to acknowledge the change. |
| `pig pt config [ACTION]` | `c` | Show or edit dynamic configuration. The default action is `show`. |
{.full-width}

> [!WARNING]
> Reinitializing a replica replaces its data. A failover can lose transactions that have not reached the candidate. Check the cluster, the roles, and the candidate's replication lag with `pig pt list CLUSTER` before proceeding.

## PIG options {#pig-options}

`--dbsu USER` (`-U USER`) selects the database OS user. Defaults to `$PIG_DBSU`, then `postgres`. Other short flags depend on the subcommand. For example, `-w 5` sets the refresh interval for `list`, while `-w` makes `reinit`, `pause`, or `resume` wait.

## Configuration file {#config-file-resolution}

PIG passes `-c /etc/patroni/patroni.yml` to patronictl. Put the cluster name in that file's `scope` field. PIG supplies it as the cluster argument for `restart`, `reload`, `reinit`, `switchover`, and `failover`. On a switch command, `-c` selects the candidate.

## Command dispatch and output {#command-dispatch-and-output}

`pig pt` and `pig pt list --help` print PIG help. An unregistered name can also produce help with exit status 0. In particular, `pig pt show-config pg-meta` displays family help. Use `pig pt config show` to read the configuration. To run a native query, invoke `patronictl -c /etc/patroni/patroni.yml query -c 'select 1'` as the database OS user.

### List members {#pt-list}

In text mode PIG runs `patronictl list` with `-e -t`. `-W` (`--watch`) or a positive `-w SECONDS` (`--interval`) requests repeated output. PIG passes the short watch flags to the installed client. Use a single snapshot for PIG's JSON or YAML output. PIG requests `-f json` from patronictl and returns members in `data.members` with lowercase field names.

With `jq` installed, extract the member names from that result. For a cluster with two members named `pg-meta-1` and `pg-meta-2`, this prints `pg-meta-1, pg-meta-2`.

```bash
pig pt list pg-meta -o json | jq -r '[.data.members[].member] | join(", ")'
```

### Restart PostgreSQL {#pt-restart}

`pig pt restart MEMBER` acts on that member immediately. `--pending` (`-p`) directly restarts members with pending changes. An unscoped restart, including one filtered only by `--role` (`-r`, one of `leader`, `replica`, or `any`), requires PIG confirmation. Use `--plan` to preview. Use `--yes` (`-y`) to skip a PIG confirmation prompt. JSON or YAML execution requires `--yes` wherever text mode would prompt.

```bash
pig pt restart pg-meta-2 --plan  # preview a restart of this member
```

### Rebuild a replica {#pt-reinit}

Use `pig pt reinit pg-meta-2 --plan` to preview rebuilding that replica. Executing a rebuild always requires PIG confirmation.

### Switch the primary {#pt-switchover}

For a planned switch, `--leader` (`-l`) identifies the current primary, `--candidate` (`-c`) selects a successor, and `--scheduled` (`-s`) sets the time. Without a candidate, Patroni selects an eligible replica.

```bash
pig pt switchover -c pg-meta-2 --plan  # preview a planned transfer
```

Before a switchover or failover, PIG reads the member list and pause state. Resume a paused cluster with `pig pt resume` before retrying. PIG asks for confirmation after these checks. `--yes` skips the prompt and is required for JSON or YAML execution.

### Fail over to a candidate {#pt-failover}

A failover requires either one positional member or `--candidate MEMBER`. Preview the promotion with `pig pt failover pg-meta-2 --plan`. Here `pg-meta-2` is the candidate to promote.

## Change dynamic settings {#pt-config}

`pig pt config show` reads the current DCS configuration. `pig pt config edit` opens the native editor and needs text mode. Choose `config set` for Patroni keys and `config pg` for PostgreSQL parameters. Each accepts one or more `KEY=VALUE` pairs of the same kind.

```bash
pig pt config set ttl=60 --plan              # preview a Patroni setting
pig pt config pg max_connections=200 --plan  # preview a PostgreSQL setting
```

Removing `--plan` applies the change immediately. PIG invokes `edit-config --force` with `-s` for each Patroni key or `-p` for each PostgreSQL key. Plans include the supplied values. After a restart-required change, check `pig pt list` and then run `pig pt restart --pending` to apply it.

## Local service {#service-management}

`pig pt svc` (`service`) controls the local `patroni` systemd unit. Its actions are `start` (`up`), `stop` (`dn`), `restart` (`rs`), `reload` (`rl`), and `status` (`st`). `pig pt start` and `pig pt stop` are shortcuts. `pig pt svc restart` restarts the Patroni daemon. Stopping the daemon can also stop PostgreSQL on this node, depending on the configuration.

The top-level `pt start` (`up`) and `pt stop` (`dn`) shortcuts are hidden from help. Their listed forms are `pig pt service start` and `pig pt service stop`.

### Status {#pt-status}

`pig pt svc st` reports just the unit state. `pig pt st -o json` returns PIG's cluster summary, including the leader, member count, and local service state. The cluster name comes from the configuration's `scope` field.

### Logs {#pt-log}

PIG reads `patroni.log` in the directory specified by `--log-dir`, then `log.dir` in `/etc/patroni/patroni.yml`, then `/pg/log/patroni`. Snapshots default to 50 lines. `show` (`cat`, `c`, `s`) supports JSON Lines. `tail` (`t`, `f`, `follow`) and `grep` (`g`, `search`) use text. `grep` searches the whole file unless you give `-n`.

```bash
pig pt log show -n 1 -o json  # one record with component and message
pig pt log -f                 # follow the local log
pig pt log grep ERROR         # print matching lines
```

## Requirements and privileges {#requirements-and-privileges}

Install `patronictl` on the caller's `PATH`. Cluster commands and log reads run as the database OS user. If you already are that user, execution is direct. Root uses `su`, and other users need `sudo` rights to switch users. Changing the systemd unit requires root or sudo access. Its status can be read unprivileged.

An ordinary account switches users through a login shell with `sudo -inu USER --`. For native arguments containing spaces, quotes, or shell metacharacters, run PIG from the database OS account to preserve the argument boundaries.

---

[PIG v1.5.1](https://github.com/pgsty/pig/tree/aa98bcad69adfe670858772e0f1e60d869f4cd70) · [Original English command reference](https://github.com/pgsty/pigsty.io/blob/2cdcc08a321141b997adf5ac725d9f756b502cb6/content/docs/pig/pt.md)

Revised against the commands and results in this release.
