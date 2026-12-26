---
title: "pig do"
description: "Run Pigsty's day-two administration playbooks by name instead of assembling ansible-playbook commands"
weight: 156
icon: fas fa-list-check
categories: [Reference]
tags: [sty, cli]
---

After deployment, most Pigsty administration is an Ansible playbook run with the right host limit,
tags, and extra variables. Adding a replica, for example, means running `pgsql.yml` limited to the new
instance and then refreshing services on the existing members. `pig do` gives these operations names
and builds the playbook commands for you, from the Pigsty directory and with the active
[Inventory](/inventory/#source-selection).

For a new replica, declare it in the Inventory before running `pgsql-add`.

```bash
pig inv edit pg-test                      # 1. declare the new replica 10.10.10.13
pig do pgsql-add pg-test 10.10.10.13      # 2. create it
```

[Preview the scope](#removal-confirmation) before removal. Other operations start Ansible immediately.
Multiple invocations run in order and stop at the first failure.

## Command overview {#command-overview}

| Command | What it does | Runs |
|:---|:---|:---|
| `pgsql-add CLS` | Initialize a declared PostgreSQL cluster | `pgsql.yml -l CLS` |
| `pgsql-add CLS IP...` | Add declared instances, then refresh services on the other members | `pgsql.yml -l IP,&CLS`, then `pgsql.yml -l CLS,!IP -t pg_service` |
| `pgsql-rm CLS [IP...]` | Remove a cluster, or only the given instances | `pgsql-rm.yml -l ... -e pg_rm_pkg=false` |
| `pgsql-db CLS DB` | Create or update a database declared in `pg_databases` | `pgsql-db.yml -l CLS -e '{"dbname":"DB"}'` |
| `pgsql-user CLS USER` | Create or update a user declared in `pg_users` | `pgsql-user.yml -l CLS -e '{"username":"USER"}'` |
| `pgsql-ext SEL [EXT...]` | Install extension packages; without names, those in `pg_extensions` | `pgsql.yml -l SEL -t pg_extension` |
| `pgsql-hba SEL` | Re-render and reload HBA rules for PostgreSQL and Pgbouncer | `pgsql.yml -l SEL -t pg_hba,pg_reload,pgbouncer_hba,pgbouncer_reload` |
| `pgsql-svc SEL` | Refresh the cluster's HAProxy services | `pgsql.yml -l SEL -t pg_service` |
| `pgmon-add CLS` | Monitor a remote PostgreSQL that Pigsty did not deploy | `pgsql-monitor.yml -e '{"clsname":"CLS"}'` |
| `pgmon-rm CLS` | Remove that monitoring target | deletes `/infra/targets/pgrds/CLS.yml` on the `infra` hosts |
| `node-add SEL...` | Bring nodes under Pigsty management | `node.yml -l SEL` |
| `node-rm SEL...` | Remove nodes from Pigsty | `node-rm.yml -l SEL` |
| `node-repo [SEL] [MODULES]` | Configure package repositories on nodes | `node.yml -t node_repo` |
| `node-pkg SEL [PKG...]` | Install or update packages on nodes | `node.yml -l SEL -t node_pkg_extra` |
| `repo-build` | Rebuild the local repository on the infra node | `infra.yml -l infra -t repo_build` |
| `redis-add SEL [PORT...]` | Create a Redis cluster, node, or instances | `redis.yml -l SEL` |
| `redis-rm SEL [PORT...]` | Remove a Redis cluster, node, or instances | `redis-rm.yml -l SEL` |
{.full-width .wide .expand}

`CLS` is a cluster name. `SEL` is an Ansible host pattern such as a host IP, a group or `pg-test:!192.0.2.9`.
Specify removal selectors directly. Empty selectors and `@file` input are rejected. See `pig do COMMAND --help` for short aliases.

## Preview and confirm removals {#removal-confirmation}

`pgsql-rm` (alias `pg-rm`), `node-rm`, `redis-rm` and `pgmon-rm` require confirmation. Review the scope first.

```bash
pig do pgsql-rm pg-test 10.10.10.13 --plan
pig do node-rm pg-test --plan
pig do redis-rm 10.10.10.11 6379 6380 --plan
pig do pgmon-rm pg-test --plan
```

A plan lists the project, Inventory and each Ansible invocation, including limits, ports and package removal options.
Previewing never starts Ansible. Ansible resolves the final targets and removal settings at execution.
Review the Inventory, then omit `--plan` and confirm in a terminal. Scripts, pipes, `PIG_NON_INTERACTIVE` and JSON/YAML output require `-y` or `--yes`.
Choose either `--plan` or `--yes`. The `--uninstall` option only controls package removal.

## PostgreSQL operations {#postgresql-operations}

```bash
pig do pgsql-add pg-meta                  # create the whole cluster
pig do pgsql-add pg-test 10.10.10.12      # add one declared replica
pig do pgsql-rm pg-test 10.10.10.13       # remove one instance
pig do pgsql-db pg-meta meta              # create or update database meta
pig do pgsql-db pg-meta meta -- --check   # forward Ansible check mode
pig do pgsql-user pg-meta dbuser_view     # create or update user dbuser_view
pig do pgsql-ext pg-meta postgis vector   # install extension packages
pig do pgsql-hba pg-meta                  # apply changed pg_hba_rules
pig do pgsql-svc pg-meta                  # apply changed pg_services
```

`pgsql-db` and `pgsql-user` apply what the Inventory already declares; they do not add the
declaration for you. Add the database to `pg_databases` or the user to `pg_users` first.
When you forward extra arguments to `pgsql-db` or `pgsql-user`, JSON and YAML results
retain the two PIG operands and withhold the Ansible output. Text mode shows Ansible's
own output, which may include values from the playbook.

`pgsql-ext` installs packages only; enable each extension in its database with `CREATE EXTENSION`.

> [!WARNING]
> `pgsql-rm` removes PostgreSQL from the selected hosts. With Pigsty's defaults it also deletes the
> data directory (`pg_rm_data: true`) and, when the primary is removed, the cluster's pgBackRest
> backups (`pg_rm_backup: true`). Set those to `false` in the Inventory, or set `pg_safeguard: true`
> to block removal, before running it against anything you want to keep.

`pgsql-rm` keeps the PostgreSQL packages unless you pass `-u, --uninstall`. This overrides the
Inventory's `pg_rm_pkg` in both directions.

### Name rules {#name-rules}

PIG checks names before calling Ansible:

| Object | Accepted names |
|:---|:---|
| Cluster | Letters, digits, and hyphens, starting with a letter or digit. Not `root`, `all`, or `ungrouped` |
| User | Up to 63 characters: lowercase letters, digits, `_`, `@`, `.`, `-`, starting with a lowercase letter or `_`. Not `postgres` |
| Database | Up to 63 characters: letters, digits, `_`, `@`, `.`, `-`, starting with a letter or `_` |
{.full-width}

## Node and repository operations {#node-and-repository-operations}

```bash
pig do node-add pg-test                    # nodes of a cluster
pig do node-rm 10.10.10.13                 # one node
pig do node-repo pg-meta node,infra        # configure these repository modules
pig do node-pkg pg-meta openssh restic     # install or update packages
pig do repo-build                          # rebuild the infra repository
```

Without a selector, `node-repo` applies to every host `node.yml` targets. Without modules, it uses
`node_repo_modules` from the Inventory. Module names come from the installed Pigsty release, such
as `local`, `infra`, `pgsql`, `node`, and `extra`. Make sure the target nodes can reach those
repositories before installing packages with `node-pkg`.

## Redis operations {#redis-operations}

```bash
pig do redis-add redis-meta                # create a declared Redis cluster
pig do redis-add 10.10.10.11 6379 6380     # create two instances on one node
pig do redis-rm 10.10.10.11 6379           # remove one instance
pig do redis-rm redis-test --uninstall     # remove a cluster and its packages
```

To address individual Redis instances, give a node IPv4 address followed by ports in the range 1024–65535. `redis-rm` deletes the instances'
data directories by default (`redis_rm_data: true`). `-u, --uninstall` also removes the Redis
packages; it applies only when removing a whole node or cluster, not single instances.

## Configuration and output {#configuration-and-output}

`pig do` uses these global options:

| Option | Purpose |
|:---|:---|
| `-H, --home` | Pigsty directory to run the playbooks from |
| `-i, --inventory` | Inventory to pass to Ansible; see [source selection](/inventory/#source-selection) |
| `-o, --output` | Wrap the result as JSON or YAML |
| `--log-level`, `--log-path` | PIG's own diagnostics |
{.full-width}

`pig do` also passes directory and executable Inventories to Ansible.
JSON and YAML identify the requested operation. The four removal commands omit captured Ansible output.
Other operations can include it. See [scripts and agents](/cmd/#automation).

For playbook variables and procedures, see the [Pigsty documentation](https://pigsty.io/docs/).
