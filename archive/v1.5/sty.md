---
title: "pig sty"
description: "Install Pigsty from a controller node: download it, prepare Ansible, generate the configuration, and deploy"
weight: 150
icon: fas fa-server
categories: [Reference]
tags: [sty]
---

Run `pig sty` (also `pig pigsty` or `pig s`) on the controller. It prepares the Pigsty distribution and its Ansible environment, generates `pigsty.yml`, and runs the deployment against the hosts declared there.

## Install Pigsty {#quick-start}

Use the account that will run Ansible. This PIG edition accompanies Pigsty 4.4.0. The release below is a Pigsty distribution, distinct from the PIG executable. See [Install PIG](/install/) for the executable.

```bash
pig sty init -v v4.4.0  # extract Pigsty 4.4.0 into ~/pigsty
pig sty boot            # prepare Ansible on the controller
pig sty conf -g         # generate pigsty.yml with random passwords
vi ~/pigsty/pigsty.yml  # review target hosts and credentials
```

After reviewing the Inventory, run `pig sty deploy` from the controller. The playbook changes the declared hosts immediately.

## sty init {#sty-init}

Download a Pigsty source tarball and extract it. An unqualified `init` resolves the latest Pigsty release available from the repository.

```bash
pig sty init -v v4.4.0                          # pin the Pigsty release
pig sty init -v v4.4.0 -p ~/pigsty-lab -d /tmp  # choose the installation and download directories
```

With an existing directory, use `-f, --force` to overlay the archive. Existing `pigsty.yml` and PKI material under `files/pki/` are protected. A valid Pro license triggers an interactive EULA prompt.

A positional version also works.

`-m, --mirror` selects the pigsty.cc download mirror.

## sty boot {#sty-boot}

Run `bootstrap` from the installed Pigsty directory. The script prepares the controller's Ansible environment. Run it as the controller administrator with sudo access for system packages and repositories.

```bash
pig sty boot -r china                # select the regional upstream repositories
pig sty boot -k -p /var/tmp/pkg.tgz  # use this offline archive and keep existing repos
```

`-r, --region`, `-p, --path` and `-k, --keep` become the script's `-r`, `-p` and `-k`. Give no positional arguments. The installed script controls package selection and offline extraction. After it completes, check `ansible-playbook --version` before configuring the deployment.

`-m, --mirror` selects `china`. Choose either `--mirror` or `--region`.

## sty conf {#sty-conf}

Generate a static Inventory from a template under the Pigsty directory. The default template is `conf/meta.yml`. `-g` replaces known demonstration passwords with generated credentials. Run as the deployment account so it can read the resulting file.

```bash
pig sty conf -g                           # generate pigsty.yml with fresh passwords
pig sty conf -c rich -g -v 17 -O lab.yml  # generate another Inventory for PostgreSQL 17
```

### Choose a template and output file {#template-and-output-paths}

Use `-c, --conf MODE`. Native configuration rejects a positional mode. Specify the installed template name relative to `conf/` and omit `.yml`. `--raw` delegates configuration to the installed shell script, whose own options and output apply.

`-O, --output-file` selects a path relative to Pigsty home or an absolute path. The default is `pigsty.yml`. Lowercase `-o` selects the command's output format.

### Set addresses, passwords and PostgreSQL version {#structural-mutations}

```bash
pig sty conf -c meta --ip 10.0.0.10 -g  # replace the template's primary IP
```

`--ip` takes one IPv4 address for the `10.10.10.10` placeholder. Use `-s, --skip` to keep the placeholder. `-n, --non-interactive` fails on ambiguous local addresses instead of asking which one to use.

`-v, --version` selects PostgreSQL 14–18, with 19 available explicitly as a beta. Generic templates honor this override. A version-pinned template can keep its declared major. `-p, --port` controls the SSH preflight port and `-x, --proxy` writes proxy settings from the environment.

When a generic template requests PostgreSQL 19, PIG adds the `beta` repository module to supported repository lists containing `pgsql`.

`-r, --region` selects repositories. `-m, --mirror` is shorthand for `--region china`. Check `all.vars.region` in the result if the template already selects a region.

### Preflight and validation {#preflight-and-validation}

Review warnings about the operating system, packages, Ansible, SSH, sudo and controller resources before deploying.

PIG parses the rendered YAML before writing it. Restrict the file's permissions yourself because the file contains the generated credentials.

### Inspect the configuration result {#conf-structured-output}

`pig sty conf -g -o json` generates the Inventory and returns a configuration result with the template, output path and warnings. `-g` writes password values to the Inventory.

## sty deploy {#sty-deploy}

```bash
pig sty deploy  # run the deployment playbook
```

Run as the Pigsty administrator with SSH access to the targets and the privilege escalation the playbooks require. PIG requires `ansible-playbook` and checks the configured Inventory before starting.

PIG prefers `deploy.yml` in the Pigsty directory and falls back to `install.yml` when only that playbook exists.

`sty install` and `sty ins` are aliases for `sty deploy`.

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
pig sty get v4.4.0 -d /tmp  # download /tmp/pigsty-v4.4.0.tgz
```

`get` leaves the tarball compressed, ready to transfer to another controller. `-v, --version` also selects the release. The default download directory is `/tmp`.

Add `-m` to `get` or `list` for the China mirror.

## Design records {#design-records}

- [Native sty conf](/design/native-sty-conf/)

---

[PIG v1.5.1](https://github.com/pgsty/pig/tree/aa98bcad69adfe670858772e0f1e60d869f4cd70) · [Original manual](https://github.com/pgsty/pigsty.io/blob/2cdcc08a321141b997adf5ac725d9f756b502cb6/content/docs/pig/sty.md)

Controller setup checked against the release's bootstrap, configuration and playbook commands.
