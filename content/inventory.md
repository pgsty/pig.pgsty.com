---
title: "pig inventory"
description: "Identify the active Pigsty Inventory, review declared instances, and edit, validate or compare configuration files"
weight: 155
icon: fas fa-list-check
categories: [Reference]
tags: [inventory, sty]
---

Use `pig inventory` (alias `pig inv`) to inspect and edit Pigsty's deployment declarations in `pigsty.yml`.
Start with `inv info` to identify the source, then use `inv desc` to see which instances belong on each host.
Use `inv validate` to check the file and [`sty check`](/sty/#sty-check) to check deployment readiness.

| Command | Alias | Purpose |
|:---|:---|:---|
| [`inv info`](#inv-status-list-show) | `i` | Identify the selected source, its path and readability |
| [`inv desc [MODULE\|CLUSTER]...`](#inv-desc) | `d`, `de` | See instances by node or inspect modules and named clusters |
| [`inv list`](#inv-status-list-show) | `ls` | Show groups, hosts, and keys with their value types, not their values |
| [`inv show`](#inv-status-list-show) | `s` | Print the YAML as is, passwords included |
| [`inv edit`](#inv-edit) | `e` | Edit the whole file or one fragment in `$EDITOR` |
| [`inv validate`](#inv-validate) | `v` | Check the file against Pigsty's rules |
| [`inv diff FILE`](#inv-diff) | `df` | Compare declarations with another Inventory, without values |
| [`inv cmdb`](#inv-cmdb) | `c` | Exchange the Inventory with the PostgreSQL CMDB (experimental) |
{.full-width}

## Quick start {#quick-start}

```bash
pig inv i                    # which file is active?
pig inv d                    # which instances share each host?
pig inv d PGSQL              # which instances belong to each PostgreSQL cluster?
pig inv de pg-meta           # which settings does pg-meta declare?
pig inv ls --depth 2         # what groups and hosts does the Inventory declare?
pig inv edit pg-meta         # edit only the pg-meta cluster
pig inv validate             # validate the file on its own
pig inv df candidate.yml     # compare the active Inventory with a candidate
pig sty check -p ssh --sudo  # can the controller reach the hosts and use sudo?
```

`show` and interactive `edit` require text output. For a structured edit result, supply the YAML with `--from FILE` or `--from -`. See [scripts and agents](/cmd/#automation).

## Source selection {#source-selection}

Every PIG command that reads the Inventory, including [`pig sty deploy`](/sty/#sty-deploy) and
[`pig do`](/do/), picks the source the same way. The first configured entry wins:

| Priority | Source | A relative path is resolved from |
|:---|:---|:---|
| 1 | Global option `-i, --inventory PATH` | Current directory |
| 2 | `PIGSTY_INVENTORY` environment variable | Current directory |
| 3 | `inventory` in `~/.pig/config.yml` | Pigsty directory |
| 4 | `[defaults] inventory` in the Pigsty directory's `ansible.cfg` | Directory of `ansible.cfg` |
| 5 | `pigsty.yml` | Pigsty directory |
{.full-width}

Select the Pigsty directory with `-H, --home`, `PIGSTY_HOME`, or the `home` configuration key, in that order. Each accepts `~/` and resolves relative paths from the caller's working directory. PIG searches `~/pigsty` only when all three are unset. An explicit `-i` can select a file outside that directory.

Omit an option to use its default. Explicitly empty or whitespace-only `-H`, `-i`, `-d` on CMDB commands, and positional selectors fail with exit code 2.
Use local paths for the project and Inventory. PIG checks the source type before opening it, so a named pipe needs no writer to finish discovery.

`pig inv info` identifies dynamic sources. Content inspection and editing require a static YAML file.
[`pig do`](/do/) can also pass a directory or script to Ansible. [`pig sty deploy`](/sty/#sty-deploy) requires a regular file.

<div id="inv-summary"></div>

## inv desc {#inv-desc}

Use `pig inv desc`, `pig inv d` or `pig inv de` to read one static Inventory. With no arguments, each shows the instances on every node.
The node table counts a host once across `all.hosts`, nested groups and top-level groups alongside `all`.
A draft shows its review reasons above the table. Shell completion offers modules and unambiguous cluster names from a local static file.
A unique close spelling can appear in a text error. PIG never applies the suggestion automatically.

Pass a module or cluster name to inspect its declared members and settings. Use [`pig inv df FILE`](#inv-diff) to compare two files.

```bash
pig inv desc
pig inv d PGSQL ETCD MINIO
pig inv d infra etcd minio
pig inv de pg-meta pg-test ETCD
pig inv d kf-test redis-ms jfs
pig inv desc -H /srv/pigsty -i /srv/pigsty/candidate.yml -o json
```

The table shows one row per IPv4 address, even when a node belongs to several groups.
The first five columns are `NODE`, `PGSQL`, `INFRA`, `ETCD` and `MINIO`.
PIG adds `VAULT`, `REDIS`, `KAFKA`, `MYSQL`, `JUICE`, `MONGO` and `APP` only when declared.
For example, `pg-meta-1` is instance 1 of the `pg-meta` cluster. A `-` means no instance name
could be determined. A `?` marks a conflict. Narrow terminals repeat `NODE` beside the remaining columns.

PostgreSQL primaries appear in orange and replicas in green. With `NO_COLOR=1` or redirected output,
the name includes the role, such as `pg-meta-1 (primary)`. Roles come from the static Inventory.
PIG does not run Ansible or contact hosts. Use [`pig sty check`](/sty/#sty-check) to check deployment readiness.

**Choosing what to inspect.** Pass one or more module names or cluster names.
PIG prints each selection in order, including repeats. An unknown name fails the whole command
with exit 2. The error identifies the argument by position.

An uppercase module name always selects the module. Otherwise PIG looks for the exact,
case-sensitive cluster name shown in the module view. If there is no match, it tries the
uppercase module name. `JUICEFS` is an alias for `JUICE`.

- `ETCD` lists every etcd cluster. `etcd` selects the cluster named `etcd` if present.
- If the Kafka clusters are named `kf-meta` and `kf-test`, `kafka` lists both. `kf-test` selects just one.
- `pgsql` selects a PostgreSQL cluster named `pgsql` when present. `PGSQL` always lists all PostgreSQL clusters.

If several modules declare the same name, a PostgreSQL cluster takes precedence. A service
cluster takes precedence over a matching `node_cluster`. For other conflicts, select one of
the uppercase modules listed in the error. An Ansible group name alone does not select a cluster.

**Module details.** Pass a column name such as `pig inv d MINIO`. The heading gives
the cluster and instance totals. Each cluster lists its instances, addresses and host overrides first.
The merged cluster settings follow, with related parameters on the same line where space permits.
An undeclared module returns zero clusters and zero instances.

PIG starts with the module's keys in `all.vars` and applies parent and child group `vars` in order.
Each override replaces the entire value, including a list or map. Host overrides stay on the instance
row. For example, if `all.vars` sets `pg_version: 17` and `pg_conf: oltp.yml`, a cluster that sets
`pg_version: 18` inherits the tuning profile. A custom port on one replica appears only on its row.

**PostgreSQL cluster details.** Selecting a cluster by name expands `pg_users` and `pg_databases`
in text output. The names appear in declaration order. Only the `name` field is shown, with
`<hidden>` for entries without a readable, safe name. For example, `pig inv de pg-sales` can show
the following cluster.

```text
pg-sales · 2 instances
├─ pg-sales-1  192.0.2.1  pg_seq=1  pg_role=primary
╰─ pg-sales-2  192.0.2.2  pg_seq=2  pg_role=replica  pg_port=5433
   pg_cluster=pg-sales
   pg_users=[writer, reader]  pg_databases=[sales, events]
   pg_version=18
   pg_conf=oltp.yml
```

PIG uses a built-in index of Pigsty CMDB parameter names and sections. For example, `patroni_port`,
`pgbouncer_enabled` and `pgbackrest_method` all belong to `PGSQL`. Undeclared defaults and
unrecognized global keys are omitted. PIG hides credentials, connection strings and unsupported
scalar values as `<hidden>`. Module views show collection sizes. Named clusters expand selected fields in text output.

| Module | What a named selection shows |
|:---|:---|
| `INFRA` | The `infra` cluster shows portal names, literal domains and service names. Proxy endpoints stay hidden. |
| `ETCD`, `VAULT` | The Raft majority required by the declared topology. `quorum 2/3` means two votes are needed from three voters. etcd learners are counted separately. |
| `MINIO` | Bucket names, data directory patterns and each account's policy. Access and secret keys stay hidden. |
| `KAFKA` | Topic names, declared partition counts and replication factors, and user names. |
| `MYSQL` | Database and user names. |
| `REDIS` | Instances by port and the names of masters monitored by Sentinel. |
| `JUICE` | Use a filesystem name such as `jfs` to see mounts, systemd units, ports and declared ownership and permissions. Metadata URLs and storage options stay hidden. |
| `NODE` | Hosts and HAProxy service names. |
| `APP`, `MONGO` | Members and displayable settings for the selected application or cluster. |
{.full-width}

Quorum describes the configuration. PIG does not check liveness or elections. An unresolved learner flag or conflicting member identities give `quorum ?`.

- `NODE` groups hosts by `node_cluster`, defaulting to `nodes`. A host appears once.
- `REDIS` uses `redis_cluster` and `redis_node` in the table. In detail, each port in `redis_instances` counts as an instance, such as `redis-ms-1-6379`.
- `JUICE` groups mounts by the filesystem names in `juice_instances`.

**Structured output.** With one module, `-o json` and `-o yaml` return `data.kind=pig.inventory.module/v1`.
One named cluster returns `pig.inventory.cluster/v1` with the same fields and just that cluster.
Both include `module`, `cluster_count`, `instance_count` and `clusters`. With several arguments,
PIG returns one `pig.inventory.selection/v1` document with the Inventory path and an ordered
`data.results` array. Each item has its own `kind`.

Membership includes source groups, host addresses, known PostgreSQL roles and variable names.
Variable values, derived labels, database names and user names stay out of structured output.

Without arguments, use `-o json` or `-o yaml` for the full `hosts` and `groups`, direct group membership, counts,
`draft` and `review` under `data.kind=pig.inventory.summary/v1`. PIG sets `draft` when there are no IPv4 hosts,
host keys cannot be resolved, or the file contains known sample addresses or credentials.
A lab address such as `10.10.10.10` can match this rule. Check `data.review` and edit the file with [`pig inv edit`](#inv-edit).

## inv info / list / show {#inv-status-list-show}

```bash
pig inv info                    # active path and source type
pig inv list                    # YAML paths and value types
pig inv list pg-meta --depth 1  # one level under the pg-meta group
pig inv show pg-meta            # the group's YAML, as written
```

`info` reports the selected source without executing it. Even a missing file can be reported successfully.
Check `data.source.exists` and `data.source.readable` in the `pig.inventory.status/v1` result.
For readable static YAML, `static_commands` lists `desc` and the other available operations.

`list` shows the structure (groups, hosts, keys, and whether each value is a string, number, list,
and so on). Its output includes group names, host names, and IP addresses.

`inv s` prints the original YAML, including passwords. Treat this output like the file itself.
`show -o json` and `show -o yaml` return an argument error before reading the file.
Use `inv d` to inspect instances with sensitive values hidden.

## Selectors {#selectors}

`list`, `show`, and `edit` accept an optional selector that addresses one fragment:

```bash
pig inv e                            # the whole Inventory
pig inv e vars                       # global parameters (all.vars)
pig inv e pg-meta                    # one cluster group
pig inv e pg-meta.vars.pg_databases  # a nested key
pig inv e 'pg-meta.hosts["10.10.10.10"]' # a key that contains dots, such as an IP
```

With shell completion enabled, try Tab after `pig inv edit vars.`. The suggestions for `list`, `show` and `edit` use unambiguous keys from local static YAML. Completion skips dynamic sources and omits scalar values.
Omit the selector to edit the entire file. An explicit `''` is an error.

## inv edit {#inv-edit}

Open the selected fragment in `$EDITOR`, then write it back into the file. The rest of the file,
including comments, key order, and formatting, stays as it was.

```bash
pig inv edit                            # the whole file
pig inv e pg-meta                       # one cluster
pig inv e vars --from vars.yml          # replace from a file, no editor
cat vars.yml | pig inv e vars --from -  # the same, from stdin
```

| Option | Description |
|:---|:---|
| `--from` | Replace the fragment with the content of a regular file, or stdin (`-`), instead of opening an editor |
{.full-width}

Before saving, PIG parses the complete file. If your edit does not parse, the original file is
kept and so is your temporary copy, so you can fix it and try again. If another process changed
the file while you were editing, PIG refuses to overwrite it. Strings that YAML would otherwise
reinterpret, such as `"1:30"`, `"010"`, or dates, keep their quotes.

At save time PIG takes a short lock and rechecks the file identity and contents before replacing it.
On conflict, reopen the latest file and merge your changes from the retained fragment at the reported path.
Treat that fragment as sensitive. Other editors may ignore the lock.

The atomic replacement belongs to the user who ran the command. Its mode is `0600` or the original owner's stricter permissions. Run `edit` as the account that runs Ansible, usually the Pigsty admin user, not
through `sudo`; otherwise the file ends up owned by root.

## inv validate {#inv-validate}

Check one complete static Inventory for YAML errors, Ansible group and host structure, and Pigsty declarations.
PIG requires a single document, unique keys, a valid `admin_ip`, and IPv4 host keys.
Diagnostics omit configuration values.

```bash
pig inv validate            # the active Inventory
pig inv v ./pigsty.yml      # a specific file
pig inv v --strict          # treat warnings as failures
pig inv v --ansible         # also parse it with ansible-inventory
pig inv v --strict -o json  # for CI
```

| Option | Description |
|:---|:---|
| `--strict` | Treat warnings as failures |
| `--ansible` | Also parse the file with `ansible-inventory` |
| `--timeout` | Time limit for `--ansible` (default `10s`) |
{.full-width}

With `--ansible`, a missing executable produces a warning. If Ansible runs but cannot parse the file, validation fails.
PIG reports opaque or templated settings as `UNVERIFIABLE`. Check them after rendering. Even `--strict` treats these findings as informational.

If the Inventory declares both PostgreSQL and etcd, a missing `infra` group produces an informational note.
Other inventories receive a warning. For a [slim installation](https://pigsty.io/docs/setup/slim/), run the `slim.yml` playbook explicitly.
Validation does not select a playbook.

Use a mapping for [`pg_parameters`](https://pigsty.io/docs/pgsql/param/#pg_parameters) in global, group or host variables.
Keys take the form `work_mem` or `cron.database_name`. File inclusion directives are invalid. A null map or value contributes no setting.
Write list settings as a single string, as in `shared_preload_libraries: 'citus, pg_stat_statements'`. The same scalar value rule applies to
`parameters` in `pg_users`, `pg_default_roles` and `pg_databases`. Use `pg_listen` for the PostgreSQL listener.

Set [`pg_ssl_groups`](https://pigsty.io/docs/pgsql/param/#pg_ssl_groups) in global or group variables.
When setting an explicit group list or preset for PostgreSQL 18+, omit `ssl_groups` and `ssl_ecdh_curve` from `pg_parameters`.
The `auto` and `default` modes allow an instance override.

Names in `pg_users` must match `^[a-z_][a-z0-9_@.-]{0,62}$`. User and database declarations accept `state: create` or `state: absent`.
Databases also accept `state: recreate`. PIG skips the missing password warning for users with `login: false` or `state: absent`.
PIG checks the database creation strategy, locale provider, and types of locale options. Verify support on the target PostgreSQL version separately.
In `pg_databases`, both `schemas` and `extensions` accept names or named mappings such as `{name: app, owner: dbuser_mimus}` for a schema
or `{name: vector, schema: public}` for an extension. The optional `state` accepts `create` or `absent`.

Reserve `root` for etcd administration. Choose other names for `pg_cluster` and `pg_shard`. If specified, `pg_group` must be a non-negative integer.
Use an empty string for the default `pg_etcd_password`. Null and whitespace are invalid. Service ports in `pg_services` range from 1 to 65535.

For PostgreSQL cluster members, a host can inherit `pg_cluster`, `pg_seq` and `pg_role` from its group, the nearest ancestor that declares the field, or `all.vars`. A host declaration takes precedence. The effective sequence must be unique within its cluster, so different clusters can each use `pg_seq: 1`. Use `ansible-inventory` to inspect the full set of effective host variables.

A complete inventory must have exactly one `primary` per `pg_cluster`, including members declared in different groups. A parent group may contain only child groups. Leaf groups still need hosts. PIG follows direct YAML aliases to plain string values for `pg_cluster` and `pg_role`. If an unresolved identity could supply the primary, PIG reports `UNVERIFIABLE` and leaves the zero-primary check open. Two known primaries always fail validation. Use the rendered inventory to check unresolved members.

### Deployment readiness {#inv-check}

Use [`pig sty check`](/sty/#sty-check) to check the controller and optionally the target hosts.
It includes the default checks from `pig inv validate`.

## inv diff {#inv-diff}

`pig inv diff FILE` (alias `pig inv df FILE`) compares the active Inventory with another file.
Use `-i` to select the first file explicitly. The output lists added, removed and changed
declarations by path and value type without printing the values.

```bash
pig inv diff other.yml
pig inv df -i current.yml other.yml -o json
```

Text output counts additions, removals and replacements. `0 changes` means the declarations compare equal.
Mapping keys retain their YAML types, including inside lists. Changing the integer key `6379` to the string key `"6379"` is visible.
Unquoted `no` and `false` resolve to the same boolean.

## inv cmdb (experimental) {#inv-cmdb}

Pigsty can keep its Inventory in PostgreSQL instead of `pigsty.yml`, using the `pigsty` and `pglog`
schemas defined in `files/cmdb.sql`, with `inventory.sh` as the Ansible inventory script.
`pig inv cmdb` moves the Inventory between the file and that database. The interface may change.

| Subcommand | What it does |
|:---|:---|
| `check [FILE]` / `ck` | Check the CMDB projection. Pass a file to compare its declarations with the CMDB |
| `init` | Apply `files/cmdb.sql`, replacing the `pigsty` and `pglog` schemas |
| `load` | Replace all declarations in the CMDB with the static Inventory, in one transaction |
| `dump` | Write the CMDB contents out as a static Inventory file |
| `enable` | Point `ansible.cfg` at `inventory.sh`, so Ansible reads from the CMDB |
| `disable` | Point `ansible.cfg` back at `pigsty.yml` |
{.full-width}

```bash
pig inv cmdb init --plan         # preview what init would replace
pig inv cmdb init                # create the schemas
pig inv cmdb load                # copy pigsty.yml into the CMDB
pig inv c ck ./pigsty.yml        # compare the CMDB with this file
pig inv cmdb enable              # switch Ansible to the CMDB
pig inv cmdb dump -f pigsty.yml  # export the CMDB back to a file
pig inv cmdb disable             # switch back to pigsty.yml
```

> [!WARNING]
> `init` replaces existing `pigsty` and `pglog` schemas without taking a backup, and `load`
> replaces every declaration row in the CMDB. Back up anything you need first. Both preview with
> `--plan`, ask for confirmation before replacing data, and require `--yes` in scripts; see [plans
> and confirmation](/cmd/#plan-and-confirm).

`check FILE` can exit 0 with differing declarations when the CMDB health checks pass. For equality, require both success and `data.equivalent == true` in JSON or YAML.
Plan commands preserve the selected project with `-H`. If you supplied `-d`, rerun your original command with the same target. PIG omits the connection from suggestions.

Command metadata classifies `dump` as an action because `dump FILE` writes a local file. A conflicting writer can prevent replacement even with `--force`.

`dump` keeps long plain strings on one YAML line. It parses the generated file and checks that the declaration matches the CMDB before writing it.

PIG reads the declarations back before committing a `load`. It checks each group’s
membership and the host keys in the dynamic inventory’s variable map. A failed check rolls back the
replacement. New databases support an inventory with only global variables and zero hosts. If an older
CMDB fails its first load or an empty group prevents Ansible from seeing other hosts, migrate the
`pigsty.inventory` view on that database. Use `files/migration/cmdb-inventory/README.md` from the matching Pigsty checkout to save the current view, apply the migration, and verify it with `pig inv cmdb check`. Running `cmdb init` on an existing CMDB replaces its schemas. Static YAML deployments need no migration. [Migration scripts and rollback procedure](https://github.com/pgsty/pigsty/tree/c9f6bbfd613112f7ac14c3f46c7315ce520b6fbb/files/migration/cmdb-inventory)

The database is selected with `-d, --database` (a database name, URI, or libpq connection string),
then the `METADB_URL` environment variable, then `service=meta`. `dump` will not overwrite a file
with different content unless you pass `-f, --force`. `enable` and `disable` accept `--plan`.

## Design records {#design-records}

- [Deployment scope and verification](/design/sty-deployment-flow/)
- [Lossless Pigsty Inventory](/design/lossless-inventory/)
- [Use the CMDB Pigsty Already Has](/design/existing-cmdb-boundary/)
