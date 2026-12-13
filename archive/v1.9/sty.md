---
title: "pig sty"
description: "Install Pigsty from a controller node: download it, prepare Ansible, generate the configuration, and deploy"
weight: 150
icon: fas fa-server
categories: [Reference]
tags: [sty]
---

Run `pig sty` (also `pig pigsty` or `pig s`) on the controller. It prepares the Pigsty distribution and its Ansible environment, generates `pigsty.yml`, and runs the deployment against the hosts declared there.

After deployment, use `sty grafana` to load or export monitoring dashboards.

## Install Pigsty {#quick-start}

Use the account that will run Ansible. This PIG edition accompanies Pigsty 4.5.0. The release below is a Pigsty distribution, distinct from the PIG executable. See [Install PIG](/install/) for the executable.

```bash
pig sty init -v v4.5.0  # extract Pigsty 4.5.0 into ~/pigsty
pig sty boot            # prepare Ansible on the controller
pig sty conf -g         # generate pigsty.yml with random passwords
pig inventory edit      # review addresses, credentials and hosts
pig inventory validate  # check the declarations
```

After reviewing the Inventory, run `pig sty deploy` from the controller. The playbook changes the declared hosts immediately.

## sty init {#sty-init}

Download a Pigsty source tarball and extract it. An unqualified `init` resolves the latest Pigsty release available from the repository.

```bash
pig sty init -v v4.5.0                          # pin the Pigsty release
pig sty init -v v4.5.0 -p ~/pigsty-lab -d /tmp  # choose the installation and download directories
```

Give one version, either positionally or with `-v, --version`. `--path` selects the installation directory and `--dir` the tarball cache. `-f, --force` overlays release files on a staged copy before replacing the directory. It preserves an existing `pigsty.yml`, `files/pki/` and unrelated files. Pigsty Pro requires agreement to the EULA. Use `--accept-eula` for unattended Pro installation.

`-m, --mirror` selects the pigsty.cc download mirror.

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
1. Sets up key-based SSH from your account to `127.0.0.1`, and initializes `~/pigsty` if it is
   missing.

A failure to get Ansible working fails the command. Problems in the last stage (SSH, locale,
`~/pigsty`) are reported as warnings so you can fix them by hand.

### Online or offline {#source-selection-and-modes}

With no `--path`, boot looks for `/tmp/pkg.tgz`. It accepts an automatically discovered archive only if it is a regular file owned by root or the invoking sudo user, with group and other write permissions clear. An unsafe candidate produces a warning. An invalid explicit path or URL fails the command.

Boot reuses a complete repository at `/www/pigsty` in preference to unpacking a tarball. It prepares the offline repository even on a controller that already runs Ansible. Offline package installation uses `pigsty-local`. Online installation configures the `node` and `pigsty` repository modules.

Online setup prepares Pigsty's signing key. Failure with an implicitly selected key produces a warning. An explicitly configured signing key must be usable.

### Repository replacement and recovery {#repository-replacement-and-recovery}

By default boot backs up the controller's repository definitions before writing new ones. If
repository setup or package installation fails, it restores the backup and reports whether the
restore worked. Use `-k` when the existing repositories are managed by another tool and must stay
as they are.

### Inspect the bootstrap result {#boot-structured-output}

`pig sty boot -o json` reports `pig.sty.boot/v2` with the Ansible, repository, SSH and Pigsty-directory results. The mode is `ready` when Ansible already works and there is no offline source, `offline` for a local repository, `online` for regional repositories, or `existing` when `--keep` falls back to existing definitions.

## sty conf {#sty-conf}

Generate a static Inventory from a template under the Pigsty directory. The default template is `conf/meta.yml`. `-g` replaces known demonstration passwords with generated credentials. Run as the deployment account so it can read the resulting file.

```bash
pig sty conf -g                        # generate pigsty.yml with fresh passwords
pig sty conf rich -g -v 17 -O lab.yml  # generate another Inventory for PostgreSQL 17
```

### Choose a template and output file {#template-and-output-paths}

Give one positional mode or `-c, --conf MODE`. A nested template needs its path relative to `conf/`. For example, `ha/full` selects `conf/ha/full.yml`. Specify the template actually present in the installed Pigsty release.

