---
title: "pig"
description: "Command map, global options, and the conventions every pig command shares: database user, plans and confirmation, and output for scripts and agents"
weight: 100
icon: fas fa-terminal
categories: [Reference]
tags: [cli]
---

`pig` has three groups of commands: package management, PostgreSQL operations on the local host,
and Pigsty administration. This page maps them, then describes the rules they all follow: which
user runs PostgreSQL tools, how dangerous operations are previewed and confirmed, and how scripts
and agents read results. Commands without a page of their own, such as `pig install` and
`pig context`, are documented here too.

`pig help COMMAND` and `pig COMMAND --help` show the options of the binary you have installed.

## Commands {#commands}

| Group | Command | Use it to |
|:---|:---|:---|
| Packages | [`pig repo`](/repo/) | Add the PGDG and Pigsty repositories, or build an offline repository |
| | [`pig ext`](/ext/) | Search the extension catalog; install, update, and remove extension packages |
| | [`pig install`](#pig-install) | Install packages by alias (`pg18`, `vector`) or by native name |
| | [`pig build`](/build/) | Build extension RPM/DEB packages from source |
| PostgreSQL host | [`pig pg`](/pg/) | Initialize, start, stop, connect to, and maintain a local instance |
| | [`pig pt`](/pt/) | Run patronictl for a Patroni cluster, plus local service and log helpers |
| | [`pig pb`](/pb/) | Create, inspect, and expire pgBackRest backups |
| | [`pig pitr`](/pitr/) | Restore an instance to a point in time, stopping and starting services for you |
| | [`pig pe`](/pe/) | Read pg_exporter metrics and reload its configuration |
| Pigsty | [`pig sty`](/sty/) | Install Pigsty, generate its configuration, deploy, manage Grafana dashboards |
| | [`pig inventory`](/inventory/) | View, edit, and validate the Pigsty inventory without breaking it |
| | [`pig do`](/do/) | Run Pigsty administration playbooks: add clusters, databases, users |
| Helpers | [`pig status`](#helper-commands) | Show the OS, PostgreSQL installations, and repository reachability |
| | [`pig context`](#pig-context) | Print a one-shot snapshot of the host for troubleshooting or an agent |
| | [`pig update`](#helper-commands), [`pig version`](#helper-commands) | Upgrade pig; print its version |
{.full-width .wide .expand}

## Global options {#global-options}

| Option | Purpose |
|:---|:---|
| `-o, --output FORMAT` | `text` (default), `json`, `yaml`, or `json-pretty`; see [scripts and agents](#automation) |
| `-H, --home PATH` | Pigsty installation directory, used by `sty`, `inventory`, and `do` |
| `-i, --inventory PATH` | Pigsty inventory file; see [source selection](/inventory/#source-selection) |
| `--log-level LEVEL` | `debug`, `info` (default), `warn`, `error`, `fatal`, or `panic` |
| `--log-path PATH` | Write logs to a file instead of the terminal |
| `--debug` | Shorthand for debug logging |
| `-h, --help` | Show help; with `-o json`, print a machine-readable command tree |
{.full-width}

## Running as the database user {#run-as-dbsu}

PostgreSQL tools must run as the operating-system user that owns the data directory, the
database superuser or *dbsu*. `pig pg`, `pig pb`, `pig pitr`, and `pig pt` make the switch for
you, so you can run them from your own account or from root:

- The dbsu is `--dbsu NAME` if given, then `$PIG_DBSU`, then `postgres`.
- If you already are that user, the tool runs directly. From root, PIG uses `su`; from any other
  account, `sudo -H -u postgres`, which needs matching sudo rights.
- Relative paths you pass, such as `-D ./data` or `-f script.sql`, are resolved from your current
  directory before the switch.
- Service commands (`pig pg svc`, `pig pt svc`) and package commands need root or sudo.

## Plans and confirmation {#plan-and-confirm}

Commands that can lose data or interrupt service, such as `pig pitr`, `pig pb restore`,
`pig pg init --force`, and `pig pg promote`, follow one pattern:

```bash
pig pitr -t "2026-11-27 09:30:00+08" --plan  # show the plan only
pig pitr -t "2026-11-27 09:30:00+08"         # show it, then ask y/N
pig pitr -t "2026-11-27 09:30:00+08" --yes   # no prompt (scripts)
```

- `--plan` checks preconditions and prints the actions, affected resources, and risks without
  executing anything. The plan describes the same command that would run.
- In a terminal, PIG prints a warning and waits for `y` or `yes`. Anything else, or a closed
  stdin as under cron, cancels the operation.
- With `-o json` or `-o yaml`, PIG never prompts. Without `--yes`, the command stops before
  changing anything and exits with status `7`; the result's `next_actions` holds the exact
  command to rerun with `--yes`.

Each command page marks which subcommands require confirmation.

## Scripts and agents {#automation}

### Structured output {#structured-output}

With `-o json` or `-o yaml`, a command prints exactly one result object on stdout. Progress,
warnings, and output from wrapped tools go to stderr, so stdout can go straight into `jq`:

```bash
pig ext info vector -o json | jq '.data'
```

```json
{
  "api": 1,
  "success": true,
  "code": 0,
  "message": "...",
  "data": {},
  "next_actions": [{"command": "...", "reason": "...", "required": false}]
}
```

`data` is specific to each command. `detail` explains a failure. `next_actions` lists follow-up
commands, such as verification steps after a restore.

Structured mode is also non-interactive: PIG asks no questions and calls `sudo -n`, which fails
instead of waiting for a password. Set `PIG_NON_INTERACTIVE=1` to get the same sudo behavior in
text mode.

A few commands keep their native output, because PIG does not own it:

- patronictl commands forwarded by `pig pt` (use their own `--format json`);
- `pig inventory show`, which prints the inventory YAML verbatim, secrets included;
- following logs (`log tail`, `log -f`). Log snapshots such as `pig pg log -o json` print JSON Lines.

### Exit status {#exit-status}

| Exit | Meaning | Typical response |
|:---|:---|:---|
| `0` | Success | |
| `1` | Operation failed | Read `detail` and the tool's log |
| `2` | Invalid arguments | Fix the command; do not retry it unchanged |
| `3` | Permission denied | Run with root or sudo, or as the right user |
| `4` | Missing dependency | Install the required tool or package |
| `5` | Network error | Check connectivity or switch mirrors |
| `6` | Resource not found | Check the name, path, or backup label |
| `7` | Confirmation required | Review the plan, then rerun with `--yes` |
| `8` | Configuration error | Fix the configuration file |
| `9` | Wrong state | For example, the instance is running when it must be stopped |
{.full-width}

The result's `code` is a six-digit status code. Its middle two digits are the category above.

### Discover commands {#discover-commands}

`pig -o json --help` prints the whole command tree, and `pig COMMAND -o json --help` one command,
with its flags, examples, and a schema of its side effects:

```bash
pig pitr -o json --help | jq '.schema'
```

```json
{"name": "pig pitr", "type": "action", "risk": "critical", "confirm": "required", "os_user": "root", "idempotent": false}
```

| Field | Values |
|:---|:---|
| `type` | `query` reads state; `action` changes it |
| `risk` | `safe`, `low`, `medium`, `high`, or `critical` (may lose data) |
| `confirm` | `none`, `recommended`, or `required` (needs `--yes` in structured mode) |
| `os_user` | `current`, `root`, or `dbsu` |
| `idempotent` | Whether running the command twice is safe |
{.full-width}

An agent can read the tree once, use `query` commands freely, and run `--plan` before supported
mutating commands whose `confirm` is not `none`.

## pig install {#pig-install}

Install packages with the system package manager, translating PostgreSQL aliases on the way.
`pig install` accepts the same extension names and package-group aliases as
[`pig ext add`](/ext/#ext-add) and passes any other name to `dnf` or `apt-get` unchanged, so one
command can mix PostgreSQL and ordinary packages:

```bash
pig install pg18 vector nginx  # PostgreSQL 18, pgvector for PG 18, and nginx
pig install pg_duckdb -v 17    # translate for PostgreSQL 17
pig install pg18 --plan        # print the translated package names, install nothing
pig install vector=VERSION -y  # a version available in the repository; no prompt
pig install postgresql18 -n    # -n: no translation, use the name as is
```

| Option | Description |
|:---|:---|
| `-v, --version` | PostgreSQL major version for translation; default is the detected installation |
| `-p, --path` | Select a PostgreSQL installation by its `pg_config` path |
| `-n, --no-translation` | Skip alias and `$v` translation while keeping each operand intact (still trims surrounding whitespace and parses `=VERSION`) |
| `--plan` | Print the package-manager command without running it or writing `~/.pig/config.yml` |
| `-y, --yes` | Answer yes to the package manager |
{.full-width}

Pigsty module aliases such as `node` and `infra` expand to the package lists Pigsty installs on
those hosts.

When you save an install plan, its `command` keeps the `-v`, `-p`, `-n`, and `-y` options you
supplied. The install action shows the native package-manager arguments for that request.
Both execution and `--plan` check the requested package name and the expanded native operands.
A leading `-` is invalid. On Debian, a trailing `-` on the package name would request removal
and is rejected. A version prefix can end in `-`. For example, `bash=5.2.15-` is passed to APT
as the single argument `bash=5.2.15-*`. With `-n`, each operand retains its boundaries and `$v`
stays literal.

## pig context {#pig-context}

Print a snapshot of the host in one call: OS and kernel, PostgreSQL instances with version, port,
and role, the Patroni cluster, pgBackRest backups, and installed extensions. Modules that are not
present are skipped. Run it first when you, or an agent, start working on an unfamiliar node.

```bash
pig context                      # text summary
pig context -o json              # one JSON object for an agent
pig context -m postgres,patroni  # only these modules (host is included by default)
pig context -m postgres,!host    # exclude a module with !
```

Modules: `host`, `postgres`, `patroni`, `pgbackrest`, `extensions`.

Select `postgres` or `extensions` to inspect PostgreSQL installations. For OS and kernel information alone, `pig context -m host` skips PostgreSQL discovery.

## pig license {#license}

Manage Pigsty commercial licenses. `status` and `verify` check an installed or supplied license;
`add` writes one into the Pigsty configuration. `issue` signs a new license with the issuer's
signing key. Its output, in every format, is the license token itself: store it as a credential.

```bash
pig license status
pig license verify ./license.jwt
```

## Helper commands {#helper-commands}

```bash
pig status            # OS, arch, PostgreSQL installs, repo reachability
pig version           # pig version and build information
pig update            # upgrade via the system package manager
pig update -v {{< param version >}}  # install a specific version
pig update -m         # download from the pigsty.cc mirror
```

`pig update` works on Linux hosts where pig was installed as an RPM or DEB. For a release archive
or macOS, replace the binary as described in [Installation](/install/#update).

## Configuration files {#configuration-files}

PIG keeps its state in `~/.pig/`:

| File | Content |
|:---|:---|
| `config.yml` | Optional defaults such as `inventory` and `home`; `PIGSTY_INVENTORY` and `PIGSTY_HOME` override them |
| `extension.csv` | Extension catalog downloaded by `pig ext reload`; used instead of the embedded copy |
| `repo.yml` | Repository catalog downloaded by `pig repo reload`; used instead of the embedded copy |
{.full-width}

A syntax error in `config.yml` stops every command that reads configuration. Fix or remove the file.

## Cheat sheet {#cheat-sheet}

The most common commands of each family. Follow the links for details.

### pig repo {#pig-repo}

```bash
pig repo add pgsql -u  # add PGDG + Pigsty PostgreSQL repositories, refresh cache
pig repo set           # back up and replace all repositories with node+infra+pgsql
pig repo list          # modules available on this OS
```

### pig ext {#pig-ext}

```bash
pig ext list duck            # search the catalog
pig ext info pg_duckdb       # setup requirements: preload, dependencies
pig ext avail pg_duckdb      # which OS / arch / PG combinations have packages
pig ext add pg_duckdb -v 18  # install the package for PostgreSQL 18
pig ext status               # extensions installed for the detected PostgreSQL
```

### pig build {#pig-build}

```bash
pig build tool               # install compilers and PostgreSQL development packages
pig build spec               # fetch build recipes
pig build pkg citus --pg 18  # fetch source, install deps, build package
```

### pig pg {#pig-pg}

```bash
pig pg status            # state of the instance in /pg/data
pig pg psql mydb         # connect as the database superuser
pig pg restart           # restart with pg_ctl
pig pg fork dev --start  # copy the instance for testing and start it on a free port
```

### pig pt {#pig-pt}

```bash
pig pt list pg-meta             # cluster members (native patronictl)
pig pt switchover pg-meta       # planned switchover (native patronictl)
pig pt set max_connections=200  # change a parameter through Patroni
```

### pig pb {#pig-pb}

```bash
pig pb info           # backups and WAL archive range
pig pb backup full    # take a full backup
pig pb expire --plan  # preview retention cleanup
```

### pig pitr {#pig-pitr}

```bash
pig pitr -t "2026-11-27 09:30:00+08" --plan  # preview a point-in-time restore
pig pitr -d                                  # restore to the latest available WAL
```

### pig pe {#pig-pe}

```bash
pig pe get     # pg_* metrics from the local exporter
pig pe reload  # reload exporter configuration
```

### pig sty {#pig-sty}

```bash
pig sty init     # download Pigsty to ~/pigsty
pig sty boot     # install Ansible and prepare the controller
pig sty conf -g  # generate pigsty.yml with random passwords
pig sty deploy   # run the deployment playbook
```

### pig inventory {#pig-inventory}

```bash
pig inventory list          # topology and value types, no secrets
pig inventory edit pg-meta  # edit one cluster in $EDITOR, keep the rest intact
pig inventory validate      # check the whole file before deploying
```

### pig do {#pig-do}

```bash
pig do pgsql-add pg-test              # create the cluster declared in the inventory
pig do pgsql-db pg-meta app           # create or update a declared database
pig do pgsql-user pg-meta dbuser_app  # create or update a declared user
```

## Design records {#design-records}

- [From Human-Friendly to Agent-Native](/design/agent-native-cli/): why results, plans, and
  context snapshots look the way they do.
- [PIG's Operations CLI Safety Contract](/design/ops-cli-safety/): the confirmation and planning
  rules for dangerous operations.
- [Why PIG Keeps the Cobra Command Layer Flat](/design/flat-cobra-command-layer/)
