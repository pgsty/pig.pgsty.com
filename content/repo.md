---
title: "pig repo"
description: "Add the repositories that carry PostgreSQL and its extensions, or build an offline repository for hosts without internet access"
weight: 110
icon: fas fa-warehouse
categories: [Reference]
tags: [repo]
---

Before PIG can install anything, the host needs repositories that carry PostgreSQL and its
extensions: PGDG for PostgreSQL and the common extensions, the Pigsty repository for the hundreds
of extensions PGDG does not package, and the OS repositories for their dependencies. Writing these
definitions by hand means picking the right URL for each OS release, architecture, and region.

`pig repo` writes them for you from a built-in catalog, grouped into modules. It also builds
offline repositories: download packages on a connected host, pack them, and unpack them on hosts
that have no internet access.

## Quick start {#quick-start}

On a host whose OS repositories already work, add PGDG and Pigsty and refresh the metadata:

```bash
pig repo add pgsql -u            # PGDG + Pigsty repositories, then refresh
pig repo add pgsql -m -u         # the same, using the China mirrors
pig repo status                  # what is configured on this host now
```

To let PIG own all repository definitions, for example on a fresh host or one with broken
mirrors, replace them instead:

```bash
pig repo set                     # back up, write node+infra+pgsql, refresh
```

Changing repositories needs root; PIG uses `sudo` when you are not root. Without `--region` or `-m`,
PIG checks the network and picks the region itself.

## Modules {#modules}

A module is a named group of repositories that serve one purpose. You add and remove modules, not
individual repositories.

| Module | Contains | Use it when |
|:---|:---|:---|
| `pgsql` | PGDG and Pigsty PGSQL | The OS repositories already work and you need PostgreSQL and extensions |
| `node` | OS repositories: BaseOS, AppStream, EPEL, ... on EL; main, updates, security on Debian/Ubuntu | You want PIG to manage the OS repositories as well |
| `infra` | Pigsty Infra: monitoring and infrastructure tools, PIG itself, some PostgreSQL fork kernels | You run Pigsty or need those tools |
| `all` | `node` + `infra` + `pgsql` | The default when `repo add` or `repo set` gets no module |
| `pgdg` | PGDG only | You do not want the Pigsty extension repository |
| `pigsty` | Pigsty Infra and PGSQL only | You do not want PGDG |
{.full-width .wide .expand}

