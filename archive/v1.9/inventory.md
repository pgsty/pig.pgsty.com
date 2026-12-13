---
title: "pig inventory"
description: "View, edit, and validate the Pigsty Inventory (pigsty.yml) without breaking its formatting or exposing its passwords"
weight: 155
icon: fas fa-list-check
categories: [Reference]
tags: [inventory, sty]
---

`pigsty.yml` declares every host, cluster, and parameter that Pigsty deploys, and it also holds
the passwords. Editing it by hand is easy to get wrong: a stray indent or a duplicate key can break
the next deployment, and printing the file to look at its structure prints every secret too.

`pig inventory` (alias `pig inv`) gives you safer tools for that file. It lists the topology
without values, edits one fragment while leaving the rest of the file, comments and formatting
included, as it was, validates the result against Pigsty's rules before you deploy, and compares two inventories without
showing their values. The experimental `cmdb` commands move the Inventory into and out of Pigsty's
PostgreSQL CMDB.

| Command | Alias | Purpose |
|:---|:---|:---|
| [`inv status`](#inv-status-list-show) | | Show which Inventory file is in use |
| [`inv list`](#inv-status-list-show) | `ls` | Show groups, hosts, and keys with their value types, not their values |
| [`inv show`](#inv-status-list-show) | | Print the YAML as is, passwords included |
| [`inv edit`](#inv-edit) | `e` | Edit the whole file or one fragment in `$EDITOR` |
| [`inv validate`](#inv-validate) | `v` | Check the file against Pigsty's rules |
| [`inv check`](#inv-check) | `ck` | Check that the controller, and optionally the targets, are ready to deploy |
| [`inv diff`](#inv-diff) | | Compare declarations with another Inventory, without values |
| [`inv cmdb`](#inv-cmdb) | | Exchange the Inventory with the PostgreSQL CMDB (experimental) |
{.full-width}

## Quick start {#quick-start}

```bash
pig inv status               # which file is active?
pig inv list --depth 2       # what clusters and hosts does it declare?
pig inv edit pg-meta         # edit only the pg-meta cluster
pig inv validate             # check it before deploying
pig inv check -p ssh --sudo  # can the controller reach the hosts and use sudo?
```

Use `list` or `status` for a value-free result. `show` writes raw YAML, `edit` needs `--from` for structured output, and a structured `cmdb dump` needs a destination file.

## Source selection {#source-selection}

`pig inventory status` reports the first configured source in this order. Use an absolute path with `-i` when switching between Pigsty directories.

| Priority | Source | Base for a relative path |
|:---|:---|:---|
| 1 | `-i, --inventory PATH` | Invoking directory |
| 2 | `PIGSTY_INVENTORY` | Invoking directory |
| 3 | `inventory` in `~/.pig/config.yml` | Pigsty directory |
| 4 | `[defaults] inventory` in `ansible.cfg` | Directory containing `ansible.cfg` |
| 5 | `pigsty.yml` | Pigsty directory |

Set the Pigsty directory with `-H, --home`. Otherwise PIG checks the configured `home`, then `~/pigsty`, for `ansible.cfg`. An invalid selected source is reported at its own priority. `status` classifies missing, static and dynamic sources without running an inventory script.

Use absolute paths for configured sources. `sty deploy` checks a file but runs Ansible without `-i`. `do` passes an explicitly supplied `-i`. Before deploying or operating, check Ansible's own inventory selection in Pigsty home.

## inv status / list / show {#inv-status-list-show}

```bash
pig inv status                  # active path and source type
pig inv list                    # whole topology with value types
pig inv list pg-meta --depth 1  # one cluster, one level deep
pig inv show pg-meta            # the cluster's YAML, as written
```

`status` reports the selected path and how it was chosen. It never executes a dynamic inventory.
`list` shows the structure (groups, hosts, keys, and whether each value is a string, number, list,
and so on) and is safe to paste into a ticket or a chat with an agent.

`show` prints the YAML exactly as written, including passwords. Treat its output like the file
itself, and do not paste it into logs. `-o json` does not change this output.

## Selectors {#selectors}

`list`, `show`, and `edit` accept an optional selector that addresses one fragment:

```bash
pig inv e                            # the whole Inventory
pig inv e vars                       # global parameters (all.vars)
pig inv e pg-meta                    # one cluster group
pig inv e pg-meta.vars.pg_databases  # a nested key
pig inv e 'pg-meta.hosts["10.10.10.10"]' # a key that contains dots, such as an IP
```

## inv edit {#inv-edit}

Open the selected fragment in `$VISUAL / $EDITOR`, then write it back into the file. The rest of the file,
including comments, key order, and formatting, stays as it was.

```bash
pig inv edit                            # the whole file
pig inv e pg-meta                       # one cluster
pig inv e vars --from vars.yml          # replace from a file, no editor
cat vars.yml | pig inv e vars --from -  # the same, from stdin
```

With `--from FILE` or `--from -`, PIG applies a replacement fragment without launching an editor. Interactive editing uses `VISUAL`, then `EDITOR`. PIG validates the candidate before replacing the file and checks the original revision again on save. On an invalid edit or a conflict it reports the retained private temporary copy. A successful change removes group and other permissions and keeps stricter owner permissions, commonly producing `0600`. Run the edit as the Ansible account so that account owns the result.

## inv validate {#inv-validate}

Check one complete static Inventory against Pigsty's rules: valid YAML with a single document and
no duplicate keys, Ansible's group and host conventions, and Pigsty requirements such as `admin_ip`,
an `infra` group, and IPv4 host keys. Error messages never print configuration values.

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

Validation checks declarations only. It does not compute the effective variables Ansible would
apply to each host.

Use plain role names in `pg_users[].roles` when validating this edition. Keep the source file and verify ambiguous YAML scalars after export if another YAML reader will consume them.

## inv check {#inv-check}

Validation tells you whether the file is right; `check` tells you whether the environment is ready
to use it. By default it runs only local checks: Inventory validation, the Pigsty directory layout,
and the required tools on the controller. Profiles add more:

```bash
pig inv check                   # local checks only
pig inv ck -p ansible           # also parse with ansible-inventory
pig inv ck -p network           # also probe network reachability of the hosts
pig inv ck -p ssh --user admin  # also try an SSH login to each host
pig inv ck -p ssh --sudo        # SSH, plus sudo -n true on each host
```

| Option | Short | Description |
|:---|:---|:---|
| `--profile` | `-p` | Extra checks: `ansible`, `network`, `ssh`; combine with commas |
| `--user` | | SSH user (default: the user running the command) |
| `--port` | | SSH or TCP port to probe (default `22`) |
| `--sudo` | | With `ssh`, also run `sudo -n true` |
{.full-width}

The SSH probe runs only `true` (and `sudo -n true` with `--sudo`) on each host. Failed logins still
appear in the target's authentication logs and count toward lockout limits. `--user` and `--port`
are taken from the command line only; they are not read from `ansible_user` or `ansible_port` in the
Inventory.

## inv diff {#inv-diff}

Compare the active Inventory with another file. The output lists declarations that were added,
removed, or changed, by path and value type, without printing any values, so you can review a
change before you replace the file.

```bash
pig inv diff other.yml
pig inv diff other.yml -o json
```

## inv cmdb (experimental) {#inv-cmdb}

A Pigsty deployment can serve its Ansible inventory from PostgreSQL. The experimental `pig inv cmdb` commands use the existing `pigsty` and `pglog` schemas defined by `files/cmdb.sql` in Pigsty home. Use a PostgreSQL account with the rights needed for the chosen action. Reading the projections, replacing declaration rows and creating or replacing schemas need different database privileges.

Set `-d, --database` to a database name, URI or libpq connection string. Without it PIG tries `METADB_URL`, then `service=meta`. Keep credentials in the account's PostgreSQL connection configuration. The generated `inventory.sh` must be usable by the Ansible account.

### Initialize and load the CMDB {#cmdb-init-load}

```bash
pig inv cmdb init --plan  # inspect the database and SQL replacement scope
pig inv cmdb init         # initialize the reviewed database
```

For a newly initialized, empty CMDB, first seed its host declarations. With zero hosts the dynamic inventory is NULL. Both native load and its plan fail with `CMDB_INVENTORY_FAILED`, even with `--yes`. From Pigsty home use the matching distribution’s `bin/inventory_load`, which requires PyYAML and psycopg2. It replaces declarations without PIG’s confirmation, so verify that the target really is empty first. Replace `service=meta` with the same database used for init.

```bash
cd ~/pigsty                                         # use the directory containing bin/inventory_load
bin/inventory_load -p pigsty.yml -d 'service=meta'  # first import, empty CMDB only
pig inv cmdb check ./pigsty.yml                     # verify the projections and compare declarations
```

For subsequent edits to an existing populated CMDB, use native load. Review the plan against the intended database before applying it.

```bash
pig inv cmdb load ./pigsty.yml --plan  # validate and compare a changed Inventory
pig inv cmdb load ./pigsty.yml --yes   # apply the reviewed replacement
```

> [!WARNING]
> `init` replaces existing `pigsty` and `pglog` schemas. Back them up first. A fresh database with neither schema needs no confirmation. `load` replaces all declaration rows in a transaction if the source differs. An equivalent load makes no change. In interactive text mode PIG asks before a replacement. For unattended changes, review `--plan` and run the command separately with `--yes`.

`load` without a file uses the active static YAML source. When a dynamic source is active, give the static file explicitly. `--strict` makes validation warnings fail the load. `--plan` and `--yes` are mutually exclusive on both `init` and `load`.

### Check, export and switch the active source {#cmdb-check-dump-switch}

```bash
pig inv cmdb check                   # check the database objects and inventory projections
pig inv cmdb check ./pigsty.yml      # also compare the declarations in this file
pig inv cmdb enable --plan           # preview the switch to inventory.sh
pig inv cmdb enable                  # switch Ansible to the database-backed script
pig inv cmdb dump ./cmdb-export.yml  # export a separate static YAML file
pig inv cmdb disable --plan          # preview the return to pigsty.yml
pig inv cmdb disable                 # point ansible.cfg back at pigsty.yml
```

Without a file, `check` inspects CMDB health. With a file, it also reports declaration equivalence or a difference warning. `dump` writes reconstructed YAML, including secrets. With no destination it writes raw YAML to stdout in text mode. JSON/YAML result mode requires a destination. `-f, --force` requires a file and permits overwriting different contents. Database export recovers declarations. Keep the original YAML for its comments and formatting.

`enable` checks the CMDB and installs or updates the managed `inventory.sh` before changing the single `[defaults] inventory` directive in `ansible.cfg`. It refuses a user-owned custom directive or an unrecognized existing script. `disable` requires an owner-controlled static `pigsty.yml` and points Ansible back to it. To carry CMDB changes back, review the export and update that file before disabling. Neither switch copies declarations.

## Design records {#design-records}

- [Lossless Pigsty Inventory](/design/lossless-inventory/)
- [Use the CMDB Pigsty Already Has](/design/existing-cmdb-boundary/)

---

[PIG v1.9.0](https://github.com/pgsty/pig/tree/9eb5488847ea34827a74c9f8bb7b2dd3778f5190) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/c2d435e7568a20f80bb02bad9d8c3ac99c8a428e/content/inventory.md)

Static Inventory editing, export and CMDB confirmation checked against this release.
