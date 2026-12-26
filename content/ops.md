---
title: "Pigsty module commands"
linkTitle: "Module operations"
description: "Select declared hosts and processes, preview changes, and apply PostgreSQL, node, infrastructure, etcd and Redis operations."
weight: 157
icon: fas fa-network-wired
categories: [Reference]
tags: [cli, inventory, sty, postgres]
---

Use the controller to resolve a name in one static Pigsty inventory, check live state, or apply a scoped playbook.
Use [pig pg](/pg/) for a local server and [pig sty deploy](/sty/) for the first installation.
This reference covers PIG v{{< param source_version >}}. Run `pig version` and check [project compatibility](#compatibility) before upgrading a controller.

```bash
# Run in your Pigsty project with an explicit inventory
pig pgsql list pg-test -H . -i lab.yml --explain
pig pgsql status pg-test -H . -i lab.yml --timeout 10s -o json
pig pgsql add-ins pg-test-3 -H . -i lab.yml --plan
pig node list 'redis.ins=redis-test-1-*' -i lab.yml --explain
pig redis set-conf 'redis-test-1-6379,redis-test-2-6380' -H . -i lab.yml --plan
```

## Scope and execution {#scope}

Follow [inventory selection](/inventory/#source-selection). Relative `-i` paths start in the caller's directory.
Only a regular, non-executable YAML file is accepted. Use IP host keys for operations.
Online changes need a matching Pigsty project, Ansible, SSH, privilege escalation and Python 3 on targets.
Keep effective variables in this file. External host and group variable directories can change the scope.

Use a trusted Pigsty checkout. The module commands recognize both native tasks and specific older
layouts for PostgreSQL roles, PgBouncer, Grafana datasources and etcd authentication. When necessary,
PIG prepares a private playbook and task files for the current step. A temporary playbook path in
`-v` output is expected. The original playbooks and roles stay unchanged. This applies to module
commands only. `pig sty deploy` runs the project's own deployment.

`--plan` leaves compatibility checks pending. Online execution checks the task layout and Ansible
host limits before saving a declaration. If a task is unrecognized, check the named file and use a
consistent checkout of the plays, roles and helpers. `-y` cannot skip this check.

- `SEL` accepts one positional expression or one `-l EXPR`. Only queries may omit it.
  Use `cls=`, `ins=`, `group=`, `host=`, `node=` or `ip=` when a bare name is ambiguous.
- Use a quoted glob such as `'pg-test-[23]'` or a standalone regular expression such as `'ins=~^pg-test-[23]$'`.
  Commas combine positive matches, then `&` intersects and `!` excludes. Every condition must match for changes.
  For example, `'pg-test,&role=replica,!pg-test-3'` selects remaining declared replicas.
- `CLS` requires an exact logical cluster or `cls=NAME`. `INS` requires one exact instance or an unambiguous endpoint.
  Select a Redis process by instance name or IPv4:port. Use `redis.node=NAME` for a Redis node.
- Every `list` accepts `--explain`. Every `status` accepts a positive `--timeout` per target, default 10 seconds.
  Text tables omit empty columns and duplicate identities. Compare the inventory role in `Declared`
  with the observed role in `Live`. The footer shows the source and shared timestamp. When observations
  span several seconds, each row has its own UTC time. Check every row even on a nonzero exit.
  Unreachable targets stay in the result.
- All changes accept `--plan`, `-y`, `-f N`, `--progress`, `-q` and `-v`. Choose preview or confirmation and one verbosity level.
  Forks must be positive, at most one for serial operations, and omitted for offline edits.
  See [confirmation](/cmd/#plan-and-confirm) and [structured output](/cmd/#automation).
  A preview does not contact hosts or read password sources. Execution resolves the scope again.

When using `--log-path`, choose a writable file in an existing directory. PIG opens it even for a list or a preview.
If the file cannot be opened, the command exits 1 and leaves the inventory untouched.

Inspect the operands with `pig pgsql add-ins --help -o json`. For a change with a positional scope,
`required_unless` identifies `--limit` as the alternative. User and database commands require both a name
and `-l CLS`. For `node add-pkg`, supply `-l` even when omitting the package list.

Machine help reports the minimum confirmation requirement in `schema.confirm`. All deletions require confirmation,
as do `etcd set-conf`, `etcd set-cert`, `node set-ntp`, `node set-repo`, `node set-tune`, `redis set-conf`,
and `redis set-sentinel`. Declared privileges and live checks can add confirmation requirements.

> [!WARNING]
> Review direct hosts, delegates, packages and retained data before confirming. Removal may stop services and permanently erase data.
> Topology operations leave the inventory intact. Correct retired declarations before refreshing services or monitoring.
> Check any partial or unknown result before retrying.

## Reading task progress {#progress}

Find the five modules under **Pigsty Module Admin Commands** in `pig --help`.
All 49 change commands share the layout and verbosity controls of [`pig sty deploy`](/sty/#deploy-verbosity).
The `list` and `status` commands keep their query output.

```bash
# Preview tags and commands without reading passwords, contacting hosts or starting Ansible
pig pgsql add-ins pg-test-3 -H . -i lab.yml --plan -v
pig pgsql set-svc pg-test -H . -i lab.yml --plan -vv
```

Use `--plan` to review all playbooks, direct hosts, delegates, risks and checks.
Execution opens the board for the current step. The title identifies the operation, target and step number.
`Direct` lists the hosts, including port pairs for Redis. `Delegate` lists delegated work.
Confirmation prompts show the full scope and risks. The board pauses while you confirm or enter a password.
Inventory-only edits with `--no-apply` have no playbook board.

Each row represents a top-level tag with its child tags alongside it. Below the board,
the current task shows elapsed time, pending hosts and per-host results.
For example, these two rows show HAProxy reloading after the service configuration was distributed.

```text
01 ✓ id                 ✓ node-id  ✓ pg-id
02 ▶ pg_service         ✓ pg_service_config  ▶ pg_service_reload
```

A dot `·` means no event has arrived for that tag. The active task has a `▶`.
A check `✓` records successful work, `–` means only skips were observed, `!` marks an issue and
`?` indicates missing events or an interrupted step. A later task can revisit a tag.
The progress bar counts top-level tags and the final independent check for this playbook.
Dynamic tasks and hosts have separate counts. Missing events hide the percentage.
The board reaches 100% only after both the receipt and the independent check pass.
A configuration check and a service reload can share a tag. If the syntax check under
`pg_service_reload` passes but a required HAProxy reload is missing, PIG reports the host and tag.
With `pg_reload: false`, PIG checks distribution only and records that policy in the receipt.

Each step has its own check. By default, the live view collapses successful intermediate steps
to one line each and keeps the final board. For example, PostgreSQL expansion initializes the new members
and then refreshes services on the existing members. If the second step fails, check live state and follow
the hint to retry only `set-svc`. With `--with-node`, node enrollment runs first.

If the playbook finishes but the verification process returns no usable evidence, the step is `unknown`.
If the check finds a stale connection pool entry after deletion, the step is `failed`. Both return a nonzero exit code.
Inspect the live service, keep the `absent` declaration and retry the same deletion command.

| Option | Text output |
|:---|:---|
| `-qqq` / `-qq` / `-q` | Silent on success, summary only, or major steps respectively. Password exposure warnings still appear. |
| Default | Live tag table, current task, host status and final verification. Line mode reports scope, preflight, major phases, problems and verification. |
| `-v` | Add the change command and host events. A preview shows the original inventory path. Execution shows the temporary snapshot path. |
| `-vv` | Add inventory, scope and verification commands, plus task numbers, tags and modules in events. |
| `-vvv` | Stream events line by line, including sequence numbers, loop counts and elapsed task time. |
| `-vvvv` | Add working directories, timestamps and pending host counts. |

`--progress=auto` refreshes interactive terminals and switches to lines in pipelines and CI.
Use `--progress=plain` for lines or `--progress=tui` to request a live display.
Redirecting stderr or setting `TERM=dumb` forces lines. Set `NO_COLOR=1` to disable color.
Choose either `-q` or `-v`.

Verbosity controls only the PIG display. Module commands keep verification at every level,
reject `--progress=raw` and never forward verbosity to Ansible. Task text, loop values, passwords
and subprocess output stay private. Progress goes to stderr. JSON and YAML disable the display
and emit a single plan or result on stdout.

## PostgreSQL {#pgsql}

```bash
# Preview both changes before applying them in a disposable project
pig pgsql add-user alice -l pg-test --roles dbrole_readwrite -p -i lab.yml --plan
pig pgsql add-db app -l pg-test --owner alice -i lab.yml --plan

# Save for review, then apply that exact declaration
pig pgsql add-user alice -l pg-test -p --no-apply -i lab.yml
pig pgsql set-user alice -l pg-test -H . -i lab.yml
```

| pig pgsql | Effect |
|:---|:---|
| `list [SEL]` | Declared cluster, instance, machine, IP and role |
| `status [SEL]` | Recovery, writability, replication and role drift |
| `add-cls CLS [--with-node]` | Initialize an empty cluster, optionally enrolling machines first |
| `add-ins SEL [--with-node]` | Initialize new replicas in one cluster and refresh existing members’ services |
| `del-cls CLS` | Remove the entire cluster, including eligible backups |
| `del-ins SEL` | Remove a proper subset of non-primary members, checking roles before each removal |
| `add-user USER -l CLS` | Append a unique role, then upsert it |
| `set-user USER -l CLS` | Apply an existing role declaration |
| `del-user USER -l CLS` | Mark the role absent, drop it and verify pool cleanup |
| `add-db DB -l CLS` | Append a unique database, then upsert it |
| `set-db DB -l CLS` | Apply existing database settings without recreation |
| `del-db DB -l CLS` | Mark absent, drop the database and verify pool and datasource cleanup |
| `set-hba SEL [--only postgres\|pgbouncer]` | Distribute authentication files to both enabled components or just one |
| `set-svc SEL` | Refresh HAProxy. A remote provider requires the complete cluster |
| `set-ssh CLS` | Exchange DBSU public keys among enabled members |
| `set-conf SEL` | Distribute Patroni configuration. Use [pig pt](/pt/) for dynamic DCS settings |
| `set-cert SEL` | Issue and distribute server certificates. Load them separately |

Both topology removals accept `--keep-data`, `--keep-backup` and `--uninstall`.
Packages stay by default. Inventory policies govern data and backup removal. With `pg_reload=false`, distribution leaves loading to the operator.

When `del-cls` or `del-ins` removes local backups, PIG checks that `<pg_fs_backup>/<pg_cluster>-<pg_version>` is gone.
It uses the inventory's `pg_version` or, if omitted, the selected project's `pg_remove` role default. If preflight cannot resolve a numeric major, set `pg_version` in the inventory before retrying. `--keep-backup` skips backup removal and this check.

### Business declarations {#objects}

Only `add-user`, `add-db`, `del-user` and `del-db` accept `--no-apply`.
Use a dedicated cluster group for edits. After saving, PIG rereads the declaration.
On failure check `data.inventory.state`, `data.runtime`, `data.steps` and `next_actions`.
Replay an addition with `set` and an absent entry with the same `del`.
Retry commands preserve the selected inventory, project and explicit output format. Review the scope and confirm again when required.
If a role is already gone, repeating `del-user` can still remove its stale PgBouncer entry.
PIG protects management identities and the default Pigsty roles. Applying role memberships or enabling privileges requires confirmation.
Deleting a database can terminate sessions. The absent entry retains other fields, including credentials.
Review before restoring a name. Normal upserts reject recreation, nested removals, revocations and baseline SQL.

| Options | Rules |
|:---|:---|
| Both additions | `--comment TEXT`, `--connlimit N` (−1 or higher), `--pgbouncer[=false]`. Only explicit fields are stored |
| User | `--roles LIST`, `--login`, `--createdb`, `--createrole`, `--inherit`. Boolean flags accept `=false` |
| User expiry | Pick `--expire-at YYYY-MM-DD` or `--expire-in DAYS` with positive days. Replaying relative expiry can extend access |
| Database | `--owner ROLE`, `--extensions LIST`, `--encoding NAME`, `--locale NAME`, `--template DB`. Install extension packages first |

Lists use unique comma-separated names. For `add-user`, omitting password options leaves the field absent.
New roles then have no password, existing passwords survive replay.
After the username, `-p` or `--password` prompts twice without echo. A following non-option supplies the plaintext instead.
Prefer the prompt because arguments can appear in process lists and history.
Use `-p=VALUE` or `--password=VALUE` before the username or for leading dashes.
Alternatively choose one of `--password-env NAME`, `--password-file PATH` (private regular file) or `--password-stdin`.
File and stdin accept one line and preserve spaces. Use `-y` when stdin supplies a password and confirmation is required.
Default storage is SCRAM-SHA-256. Explicit `--scram` and confirmed `--plaintext` require a source and exclude each other.
Use a reviewed declaration for existing verifiers. For Citus, use a separate workflow to distribute passwords. PIG rejects password-bearing role creation or updates and provisioning from a user list containing passwords. This also applies to SCRAM verifiers.

PIG sends password-bearing role SQL to `psql` on standard input. When deleting a pool user on an
older project with an add-only helper, it removes the exact quoted username before reloading the pool.
A split playbook that explicitly invokes `pgb-user --remove` still needs that helper. For registered
databases, deletion checks both the Grafana API and the generated datasource file on every infrastructure host.

## Machines {#node}

```bash
pig node add-pkg jq htop -l pg-test -i lab.yml --plan
pig node set-repo pg-test --modules node,pgsql -i lab.yml --plan
```

| pig node | Effect |
|:---|:---|
| `list [SEL]` | One row per machine. Select by module identity such as `pgsql.ins=pg-test-2` |
| `status [SEL]` | Management channel and enabled agents |
| `add SEL` | Enroll existing machines |
| `del SEL` | Retire idle nodes, deregister monitoring and remove agents, logs, proxy and VIP configuration |
| `add-pkg [PKG...] -l SEL` | Install named packages or use declared `node_packages` |
| `set-hosts SEL` | Update managed hosts entries |
| `set-dns SEL` | Update client resolvers |
| `set-ntp SEL` | Update and restart chrony |
| `set-repo SEL [--modules LIST]` | Configure upstream package sources |
| `set-tune SEL` | Apply the tuned profile |
| `set-cert SEL` | Distribute the trusted CA |

## Infrastructure {#infra}

```bash
pig infra set-env infra-2 --only etcd -i lab.yml --plan
pig infra set-repo infra-1 --modules node,pgsql -i lab.yml --plan
```

| pig infra | Effect |
|:---|:---|
| `list [SEL]` | Members of the infra group |
| `status [SEL]` | Enabled proxy, monitoring, logs and dashboard services |
| `add SEL` | Append nodes using an existing controller CA and live infrastructure |
| `del INS` | Retire one member, deregister across peers and remove local packages, repository, monitoring and Grafana data |
| `set-repo SEL [--modules LIST]` | Build the local package repository on enabled members |
| `set-nginx SEL` | Configure and reload Nginx |
| `set-portal SEL` | Render the portal index |
| `set-dns SEL` | Refresh server-side DNS records |
| `set-cert SEL` | Issue and distribute infrastructure certificates |
| `set-env SEL [--only patroni\|etcd]` | Refresh all administration environments or just one |
| `set-dashboard SEL` | Provision Grafana dashboards |

When re-adding a member, the package can recreate `/var/lib/grafana` with root ownership.
If the project only prepares the plugins subdirectory, `infra add` assigns the parent directory to
Grafana before startup. This step leaves child files alone and does not run during `set-dashboard`.

## etcd {#etcd}

```bash
pig etcd status etcd -H . -i lab.yml
pig etcd set-cert etcd -H . -i lab.yml --plan
```

| pig etcd | Effect |
|:---|:---|
| `list [SEL]` | Declared voters and learners |
| `status [SEL]` | Cluster ID, member ID, leader and healthy votes |
| `add-cls CLS` | Bootstrap a new group and verify authentication, membership and healthy votes |
| `del-cls CLS` | Stop all members after checking dependencies and a snapshot |
| `add-ins INS` | Join one voter or learner using existing-cluster initialization |
| `del-ins INS` | Confirm the ID has left before cleaning up |
| `set-conf SEL` | Configure and restart one member at a time |
| `set-cert SEL` | Rotate certificates serially and recheck quorum |

Learners do not vote. Offline voters still count toward the majority threshold. A restart that would leave too few healthy voters stops before service changes. Recover the current member before continuing. Refresh clients separately.
For a learner, PIG uses a declared voter to authenticate and checks the learner’s TLS maintenance endpoint. The cluster ID, member ID, leader and applied Raft index must be verifiable.
For retirement, migrate all consumers and remove PostgreSQL dependencies from this inventory.
Set `PIG_ETCD_SNAPSHOT` to a local recovery snapshot readable by `etcdutl snapshot status`. Check cluster provenance and restore it in isolation first.

## Redis {#redis}

```bash
pig redis list 'redis-test-1,!redis-test-1-6379' --as node -i lab.yml
pig redis del-ins 10.10.10.12:6380 --keep-data -i lab.yml --plan
```

| pig redis | Effect |
|:---|:---|
| `list [SEL] [--as ins\|node\|cls]` | Select processes first, then group them for display. Use `port=6380` for a port |
| `status [SEL]` | Per-port role, replication and mode readiness |
| `add-cls CLS` | Create a complete cluster, checking native slot coverage or Sentinel monitoring |
| `del-cls CLS` | Retire an entire cluster |
| `add-node RNode` | Install one node and all its ports |
| `del-node RNode` | Retire one node while keeping other nodes |
| `add-ins INS` | Add one port beside existing processes |
| `del-ins INS` | Remove one port and preserve siblings, shared packages and exporter |
| `set-conf SEL` | Restart exact host and port pairs in sequence |
| `set-exporter SEL` | Refresh exporters for entire nodes |
| `set-monitor SEL` | Register complete nodes for monitoring and logs |
| `set-sentinel CLS` | Apply Sentinel monitor definitions to the complete cluster |

`RNode` is a Redis node name, `redis.node=NAME` or unique IP.
Deletion accepts `--keep-data`. Only cluster and node deletion accept `--uninstall`.
Use a separate migration procedure for native Cluster joins, slot moves and departures.
After an addition, `set-conf` or `set-sentinel`, PIG allows up to 30 seconds per process for replication, quorum or slot coverage to converge. It repeats only read-only observations of a running but unready process. A failed observation stops the check.
Retirement may leave per-instance configuration in `/etc/redis/`. Inspect it before reuse. An existing configuration blocks creation even on an idle port.

## Project compatibility {#compatibility}

For a new project, use [`pig sty init -v {{< param pigsty_version >}}`](/sty/#sty-init) to select the Pigsty version paired with PIG.

If you use [Pigsty v4.7.0](https://repo.pigsty.io/src/pigsty-v4.7.0.tgz), verify the archive before running module commands.
The [v4.7.0 release manifest](https://github.com/pgsty/pigsty/releases/download/v4.7.0/SHA256SUMS) lists the source archive SHA-256 as `afee6726fc67b4e6bebce0af56e1f017b9868ca060468653ec1ce2b27fe00943`.
To check a local copy, run `shasum -a 256 pigsty-v4.7.0.tgz`.

An earlier archive with the same name lacks the guard for disabled PgBouncer and the protected Grafana
dashboard task. PIG stops before applying `pgsql add-db`, `set-db`, `del-db`, `infra add` or
`infra set-dashboard` on that layout. Older releases such as v4.6.0 have additional limitations.
Prepare a fresh directory and review inventory and local overrides before switching `-H`. Downloading a new
archive leaves an existing project in place. The [design record](/design/module-operations/#verification)
describes the verified inputs.

For `redis del-ins`, PIG checks that only the chosen service and data directory can be removed, even without
an `infra` group. A recognized older monitoring template needs a temporary fix so that quoted and numeric
port keys match the same endpoint. After removal, verify the remaining ports and update your inventory
before registering the node again.
