---
title: "pig repo"
description: "Add the repositories that carry PostgreSQL and its extensions, or build an offline repository for hosts without internet access"
weight: 110
icon: fas fa-warehouse
categories: [Reference]
tags: [repo]
---

PGDG supplies PostgreSQL and many common extensions. Pigsty supplies additional packages, and the OS repositories supply their dependencies. Use `pig repo` (alias `r`) to add the sources for this host or to carry a local repository to a disconnected host.

## Quick start {#quick-start}

On a host with working OS repositories, inspect the PostgreSQL sources and add them alongside the existing definitions.

```bash
pig repo info pgdg               # inspect the URLs and the definitions for this OS
pig repo add pgsql -u            # write the sources and refresh metadata
pig repo status                  # inspect the host’s configured sources
```

Writing system definitions or refreshing the package index requires root or sudo. For a fresh host whose sources PIG should manage, use [repo set](#repo-set).

## Modules {#modules}

A module groups repositories into one file. PIG selects entries for the host distribution, release and CPU architecture. Use `repo list` to see which entries a module contains here.

| Module | Packages it provides |
|:---|:---|
| `pgdg` | Upstream PostgreSQL server, clients and extensions |
| `pgsql` | PGDG and the Pigsty PostgreSQL extension repository |
| `pigsty` | Pigsty infrastructure and PostgreSQL extension repositories |
| `node` | Distribution libraries, base OS packages and updates |
| `infra` | Infrastructure and monitoring tools |
| `extra` | Additional vendor repositories, including TimescaleDB where available |
| `all` | Default modules expanded to `node,pgsql,infra` |

To test PostgreSQL 19 beta, add the `beta` module on a supported host. Stable packages for PostgreSQL 14–18 use `pgsql`.

## Add or replace {#trust-and-configuration-ownership}

`repo add` writes the selected module files. `repo set` and `repo add -r` first move existing repository definitions into a backup directory. If another tool manages these files, change its configuration as well.

| System | Module file | Backup directory |
|:---|:---|:---|
| EL | `/etc/yum.repos.d/<module>.repo` | `/etc/yum.repos.d/backup/` |
| Debian / Ubuntu | `/etc/apt/sources.list.d/<module>.list` | `/etc/apt/sources.list.d/backup/` |

Replacement validates the modules first. If a later write or metadata refresh fails, PIG attempts to restore the files from that replacement. Check the reported rollback and inspect the active files before retrying. An ordinary additive request can keep successfully written modules when another fails.

## Inspect repositories {#inspect-repositories}

### repo list {#repo-list}

List the modules and repositories available on this host's OS and architecture.

```bash
pig repo list                    # filtered for this host
pig repo list all                # the whole catalog, unfiltered
```

### repo info {#repo-info}

Show the definition of modules or repositories: URLs for each region, metadata, and the exact
`.repo` or `.list` content PIG would write.

```bash
pig repo info pgsql
pig repo info pgdg pigsty
```

### repo status {#repo-status}

Show the repository files currently configured on the host.

```bash
pig repo status
```

## Change repositories {#change-repositories}

### repo add {#repo-add}

Add one or more module names or a comma-separated list. With no names, PIG selects `all`. Add `-u` (`--update`) to refresh the index afterwards or `-r` (`--remove`) to back up existing definitions first.

```bash
pig repo add pgdg pigsty -u      # add both module files
pig repo add pgdg --region china # select a regional URL
pig repo add pgsql -m -u         # use the mirror and refresh
```

`-m / --mirror` explicitly selects the bundled `china` definitions. PGDG prefers the Tencent Cloud mirror. `--region default` or `--region europe` selects that route where defined. Without a region PIG tests the network. An entry without the chosen region uses its default URL.

An ordinary `repo add … -u` writes the files before refreshing the index. If the refresh fails, the new files remain in the active directory. Check their repository URLs before retrying `pig repo update`.

### repo set {#repo-set}

Replace definitions on a host that PIG should manage. The alias is `overwrite`. For the files moved during replacement, see [backup and restore](#repo-rm).

```bash
pig repo set                     # back up sources, configure the default set, refresh
pig repo set node,pgsql          # replace with the OS and PostgreSQL sources
```

`set` includes the index refresh.

### repo rm {#repo-rm}

A bare `pig repo rm` backs up eligible definitions. A named request targets the selected module files. Removing a source leaves installed packages in place.

On Debian and Ubuntu, a backup moves both `.list` and Deb822 `.sources` files from `/etc/apt/sources.list.d/` into `/etc/apt/sources.list.d/backup/`. PIG moves a nonempty `/etc/apt/sources.list` to `/etc/apt/sources.list.d/backup/.pig-root-sources.list` and leaves an empty file at the original path. Use `ls -a` to see this hidden backup when restoring the top-level file.

```bash
pig repo rm pgdg -u              # remove the named source and refresh
```

`all` expands to the default module filenames. To back up every matching definition on the host, omit the operands.

### repo update {#repo-update}

`pig repo update` refreshes the metadata PIG and the package manager use to resolve packages. It runs `dnf makecache` on EL 8/9 and `apt-get update` on Debian and Ubuntu. Check errors naming a repository before attempting to install from it.

## Repository definitions {#repository-definitions}

PIG reads its repository definitions from `~/.pig/repo.yml` when a usable local catalog exists. Otherwise it uses its embedded copy. Each entry gives its module, releases, architectures and regional URLs. [Bundled repository definitions](https://github.com/pgsty/pig/blob/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f/cli/repo/assets/repo.yml)

On EL 8 and later, PGDG and Pigsty opt out of DNF module filtering with `module_hotfixes=1`. BaseOS, AppStream and EPEL keep their native filtering. An EL 7 definition omits this DNF option. EL 7 coverage here is limited to repository definitions, including archived CentOS 7 and EPEL sources for x86_64 plus eligible Pigsty and PGDG entries.

### repo reload {#repo-reload}

`pig repo reload` downloads a fresh repository catalog to `~/.pig/repo.yml`. Save any custom definitions first. Move that file aside to use the bundled catalog again. To apply the new definitions to the host, run the appropriate `repo add` or `repo set` command.

## Signing keys {#repo-key}

Selecting a Pigsty repository prepares its embedded public key, even offline. EL stores it at `/etc/pki/rpm-gpg/RPM-GPG-KEY-pigsty`, Debian and Ubuntu at `/etc/apt/keyrings/pigsty.asc`. Selecting only `pgdg` or `node` skips this step. The bundled definitions use `gpgcheck=0` on EL and `trusted=yes` on APT. To turn on signature checks for the Pigsty sources, run `pig sty boot` with the key available.

If installation of the implicit Pigsty key fails, PIG warns and continues with verification disabled. If a definition explicitly requires a key, preparation must succeed before the source is written. APT accepts absolute keyring paths in `signed-by`. EL imports explicitly specified `gpgkey` references.

## Offline repository {#offline-repository}

Prepare the bundle on a connected host matching the target OS release and architecture. Put only packages intended for distribution in the indexing directory.

```bash
pig ext import vector -v 18      # download the package and dependencies into /www/pigsty
```

```bash
pig repo create                  # index /www/pigsty
pig repo cache                   # pack the repository into /tmp/pkg.tgz
```

Copy `/tmp/pkg.tgz` to the disconnected host. Use the same path there, or pass the actual location to `repo boot -p`.

```bash
pig repo boot                    # extract and register the local repository
pig repo update                  # read the local index
pig ext add vector -v 18         # install the package for this major
```

### repo create {#repo-create}

`pig repo create /srv/repo` indexes a directory of packages. Give several paths to index each directory. On Linux the default is `/www/pigsty`. The result includes a `repo_complete` marker and native metadata for the package manager.

PIG prefers `sow` on PATH. On Linux it falls back to `createrepo_c` or `dpkg-scanpackages` from `dpkg-dev`. On macOS `sow` is required and the default is the current directory. Use `sow` on a directory containing one package format.

The SOW backend prunes unwanted packages such as i386 DEBs and emits SHA-256 checksums. Documentation RPMs such as `annobin-docs` are retained. The legacy backend records MD5. Verify packages before distributing the archive.

### repo cache {#repo-cache}

`pig repo cache` packs `/www/pigsty` into `/tmp/pkg.tgz`. Positional names select top-level directories to include. `-d /srv` chooses the parent directory, `-p /mnt/pkg.tgz` the output file. Use a separate output path for each OS release and architecture.

```bash
pig repo cache pigsty docker     # include both /www/pigsty and /www/docker
```

Include `pigsty` with a regular `repo_complete` marker. Missing optional directories are reported. Symbolic links are rejected. If packing fails, the existing output archive is preserved.

### repo boot {#repo-boot}

`pig repo boot -p /mnt/pkg.tgz` extracts the chosen archive into `/www`. `-d` changes the target directory. The default input is `/tmp/pkg.tgz`. PIG registers the `pigsty` directory in `local.repo` on EL or `local.list` on Debian and Ubuntu. Refresh the package index afterwards.

PIG stages the files and requires `pigsty/repo_complete` before moving them into place. An already complete repository is reused, including when the archive contains additional repositories. A conflicting destination stops extraction. Inspect leftover directories before retrying.

## Design records {#design-records}

- [Install the Pigsty Repository Key Automatically](https://pig.pgsty.com/design/automatic-pigsty-repo-key/)

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/repo.md)
