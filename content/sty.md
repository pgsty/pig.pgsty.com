---
title: "pig sty"
description: "Prepare a Pigsty project from a template, review deployment targets and check services"
weight: 150
icon: fas fa-server
categories: [Reference]
tags: [sty]
---

Run `pig sty` on the controller to generate an Inventory and deploy Pigsty to the declared hosts with Ansible.
Use [`pig inv`](/inventory/) to inspect the configuration and [`pig do`](/do/) for individual administration tasks.

## Install Pigsty {#quick-start}

For a standard single-node installation, start with `setup`. It prepares the project and stops for review.
Older builds may lack some commands and options. Check `pig sty --help` and `pig sty deploy --help` for the features available in your build.

```bash
pig sty setup           # prepare the project, Ansible and Inventory
pig inv desc            # check the instances and roles on each node
pig sty check           # check local readiness after any edits
pig sty deploy --plan   # review the playbook and targets
```

Run `pig sty deploy` when the scope is correct. It checks services after deployment. Use `pig sty status` to repeat the checks.
For `slim` or `infra`, include the [`--playbook`](#sty-deploy) suggested by setup in both commands that invoke deploy.

To select an offline package or generate a candidate file, prepare the project in separate steps.

```bash
pig sty init -H /srv/pigsty
pig sty boot -H /srv/pigsty
pig sty conf -H /srv/pigsty -g
```

Keep the same `-H` on subsequent commands. With older versions of `init`, specify the destination with `-p /srv/pigsty`.
Omit `-g` to keep custom credentials from your template.
See the [Pigsty installation guide](https://pigsty.io/docs/setup/install/) for hardware and network requirements.

| Command | Purpose |
|:---|:---|
| [`sty template`](#sty-template) | Compare templates, address slots and playbooks |
| [`sty setup`](#sty-setup) | Prepare the project, controller and standard Inventory in one command |
| [`sty init`](#sty-init) | Download and extract Pigsty |
| [`sty boot`](#sty-boot) | Prepare Ansible, repositories and offline packages |
| [`sty conf`](#sty-conf) | Generate and validate an Inventory from a template |
| [`sty check`](#sty-check) / `ck` | Check the Inventory, controller and optional target hosts |
| [`sty deploy`](#sty-deploy) | Preview or run an installation playbook |
| [`sty status`](#sty-status) / `st` / [`sty verify`](#sty-verify) | Check declared services from the controller |
| [`sty list`](#sty-list) / [`sty get`](#sty-get) | List or download Pigsty releases |
| [`sty grafana`](#sty-grafana) | Load, export and clean Grafana dashboards. Alias `gf` |
{.full-width}

## sty template {#sty-template}

```bash
pig sty template                         # browse templates
pig sty template trio -H /srv/pigsty     # inspect the three-node template
pig sty template --pg 17                 # filter for PG 17
```

PIG reads the project's `conf/` using the [conf lookup order](#template-and-output-paths).
Without a local template directory, it shows a short list of built-in examples. Check the project's own files after installation.
This command performs no downloads and runs no Ansible processes.

Use Tab to complete a template name after `sty template`, `sty conf` or `sty setup`. Completion uses the selected project's catalog and the `--pg` filter.
For a project template, the detail view warns about example hosts left after filling every slot. If it detects custom credentials, choose `--generate` or `--generate=false` explicitly for `setup`.

`HOSTS` counts distinct declared hosts. `IP SLOTS` counts the addresses `setup` can fill in sequence.
For example, `ha/citus` can declare 13 hosts with just one consecutive address slot. Edit the other addresses in the Inventory.
`--pg` filters for selectable PostgreSQL majors. The target OS must also have suitable packages.
Specify a name to see available majors, the suggested installation playbook and any separate playbooks.
For applications, check the template instructions for application settings and credentials.
For example, `app/insforge` requires extension preparation. For templates with these prerequisites, `setup` and `conf` point to the instructions and suggest a preview first.

In JSON and YAML, `data.kind` is `pig.sty.template/v1`. The `source` is `project` or `examples`.
Each entry in `templates` includes `name`, `hosts`, `ip_slots` and `playbook`. When present, `pg_version` gives the effective major, `warnings` includes template warnings and `follow_up` lists separate playbooks.

## sty setup {#sty-setup}

`pig sty setup [CONF [IP...]]` prepares a standard project and stops for review. It defaults to the `meta` template
and generates random passwords for a new Inventory. Templates follow the [same search order](#template-and-output-paths) as conf.

```bash
pig sty setup rich --pg 17                       # rich template with PG 17
pig sty setup meta 10.0.0.10 -m                  # explicit address and China mirror
pig sty setup trio 10.0.0.10 10.0.0.11 10.0.0.12
pig sty setup ha/trio 10.0.0.10,10.0.0.11,10.0.0.12 --plan
pig sty setup -p /srv/pigsty -n -y -o json      # unattended execution
pig inv edit -H /srv/pigsty                      # optional
pig sty deploy -H /srv/pigsty                    # deploy when ready
```

Separate IPv4 addresses with spaces or commas. Include a template name even for one address.
Starting at `10.10.10.10`, setup binds up to ten consecutive declared host addresses. A host in several groups counts once.
Comments and variable references consume no slots. Extra addresses beyond [`IP SLOTS`](#sty-template) fail.
One address for `trio` leaves two sample hosts and produces a draft. On a fresh install PIG checks the actual template after extraction. Once the template is available, the setup plan and confirmation show its effective PostgreSQL major.

If you omit addresses, setup detects one. An ambiguous choice prompts in a terminal and requires an explicit choice in unattended mode.
Both `-s` and build templates reject explicit addresses.

| Option | Behavior |
|:---|:---|
| `-p, --path` | Project directory. Global `-H` selects the same directory and must agree. Otherwise use [Home settings](/inventory/#source-selection), defaulting to `~/pigsty` |
| `-v, --version` | Pigsty version or prefix. New installs use [init](#sty-init) selection by default. Existing projects are reused |
| `-d, --dir` | Source download directory, default `/tmp` |
| `-f, --force` | Refresh source files, preserving the Inventory, ansible.cfg and PKI. Use Git for Git workspaces |
| `-m, --mirror` | Select the China download mirror and region. Otherwise detect the region |
| `-k, --keep` | Keep existing repositories during bootstrap. By default back them up before replacement. Offline packages follow [boot discovery](#source-selection-and-modes) |
| `-V, --pg` | PostgreSQL major, subject to the template's constraints |
| `--domain`, `-x, --proxy` | Replace `i.pigsty` or copy proxy settings into the new Inventory |
| `-g, --generate` | Randomize [known password fields](#structural-mutations). Use `--generate=false` to preserve custom template credentials |
| `--port`, `-s, --skip` | Set the SSH preflight port (1–65535) or keep placeholder addresses and skip the admin probe. Omit addresses with `-s` and edit the result before use |
| `--progress` | Default `auto` shows live progress on interactive terminals. Use `plain` for a summary or `tui` to request a live display on a capable terminal |
| `--plan`, `-y, --yes` | Preview without changes or confirm execution. Choose one. Execution may change repositories, install packages and prepare localhost SSH |
| `-n, --non-interactive`, `--accept-eula` | Disable prompts. Unattended execution needs `-y`. Accept the Pro license separately when installing Pro |
{.full-width}

### Existing projects and offline installation {#setup-reuse}

- For a new project, setup extracts the source into a temporary directory on the same filesystem and ignores the sample Inventory.
  It writes the new Inventory with mode `0600` and publishes the project only after verification.
- Setup reuses projects unpacked by an installer, Git or an offline installation. It can create a missing `pigsty.yml`.
  Empty directories shipped under `files/pki/` are safe for setup. If certificates or keys remain, restore their matching Inventory first. A requested `-v` must match the local version.
  Use Git to update a checkout. For other projects, preview a source refresh with `--force --plan`.
- New installations select the latest release by default. If the release list is unavailable and no version was requested,
  the community edition tries the highest versioned source archive in `/www/pigsty/`. Use `-d` with a full `-v` to reuse a downloaded source archive.
  Execution can probe the network. Use [sty boot](#sty-boot) to specify an offline repository package path.
- Setup preserves every existing `pigsty.yml`, including a sample. Omit the template, addresses and configuration options on repeat runs.
  To regenerate, use [sty conf](#sty-conf) with `-O` and an unused path, then compare with [inv diff](/inventory/#inv-diff).
  For a template with custom passwords, choose `--generate` or `--generate=false` explicitly.
- Setup rejects global `-i`. If the environment, PIG configuration or `ansible.cfg` selects another Inventory, a dynamic script or CMDB,
  inspect `pig inv info -H <Home>` and use the individual commands.

### Reading the result {#setup-result}

The terminal shows one row each for Project, Controller, Inventory and Verify. The active row shows the current
operation and bytes transferred during downloads. Each row keeps its result and elapsed time so you can see what
setup installed or reused. Look for `!` on steps that need attention and `✗` on a failed step, then read the summary below.
Answering `n` prints one cancellation notice and exits with code 7. To see just the summary, run the following command.

```bash
pig sty setup --progress=plain
```

Pipelines, CI and unattended runs default to a compact summary. Progress goes to stderr and stays off when stderr
has no terminal or `TERM=dumb`. Set `NO_COLOR` to disable colors. Structured output always suppresses live progress.

`--plan` skips downloads, privilege escalation and project writes. Checks requiring extraction appear as `deferred`.
Only bootstrap may elevate privileges. Use `-y` when running without a terminal, with `-n`, with `PIG_NON_INTERACTIVE` set
or with structured output. Missing confirmation exits with code 7.

`-o json` or `-o yaml` returns a single result with `data.kind` set to `pig.sty.setup/v1`. In automation check both `success` and `data.local_ready`.
A draft created with `-s` or an Inventory with sample credentials or placeholder addresses can pass full static validation
and the [Ansible profile of sty check](#sty-check) with `local_ready=false`.

`data.hosts` counts declared hosts. The terminal and `next_actions` include `-H` for an explicit or non-default Home.

- Drafts suggest only `pig inv edit`. Check `data.review` in [`pig inv desc -o json`](/inventory/#inv-desc) for sample addresses or credentials.
- A ready new Inventory suggests an optional edit and a deployment or preview command. For `slim` and `infra`, it includes the appropriate `--playbook`.
- A reused Inventory may have no reliable template history. Review the scope with `pig sty deploy --plan` first.

On failure, inspect `data.stages`, `data.changed`, `data.repository_rollback` and `data.warnings`.
Package, locale and localhost SSH changes may persist even if the project was never published.

## sty init {#sty-init}

Download a Pigsty release and extract it into `~/pigsty`. Without a version, PIG selects the latest stable release discovered online and falls back to its embedded Pigsty version when discovery fails.

```bash
pig sty init                 # latest release into ~/pigsty
pig sty init -v {{< param pigsty_version >}}        # a specific version
pig sty init 4               # latest release in the 4.x series
pig sty init -p /opt/pigsty  # another directory
pig sty init -m              # download from the pigsty.cc mirror first
pig sty init -f              # replace an existing directory
```

| Option | Description |
|:---|:---|
| `-v`, `--version` | Pigsty version; also accepted as a positional argument |
| `-p`, `--path` | Installation directory, default `~/pigsty`. You can also pass global `-H`. If you supply both, they must agree |
| `-f`, `--force` | Overwrite an existing installation directory |
| `-m`, `--mirror` | Prefer the `pigsty.cc` mirror |
| `-d`, `--dir` | Download directory for the tarball (default `/tmp`) |
| `--accept-eula` | Accept the Pigsty Pro EULA without a prompt (Pro releases only) |
{.full-width}

With `-f`, PIG stages a copy of the installation, overlays the release and then replaces the target directory. It preserves an existing `pigsty.yml`, `ansible.cfg`, local PKI and user-added files. A root-only archive fails before replacement. New directories receive their archive permissions after extraction.

## sty boot {#sty-boot}

A fresh controller usually cannot run Pigsty's playbooks yet: Ansible is missing, the package
repositories may be unreachable, and an offline package may still be sitting in a tarball. Boot
fixes these in one step.

```bash
pig sty boot                      # online, region detected automatically
pig sty boot -m                   # use the China-region mirrors (same as -r china)
pig sty boot -p /path/to/pkg.tgz  # use an offline package
pig sty boot -p https://host/pkg.tgz # download an offline package, then use it
pig sty boot -k                   # keep the existing repository definitions
```

| Option | Description |
|:---|:---|
| `-r`, `--region` | Repository region, such as `default`, `china`, or `europe` |
| `-m`, `--mirror` | Same as `--region china`; cannot be combined with `--region` |
| `-p`, `--path` | Offline package: a local file or an HTTP(S) URL |
| `-k`, `--keep` | Keep existing repository definitions instead of replacing them |
{.full-width}

You can run boot without `sudo`. When a step needs root, PIG re-executes itself through `sudo`
once. Set `PIG_NO_SUDO=1` to disable that.

### What boot does {#bootstrap-stages}

1. On Debian 12/13, checks the `en_US.UTF-8` locale and tries to repair it, because Ansible
   cannot start without it.
1. Checks that Ansible runs and that its Python environment has `yaml`, `jmespath`, and
   `cryptography` or `OpenSSL`.
1. Prepares the offline repository, if one is selected or found. If Ansible is not usable, installs
   it from that repository or from the online repositories.
1. Checks key-based SSH from your account to `127.0.0.1`. To repair access, PIG
   tries existing `id_ecdsa`, `id_ed25519`, and `id_rsa` keys in that order. If it needs a new key
   and neither `~/.ssh/id_ecdsa` nor `~/.ssh/id_ecdsa.pub` exists, it creates an ECDSA P-384 pair there.
1. Keeps the selected project across sudo. If no project was selected and the invoking user's `~/pigsty` is missing, boot tries to initialize it.

On boot, `-p` selects an offline package. Use `-H` for the project. If an Inventory exists, review it with `pig inv desc` before regenerating it.

A failure to get Ansible working fails the command. Problems with SSH, the locale, or `~/pigsty`
produce warnings so you can fix them by hand.

### Online or offline {#source-selection-and-modes}

Boot uses an offline package when you pass `-p`, or when it finds `/var/tmp/pkg.tgz` (or the older
`/tmp/pkg.tgz`). A package found automatically is used only if it is owned by root or by the user
who ran `sudo` and is not writable by group or others; otherwise boot ignores it with a warning.
The package is extracted under `/www`, which boot creates as a link to `/data/nginx` if it does not
exist. If `/www/pigsty` already holds a complete local repository, boot reuses it and leaves the
package untouched. Boot prepares the offline repository even when Ansible already works, so you
can also use it to stage packages on a ready controller.

Online bootstrap in boot and setup selects the regional `node` and `pigsty` modules and uses
[PIG repository keys](/repo/#repo-key). APT uses distribution keyrings and `signed-by`. EL uses `gpgkey`
and package signature verification. China mirrors use the same publisher keys. If an older or custom catalog
disables verification or lacks a required key, the command stops before backing up or writing source definitions.
Update `repo.yml` or use the bundled catalog. `--keep` preserves existing sources and applies the same checks to newly added upstream sources.

Offline controller package installation uses only `pigsty-local`. Its locally built index has no upstream signature.
The existing local trust policy still applies. Use offline packages from a trusted source.

The result reports which mode was used:

| Mode | Meaning |
|------|---------|
| `ready` | Ansible already worked and there was no offline package to prepare |
| `offline` | An offline package or existing local repository was used |
| `online` | Online repositories were configured to install Ansible |
| `existing` | The online refresh failed under `--keep`, and the existing repositories were used instead |
{.full-width}

### Repository replacement and recovery {#repository-replacement-and-recovery}

By default boot backs up the controller's repository definitions before writing new ones. If
repository setup or package installation fails, it restores the backup and reports whether the
restore worked. Use `-k` when the existing repositories are managed by another tool and must stay
as they are.

### Structured output {#boot-structured-output}

`-o json` or `-o yaml` returns a `pig.sty.boot/v2` result with the mode, Ansible state, sources,
repository recovery, SSH and `~/pigsty` status, and warnings; see [scripts and
agents](/cmd/#automation). For the offline procedure, see [Pigsty offline
installation](https://pigsty.io/docs/setup/offline/#bootstrap).

## sty conf {#sty-conf}

`sty conf` builds and validates `pigsty.yml` from a template under `<Home>/conf`. Pigsty ships templates for single nodes, HA clusters, PostgreSQL forks and applications.
The command fills in host addresses, region, PostgreSQL version and passwords as requested. It validates the result before writing the file.

```bash
pig sty conf -g                 # default template (meta), random passwords
pig sty conf rich -g            # another template
pig sty conf ha/trio -g --ip 10.0.0.10,10.0.0.11,10.0.0.12
pig sty conf rich --pg 19       # PostgreSQL 19 with TimescaleDB
pig sty conf -m                 # China-region mirrors
pig sty conf -s                 # keep placeholder IPs, skip SSH/sudo checks
pig sty conf full -g -O ha.yml  # write to another file
```

| Option | Description |
|:---|:---|
| `-c`, `--conf` | Template name; same as the positional argument, use one or the other |
| `-g`, `--generate` | Generate 24-character random passwords for the [listed keys and placeholders](#structural-mutations), including keys with custom values |
| `--ip` | Up to ten comma-separated IPv4 addresses for the template's placeholder IPs |
| `--pg` | PostgreSQL major 15–19 or beta 20, subject to template restrictions. Choose either `--pg` or its aliases `-v` and `--version` |
| `-f`, `--force` | Confirm replacement of an existing output file |
| `-r`, `--region` | Repository region, such as `default`, `china`, or `europe` |
| `-m`, `--mirror` | Same as `--region china`; cannot be combined with `--region` |
| `--domain` | Replace the `i.pigsty` placeholder domain |
| `-x`, `--proxy` | Write the current proxy environment variables into the configuration |
| `-s`, `--skip` | Keep placeholder IPs and skip the SSH/sudo checks; cannot be combined with `--ip` |
| `-n`, `--non-interactive` | Fail instead of asking when the controller has several IP addresses |
| `-p`, `--port` | SSH port used by the preflight check |
| `-O`, `--output-file` | Output file (default `pigsty.yml`) |
{.full-width}

`-O` (capital) names the configuration file. Lowercase `-o` is the global option that selects
text, JSON, or YAML command output.

### Choose a template {#template-and-output-paths}

Without a template name, conf uses `meta`. Since v1.11.0 it searches for bare names in the
following order. On v1.10.x and earlier, use the relative path for a nested template, such as `ha/full`.

```text
conf/ → conf/ha/ → conf/fork/ → conf/app/ → conf/demo/ → conf/build/
```

So `full` finds `conf/ha/full.yml` and `halo` finds `conf/fork/halo.yml`. To pick a file
explicitly, give its path relative to `conf/`, such as `ha/full`. The `conf/` prefix and `.yml`
suffix are optional; absolute paths and `..` are not accepted.

Relative `-O` paths start at the project directory. PIG writes the file with mode `0600` because it contains passwords.
Replacing any existing file, including a shipped sample or a custom `-O` destination, requires confirmation.
In pipelines, unattended sessions and structured output, replacement requires `--force`.
PIG stops if it detects a change after confirmation. To keep the current Inventory, write a candidate and compare it first.

```bash
pig sty conf trio -H /srv/pigsty -g -O candidate.yml --ip 10.0.0.10,10.0.0.11,10.0.0.12
pig inv df /srv/pigsty/candidate.yml -H /srv/pigsty
pig inv desc -H /srv/pigsty -i /srv/pigsty/candidate.yml
```

`-O` selects the output file only. To continue with the candidate, select it with `-i` on later commands.

### What conf changes {#structural-mutations}

| Input | Change to the template |
|-------|-----------------|
| `--ip A,B,...` | Replaces the placeholders `10.10.10.10`, `10.10.10.11`, ... `10.10.10.19` in order |
| no `--ip` | Uses the controller's IPv4 address for `10.10.10.10`; asks when there are several, and fails under `-n` or structured output |
| `-g` | Sets random values for `grafana_admin_password`, `pg_admin_password`, `pg_monitor_password`, `pg_replication_password`, `patroni_password`, `haproxy_admin_password`, `minio_secret_key`, `etcd_root_password`, `mysql_root_password`, `mysql_monitor_password`, `mysql_cluster_password`, and the documented `DBUser.*`, `S3User.*`, `Vibe.Coding` and `CHANGE_ME_GRAFANA_VIEW` placeholder passwords |
| `--pg N` | Sets the PostgreSQL major version. Explicit locale settings take precedence over generated defaults. If the template omits the global major, conf rewrites standard PG 18 and PG 19 package aliases. For PG 20, conf adds `beta` to global repository module lists containing `pgsql`. |
| `-r` / `-m` | Writes `all.vars.region`; `china` also turns on the template's Docker and pip mirrors |
| `--domain NAME` | Replaces the exact `i.pigsty` token, not names that merely contain it |
| `-x` | Writes `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, and `NO_PROXY` into `all.vars.proxy_env` |
| fewer than 4 CPUs | Switches `node_tune` and `pg_conf` to the `tiny` profiles |
{.full-width}

Without `-r` or `-m`, conf detects the region from network conditions and writes it, replacing the
template's own value. Build templates under `conf/build/` keep their placeholder IPs and skip
the controller's SSH/sudo checks.

In a mixed inventory, `--pg` preserves cluster and host overrides. PIG rewrites complete aliases such as `pg18-main` only where the effective major matches the selected version. This applies to `repo_packages`, `repo_extra_packages`, `node_packages`, `node_default_packages`, `pg_packages` and `pg_extensions`. The `fat` template updates only the last two. Custom package names, hostnames, database names, paths and comments stay intact.

Omit `--pg` to use the local template's default. In Pigsty v{{< param pigsty_version >}}, `meta`, `rich` and `ha/citus` default to PG 19. For EL 8 targets, pass `--pg 18` to `sty conf` or `sty setup`. The controller's OS does not set the target hosts' package versions.
With `--pg 19`, conf preserves the template's TimescaleDB and Citus packages, preload libraries and database extensions.
Use `pg19-time` and `pg19-olap` for the package groups built for PG 19. Older `pg19.yml` templates drop the `beta` repository.

`fat`, `rich`, `docker`, `supabase`, `app/supa`, `fork/pgsql`, `fork/pgedge`, `ha/citus`, `demo/demo`, `demo/saas` and `build/oss` accept 15–19.
`vibe`, `app/insforge` and `app/keycloak` accept 15–18. `app/discourse` requires 18 to match the upstream container image. `app/jumpserver` accepts 16–19. `pg19` selects 19.
Omit `--pg` for `infra` and `demo/kernel`. The latter sets each cluster's major independently. When `demo/wool` has one version pin under `pg-meta`, `--pg` changes it there. Unsupported combinations exit with code 2 before preflight.
OpenHalo defaults to 19. If your Pigsty checkout includes `fork/mimus`, it requires 19 and installs the `mimus` and `mimus-extra` package groups. Babelfish defaults to 18 and also accepts 17.

IvorySQL and PGTDE templates that default to 19 also accept 18. The older PGTDE template shipped with Pigsty v4.6.0 selects 18. For a fork pinned in Inventory, a child group or host inherits `pg_mode` and can supply its own `pg_version`.

`fat --pg 18` changes instance aliases such as `pg19-gis` to `pg18-gis` and preserves the template's multi-version cache list. Literal package names such as `vendor-pg19-addon` stay unchanged. If you use an older `fat.yml` offline, check that its package list includes the requested major.

Mongo uses 16–18 with the v4.6.0 package set. To select 19 with the current template, the deployment hosts need PG 19 DocumentDB packages (EL 9/10, Debian 12/13, or Ubuntu 22.04/24.04/26.04). On EL 8 use 18 or earlier. The controller may generate an Inventory for hosts running another OS.

PIG writes generated passwords only to the selected file. Command output lists the changed identifiers and omits their values.

### Preflight and validation {#preflight-and-validation}

`conf` checks the operating system, package manager, controller resources and Ansible. By default it also checks SSH and sudo locally and at the admin address.
`conf -s` and `build/*` templates skip both sets of SSH and sudo probes. `setup -s` still prepares the controller.

Before publication, the candidate must pass [complete Inventory validation](/inventory/#inv-validate) and, when installed, `ansible-inventory` parsing.
For example, if a statically identified PostgreSQL cluster has only replicas, PIG reports the invalid primary count and leaves the destination untouched.
A concurrent edit can stop replacement even with `--force`. Review the current file before retrying.

### Structured output {#conf-structured-output}

`-o json` or `-o yaml` returns a `pig.sty.configure/v1` result with the resolved template (for
example `ha/full` for input `full`), output path, region, IPs, PostgreSQL version, generated password
identifiers, and warnings.

`host_count` counts declared hosts and `bound_ips` counts supplied addresses bound to hosts.
With standalone `conf`, `ip_replacements` can include substitutions in references or comments.
If PIG warns about unused host addresses, review the deployment plan. Edit the Inventory first if `draft=true`.

## sty check {#sty-check}

Run `pig sty check` (alias `pig sty ck`) before deployment. By default it runs the static checks from
[`inv validate`](/inventory/#inv-validate), checks the Pigsty project layout and verifies that the controller
has `ansible-playbook` and `ssh`. Only `-p network` and `-p ssh` contact target hosts.

```bash
pig sty check                   # local checks only
pig sty ck -p ansible           # also parse with ansible-inventory
pig sty ck -p network           # also probe network reachability of the hosts
pig sty ck -p ssh --user admin  # also try an SSH login to each host
pig sty ck -p ssh --sudo        # SSH, plus sudo -n true on each host
```

| Option | Short | Description |
|:---|:---|:---|
| `--profile` | `-p` | Combine `ansible`, `network` and `ssh` with commas |
| `--user` | | SSH user (default: the user running the command) |
| `--port` | | SSH or TCP port to probe (default `22`) |
| `--sudo` | | With `ssh`, also run `sudo -n true` |
{.full-width}

The SSH probe runs only `true` (and `sudo -n true` with `--sudo`) on each host. Failed logins still
appear in the target's authentication logs and count toward lockout limits. `--user` and `--port`
apply only to the requested probes. PIG does not infer them from `ansible_user` or `ansible_port`.

A [draft](/inventory/#inv-desc) returns nonzero and `ready=false` even if validation passed.
Local checks and the requested Ansible parse still run. Network, SSH and sudo probes are skipped.
Use [`pig sty status`](#sty-status) for service checks after deployment.

When the remaining issue is a draft, follow the three suggested commands to inspect the nodes, edit the file and repeat the local check.
These `next_actions` retain the selected project and file, including paths with spaces. The retry keeps an explicitly requested Ansible parse and omits network, SSH and sudo probes.

In JSON and YAML, read `data.ready` together with `data.profiles`. A passing `local` check alone gives no evidence of remote access.
The result type remains `pig.inventory.check/v1`.

## sty deploy {#sty-deploy}

Preview the project, Inventory and playbook. Remove `--plan` from the selected command when the scope is correct.

```bash
pig sty deploy --plan
pig sty deploy --plan --playbook slim.yml
pig sty deploy --plan --playbook infra.yml -H /srv/pigsty -i /srv/pigsty/candidate.yml
```

PIG uses `deploy.yml` by default. It falls back to `install.yml` only when `deploy.yml` is absent and you omit `--playbook`.
The only explicit choices are `deploy.yml`, `slim.yml` and `infra.yml`. Template selection does not change the default for a later command.

| Installation | Command |
|:---|:---|
| Standard | `pig sty deploy` |
| Minimal | `pig sty deploy --playbook slim.yml` |
| Monitoring infrastructure only | `pig sty deploy --playbook infra.yml` |

A preview uses the same project, [Inventory source](/inventory/#source-selection) and arguments as execution.
It reads local files without running an Inventory script, invoking Ansible, contacting hosts or creating a deployment log.
The text plan leads with project, file, playbook and scope.
`inventory hosts` counts distinct declared IPv4 hosts, including groups alongside `all`. `direct play targets` estimates direct members of simple plays, with `localhost` shown separately.
The preview abbreviates long host lists. Use [`pig inv desc -o json`](/inventory/#inv-desc) for all members.
When dynamic sources, unresolved declarations, nested membership or complex selectors prevent a reliable count, the preview shows `deferred`. Ansible resolves membership, conditions and delegation at execution.
The plan flags draft settings and static validation problems.

> [!WARNING]
> Omitting `--plan` starts deployment immediately and may change the target hosts and the controller.
> There is no confirmation prompt or `--yes` option. Press Ctrl+C to interrupt.
> PIG forwards `SIGINT` and `SIGTERM` to Ansible and waits for it to exit. Completed changes remain in place.

PIG passes the selected Inventory file to Ansible with `-i`. A missing file fails the command.
If a complete Ansible recap reports zero processed hosts, PIG reports failure even when Ansible exits successfully.
When the callback is unavailable or events are incomplete, PIG keeps Ansible's result. It never retries automatically.

After a successful run with a complete recap, PIG [checks services](#sty-status) from the controller.
It probes only static IPv4 host keys that returned a successful task in this run, including participating sample addresses.
A target with no observed success stays `unknown`. `infra.yml` checks infrastructure only. `slim.yml` checks the PostgreSQL stack and etcd.
An interruption, failure, incomplete recap or invalid static Inventory prevents automatic probes.
If the Inventory changes during deployment, review it before running `pig sty status` manually. PIG skips the automatic check.
Raw text mode and `--no-status` also skip them.

The `deploy` exit code describes playbook execution. If a check fails, inspect the affected host and repeat the checks with `pig sty status`.
Automation can inspect `data.services.status` or use the exit code of `pig sty status` to decide whether to proceed.

Run additional playbooks separately,
including `docker.yml` and `app.yml` for `supabase` or `juice.yml` and `vibe.yml` for `vibe`.

### Reading deployment progress {#deploy-progress}

The log path stays above the live region so you can select it during deployment. The header shows the start time,
elapsed time and plan progress. The board tracks 24 steps across preparation, platform setup, services and PostgreSQL.
`▶` marks current work, `✓` a completed step, `–` a step with no work, `·` an unobserved step,
`!` a task issue and `?` an uncertain result. Check the recap for rescued or ignored failures.

`Plan` shows the furthest position reached in the static tasks Ansible loaded. A skipped play
can advance the bar by several tasks at once. A dynamic include, handler or repeated batch
can advance the observed `Task` counter while the bar stays still. Running the same task on
four hosts consumes one plan position. Task durations vary, so use the elapsed time, pending
hosts and time since the last event to judge a long wait.

The bar reaches 100% only after a successful exit and a complete recap with participating hosts
and no failed or unreachable hosts.
If the plan is unavailable, events are missing or tasks run out of order under a parallel strategy,
PIG shows the observed task count.

Two rules below the milestones frame the task number, duration, pending host count and time since the last event.
The heading shows the play and the original task `name` as written in the playbook, with the tag aligned to the right.

```text
──────────────────────────────────────────────────────────────────────────────────────────────
Task 230   elapsed 00:02   pending 1   last event 00:00 ago   Ctrl+C interrupt
──────────────────────────────────────────────────────────────────────────────────────────────
ETCD INIT  /  generate etcd config                                               [etcd_config]
IP           Nodename   Status       Module    Message
10.10.10.10  pg-meta-1  RUNNING      template  etcd.conf -> /etc/etcd/etcd.conf mode=0644 …
```

Each host keeps a single row. `Message` uses the remaining terminal width and ends with `…` if it would wrap.
The node name appears when available and space permits. Each loop result replaces the previous one on that host's row.
The message starts with the package names, directory or source and destination paths when available, followed by
the item number and outcome. Ansible can supply the total for `item 2/3`. Otherwise the board shows `item 2`.
When the loop finishes, the row keeps the last item and the count. Messages can also include retries, command exit
codes, HTTP status codes, file sizes and service states. PIG displays literal loop items and recognizes the repository package list template.
Protected or unrecognized items show only the available status and counts. Short terminals compress the overview first, then summarize any hosts that do not fit.
Parallel strategies show a play summary.

For aliases, PIG prefers a literal IP set on the host in `ansible_host`. The node name comes from `nodename`,
the node identity task or a usable alias. Without an IP, PIG shows `localhost`, a short Inventory name or `host #N`.
Protected tasks omit names, tags and modules.

During package downloads in `Build repo`, the live board runs a separate Ansible `du -sk` command on active
`infra` hosts to measure `repo_home/repo_name` (default `/www/pigsty`). Sampling starts after about two seconds
and repeats every six seconds. For example, `812.5 MiB (+96.0)` means the directory occupies 812.5 MiB,
up 96.0 MiB since the first sample. Existing files count toward the total, so it cannot predict a download percentage.
Each sample uses a private temporary copy of the static Inventory. PIG skips sampling if the file changes or if its directory contains `host_vars` or `group_vars`.
If the host, path or measurement is unavailable, the regular task display continues. Use `-q` or `--progress=plain` to disable sampling.

`Playbook readiness checks` summarizes checks for primaries, replicas and PgBouncer during deployment.
The last result per host counts. PIG omits these totals if events were lost. The service table below the recap
comes from separate checks after the playbook exits.

### Choosing the level of detail {#deploy-verbosity}

The default view refreshes the active task. Use `-v` to look back at recent loop items or `-vv` to
read native module output. Both windows use the space below the host table, up to ten lines.
On a short terminal, the window shrinks first so the current task and hosts stay visible.

| Option | What you see |
|:---|:---|
| `-qqq` | Silent on success. Playbook errors include the log path when available. Failed or unknown service checks produce a one-line alert. |
| `-qq` | Final playbook recap, service totals and log path. |
| `-q` | Add the milestone board, current task and host counts. Plain output shows plays, milestones and issues. |
| Default | Update one row per host and show per-host service status at the end. Plain output shows plays, tasks, changes, retries and issues. |
| `-v` | Add a window of per-host starts, loop items and results in event order. Plain mode prints those events. |
| `-vv` | Replace the event window with native Ansible output. Plain mode streams it to stderr. |
| `-vvv` | Stream the full Ansible diagnostics, including module calls. |
| `-vvvv` | Add connection debugging to the full stream for troubleshooting SSH and other transports. |

Use up to three `-q` (`--quiet`) or four `-v` (`--verbose`) flags. PIG forwards the selected number of
`v` flags to Ansible. Combining the two families or using `-q` with `--progress=raw` is an error.

For text output, `-vvv` and `-vvvv` force `raw` mode. They preserve Ansible's stdout and stderr and skip
post-deployment service checks. Use `-vv` to see native output and keep the checks. The terminal may
show secrets at `-vv` and above.

| `--progress` | Behavior |
|:---|:---|
| `auto` (default) | Live board on a terminal. Pipelines, CI and non-interactive sessions use plain output. |
| `tui` | Request a live board. Falls back to plain output if stderr is redirected or `TERM=dumb`. |
| `plain` | Print events to stderr without redrawing the screen. |
| `raw` | Use Ansible directly for interactive or custom plays. Native output may contain secrets. |

JSON and YAML take precedence over all display options and return one `pig.sty.deploy/v1` result
without subprocess output or a log path. After a successful playbook exit, `data.services.status` is
`passed`, `failed`, `unknown` or `skipped`. See `data.services.checks` for individual results or `data.services.reason` when PIG skips all checks.

PIG supplies a temporary callback for progress. No extra Python package or playbook edit is required.
Missing events never cause PIG to restart the playbook.

If you set `callback_plugins` in `ansible.cfg`, PIG uses `ansible-config dump --format json` to find
your callback directories. If that lookup fails, PIG keeps your configuration and runs the playbook
once without progress events. On older controllers without JSON support, set
`ANSIBLE_CALLBACK_PLUGINS` to your colon-separated callback directories to keep both features.

### Finding the Ansible log {#deploy-log}

Each invocation that starts Ansible saves its stdout and stderr together in a new file under
`~/.pig/logs/deploy/` on the controller, including quiet, raw and structured runs. The directory
is private (`0700`) and each timestamped file has mode `0600`. Live boards print `Ansible log` once above the progress area.
Plain mode prints the path at the end. With `-qqq` the path appears only on playbook failure.
Check that file before considering another deployment.
If PIG cannot create or finish the log, it warns in text mode and preserves the playbook result.

> [!WARNING]
> The transcript and native output may contain secrets. Use `--no-log` to disable PIG's
> transcript for this run. It is separate from `--log-path` and any logging configured in
> Ansible itself. PIG keeps these files until you remove them. Review them before sharing.

## sty status {#sty-status}

Check the supported services across a static Inventory from the controller at any time.
If you deployed a candidate, use the same `-H` and `-i`. Use `pig status` to inspect the local environment.

```bash
pig sty status
pig sty status -H /srv/pigsty -i /srv/pigsty/candidate.yml -o json
```

Read one row per host. `ok` means the check passed. The Patroni column shows the observed role.
A dash marks a disabled or undeclared service. Reasons for `failed` and `unknown` appear below the table.

| Service | Observation |
|:---|:---|
| PostgreSQL, PgBouncer | PostgreSQL protocol handshake without a login or SQL |
| Patroni | `/patroni` reports a running instance and a recognized role. Leader counts are checked per cluster, allowing switchovers |
| Grafana | `/api/health` reports database status `ok`. On HTTP 301 or 302, PIG checks `/ui/api/health` at the same address |
| VictoriaMetrics | `/health` returns `OK` |
| etcd | TCP reachability only. This gives no evidence of quorum |
| Vault / OpenBao | HTTPS `/v1/sys/health` reports an initialized, unsealed member. Active and standby members qualify |
| MinIO / Silo | `/minio/health/cluster` returns HTTP 200 with an empty body. HTTPS is the default |

The Inventory must pass static validation and declare at least one host. Every host key must be a literal IPv4 address.
Labs using the template addresses can run `pig sty status` directly. Sample addresses and passwords still affect
[deployment readiness](#sty-check). Service checks use neither SSH nor login credentials.
Redirected addresses, conflicting ports and unresolved settings produce `unknown`.
TLS checks use the project's `files/pki/ca/ca.crt`. Without a usable CA, the check stays `unknown` and skips the connection.
PIG runs up to eight checks concurrently, allowing three seconds per check and 30 seconds overall.

JSON and YAML use `data.kind=pig.sty.verify/v1`. See `data.status` for the overall result and `data.checks` for individual
`passed`, `failed`, `unknown` or `disabled` entries. Failures, incomplete observations and empty sets of applicable checks
return a nonzero [exit code](/cmd/#automation). Application logins, replication lag, backups and recovery require separate checks.
For controller and SSH readiness before deployment, use [`pig sty check`](#sty-check).

### sty verify {#sty-verify}

`pig sty verify` is an alias for `pig sty status` with the same options, result format and exit codes.

## sty list {#sty-list}

List available Pigsty releases.

```bash
pig sty list      # recent releases
pig sty list all  # every release
pig sty list 4    # from the latest stable 4.x release onward
```

A version prefix matches whole components: `1.1` does not match `1.10`.

For JSON or YAML, use `data.result.source` and `data.result.releases`. Releases follow the table order and contain `version`, `download_url` and, when available, `checksum`.
Both `list` and `get` retain `data.captured_output` for existing clients. Omit the version to use the default. An explicitly blank version fails with exit code 2.

## sty get {#sty-get}

Download a Pigsty release tarball without extracting it, for example to copy it to an offline host.

```bash
pig sty get        # latest release into /tmp
pig sty get {{< param pigsty_version >}}  # a specific version
pig sty get -m     # prefer the pigsty.cc mirror
```

Each download queries the release list. If both repositories return usable lists, the international list takes precedence.
With `-m`, the archive URL points to the China mirror and retains any checksum from the selected list.

On success, `data.result.releases` contains the selected release and `data.result.path` identifies the local archive, including a verified cache hit.
With `-m`, consult the release's `download_url` for the archive location. `source` identifies the version list.

## sty grafana {#sty-grafana}

Pigsty's monitoring dashboards are JSON files under `~/pigsty/files/grafana`. `sty grafana` (alias
`gf`) moves them between that directory and a running Grafana through its HTTP API: load them after
a fresh install or after editing the files, and export them after editing dashboards in the UI.

```bash
pig sty grafana info             # check health and credentials
pig sty grafana init             # load all, then set the home page
pig sty grafana load pgsql       # load one folder (or one JSON file)
pig sty grafana dump             # export all remote dashboards to the local files
pig sty grafana list             # list remote dashboards
pig sty grafana clean --dry-run  # preview which dashboards clean would delete
pig sty grafana lang zh-Hans     # set the organization and user language
pig sty grafana style dark       # dark, light, or auto
```

### Operations {#select-the-operation-scope}

The optional `PATH` selects the whole dashboard directory, one folder in it, or one JSON file. The
default is `<PIGSTY_HOME>/files/grafana`.

| Command | What it does |
|:---|:---|
| `info` / `i` | Check Grafana health; with credentials, also report the organization, dashboard counts, and preferences |
| `list` / `ls` | List all dashboards in the current organization |
| `load [PATH]` | Create or update dashboards from local files; other remote dashboards are kept |
| `boot` | Rename the organization to Pigsty, star the `pigsty` dashboard, and make it the home page |
| `init [PATH]` | `load` the whole directory, then `boot`; boot is skipped if any load fails |
| `dump [PATH]` | Export remote dashboards into local files; `-d DIR` exports everything to another directory. Never deletes local files |
| `clean [PATH]` | Delete the remote dashboards that the local files declare |
| `lang LANG` / `style MODE` | Set the language or theme for the organization and the current user |
{.full-width}

> [!WARNING]
> `clean` deletes remote dashboards whose UIDs appear in the selected files, then deletes selected folders that are empty. `--all` selects the entire organization, including manually created dashboards, and is mutually exclusive with a path. Preview with `--dry-run`. Run the command again to confirm interactively, or pass `--yes` in a script.

### Connection and credentials {#grafana-credentials}

Each setting comes from the first source that has it:

| Setting | Option | Environment | Inventory (`all.vars`) | Default |
|:---|:---|:---|:---|:---|
| Endpoint | `--endpoint` | `GRAFANA_ENDPOINT` | `grafana_endpoint` | `http://i.pigsty/ui` |
| User | `--username` | `GRAFANA_USERNAME` | `grafana_admin_username` | `admin` |
| Password | `--password-file` or `--password` | `GRAFANA_PASSWORD` | `grafana_admin_password` | none |
{.full-width .wide .expand}

On a Pigsty controller this usually means no options at all: the password comes from `pigsty.yml`.
Prefer `--password-file`, which must be readable only by its owner. A value passed with `--password`
is visible to other users in the process list and stays in your shell history.

The client verifies TLS certificates, does not follow redirects, and limits request time and
response size.

### Dashboard formats {#legacy-dashboards-and-schema-v2-resources}

`load` accepts both classic dashboard JSON and Grafana schema v2 resources
(`apiVersion: dashboard.grafana.app/v2`). In both cases the file name without `.json` must equal the
dashboard UID (`uid` for classic JSON, `metadata.name` for v2), and dashboards sit at most one folder
deep; the folder name becomes the Grafana folder UID.

`dump` writes classic JSON unless the local file already exists in v2 form; then it exports the v2
resource. Other `dashboard.grafana.app` versions are not supported.

## Design records {#design-records}

- [Prepare a Pigsty controller with one command](/design/sty-setup/)
- [Deployment scope and verification](/design/sty-deployment-flow/)
- [Native sty boot](/design/native-sty-boot/)
- [Native sty conf](/design/native-sty-conf/)
- [Deployment progress](/design/deploy-progress/)
- [Native Grafana Management](/design/native-grafana-management/)
- [Use the CMDB Pigsty Already Has](/design/existing-cmdb-boundary/)
