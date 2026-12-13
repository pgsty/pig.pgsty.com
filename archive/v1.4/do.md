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
vi ~/pigsty/pigsty.yml        # declare the new replica and its host variables
pig do pgsql-add 10.10.10.13  # provision that declared replica
```

PIG logs the Ansible invocation and starts it immediately. Review the target limit before running a removal. A playbook failure stops the operation. Tasks already completed on a host may have changed its state.

## Command overview {#command-overview}

| Command | What it does | Runs |
|:---|:---|:---|
| `pgsql-add SEL` | Initialize a declared PostgreSQL cluster | `pgsql.yml -l SEL` |
| `pgsql-rm SEL` | Remove the instances matched by one host pattern | `pgsql-rm.yml -l SEL` |
| `pgsql-db CLS DB` | Create or update a database declared in `pg_databases` | `pgsql-db.yml -l CLS -e dbname=DB` |
| `pgsql-user CLS USER` | Create or update a user declared in `pg_users` | `pgsql-user.yml -l CLS -e username=USER` |
| `pgsql-ext SEL [EXT...]` | Install extension packages; without names, those in `pg_extensions` | `pgsql.yml -l SEL -t pg_extension` |
| `pgsql-hba SEL` | Re-render and reload HBA rules for PostgreSQL and Pgbouncer | `pgsql.yml -l SEL -t pg_hba,pg_reload,pgbouncer_hba,pgbouncer_reload` |
| `pgsql-svc SEL` | Refresh the cluster's HAProxy services | `pgsql.yml -l SEL -t pg_service` |
| `pgmon-add CLS` | Monitor a remote PostgreSQL that Pigsty did not deploy | `pgsql-monitor.yml -e clsname=CLS` |
| `pgmon-rm CLS` | Remove that monitoring target | deletes `/etc/prometheus/targets/pgrds/CLS.yml` on the `infra` hosts |
| `node-add SEL` | Bring nodes under Pigsty management | `node.yml -l SEL` |
| `node-rm SEL` | Remove nodes from Pigsty | `node-rm.yml -l SEL` |
| `node-repo [SEL] [MODULES]` | Configure package repositories on nodes | `node.yml -t node_repo` |
| `node-pkg SEL [PKG...]` | Install or update packages on nodes | `node.yml -l SEL -t node_pkg_extra` |
| `repo-build` | Rebuild the local repository on the infra node | `infra.yml -l infra -t repo_build` |
| `redis-add SEL [PORT]` | Create a Redis cluster, node, or instances | `redis.yml -l SEL` |
| `redis-rm SEL [PORT]` | Remove a Redis cluster, node, or instances | `redis-rm.yml -l SEL` |
{.full-width .wide .expand}

`CLS` is a cluster name; `SEL` is any Ansible host pattern the Inventory understands, such as a
cluster name, a host IP, or a group. Run `pig do COMMAND --help` for each command's short aliases.

## PostgreSQL operations {#postgresql-operations}

```bash
pig do pgsql-add pg-meta               # initialize all declared members
pig do pgsql-rm 10.10.10.13            # remove only the selected instance
pig do pgsql-db pg-meta meta           # apply the meta database declaration
pig do pgsql-user pg-meta dbuser_view  # apply this user declaration
pig do pgsql-ext pg-meta postgis       # install the extension package
pig do pgsql-hba pg-meta               # render and reload access rules
pig do pgsql-svc pg-meta               # refresh HAProxy services
```

Place databases under `pg_databases` and users under `pg_users` in the Inventory first. `pgsql-db` and `pgsql-user` accept additional Ansible arguments after the two names. For example, append `-- --list-hosts` to list the hosts selected by the playbook. `pgsql-ext` installs OS packages. Run `CREATE EXTENSION` separately in each database that needs the extension.

`pgsql-add` requires exactly one selector. To initialize two hosts, give one comma-separated host pattern. `pgsql-rm` uses only its first selector and ignores trailing arguments. To remove one replica, pass that replica's address alone.

> [!WARNING]
> In Pigsty 4.3.0, `pg_rm_data: true` removes PostgreSQL data on the selected hosts. `pg_rm_backup: true` enables backup cleanup. On a selected primary with `/etc/pgbackrest/pgbackrest.conf`, the playbook attempts to delete the cluster’s pgBackRest stanza. On each selected host with `pgbackrest_method: local`, it also removes the `<pg_cluster>-<pg_version>` directory under `pg_fs_backup`. PIG starts without confirmation. Check the target hosts and keep an independent copy of any backup you need. The role defaults to `pg_safeguard: false`. Set it to `true` in the Inventory to block removal.

The role also defaults to `pg_rm_pkg: true`, so packages are removed even when `-u, --uninstall` is omitted. The flag passes the older `pg_uninstall=true`, which the package task does not read. Set `pg_rm_pkg: false` in the Inventory to keep packages.

```bash
pig do pgmon-add pg-foo  # register the declared remote PostgreSQL monitoring target
pig do pgmon-rm pg-foo   # delete its target file on the infra hosts
```

`pgmon-rm` uses Ansible's `file` module with `-b` and `state=absent`. Removing the monitoring target leaves the remote database running.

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

`node-add` and `node-rm` accept exactly one host pattern. `node-repo` uses its first two arguments. A third argument prints help and still runs the task with the first two. Give the module list as one comma-separated argument.

For `pgsql-svc`, `pgsql-hba`, `pgmon-add` and `pgmon-rm` only the first target is used. `repo-build` always targets `infra`, even if you supply a positional argument.

## Redis operations {#redis-operations}

```bash
pig do redis-add redis-meta        # provision all declared instances in the cluster
pig do redis-add 10.10.10.11 6380  # provision the specified ports on one node
pig do redis-rm 10.10.10.11 6379   # remove the instance on port 6379
```

`redis-rm` runs the removal playbook and can delete the instances' data directories. Inspect its settings and back up the data first.

Pass one port per invocation. If you give several, both commands return after the first port. The `redis-rm` flag `-u, --uninstall` is registered but sends no package-removal variable to the playbook.

## Configuration and output {#configuration-and-output}

Use `-H, --home` for the Pigsty directory. To target an alternate Inventory reliably, pass an absolute path with `-i, --inventory`. Without an explicit `-i` the runner invokes Ansible in Pigsty home with no inventory argument. Check the default in `ansible.cfg`.

`-o json` or `-o yaml` wraps the operation and captured Ansible output. The command still runs. Keep playbook output private when it contains host or application details.

---

[PIG v1.4.2](https://github.com/pgsty/pig/tree/1fb1aa33e45e7baa00791197115513c5fd5cb36e) · [Tagged command source](https://github.com/pgsty/pig/blob/1fb1aa33e45e7baa00791197115513c5fd5cb36e/cmd/do.go) · [Period release history](https://github.com/pgsty/pigsty.io/blob/e97f47b21041c3b7fea75f5ab17390fd4d3a01e0/content/docs/pig/release.md)

The playbook procedures are reconstructed from the registered commands and Ansible calls in this release.
