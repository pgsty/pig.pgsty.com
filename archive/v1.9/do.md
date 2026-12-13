---
title: "pig do"
description: "Run Pigsty's day-two administration playbooks by name instead of assembling ansible-playbook commands"
weight: 156
icon: fas fa-list-check
categories: [Reference]
tags: [sty, cli]
---

`pig do` (alias `pig d`) runs administration tasks through Ansible from the Pigsty directory. First declare the change in the Inventory, then run the command for that change. Use the Pigsty administrator's account, with SSH access to the targets and the sudo privileges required by the playbook.

```bash
pig inv edit pg-test                  # declare the new replica and its host variables
pig do pgsql-add pg-test 10.10.10.13  # provision that declared replica
```

PIG logs the Ansible invocation and starts it immediately. Review the target limit before running a removal. A playbook failure stops the operation. Tasks already completed on a host may have changed its state.

## Command overview {#command-overview}

| Command | What it does | Runs |
|:---|:---|:---|
| `pgsql-add CLS` | Initialize a declared PostgreSQL cluster | `pgsql.yml -l CLS` |
| `pgsql-add CLS IP...` | Add declared instances, then refresh services on the other members | `pgsql.yml -l IP,&CLS`, then `pgsql.yml -l CLS,!IP -t pg_service` |
| `pgsql-rm CLS [IP...]` | Remove a cluster, or only the given instances | `pgsql-rm.yml -l ...` |
| `pgsql-db CLS DB` | Create or update a database declared in `pg_databases` | `pgsql-db.yml -l CLS -e '{"dbname":"DB"}'` |
| `pgsql-user CLS USER` | Create or update a user declared in `pg_users` | `pgsql-user.yml -l CLS -e '{"username":"USER"}'` |
| `pgsql-ext SEL [EXT...]` | Install extension packages; without names, those in `pg_extensions` | `pgsql.yml -l SEL -t pg_extension` |
| `pgsql-hba SEL` | Re-render and reload HBA rules for PostgreSQL and Pgbouncer | `pgsql.yml -l SEL -t pg_hba,pg_reload,pgbouncer_hba,pgbouncer_reload` |
| `pgsql-svc SEL` | Refresh the cluster's HAProxy services | `pgsql.yml -l SEL -t pg_service` |
| `pgmon-add CLS` | Monitor a remote PostgreSQL that Pigsty did not deploy | `pgsql-monitor.yml -e '{"clsname":"CLS"}'` |
| `pgmon-rm CLS` | Remove that monitoring target | deletes `/etc/prometheus/targets/pgrds/CLS.yml` on the `infra` hosts |
| `node-add SEL...` | Bring nodes under Pigsty management | `node.yml -l SEL` |
| `node-rm SEL...` | Remove nodes from Pigsty | `node-rm.yml -l SEL` |
| `node-repo [SEL] [MODULES]` | Configure package repositories on nodes | `node.yml -t node_repo` |
| `node-pkg SEL [PKG...]` | Install or update packages on nodes | `node.yml -l SEL -t node_pkg_extra` |
| `repo-build` | Rebuild the local repository on the infra node | `infra.yml -l infra -t repo_build` |
| `redis-add SEL [PORT...]` | Create a Redis cluster, node, or instances | `redis.yml -l SEL` |
| `redis-rm SEL [PORT...]` | Remove a Redis cluster, node, or instances | `redis-rm.yml -l SEL` |
{.full-width .wide .expand}

`CLS` is a cluster name; `SEL` is any Ansible host pattern the Inventory understands, such as a
cluster name, a host IP, or a group. Run `pig do COMMAND --help` for each command's short aliases.

## PostgreSQL operations {#postgresql-operations}

```bash
pig do pgsql-add pg-meta               # initialize all declared members
pig do pgsql-rm pg-test 10.10.10.13    # remove only the selected instance
pig do pgsql-db pg-meta meta           # apply the meta database declaration
pig do pgsql-user pg-meta dbuser_view  # apply this user declaration
pig do pgsql-ext pg-meta postgis       # install the extension package
pig do pgsql-hba pg-meta               # render and reload access rules
pig do pgsql-svc pg-meta               # refresh HAProxy services
```

Place databases under `pg_databases` and users under `pg_users` in the Inventory first. `pgsql-db` and `pgsql-user` accept additional Ansible arguments after the two names. For example, append `-- --list-hosts` to list the hosts selected by the playbook. `pgsql-ext` installs OS packages. Run `CREATE EXTENSION` separately in each database that needs the extension.

For one or more new IPv4 addresses, `pgsql-add CLS IP...` first provisions the intersection of those addresses with the cluster, then runs `pg_service` on its other members. `pgsql-rm CLS IP...` limits removal to that intersection, while `pgsql-rm CLS` selects the entire cluster.

> [!WARNING]
> In Pigsty 4.5.0, `pg_rm_data: true` removes PostgreSQL data on the selected hosts. `pg_rm_backup: true` enables backup cleanup. On a selected primary with `/etc/pgbackrest/pgbackrest.conf`, the playbook attempts to delete the cluster’s pgBackRest stanza. On each selected host with `pgbackrest_method: local`, it also removes the `<pg_cluster>-<pg_version>` directory under `pg_fs_backup`. PIG starts without confirmation. Check the target hosts and keep an independent copy of any backup you need. The role defaults to `pg_safeguard: false`. Set it to `true` in the Inventory to block removal.

The role defaults to `pg_rm_pkg: true`, so an unmodified Inventory also removes packages. To keep them, set `pg_rm_pkg: false` in the Inventory and omit `-u, --uninstall`. Supplying the flag passes `pg_rm_pkg=true` and overrides the Inventory.

```bash
pig do pgmon-add pg-foo  # register the declared remote PostgreSQL monitoring target
pig do pgmon-rm pg-foo   # delete its target file on the infra hosts
```

`pgmon-rm` uses Ansible's `file` module with `-b` and `state=absent`. Removing the monitoring target leaves the remote database running.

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

`node-add` and `node-rm` join multiple selectors into one comma-separated host limit. `node-repo` accepts at most a selector and one comma-separated module list.

`pgsql-svc`, `pgsql-hba`, `pgmon-add` and `pgmon-rm` require exactly one selector or cluster name. `repo-build` takes none.

## Redis operations {#redis-operations}

```bash
pig do redis-add redis-meta             # provision all declared instances in the cluster
pig do redis-add 10.10.10.11 6379 6380  # provision the specified ports on one node
pig do redis-rm 10.10.10.11 6379        # remove the instance on port 6379
```

`redis-rm` runs the removal playbook and can delete the instances' data directories. Inspect its settings and back up the data first.

With ports, use a node IPv4 address. Each port (1024–65535) gets its own playbook run, in argument order. `redis-rm SEL --uninstall` sets `redis_rm_pkg=true` for a whole node or cluster. Package removal is rejected for individual ports.

## Configuration and output {#configuration-and-output}

Use `-H, --home` for the Pigsty directory. To target an alternate Inventory reliably, pass an absolute path with `-i, --inventory`. Without an explicit `-i` the runner invokes Ansible in Pigsty home with no inventory argument. Check the default in `ansible.cfg`.

`-o json` or `-o yaml` wraps the operation and captured Ansible output. The command still runs. Keep playbook output private when it contains host or application details.

---

[PIG v1.9.0](https://github.com/pgsty/pig/tree/9eb5488847ea34827a74c9f8bb7b2dd3778f5190) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/c2d435e7568a20f80bb02bad9d8c3ac99c8a428e/content/do.md)

Playbook names, argument limits and removal scope checked against this release.