`-O, --output-file` selects a path relative to Pigsty home or an absolute path. The default is `pigsty.yml`. Lowercase `-o` selects the command's output format.

### Set addresses, passwords and PostgreSQL version {#structural-mutations}

```bash
pig sty conf ha/trio --ip 10.0.0.10,10.0.0.11,10.0.0.12 -g  # map three template IPs in order
pig sty conf --domain infra.example.com -g                  # replace the template domain
```

`--ip` takes up to ten distinct IPv4 addresses. They replace `10.10.10.10` through `10.10.10.19` in order. `--domain` replaces the exact `i.pigsty` token. Build templates skip IP mapping and controller SSH/sudo checks.

`-v, --version` selects PostgreSQL 14–18, with 19 available explicitly as a beta. Generic templates honor this override. A version-pinned template can keep its declared major. `-p, --port` controls the SSH preflight port and `-x, --proxy` writes proxy settings from the environment.

When a generic template requests PostgreSQL 19, PIG adds the `beta` repository module to supported repository lists containing `pgsql`.

`-r, --region` selects repositories. `-m, --mirror` is shorthand for `--region china`. Check `all.vars.region` in the result if the template already selects a region.

`-s, --skip` preserves placeholder IPs and skips the administrator SSH/sudo checks. It is exclusive with `--ip`. `-n, --non-interactive` requires an unambiguous local address or an explicit `--ip`.

### Preflight and validation {#preflight-and-validation}

Review warnings about the operating system, packages, Ansible, SSH, sudo and controller resources before deploying.

The completed Inventory must pass Pigsty validation. PIG also checks it with `ansible-inventory` when available. A successful configuration atomically writes an owner-only file (mode `0600`).

### Inspect the configuration result {#conf-structured-output}

`pig sty conf -g -o json` generates the Inventory and returns `pig.sty.configure/v1`, including the template, output path and warnings. `-g` writes password values to the Inventory.

## sty deploy {#sty-deploy}

```bash
pig sty deploy  # run the deployment playbook
```

Run as the Pigsty administrator with SSH access to the targets and the privilege escalation the playbooks require. PIG requires `ansible-playbook` and checks the configured Inventory before starting.

PIG prefers `deploy.yml` in the Pigsty directory and falls back to `install.yml` when only that playbook exists.

From Pigsty home, PIG runs `ansible-playbook deploy.yml` (or its fallback) without passing `-i`. Ansible uses its own configured inventory. If you checked an alternate file, set the inventory in `ansible.cfg` or run the playbook yourself with its absolute `-i` path.

> [!WARNING]
> Deployment starts without a PIG confirmation prompt. Review the hosts, network settings and passwords in the Inventory that Ansible will actually use.

## sty list {#sty-list}

```bash
pig sty list      # list Pigsty releases since v3.0.0
pig sty list all  # start the listing at v1.0.0
```

A positional release sets the starting version of the listing.

## sty get {#sty-get}

```bash
pig sty get v4.5.0 -d /tmp  # download /tmp/pigsty-v4.5.0.tgz
```

`get` leaves the tarball compressed, ready to transfer to another controller. `-v, --version` also selects the release. The default download directory is `/tmp`.

Add `-m` to `get` or `list` for the China mirror.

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
> `clean` deletes dashboards in Grafana. By default it deletes only the dashboards whose UIDs appear
> in the selected local files. `clean --all` deletes every dashboard and folder in the organization,
> including ones you created by hand. Run it with `--dry-run` first; it then asks for confirmation,
> or takes `--yes` in scripts.

`init` accepts a dashboard root. Use `load` for a single folder or file. For `dump`, give either `-d, --dir DIR` or one positional path. Previewing a cleanup is a separate run from applying it.

```bash
pig sty grafana boot                   # set the existing pigsty dashboard as home
pig sty grafana clean pgsql --dry-run  # list UIDs selected from the local pgsql folder
```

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
- [Native Grafana Management](/design/native-grafana-management/)
- [Use the CMDB Pigsty Already Has](/design/existing-cmdb-boundary/)

---

[PIG v1.9.0](https://github.com/pgsty/pig/tree/9eb5488847ea34827a74c9f8bb7b2dd3778f5190) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/c2d435e7568a20f80bb02bad9d8c3ac99c8a428e/content/sty.md)

Controller setup checked against the release's bootstrap, configuration and playbook commands.
