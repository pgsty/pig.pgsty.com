---
title: "pig sty"
description: "Install Pigsty from a controller node: download it, prepare Ansible, generate the configuration, and deploy"
weight: 150
icon: fas fa-server
categories: [Reference]
tags: [sty]
---

Pigsty is deployed from one controller node, which runs Ansible against the hosts declared in its
Inventory (`pigsty.yml`). `pig sty` handles the controller side: it downloads Pigsty, gets Ansible
working (online or from an offline package), generates `pigsty.yml` from a template, and starts
the deployment playbook. It also loads and exports the Grafana dashboards that ship with Pigsty.

Use [`pig inventory`](/inventory/) to review or edit the generated configuration, and
[`pig do`](/do/) to run individual administration playbooks after deployment.

## Install Pigsty {#quick-start}

Check `pig sty --help` for `setup`. If present, run `pig sty setup` to prepare the controller. Use `--plan` for a full preview.

```bash
pig sty setup
pig inv edit      # optional
pig sty deploy    # deploy when ready
```

[Edit the Inventory](/inventory/#inv-edit) if needed. Check hosts, passwords and the playbook before running [`pig sty deploy`](#sty-deploy). Deployment starts immediately.

Use the individual commands below if your version lacks `setup`, or if you need finer control, a different Inventory or a specific offline package. Skip the first three steps if setup has already completed.

1. Download Pigsty into `~/pigsty`.

   ```bash
   pig sty init
   ```

1. Make the controller able to run Ansible. Boot installs Ansible and its Python dependencies,
   configures package repositories, and stages an offline package if one is present.

   ```bash
   pig sty boot
   ```

1. Generate `pigsty.yml` from the stock template with random passwords. If a custom template already contains passwords you need to keep, omit `-g`.

   ```bash
   pig sty conf -g
   ```

1. Review the target hosts and settings, then validate the file.

   ```bash
   pig inventory edit
   pig inventory validate
   ```

1. Deploy.

   ```bash
   pig sty deploy
   ```
{.steps}

The [Pigsty installation guide](https://pigsty.io/docs/setup/install/) covers the deployment
itself, including hardware, network, and template choices.

| Command | Purpose |
|:---|:---|
| [`sty setup`](#sty-setup) | Install the project, prepare the controller and verify the standard Inventory |
| [`sty init`](#sty-init) | Download and extract Pigsty |
| [`sty boot`](#sty-boot) | Prepare Ansible, repositories, and an offline package on the controller |
| [`sty conf`](#sty-conf) | Generate and validate `pigsty.yml` from a template |
| [`sty deploy`](#sty-deploy) | Run the deployment playbook |
| [`sty list`](#sty-list) / [`sty get`](#sty-get) | List or download Pigsty releases |
| [`sty grafana`](#sty-grafana) | Load, export, and clean Grafana dashboards; alias `gf` |
{.full-width}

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

Supply up to ten IPv4 addresses after the template to replace its placeholders in order. Include the template name
even for a single address. Setup detects the address when omitted. If the choice is ambiguous, it prompts in a terminal
and requires an explicit address in unattended mode. Both `-s` and build templates reject explicit addresses.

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
  If PKI remains, restore its matching Inventory first. A requested `-v` must match the local version.
  Use Git to update a checkout. For other projects, preview a source refresh with `--force --plan`.
- New installations select the latest release by default. If the release list is unavailable and no version was requested,
  the community edition tries the highest versioned source archive in `/www/pigsty/`. Use `-d` with a full `-v` to reuse a downloaded source archive.
  Execution can probe the network. Use [sty boot](#sty-boot) to specify an offline repository package path.
- Setup preserves every existing `pigsty.yml`, including a sample. Omit the template, addresses and configuration options on repeat runs.
  To regenerate, use [sty conf](#sty-conf) with `-O` and an unused path, then compare with [inv diff](/inventory/#inv-diff).
  For a template with custom passwords, choose `--generate` or `--generate=false` explicitly.
- Setup rejects global `-i`. If the environment, PIG configuration or `ansible.cfg` selects another Inventory, a dynamic script or CMDB,
  inspect `pig inv status -H <Home>` and use the individual commands.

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
and the [Ansible profile of inv check](/inventory/#inv-check) with `local_ready=false`.

The terminal and `next_actions` show the same sequence. When ready, setup suggests an optional `pig inv edit` followed by `pig sty deploy`.
For drafts, it only suggests `pig inv edit`. Complete the Inventory first. Both commands include `-H` for an explicit or non-default Home.

On failure, inspect `data.stages`, `data.changed`, `data.repository_rollback` and `data.warnings`.
Package, locale and localhost SSH changes may persist even if the project was never published.
Template selection does not change the [deploy](#sty-deploy) playbook. For a slim installation, run `slim.yml` separately.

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
| `-p`, `--path` | Installation directory (default `~/pigsty`) |
| `-f`, `--force` | Overwrite an existing installation directory |
| `-m`, `--mirror` | Prefer the `pigsty.cc` mirror |
| `-d`, `--dir` | Download directory for the tarball (default `/tmp`) |
| `--accept-eula` | Accept the Pigsty Pro EULA without a prompt (Pro releases only) |
{.full-width}

With `-f`, PIG stages a copy of the installation, overlays the release and then replaces the target directory. It preserves an existing `pigsty.yml`, local PKI and user-added files. A root-only archive fails before replacement. New directories receive their archive permissions after extraction.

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
1. Initializes `~/pigsty` if the directory is missing.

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

Pigsty ships configuration templates under `~/pigsty/conf`: single node, HA clusters, PostgreSQL
forks, applications, and more. `sty conf` turns one of them into `pigsty.yml` and fills in what is
specific to your environment: host IPs, region, PostgreSQL version, and passwords. The result is
validated before it is written.

```bash
pig sty conf -g                 # default template (meta), random passwords
pig sty conf rich -g            # another template
pig sty conf ha/trio -g --ip 10.0.0.10,10.0.0.11,10.0.0.12
pig sty conf rich -v 17         # PostgreSQL 17 instead of the template default
pig sty conf -m                 # China-region mirrors
pig sty conf -s                 # keep placeholder IPs, skip SSH/sudo checks
pig sty conf full -g -O ha.yml  # write to another file
```

| Option | Description |
|:---|:---|
| `-c`, `--conf` | Template name; same as the positional argument, use one or the other |
| `-g`, `--generate` | Generate 24-character random passwords for the [listed keys and placeholders](#structural-mutations), including keys with custom values |
| `--ip` | Up to ten comma-separated IPv4 addresses for the template's placeholder IPs |
| `-v`, `--version` | PostgreSQL major version: `15` to `19`, or `20` for the beta |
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

The output path is relative to the Pigsty directory unless it is absolute. The file is written
with mode `0600` because it holds passwords. If anything fails, the existing output file is left
unchanged.

### What conf changes {#structural-mutations}

| Input | Change to the template |
|-------|-----------------|
| `--ip A,B,...` | Replaces the placeholders `10.10.10.10`, `10.10.10.11`, ... `10.10.10.19` in order |
| no `--ip` | Uses the controller's IPv4 address for `10.10.10.10`; asks when there are several, and fails under `-n` or structured output |
| `-g` | Sets random values for `grafana_admin_password`, `pg_admin_password`, `pg_monitor_password`, `pg_replication_password`, `patroni_password`, `haproxy_admin_password`, `minio_secret_key`, `etcd_root_password`, `mysql_root_password`, `mysql_monitor_password`, `mysql_cluster_password`, and the documented `DBUser.*`, `S3User.*`, and `Vibe.Coding` placeholder passwords |
| `-v N` | Sets the PostgreSQL major version. Explicit locale settings take precedence over generated defaults. Templates that omit the global major inherit PG 18 for package alias rewrites. For PG 20, conf adds `beta` to global repository module lists containing `pgsql`. |
| `-r` / `-m` | Writes `all.vars.region`; `china` also turns on the template's Docker and pip mirrors |
| `--domain NAME` | Replaces the exact `i.pigsty` token, not names that merely contain it |
| `-x` | Writes `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, and `NO_PROXY` into `all.vars.proxy_env` |
| fewer than 4 CPUs | Switches `node_tune` and `pg_conf` to the `tiny` profiles |
{.full-width}

Without `-r` or `-m`, conf detects the region from network conditions and writes it, replacing the
template's own value. Build templates under `conf/build/` keep their placeholder IPs and skip
the controller's SSH/sudo checks.

On PG 19, conf retains the Citus packages, preload libraries, and database extensions. It removes optional TimescaleDB entries from declarations targeting that major. Older `pg19.yml` templates also drop the `beta` repository.

`ha/citus` and `build/oss` accept 15–19. `fat`, `rich`, `vibe`, `docker`, `supabase`, `app/supa`, `fork/pgsql`, `demo/demo`, and `demo/saas` accept 15–18. `app/jumpserver` accepts 16–19. `pg19` selects 19. Omit `-v` for `demo/kernel`, which sets each cluster's major independently. Unsupported combinations exit with code 2 before preflight. OpenHalo defaults to 19. If your Pigsty checkout includes `fork/mimus`, it requires 19 and installs the `mimus` and `mimus-extra` package groups. Babelfish defaults to 18 and also accepts 17.

IvorySQL and PGTDE templates that default to 19 also accept 18. The older PGTDE template shipped with Pigsty v4.6.0 selects 18. For a fork pinned in Inventory, a child group or host inherits `pg_mode` and can supply its own `pg_version`. The `fat` template accepts 15–18 and keeps all four majors in its offline package lists. For example, `fat -v 17` changes the instance alias `pg18-gis` to `pg17-gis` and preserves a literal package name such as `vendor-pg18-addon`.

Mongo uses 16–18 with the v4.6.0 package set. To select 19 with the current template, the deployment hosts need PG 19 DocumentDB packages (EL 9/10, Debian 12/13, or Ubuntu 22.04/24.04/26.04). On EL 8 use 18 or earlier. The controller may generate an Inventory for hosts running another OS.

Generated passwords are written only to `pigsty.yml`; the command output names the identifiers it
changed, not their values.

### Preflight and validation {#preflight-and-validation}

Before writing, conf checks the operating system, package manager, controller resources, SSH to
the admin IP, sudo, and Ansible. These problems are reported as warnings. Argument, template, and
validation errors stop the command. The result must pass [inventory
validation](/inventory/#inv-validate), and also `ansible-inventory` parsing when Ansible is installed.

### Structured output {#conf-structured-output}

`-o json` or `-o yaml` returns a `pig.sty.configure/v1` result with the resolved template (for
example `ha/full` for input `full`), output path, region, IPs, PostgreSQL version, generated password
identifiers, and warnings.

## sty deploy {#sty-deploy}

Run Pigsty's `deploy.yml` playbook against the active Inventory. Older Pigsty releases that have
only `install.yml` run that instead.

```bash
pig sty deploy                    # live progress in a terminal
pig sty deploy --progress=plain   # one event per line
pig sty deploy --progress=raw     # native Ansible output and prompts
```

> [!WARNING]
> Choose one invocation. Each starts deployment immediately and can change every host in the Inventory.
> There is no confirmation prompt or `--yes` gate. Run `pig inventory status` and `pig inventory validate`
> first. To interrupt, press Ctrl+C. In every output mode PIG forwards `SIGINT` and `SIGTERM` to
> `ansible-playbook` and waits for it to exit. Changes already made remain in place.

Deploy uses the Inventory that `pig inventory status` reports (see [source
selection](/inventory/#source-selection)) and passes it to Ansible explicitly. That source must be
a regular file; a missing file is an error, not a fallback to another inventory.

### Reading deployment progress {#deploy-progress}

The board tracks 24 steps across preparation, platform setup, services and PostgreSQL.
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

The board, event window and failure messages identify hosts by their Inventory IP address or
`localhost`. For an alias such as `pg-test-1`, PIG prefers a literal IP set directly on that host
in `ansible_host`. Otherwise it shows a short, valid DNS-style Inventory name. Only hosts without
a usable label appear as `host #N`. With enough space, the board lists up to four hosts together.
For larger batches it highlights the host that has been waiting longest.

When the playbook runs primary, replica or PgBouncer readiness checks, the recap shows passes
over checked hosts for each service. A recheck replaces the previous result for that host. PIG omits
these counts if events were lost. The numbers describe checks during deployment. PIG does not
open extra connections to check current service health.

### Choosing the level of detail {#deploy-verbosity}

The live window below the status area holds up to ten recent lines. Narrow terminals compress
the board. Short terminals show fewer lines. Choose one level before starting the deployment.

| Option | What you see |
|:---|:---|
| `-qqq` | Silent on success. Failures include the log path when available. |
| `-qq` | Final recap and log path. |
| `-q` | Board without the event window. Plain output shows plays, milestones and issues. |
| Default | Board with plays, tasks, changes, retries and issues. |
| `-v` | Add per-host starts, results and loop events. |
| `-vv` | Show recent native Ansible lines below the board. Plain mode streams them to stderr. |
| `-vvv` | Stream the full native output, even when a board was requested. |

Repeat either `-q` (`--quiet`) or `-v` (`--verbose`) up to three times. PIG forwards the selected
number of `v` flags to Ansible. Combining the two families or using `-q` with `--progress=raw` is an error.

| `--progress` | Behavior |
|:---|:---|
| `auto` (default) | Live board on a terminal. Pipelines, CI and non-interactive sessions use plain output. |
| `tui` | Request a live board. Falls back to plain output if stderr is redirected or `TERM=dumb`. |
| `plain` | Print events to stderr without redrawing the screen. |
| `raw` | Use Ansible directly for interactive or custom plays. Native output may contain secrets. |

JSON and YAML take precedence over all display options and return one `pig.sty.deploy/v1` result
without subprocess output or a log path.

PIG supplies a temporary callback for progress. No extra Python package or playbook edit is required.
Missing events never cause PIG to restart the playbook.

If you set `callback_plugins` in `ansible.cfg`, PIG uses `ansible-config dump --format json` to find
your callback directories. If that lookup fails, PIG keeps your configuration and runs the playbook
once without progress events. On older controllers without JSON support, set
`ANSIBLE_CALLBACK_PLUGINS` to your colon-separated callback directories to keep both features.

### Finding the Ansible log {#deploy-log}

Each invocation that starts Ansible saves its stdout and stderr together in a new file under
`~/.pig/logs/deploy/` on the controller, including quiet, raw and structured runs. The directory
is private (`0700`) and each timestamped file has mode `0600`. In text mode look for
`Ansible log` at the end of the run. Check that file before considering another deployment.
If PIG cannot create or finish the log, it warns in text mode and preserves the playbook result.

> [!WARNING]
> The transcript and native output may contain secrets. Use `--no-log` to disable PIG's
> transcript for this run. It is separate from `--log-path` and any logging configured in
> Ansible itself. PIG keeps these files until you remove them. Review them before sharing.

## sty list {#sty-list}

List available Pigsty releases.

```bash
pig sty list      # recent releases
pig sty list all  # every release
pig sty list 4    # from the latest stable 4.x release onward
```

A version prefix matches whole components: `1.1` does not match `1.10`.

## sty get {#sty-get}

Download a Pigsty release tarball without extracting it, for example to copy it to an offline host.

```bash
pig sty get        # latest release into /tmp
pig sty get {{< param pigsty_version >}}  # a specific version
pig sty get -m     # prefer the pigsty.cc mirror
```

Each download queries the release list. If both repositories return usable lists, the international list takes precedence.
With `-m`, the archive URL points to the China mirror and retains any checksum from the selected list.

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
| `info` | Check Grafana health; with credentials, also report the organization, dashboard counts, and preferences |
| `list` | List all dashboards in the current organization |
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

- [Native sty boot](/design/native-sty-boot/)
- [Native sty conf](/design/native-sty-conf/)
- [Deployment progress](/design/deploy-progress/)
- [Native Grafana Management](/design/native-grafana-management/)
- [Use the CMDB Pigsty Already Has](/design/existing-cmdb-boundary/)
