---
title: "pig patroni"
description: "Inspect cluster members, manage Patroni settings, and control the local Patroni service."
weight: 170
icon: fas fa-infinity
categories: [Reference]
tags: [patroni]
---

Use `pig patroni` (alias `pig pt`) on a Patroni-managed node. PIG implements a set of cluster operations and builds the native arguments for each one. It also manages the local service. For native commands outside this set, invoke `patronictl` directly. For a standalone PostgreSQL instance, use [pig pg](/pg/).

## Common tasks {#quick-start}

```bash
pig pt list  # inspect members, roles and lag
pig pt config show  # read the dynamic configuration
pig pt status  # inspect the service, processes, and members
```

## PIG options {#pig-options}

PIG supplies `-c /etc/patroni/patroni.yml` when invoking patronictl. `-U USER` (`--dbsu`) selects the OS account, then `$PIG_DBSU` and finally `postgres`. Put a different configuration on a direct patronictl invocation. On PIG switch commands, `-c` selects the candidate.

## Config-File Resolution {#config-file-resolution}

These wrappers pass the fixed configuration path, but do not insert a cluster name before a member. For a native command that requires `CLUSTER MEMBER`, give both names directly to patronictl. In particular, a single member after `pt restart` or `pt reinit` can occupy the cluster position in the native parser.

## Command Overview {#command-overview}

| Command | Aliases | Task |
|:---|:---|:---|
| `list` | `ls` | List cluster members |
| `restart` / `reload` | `reboot`, `rt` / `rl`, `hup` | Restart PostgreSQL or reload its configuration |
| `reinit` | `ri` | Rebuild a replica from the leader |
| `switchover` / `failover` | `sw` / `fo` | Planned primary transfer or emergency promotion |
| `pause` / `resume` | `p` / `r` | Suspend or resume automatic failover |
| `config` | `cfg`, `c` | Show, edit or change cluster settings |
| `status` / `service` | `st`, `stat` / `svc`, `s` | Inspect cluster and node or control the local unit |
| `start` / `stop` | `up` / `dn` | Start or stop the local Patroni daemon |
| `log` | `lg` | Read the systemd journal |
{.full-width}

## Command dispatch and output {#command-dispatch-and-output}

Use `pig pt list --help` for PIG’s list options. `pig pt query` and `pig pt show-config` are native names outside the registered set. A zero exit from a help screen does not establish that a cluster call ran.

### List members {#pt-list}

```bash
pig pt list  # show extended membership with timestamps
pig pt list -W -w 5  # watch at five-second intervals
```

The wrapper sends `list -e -t`. To list another cluster by name, run `patronictl -c /etc/patroni/patroni.yml list pg-meta`.

`pig pt list -o json` requests a single snapshot and returns the member list under `data.members`. Watch and positive refresh intervals require text output.

### Restart and reload PostgreSQL {#pt-restart}

```bash
patronictl -c /etc/patroni/patroni.yml restart pg-meta pg-meta-2  # target exactly one member
```

```bash
pig pt restart --pending  # request a restart of pending members
pig pt reload  # ask patronictl to reload PostgreSQL configuration
```

A restart accepts `--role` to filter by role. `-f` passes native `--force` and skips the native prompt. A restart can interrupt client connections. `pig pt svc restart` acts on the Patroni daemon itself.

### Rebuild a replica {#pt-reinit}

`pig pt reinit MEMBER` selects a replica for reinitialization. `-w` waits for completion and `-f` skips the prompt. Reinitializing overwrites the replica’s data. Inspect the current leader and replica lag first.

```bash
patronictl -c /etc/patroni/patroni.yml reinit pg-meta pg-meta-2 --wait  # rebuild the specified replica after native confirmation
```

### Switch or fail over {#pt-switchover}

For planned maintenance, `switchover` accepts `--leader`, `--candidate` and `--scheduled`. For a failed leader, `failover --candidate MEMBER` requests promotion of the candidate. It may lose transactions that never reached that replica. Both accept `-f` for native forced execution.

### Choose the candidate {#pt-failover}

```bash
pig pt switchover --candidate pg-meta-2 --plan  # inspect the proposed transfer
pig pt failover --candidate pg-meta-2 --plan  # inspect the emergency promotion plan
```

Execution with structured output requires `--force` for both switch operations. Plans do not change the primary.

### Pause and resume automatic failover {#pt-pause}

```bash
pig pt pause -w  # wait for members to acknowledge maintenance mode
pig pt resume -w  # resume automatic failover and wait
```

## Change dynamic settings {#pt-config}

```bash
pig pt config show  # read the current configuration
pig pt config edit  # edit interactively
pig pt config set ttl=60  # set a Patroni parameter
pig pt config pg max_connections=200  # set a PostgreSQL parameter
```

`config set` constructs `edit-config --force -s KEY=VALUE`, and `config pg` uses `--force -p KEY=VALUE`. Both apply without an interactive review. If changing PostgreSQL settings requires a restart, inspect the members and schedule it.

## Service Management {#service-management}

`pig pt svc` controls the local `patroni` systemd unit. `start`, `stop`, `restart`, `reload` and `status` map to the corresponding `systemctl` actions. `pig pt start` and `pig pt stop` are also public commands. Stopping the daemon can stop PostgreSQL on that node.

```bash
pig pt svc status  # inspect the local unit
pig pt svc reload  # reload the local daemon
```

### pt status {#pt-status}

`pig pt status` combines the unit status, Patroni processes and cluster list. Use `pig pt svc status` for the service alone.

### pt log {#pt-log}

```bash
pig pt log -n 20  # read the latest 20 journal entries; default 50
pig pt log -f  # follow journalctl -u patroni
```

Use `log` or `lg` in scripts. Both `list` and `log` register the alias `l`, and `pig pt l` selects the member list. Journal reads require permission to see the local service journal.

## Requirements and privileges {#requirements-and-privileges}

Install patronictl on the caller’s PATH. The chosen database user runs cluster commands. PIG runs them directly as that account, via `su` from root or via `sudo` otherwise. Local systemd actions, including unit status in this release, use root or sudo.

---

[PIG v1.1.1](https://github.com/pgsty/pig/tree/b794137b48906461aa380980546a74f72bdf06b3) · [Original English command reference](https://github.com/pgsty/pigsty.io/blob/c095c48f6c591eda7158ccb2d3cea6e59ca50956/content/docs/pig/pt.md)

Revised against the commands and results in this release.
