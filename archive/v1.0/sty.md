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

Use the account that will run Ansible. This PIG edition accompanies Pigsty 4.0.0. The release below is a Pigsty distribution, distinct from the PIG executable. See [Install PIG](/install/) for the executable.

```bash
pig sty init -v v4.0.0  # extract Pigsty 4.0.0 into ~/pigsty
pig sty boot            # prepare Ansible on the controller
pig sty conf -g         # generate pigsty.yml with random passwords
vi ~/pigsty/pigsty.yml  # review target hosts and credentials
```

After reviewing the Inventory, run `pig sty deploy` from the controller. The playbook changes the declared hosts immediately.

## sty init {#sty-init}

Download a Pigsty source tarball and extract it. An unqualified `init` resolves the latest Pigsty release available from the repository.

```bash
pig sty init -v v4.0.0                          # pin the Pigsty release
pig sty init -v v4.0.0 -p ~/pigsty-lab -d /tmp  # choose the installation and download directories
```

With an existing directory, use `-f, --force` to overlay the archive. Existing `pigsty.yml` and PKI material under `files/pki/` are protected. A valid Pro license triggers an interactive EULA prompt.

A positional version also works.

## sty boot {#sty-boot}

Run `bootstrap` from the installed Pigsty directory. The script prepares the controller's Ansible environment. Run it as the controller administrator with sudo access for system packages and repositories.

```bash
pig sty boot -r china                # select the regional upstream repositories
pig sty boot -k -p /var/tmp/pkg.tgz  # use this offline archive and keep existing repos
```

`-r, --region`, `-p, --path` and `-k, --keep` become the script's `-r`, `-p` and `-k`. Give no positional arguments. The installed script controls package selection and offline extraction. After it completes, check `ansible-playbook --version` before configuring the deployment.

## sty conf {#sty-conf}

Generate `pigsty.yml` by running the installed `configure` script in Pigsty home. The script reads the selected template under `conf/`. Review the result, especially target addresses and credentials, before running the playbook.

```bash
pig sty conf -c meta --ip 10.10.10.10  # select the meta template and controller address
pig sty conf -c full -v 16             # request PostgreSQL 16 in the full template
```

`-c, --conf` selects the template. `--ip` is passed to the script as `-i`, `-v, --version` sets the PostgreSQL major, `-r, --region` selects upstreams, and `-s, --skip` skips IP probing. Extra positional arguments follow the translated options in the script's argument list.

```bash
pig sty conf -c meta -g -o lab.yml  # generate passwords and write a separate Inventory
```

`-x, --proxy` imports proxy settings, `-p, --port` sets the SSH port and `-n, --non-interactive` forwards `-n`. Use `-g, --generate` for random passwords. The output-file shorthand is `-o`, forwarded to the script as `-o`.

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
pig sty get v4.0.0 -d /tmp  # download /tmp/pigsty-v4.0.0.tgz
```

`get` leaves the tarball compressed, ready to transfer to another controller. `-v, --version` also selects the release. The default download directory is `/tmp`.

---

[PIG v1.0.0](https://github.com/pgsty/pig/tree/dc8f34366373bd913182ecb71c6eee09ed589e92) · [Original manual](https://github.com/pgsty/pigsty.io/blob/436c6cbd96af8c424d37925b5c09e6c213efc56c/content/docs/pig/sty.md)

Controller setup checked against the release's bootstrap, configuration and playbook commands.
