---
title: "pig"
description: "Root command map, global options, permissions, output, exit status and helper commands"
weight: 100
icon: "fas fa-terminal"
categories: ["Reference"]
tags: ["cli"]
---

Use `pig install` for PostgreSQL packages and `pig pg` for an instance on the local host. Use `pig pb` to inspect or restore a backup, `pig pitr` to coordinate service recovery, and `pig sty` to work on a Pigsty deployment.

## Commands {#commands}

| Command and aliases | Use it to |
|:---|:---|
| [`pig repo`](/repo/) (`r`) | Configure repositories and refresh the package index |
| [`pig ext`](/ext/) (`e`, `ex`, `pgext`, `extension`) | Find extensions and install their operating-system packages |
| [`pig install`](#pig-install) (`i`, `ins`) | Install packages by alias or native name |
| [`pig build`](/build/) (`b`) | Prepare a build host and build extension packages |
| [`pig postgres`](/pg/) (`pg`) | Initialize, start, inspect or connect to a local instance |
| [`pig pgbackrest`](/pb/) (`pb`) | Take a backup or restore files into a stopped destination |
| [`pig pitr`](/pitr/) | Coordinate service shutdown, recovery and restart |
| [`pig pg_exporter`](/pe/) (`pe`, `pgexp`, `pgexporter`) | Inspect exporter metrics or reload configuration |
| [`pig patroni`](/pt/) (`pt`) | Inspect and manage a Patroni cluster |
| [`pig sty`](/sty/) (`s`, `pigsty`) | Obtain Pigsty, prepare the controller and deploy |
| [`pig do`](/do/) (`d`) | Run a Pigsty playbook against the selected inventory |
| [`pig inventory`](/inventory/) (`inv`) | Inspect, edit and validate a Pigsty inventory |
| [`pig context`](#pig-context) (`ctx`) | Collect host, instance, cluster, extension and backup information |
| [`pig status`](#helper-commands) (`st`, `info`) | Inspect the host and PostgreSQL installations |
| [`pig version`](#helper-commands) (`v`) | Print the PIG version and build information |
| [`pig update`](#helper-commands) (`upd`, `u`) | Fetch and install a PIG release |
| [`pig help`](#discover-commands), [`pig completion`](#completion) | Read help or generate shell completions |
{.full-width}

## Find a command {#discover-commands}

```bash
pig --help  # list the public commands in this binary
pig help repo add  # show repository selection and refresh options
```

```bash
pig pitr -o json --help | jq -r '.schema.risk'  # critical
```

`pig -o json --help` returns the command tree. A selected command’s help includes its flags, examples and schema. Read the individual command’s restrictions before using automation.

## Global options {#global-options}

| Option | Effect |
|:---|:---|
| `-o, --output FORMAT` | `text` (default), `json`, `json-pretty` or `yaml`. See [structured output](#structured-output). |
| `-H, --home PATH` | Pigsty installation directory |
| `-i, --inventory PATH` | Pigsty inventory file |
| `--log-level LEVEL` | `debug`, `info` (default), `warn`, `error`, `fatal` or `panic` |
| `--log-path PATH` | Write logs to this file. The default destination is stderr. |
| `--debug` | Enable debug logging |
| `-h, --help` | Show help for the selected command |
{.full-width}

## Run as the database user {#run-as-dbsu}

PostgreSQL tools must run as the operating-system user that owns the data directory. For `pig pg` and `pig pb`, `--dbsu NAME` takes precedence over `PIG_DBSU`, then the default `postgres`. As that user PIG runs the tool directly. From root it uses `su`, and from another account it uses `sudo -H -u` with the selected user. Use absolute paths readable by that account.

System service changes and package transactions require root or suitable sudo rights. To inspect host configuration or query the extension catalog, start with your ordinary account.

## Preview and confirm changes {#plan-and-confirm}

```bash
pig pitr -d --plan  # inspect recovery through the end of available WAL
pig pb restore -d --plan  # preview the restore into a stopped destination
```

Recovery needs a configured stanza, usable backups and WAL. `pig pb restore` writes restored files and leaves the destination stopped. `pig pitr` also coordinates services and normally starts the recovered instance. Check the destination, recovery target and restart steps in the plan.

> [!WARNING]
> A restore can overwrite the target data directory. At the confirmation prompt, only `y` or `yes` proceeds. Empty input or closed stdin cancels. For these recovery commands in structured mode, reaching the confirmation gate without `--yes` gives exit 7. Supply `--yes` only after reviewing this target.

## Scripts and exit status {#automation}

### Read structured output {#structured-output}

```bash
pig ext info vector -o json | jq -r '.data.name'  # vector
```

For this query PIG writes one JSON object to stdout. `success` records the outcome, `code` identifies the result, `message` describes it, and `data` contains the extension record. A failure can include `detail`. Actions can include suggested follow-up commands in `next_actions`.

The result also carries `api: 1`. Direct diagnostics go to stderr. A wrapped command may return captured text inside its `data`. Use the format documented for the particular operation.

[`pig inventory show`](/inventory/) can print raw inventory YAML, including secrets. Forwarded [patronictl commands](/pt/) use the native output options. Local log snapshots with `-o json` produce JSON Lines. Live log following uses text.

When sudo access must work unattended, configure the required privileges first. `PIG_NON_INTERACTIVE=1` selects non-interactive sudo for the database-user switch.

### Exit status {#exit-status}

```bash
pig ext info __entry_no_such_ext__ -o json  # unknown extension: result code 100501
echo $?  # 6
```

| PIG result exit | Meaning |
|:---|:---|
| 0 | Success |
| 1 | Operation or internal error |
| 2 | Invalid arguments |
| 3 | Permission denied |
| 4 | Missing dependency |
| 5 | Network error |
| 6 | Resource not found |
| 7 | Explicit confirmation required |
| 8 | Invalid configuration |
| 9 | Wrong resource state |
{.full-width}

The numeric `code` in JSON and the shell’s `$?` serve different purposes. Cobra can return 1 for an unknown command before a result object is produced.

## pig install {#pig-install}

Give one or more package names after `pig install` (aliases `i` and `ins`). PIG expands PostgreSQL package groups and extension names, and passes ordinary package names through to the system package manager.

```bash
pig install -v 18 pg18 vector --plan  # preview the package-manager action
sudo pig install -v 18 pg18 vector  # install the server packages and pgvector
sudo pig install -n postgresql-18-pgvector  # Debian / Ubuntu native package name
```

The plan shows the translated installation under its actions. Its command summary omits the PostgreSQL major and pg_config path. Keep your original invocation when moving from preview to execution.

`-v 18` names the PostgreSQL major. Alternatively, `-p /usr/lib/postgresql/18/bin/pg_config` selects a particular installation on Debian. With neither option PIG tries the active PostgreSQL installation and falls back to 18.

`-n` accepts native package names directly. `-y` answers the package manager’s prompt. To request a particular package version, use `name=VERSION` with a version available in your repository. [Getting started](/start/) shows the database step after installation.

## pig context {#pig-context}

Take one snapshot of an unfamiliar node. Select modules with `-m, --module`. The available names are `host`, `postgres`, `patroni`, `pgbackrest` and `extensions`. The host is included by default. Prefix a module with `!` to exclude it.

```bash
pig context -m host -o json | jq -r '.data.host.os'  # operating system for the current host
pig context -m 'postgres,!host'  # PostgreSQL module without the host section
pig context -m invalid -o json  # invalid module: exit 2
```

## Inspect the host and the PIG executable {#helper-commands}

```bash
pig status  # operating system, PostgreSQL installations and network checks
pig version  # pig version 1.10.4 linux/arm64
```

On a host with several PostgreSQL installations, look for the active one in `pig status` before choosing a package major.

```bash
sudo pig update -v 1.10.4  # request this PIG release on Linux
```

`pig update` (aliases `u` and `upd`) fetches the latest package if you omit `-v`. `--region china` selects the China mirror (also `-m`). For a tarball installation use the [release archive](/install/#download-release-artifacts).

### Shell completion {#completion}

```bash
pig help repo  # show the repository commands
pig completion bash > pig-completion.bash  # write the Bash completion definitions
source ./pig-completion.bash  # enable completion in this Bash session
```

`pig completion --help` lists the generators for Bash, Zsh, Fish and PowerShell. Choose the generator for the shell that will load the output.

## Pigsty licenses {#license}

`pig license` is registered as a hidden command. Use `pig license --help` to see its operations. Its aliases are `lic` and `l`.

```bash
pig license status  # check the configured token
pig license verify ./license.jwt  # read and validate a supplied token file
pig license add ./license.jwt  # save a valid license to PIG’s configuration
pig license list  # show the license type and local issue history
```

`verify` and `add` also accept the token itself. Prefer a file to keep it out of shell history. With a fresh configuration `status` logs `No active license configured`. A malformed token fails verification. `list` reads issuance history from `~/.pigsty_license.csv` and can print an empty line on a new host.

```bash
pig license issue tenant -k ./issuer.pem -m 12 -n 3  # issuer only: 12 months, up to 3 nodes
```

`issue NAME` requires the issuer’s signing key. `-b` sets the issuer (default `pigsty`), `-s` the start date (YYYY-MM-DD, default today), and `-t` the license type (default `pro`). Its text output contains the issued token and decoded fields. Treat the output and issuance history as credentials.

With `-o json` the license commands use PIG’s result object. Successful `issue` includes the captured description in `data`. Retain the whole result only in credential storage.

## Configuration files {#configuration-files}

User settings are read from `~/.pig/config.yml`. A Pigsty inventory is a separate YAML file. Use `-i PATH` to point PIG at the inventory for your deployment.

Directory and inventory defaults can be set with `PIGSTY_HOME` and `PIGSTY_INVENTORY`. Existing unreadable or malformed configuration can stop a command during startup.

`pig ext reload` writes `~/.pig/extension.csv`. `pig repo reload` writes `~/.pig/repo.yml`. A downloaded catalog takes precedence over its embedded copy. Use a fresh user directory to inspect the catalog that shipped with this edition.

## Common tasks {#cheat-sheet}

### Configure package repositories {#pig-repo}

```bash
pig repo list  # inspect the repository definitions for this host
sudo pig repo add pgsql -u  # write the sources and refresh the package index
```

### Find and inspect an extension {#pig-ext}

```bash
pig ext list duckdb  # find matching catalog entries
pig ext info vector  # show pgvector metadata and package names
pig ext status -v 18  # show the extension files for this PostgreSQL major
```

### Build an extension package {#pig-build}

```bash
pig build spec  # fetch the packaging recipes
pig build pkg citus --pg 18  # build the package for this major on a prepared builder
```

Use a dedicated build host with access to the source and package repositories. Follow [the build workflow](/build/) to prepare its dependencies.

### Prepare and deploy Pigsty {#pig-sty}

```bash
pig sty init -v 4.5.0  # obtain Pigsty 4.5.0 for the controller
pig sty boot  # prepare controller dependencies
pig sty conf  # generate the deployment inventory
pig sty deploy  # run the deployment playbook after reviewing the inventory
```

### Inspect and validate the inventory {#pig-inventory}

```bash
pig inventory list  # list topology and value types
pig inventory validate  # check the inventory before deployment
```

Use `-i PATH` to select a file. To change one cluster with your editor, see [inventory editing](/inventory/).

### Operate a local instance {#pig-pg}

```bash
pig pg status -D /pg/data  # inspect the instance in this directory
pig pg psql postgres -c 'SELECT current_database()'  # connect to the default local instance
```

Set the intended data directory explicitly for service operations. For a second instance on a private socket, follow [Getting started](/start/#start-a-test-instance).

### Inspect and restore pgBackRest backups {#pig-pb}

```bash
pig pb info  # show backups and WAL archive range for the configured stanza
pig pb backup full  # take a full backup in the configured repository
```

Choose [`pig pb restore`](/pb/) for a file restore into a stopped destination. The operator starts PostgreSQL afterwards.

### Recover to a point in time {#pig-pitr}

```bash
pig pitr --name before_change --plan  # preview recovery to this named restore point
```

Top-level [`pig pitr`](/pitr/) coordinates local services, restores the backup and normally restarts PostgreSQL. Use `--no-restart` to leave it stopped for inspection. Check the recovered rows and recovery state before returning control to Patroni.

### Read pg_exporter metrics {#pig-pe}

```bash
pig pe list  # list the metric types exposed by the local exporter
pig pe get  # read the PostgreSQL metrics
```

The exporter must be reachable. The default address is `127.0.0.1:9630`. See [pg_exporter](/pe/).

### Inspect a Patroni cluster {#pig-pt}

```bash
pig pt list pg-meta --format json  # native patronictl member array
pig pt status -o json  # PIG’s local cluster summary
```

`set`, `status`, `service`, `start`, `stop` and `log` are local helpers. Other verbs pass through to patronictl, which owns their arguments, prompts, output and exit status. `pig -o json pt list pg-meta` is rejected before dispatch. Put native options after the forwarded verb. See [Patroni](/pt/).

### Run a Pigsty playbook {#pig-do}

```bash
pig do pgsql-add pg-meta  # deploy the inventory’s pg-meta cluster
```

Run this on a configured Pigsty control node with SSH access to the inventory hosts. PIG calls the PostgreSQL playbook with the cluster as its host limit. See [playbook commands](/do/).

## Design records {#design-records}

The shared [design records](https://pig.pgsty.com/design/) explain command design and its history. For this edition’s arguments and effects, use the command references above.

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/cmd.md)