Optional modules add third-party repositories: `extra` (PGDG non-free, TimescaleDB, Citus),
`beta` (PGDG testing repository for the development branch's PostgreSQL 20 target), `percona` (Percona PostgreSQL with pg_tde), `groonga`
(PGroonga), `llvm`, `nginx`, `docker`, `grafana`, `haproxy`, `redis`, `mongo`, `mysql`, `click`
(ClickHouse), `kube`, and `gitlab`.

Not every repository exists on every platform; for example, PGDG publishes no PostgreSQL 19
packages for EL 8. PIG keeps only what applies to the host's OS release and architecture. Run
`pig repo list` to see the result for your host.

## Add or replace {#trust-and-configuration-ownership}

There are two ways to change repositories, and the choice decides who owns the files afterwards.

- `repo add` writes the files for the selected modules and leaves every other definition alone. Use
  it to add PostgreSQL repositories to a host that someone else manages.
- `repo set` moves all existing definitions to a backup directory, writes the selected modules, and
  refreshes the metadata. If that fails, PIG restores the backup. Use it when PIG should own the
  host's repository configuration. `repo add -r` does the same without the refresh.

| Platform | Module files | Backup directory |
|:---|:---|:---|
| EL | `/etc/yum.repos.d/<module>.repo` | `/etc/yum.repos.d/backup/` |
| Debian / Ubuntu | `/etc/apt/sources.list.d/<module>.list` | `/etc/apt/sources.list.d/backup/` |
{.full-width}

If Ansible or another tool manages these files, change the definitions in that tool instead; its
next run overwrites what PIG wrote.

On Debian and Ubuntu, every source for the same URI and suite must use the same trust options
(`trusted`, `signed-by`), or APT refuses the whole source list. `repo add` therefore inherits the
policy already in place, for example signature checking enabled by `pig sty boot`. If existing
definitions already conflict, PIG stops before writing anything; reconcile them, or replace
everything with `repo set`.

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

For `repo info all`, the catalog groups `pigsty`, `pgdg`, and `node`. When writing files, `repo add all` and `repo set all` expand to the `node`, `infra`, and `pgsql` modules.

### repo status {#repo-status}

Show the repository files currently configured on the host.

```bash
pig repo status
```

## Change repositories {#change-repositories}

### repo add {#repo-add}

Add modules, keeping other definitions. With no module, `repo add` adds `all`.

```bash
pig repo add pgsql -u            # add a module and refresh metadata
pig repo add pgdg pigsty         # several modules (comma-separated also works)
pig repo add all extra -u        # core set + third-party extension repos
pig repo add all -ru             # back up everything first, then add and refresh
pig repo add pgsql --region europe
```

| Option | Description |
|:---|:---|
| `-u, --update` | Refresh package metadata afterwards |
| `-r, --remove` | Back up and remove all existing definitions first |
| `-m, --mirror` | Use the China mirrors; same as `--region china` |
| `--region` | `default`, `china`, or `europe`; detected from the network when omitted |
{.full-width}

### repo set {#repo-set}

Back up all existing definitions, write the selected modules, and refresh metadata. Equivalent to
`repo add -ru`. Alias: `overwrite`.

```bash
pig repo set                     # node + infra + pgsql
pig repo set node,pgsql          # OS, PGDG, and Pigsty extension repositories only
pig repo set all docker -m       # add Docker, using China mirrors
```

`repo set` accepts `--region` and `-m` like `repo add`. On Debian and Ubuntu, the backup includes
`/etc/apt/sources.list`.

### repo rm {#repo-rm}

Remove repository definitions.

```bash
pig repo rm                      # move every definition to the backup directory
pig repo rm pgdg                 # delete the pgdg module's file
pig repo rm node pigsty -u       # delete two modules and refresh metadata
```

With no arguments, `repo rm` moves every repository file to the backup directory, the same backup
`repo set` makes. With module names, it deletes only those module files; `all` means the `node`,
`infra`, and `pgsql` files, not every file on the host. Removing a module that is not configured
succeeds.

### repo update {#repo-update}

Refresh package metadata: `dnf makecache` on EL (`yum makecache` on EL 7), `apt-get update` on
Debian and Ubuntu.

```bash
pig repo update
```

## Repository definitions {#repository-definitions}

PIG's built-in catalog is [`cli/repo/assets/repo.yml`](https://github.com/pgsty/pig/blob/main/cli/repo/assets/repo.yml).
Each repository lists the OS releases and architectures it supports and a URL per region. `--region`
selects a regional URL and falls back to `default` when a repository has none for that region.

To change a definition, put your own catalog in `~/.pig/repo.yml`, using the file above as the
format reference. PIG uses it instead of the built-in one.

On EL, two settings affect which packages you get:

- PGDG, Pigsty, and the `nginx`, `percona`, `mysql`, and `redis` repositories set
  `module_hotfixes=1`, so DNF module streams in AppStream do not hide their packages.
- The `appstream` repository in `node` excludes `postgresql*` and `libpq*`, so the distribution's
  own PostgreSQL never competes with the PGDG packages.

### repo reload {#repo-reload}

Download the latest repository catalog from repo.pigsty.io, falling back to repo.pigsty.cc, into
`~/.pig/repo.yml`.

```bash
pig repo reload
```

This overwrites `~/.pig/repo.yml`. Keep a copy of local changes before reloading, and delete the
file to go back to the catalog built into your PIG version.

## Signing keys {#repo-key}

By default, EL definitions use `gpgcheck=0` for RPM package signatures. Debian and Ubuntu definitions use `trusted=yes` for APT repository metadata. When adding a source, `repo add` inherits compatible trust settings already in place for the same URI and suite.

When a selected module includes `pigsty-infra` or `pigsty-pgsql`, PIG can install the embedded Pigsty public key locally or reuse an existing key file.

| Platform | Key file |
|:---|:---|
| EL | `/etc/pki/rpm-gpg/RPM-GPG-KEY-pigsty` |
| Debian / Ubuntu | `/etc/apt/keyrings/pigsty.asc` |
{.full-width}

In online mode, [`pig sty boot`](/sty/#sty-boot) enables verification for the selected Pigsty repositories once the key is ready. On EL it sets `gpgcheck=1`. On Debian and Ubuntu it uses `signed-by` without the `trusted=yes` override.

To require verification with a custom `~/.pig/repo.yml`, set `gpgcheck: 1` and `gpgkey` under `meta` on EL. On Debian and Ubuntu, set `trusted: "no"` and point `signed-by` at the keyring. `signed-by` alone leaves the default `trusted=yes` in effect for a new source.

For `pigsty-infra` and `pigsty-pgsql`, an explicit key reference must be usable before PIG writes the definitions. If preparation of the implicit key fails, PIG warns and falls back to disabled checking for those definitions. [Repository key policy](/design/automatic-pigsty-repo-key/)

## Offline repository {#offline-repository}

For hosts without internet access, build a repository on a connected host with the same OS release
and architecture, then carry it over as one archive:

```bash
# On the connected build host
pig repo add pgsql -u
pig ext import -v 18 pg18 pgsql-common postgis vector   # packages + deps into /www/pigsty
pig repo create                                   # index it, mark it complete
pig repo cache                                    # pack it into /var/tmp/pkg.tgz
```

Copy `/var/tmp/pkg.tgz` to the target host, then:

```bash
pig repo rm                      # optional: drop unreachable online repos
pig repo boot                    # unpack to /www/pigsty, add local repo
pig repo update
pig install -v 18 pg18 postgis vector
```

To install Pigsty itself offline, [`pig sty boot`](/sty/#sty-boot) runs the target-host steps for
you.

### repo create {#repo-create}

Index a directory of packages as a local repository. The default directory is `/www/pigsty` on
Linux and the current directory on macOS.

```bash
pig repo create                  # /www/pigsty
pig repo create /srv/repo        # another directory
```

When [`sow`](https://sow.pgsty.com/docs/reference/cli/create/) is on `PATH`, PIG runs
`sow create --pigsty --timeout 10m`. The ten minutes limit how long SOW waits for the directory
lock. An error from SOW ends the command. SOW indexes top-level RPMs and DEBs, removes i386 DEBs
and Patroni 3.0.4 packages, and writes the SHA-256 hashes of the remaining packages to `repo_complete`.

When SOW is absent, Linux uses `createrepo_c` on EL or `dpkg-scanpackages` (from `dpkg-dev`) on
Debian and Ubuntu. These backends have their own cleanup rules and write MD5 hashes. macOS
requires SOW. `repo cache` and `repo boot` check for the `repo_complete` marker. Verify the
listed hashes separately before distributing an offline bundle.

### repo cache {#repo-cache}

Pack repositories under `/www` into an offline archive.

```bash
pig repo cache                   # /www/pigsty into /var/tmp/pkg.tgz
pig repo cache pigsty docker     # pigsty plus another repository under /www
pig repo cache -d /srv -p /tmp/pkg.tgz
```

| Option | Description |
|:---|:---|
| `-d, --dir` | Directory that holds the repositories (default `/www/`) |
| `-p, --path` | Archive to write (default `/var/tmp/pkg.tgz`) |
{.full-width}

The archive must contain `pigsty` with its `repo_complete` file, so name `pigsty` whenever you list
repositories. Named repositories that do not exist are skipped and reported. Symbolic links are rejected. If packing fails, an
existing archive at the output path is left unchanged.

### repo boot {#repo-boot}

Unpack an offline archive and register it as the local repository.

```bash
pig repo boot                    # /var/tmp/pkg.tgz into /www
pig repo boot -p /mnt/pkg.tgz    # another archive
pig repo boot -d /srv            # another target directory
```

| Option | Description |
|:---|:---|
| `-p, --path` | Archive to read (default `/var/tmp/pkg.tgz`, then `/tmp/pkg.tgz`) |
| `-d, --dir` | Target directory (default `/www/`) |
{.full-width}

PIG unpacks into a staging directory, moves the repositories into place, and writes a local
repository definition pointing at `/www/pigsty`: `/etc/yum.repos.d/local.repo` on EL or
`/etc/apt/sources.list.d/local.list` on Debian and Ubuntu. Run `pig repo update` afterwards.

- If `/www/pigsty` already holds a complete repository, PIG keeps it and does not unpack the archive.
  Move the old directory away to replace it.
- If a target path already exists, PIG stops. After an interrupted run, move the leftovers away and
  retry.
- An archive picked up from a default path must be owned by root (or by you, under `sudo`) and not
  writable by others; otherwise PIG refuses it. An archive passed with `-p` is not checked this way.

## Design records {#design-records}

- [Install the Pigsty Repository Key Automatically](/design/automatic-pigsty-repo-key/)
