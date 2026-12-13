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
| Pigsty module admin | [`pig pgsql`, `node`, `infra`, `etcd`, `redis`](/ops/) | Select module targets, observe state, preview and apply changes |
| Helpers | [`pig status`](#helper-commands) | Show the OS, PostgreSQL installations, and connectivity to Pigsty download mirrors |
| | [`pig context`](#pig-context) | Print a one-shot snapshot of the host for troubleshooting or an agent |
| | [`pig update`](#helper-commands), [`pig version`](#helper-commands) | Upgrade pig; print its version |
{.full-width .wide .expand}

## Global options {#global-options}

| Option | Purpose |
|:---|:---|
| `-o, --output FORMAT` | `text` (default), `json`, `yaml`, or `json-pretty`; see [scripts and agents](#automation) |
| `-H, --home PATH` | Select the Pigsty project directory. On `sty init` and `sty setup`, `-p` also selects this directory. The two flags must agree |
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

`pig pitr`, `pig pb restore`, and `pig pg promote` support both `--plan` and explicit confirmation.
For an in-place recovery into an existing data directory, pass the same pgBackRest options to
the preview and to the restore:

```bash
pig pitr -t "2026-11-27 09:30:00+08" --plan -- --delta  # preview
pig pitr -t "2026-11-27 09:30:00+08" -- --delta         # confirm interactively
pig pitr -t "2026-11-27 09:30:00+08" --yes -- --delta   # confirm in a script
```

- `--plan` shows the intended actions. Check the reported preconditions. Some checks run only
  when the operation executes.
- For these three commands, PIG waits for `y` or `yes` in text mode. Any other answer or a closed
  stdin cancels the operation.
- In JSON or YAML mode, these commands exit with status `7` when execution needs confirmation
  and `--yes` is missing. Read `next_actions`. If sensitive arguments were withheld, rerun your original
  invocation with `--yes`.

Preview flags are command-specific. [`pig pg init --force`](/pg/#pg-init) requires confirmation
when overwriting an existing data directory and has no `--plan` flag.
[`pig sty grafana clean`](/sty/#sty-grafana) previews dashboard removal with `--dry-run`.

Pigsty commands use the following confirmation rules. You cannot combine `--plan` and `--yes`.

| Operation | Preview | Unattended execution |
|:---|:---|:---|
| [`sty setup`](/sty/#sty-setup) | `--plan` | `--yes` confirms project and controller changes |
| [`sty conf`](/sty/#sty-conf) | Write a different file with `-O`, then run `inv diff` | Replacing an existing file requires `--force` |
| [`sty deploy`](/sty/#sty-deploy) | `--plan` | Omit `--plan` to execute immediately. No `--yes` option |
| [Four `do` removals](/do/#removal-confirmation) | `--plan` | `--yes` confirms removal |

## Scripts and agents {#automation}

### Structured output {#structured-output}

PIG writes a single JSON or YAML value to stdout. Diagnostics go to stderr. Some command results include captured output from an underlying tool in `data`. For example, this query selects four fields from an extension result.

```bash
pig ext info vector -o json | jq '{api, success, code, extension: .data.name}'
```

```json
{"api": 1, "success": true, "code": 0, "extension": "vector"}
```

Ordinary results include `success`, `code`, and `message`. `data` is specific to the command. Failures may include `detail`, and `next_actions` may list follow-up commands. A successful `pig pitr -d --plan -o json` returns a plan with `command` and `actions` at the top level.

Structured mode is also non-interactive: PIG asks no questions and calls `sudo -n`, which fails
instead of waiting for a password. Set `PIG_NON_INTERACTIVE=1` to get the same sudo behavior in
text mode.

Check the output mode when scripting these commands:

- Forwarded `pig pt` commands accept patronictl's own output options, such as `pig pt list --format json`. PIG structured modes are rejected.
- `pig inventory show` prints raw YAML, including secrets, in text mode. A structured request returns an error before reading the file.
- For `pg`, `pb`, and `pt`, `log` and `log show` accept text or `-o json` for JSON Lines, one record per line. Using `-o json-pretty` or `-o yaml` exits 2. Following logs with `log tail` or `log -f` requires text mode.
- [`pig pb info --raw`](/pb/#pb-info) prints pgBackRest's native text or JSON directly.

### Exit status {#exit-status}

A command group such as `pig ext` shows help and exits 0 when run on its own. An unknown
subcommand such as `pig ext typo` exits 2, as do mutually exclusive flags and a nonpositive
line count for a log snapshot.

| Exit | Meaning | Typical response |
|:---|:---|:---|
| `0` | Success | |
| `1` | Operation failed | Read `detail` and the tool's log |
| `2` | Invalid arguments | Fix the command; do not retry it unchanged |
| `3` | Permission denied | Run with root or sudo, or as the right user |
| `4` | Missing dependency | Install the required tool or package |
| `5` | Network error | Check connectivity or switch mirrors |
| `6` | Resource not found | Check the name, path, or backup label |
| `7` | Confirmation required | Review the scope and use the [confirmation option for the command](#plan-and-confirm) |
| `8` | Configuration error | Fix the configuration file |
| `9` | Wrong state | For example, the instance is running when it must be stopped |
{.full-width}

Check each deployment step separately. A successful `sty setup` also needs `data.local_ready=true` before deployment.
A draft returns `8` from [`sty check`](/sty/#sty-check). [`sty status`](/sty/#sty-status) (alias `sty verify`) accepts sample addresses and credentials.
An empty host list or unresolved host keys still return `8`.
`sty status` returns `1` for failed checks and `9` for incomplete results without failures or no applicable checks.
A complete zero-host recap returns `1` from `sty deploy`. Post-deployment checks appear under `data.services` and leave the deployment exit code unchanged.

On success, `code` is `0`. A PIG error uses six digits (`MMCCNN`). The middle pair identifies
the error category. For example, `100101` denotes an argument error (category `01`) and maps to
process exit status `2`. An unsupported output format such as `-o xml` exits 1 before a structured result is available. Forwarded patronictl commands return patronictl's exit status.

A failure to initialize PIG's own configuration returns `990701` and exits 8, including for [module commands](/ops/).
In text mode, [instance control](/pg/#service-control-commands) and [physical backups](/pb/#pb-backup) pass through the native tool's exit status once invoked.
Structured results may require additional verification. When `pb backup` returns `140802`, check `data.backup_completed` before retrying.

### Discover commands {#discover-commands}

`pig -o json --help` prints the visible PIG command tree, and `pig COMMAND -o json --help` one command,
with its flags, examples, and a schema of its side effects:

```bash
pig pitr -o json --help | jq '.schema | {name, type, risk, confirm, os_user, idempotent}'
```

```json
{"name": "pig pitr", "type": "action", "risk": "critical", "confirm": "required", "os_user": "root", "idempotent": false}
```

JSON and YAML help mark repeatable operands with `args[].variadic`. An operand marked `after_dash: true` follows a literal `--`, as in `pig pb restore -d -- --delta`. The `required_unless` field names the flag that replaces a positional requirement, as in `pig pg fork --list`.

| Field | Values |
|:---|:---|
| `type` | `query` reads state; `action` changes it |
| `risk` | `safe`, `low`, `medium`, `high`, or `critical` (may lose data) |
| `confirm` | `none`, `recommended`, or `required`. Check the command's flags for how to confirm execution. |
| `os_user` | `current`, `root`, or `dbsu` |
| `idempotent` | Whether repeating the operation has the same effect on state |
{.full-width}

Use the schema to select commands, then check the command's flags for the available preview.

## pig install {#pig-install}

Install packages with the system package manager, translating PostgreSQL aliases on the way.
`pig install` accepts the same extension names and package-group aliases as
[`pig ext add`](/ext/#ext-add) and passes any other name to `dnf` or `apt-get` unchanged, so one
command can mix PostgreSQL and ordinary packages:

```bash
pig install -v 18 pg18 vector nginx  # PostgreSQL 18, pgvector for PG 18, and nginx
pig install pg_duckdb -v 17    # translate for PostgreSQL 17
pig install pg18 --plan        # print the translated package names, install nothing
pig install mimus mimus-extra   # Mimus 19, contrib, and all 17 Mimus extension packages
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

An install plan exits with an error when the platform has no supported package manager.

When you save an install plan, its `command` keeps the `-v`, `-p`, `-n`, and `-y` options you
supplied. The install action shows the native package-manager arguments for that request.
Both execution and `--plan` check the requested package name and the expanded native operands.
A leading `-` is invalid. On Debian, a trailing `-` on the package name would request removal
and is rejected. A version prefix can end in `-`. For example, `bash=5.2.15-` is passed to APT
as the single argument `bash=5.2.15-*`. With `-n`, each operand retains its boundaries and `$v`
stays literal.

If PIG recognizes a target but cannot translate it to a package name for the selected OS and major, the whole request exits 6. For example, on EL 8 or Debian 11, `pig install -v 19 pg19-server htop` reports the unavailable target before invoking the package manager, in both plan and execution modes. When a name resolves, `--plan` shows the package that APT or DNF will request. Use `pig ext avail NAME` to check the catalog snapshot. The enabled repositories determine what can actually be installed.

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
pig status            # OS, arch, PostgreSQL installs, Pigsty mirror connectivity
pig version           # pig version and build information
pig update            # download, verify, and install the latest PIG package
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
| `extension.csv` | Custom extension catalog, with [upgrade handling for the v1.11.0 default cache](/ext/#ext-reload) |
| `repo.yml` | Repository catalog downloaded by `pig repo reload`; used instead of the embedded copy |
{.full-width}

`PIGSTY_CONFIG` selects an additional configuration file whose name must end in `.yml`. Its keys override matching keys in `~/.pig/config.yml`. `pig license add` writes to the user's `~/.pig/config.yml`. A command that needs configuration exits 8 if its configuration file cannot be loaded.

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
pig pitr -s pg-meta -r 1 -t "2026-11-27 09:30:00+08" --plan -- --delta
pig pitr -s pg-meta -r 1 -t "2026-11-27 09:30:00+08" -- --delta
```

### pig pe {#pig-pe}

```bash
pig pe get     # pg_* metrics from the local exporter
pig pe reload  # reload exporter configuration
```

### pig sty {#pig-sty}

```bash
pig sty template meta  # inspect address slots and PG versions
pig sty setup          # prepare the default single-node project
pig inv desc           # review declared hosts
pig sty check          # validate the Inventory and controller
pig sty deploy --plan  # preview the playbook and targets
pig sty deploy         # start deployment immediately
pig sty status         # recheck services from the controller
```

### pig inventory {#pig-inventory}

```bash
pig inventory info          # identify the selected Inventory source
pig inv d PGSQL             # inspect PostgreSQL clusters
pig inv de pg-meta          # describe the named cluster
pig inventory list          # YAML paths and value types
pig inventory edit pg-meta  # edit one cluster in $EDITOR, keep the rest intact
pig inventory validate      # check the whole file before deploying
pig inv df candidate.yml    # compare declarations with a candidate
```

### pig do {#pig-do}

```bash
pig do pgsql-add pg-test              # create the cluster declared in the inventory
pig do pgsql-db pg-meta app           # create or update a declared database
pig do pgsql-user pg-meta dbuser_app  # create or update a declared user
pig do pgsql-rm pg-test --plan        # preview removal only
```

## Design records {#design-records}

- [From Human-Friendly to Agent-Native](/design/agent-native-cli/): why results, plans, and
  context snapshots look the way they do.
- [PIG's Operations CLI Safety Contract](/design/ops-cli-safety/): the confirmation and planning
  rules for dangerous operations.
- [Why PIG Keeps the Cobra Command Layer Flat](/design/flat-cobra-command-layer/)
