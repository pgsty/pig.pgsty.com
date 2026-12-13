---
title: "pig"
description: "Root command map, global options, permissions, output, exit status and helper commands"
weight: 100
icon: "fas fa-terminal"
categories: ["Reference"]
tags: ["cli"]
---

Use `pig install` for PostgreSQL packages and `pig pg` for an instance already installed on this host. Choose `pig pb` to work with backups or `pig pitr` when recovery also needs to stop and restart PostgreSQL.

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

## Global options {#global-options}

| Option | Effect |
|:---|:---|
| `-H, --home PATH` | Pigsty installation directory |
| `-i, --inventory PATH` | Pigsty inventory file |
| `--log-level LEVEL` | `debug`, `info` (default), `warn`, `error`, `fatal` or `panic` |
| `--log-path PATH` | Write logs to this file. The default destination is stderr. |
| `--debug` | Enable debug logging |
| `-h, --help` | Show help for the selected command |
{.full-width}

Root help also lists `-t, --toggle`. This root-only flag has no operation attached.

## Run as the database user {#run-as-dbsu}

PostgreSQL tools must run as the operating-system user that owns the data directory. For `pig pg` and `pig pb`, `--dbsu NAME` takes precedence over `PIG_DBSU`, then the default `postgres`. As that user PIG runs the tool directly. From root it uses `su`, and from another account it uses `sudo -inu` with the selected user. Use absolute paths readable by that account.

System service changes and package transactions require root or suitable sudo rights. To inspect host configuration or query the extension catalog, start with your ordinary account.

## Scripts and exit status {#automation}

### Command output {#structured-output}

`pig pb info --raw -o json` requests native pgBackRest JSON for a configured stanza. The short `-o` belongs to this subcommand. Root-level `pig -o json --help` is rejected.

### Exit status {#exit-status}

```bash
pig no-such-command  # unknown command
echo $?  # 1
```

With no operands, `pig install` logs `no package names provided` and exits 0. After a package operation, inspect `dpkg-query` or `rpm -q` before running a dependent step.

## pig install {#pig-install}

Give one or more package names after `pig install` (aliases `i` and `ins`). PIG expands PostgreSQL package groups and extension names, and passes ordinary package names through to the system package manager.

```bash
sudo pig install -v 18 pg18 vector  # install the server packages and pgvector
sudo pig install -n postgresql-18-pgvector  # Debian / Ubuntu native package name
```

`-v 18` names the PostgreSQL major. Alternatively, `-p /usr/lib/postgresql/18/bin/pg_config` selects a particular installation on Debian. With neither option PIG tries the active PostgreSQL installation and falls back to 18.

`-n` accepts native package names directly. `-y` answers the package manager’s prompt. To request a particular package version, use `name=VERSION` with a version available in your repository. [Getting started](/start/) shows the database step after installation.

## Inspect the host and the PIG executable {#helper-commands}

```bash
pig status  # operating system, PostgreSQL installations and network checks
pig version  # pig version 1.0.0 linux/arm64
```

On a host with several PostgreSQL installations, look for the active one in `pig status` before choosing a package major.

```bash
sudo pig update -v 1.0.0  # request this PIG release on Linux
```

`pig update` (aliases `u` and `upd`) fetches the latest package if you omit `-v`. `--region china` selects the China mirror. For a tarball installation use the [release archive](/install/#download-release-artifacts).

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

## Configuration files {#configuration-files}

User settings are read from `~/.pig/config.yml`. A Pigsty inventory is a separate YAML file. Use `-i PATH` to point PIG at the inventory for your deployment.

`-H PATH` sets the Pigsty directory. Inspect the selected paths with `pig status`.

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
pig sty init -v 4.0.0  # obtain Pigsty 4.0.0 for the controller
pig sty boot  # prepare controller dependencies
pig sty conf  # generate the deployment inventory
pig sty deploy  # run the deployment playbook after reviewing the inventory
```

`pig sty deploy` runs `deploy.yml` from a configured Pigsty directory, falling back to `install.yml` if needed. `pig sty install` is an alias.

## Operate a local instance {#pig-pg}

```bash
pig pg status -D /pg/data     # inspect this data directory and related services
```

The default data directory is `/pg/data`. For a separate test instance, use the [private socket and port example](/start/#start-a-test-instance).

## Inspect or restore a backup {#pig-pb}

```bash
pig pb info              # show configured backups and the WAL archive range
pig pb restore           # show recovery target options
```

Configure pgBackRest and a stanza first. `pig pb restore -d` restores through the end of available WAL into a stopped destination. Specify `-D PATH` to choose the directory. The operator starts PostgreSQL afterwards. `pig pb pitr` is an alias of this restore subcommand. See [pgBackRest](/pb/).

## Coordinate recovery and services {#pig-pitr}

```bash
pig pitr -d --dry-run -D /pg/data   # print the local state, recovery target and planned service actions
```

Use an initialized data directory. A real run needs a usable backup and WAL for the target. Top-level `pig pitr` stops active Patroni, ensures PostgreSQL is stopped, calls pgBackRest restore, then normally starts PostgreSQL. `--skip-patroni` skips the Patroni step and `--no-restart` leaves PostgreSQL stopped. Verify the recovered data before returning control to Patroni. See [point-in-time recovery](/pitr/).

### Preview and countdown {#plan-and-confirm}

> [!WARNING]
> A restore can overwrite the target. Use `pig pitr --dry-run` with a recovery target to inspect orchestration, or `pig pb restore --help` to inspect the primitive. With a target selected, both restore commands normally continue after a five-second countdown, even with closed stdin. Press Ctrl+C during the countdown to cancel. `-y` skips the countdown.

### pg_exporter {#pig-pe}

```bash
pig pe list    # list metric types from the local exporter
```

The default exporter address is `127.0.0.1:9630`.

## Patroni {#pig-pt}

`pig pt list` lists cluster members. Run `pig pt --help` to choose a registered cluster, service or log command. See the [Patroni reference](/pt/).

## Run a Pigsty playbook {#pig-do}

On a configured control node, `pig do pgsql-add pg-meta` runs `pgsql.yml -l pg-meta` with Ansible and the selected inventory. Use it to deploy the cluster declared there.

---

[PIG v1.0.0](https://github.com/pgsty/pig/tree/dc8f34366373bd913182ecb71c6eee09ed589e92) · [Original manual](https://github.com/pgsty/pigsty.io/blob/436c6cbd96af8c424d37925b5c09e6c213efc56c/content/docs/pig/cmd.md)
