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
| `local` | Pigsty intranet repository | An admin node serves packages over HTTP at `/pigsty/` |
{.full-width .wide .expand}

Optional modules add third-party repositories: `extra` (PGDG non-free, TimescaleDB, Citus),
`beta` (PGDG testing repository for PostgreSQL 20), `percona` (Percona PostgreSQL with pg_tde), `groonga`
(PGroonga), `llvm`, `nginx`, `docker`, `grafana`, `haproxy`, `redis`, `mongo`, `mysql`, `kube`,
and `gitlab`.

On EL9 and EL10 `x86_64` hosts, use `pig repo add extra -u` to enable the optional repositories, including `pgdg19-nonfree` for packages such as `db2_fdw_19` and `oracle_fdw_19`.

Not every repository exists on every platform; for example, PGDG publishes no PostgreSQL 19
packages for EL 8. PIG keeps only what applies to the host's OS release and architecture. Run
`pig repo list` to see the result for your host. Pigsty targets EL 9.9 and 10.3 for new deployments. Its PGDG mirror also syncs the 9.8 and 10.2 repositories for existing hosts.
On EL 8–10, the bundled EPEL definition excludes `pgbouncer` so it can come from the PostgreSQL repositories. For historical Debian 11 installations, `pgdg` uses the signed `bullseye-pgdg` archive, which receives no further package updates. Installations that need older system libraries also need matching [Debian archives](https://archive.debian.org/).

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

APT combines sources by URI and suite. All definitions for the same release must agree on
release-level trust options. A module being rewritten adopts the requested policy. A conflicting
retained source stops the operation before PIG writes keys or definitions. See [signing keys](#repo-key).

If an APT `.list` or `.sources` file is readable only by root, run `sudo -H pig repo add pgsql`
so PIG can check it for overlaps. With `sudo -H`, PIG looks for a custom catalog in root’s `~/.pig/repo.yml`.

## Inspect repositories {#inspect-repositories}

### repo list {#repo-list}

List the modules and repositories available on this host's OS and architecture.

```bash
pig repo list                    # filtered for this host
pig repo list all                # all catalog entries across platforms
```

On Linux, JSON and YAML return the host's module selection in `modules`. With `all`, `repos` contains every catalog row, including its `module` and host availability. On macOS, the default `repos` is `[]`. Use `all` to browse the catalog there. Every row is marked unavailable, and `modules` lists cross-platform names for browsing.

### repo info {#repo-info}

Show regional URLs, metadata, and the catalog's default-region rendering. When you add a source, `--region`, `-I`, and any matching distribution keyring on the host determine the installed definition.

```bash
pig repo info pgsql
pig repo info pgdg pigsty
```

For `repo info all`, the catalog groups `pigsty`, `pgdg`, and `node`. When writing files, `repo add all` and `repo set all` expand to the `node`, `infra`, and `pgsql` modules.

### repo status {#repo-status}

List local repository files. On Debian and Ubuntu, `repo_files` includes `/etc/apt/sources.list` and the
`.list` and Deb822 `.sources` files in `/etc/apt/sources.list.d/`, including disabled definitions.
On APT, `active_repos` lists network repository URLs found in the package cache. Run
`apt-cache policy` to see package priorities and local `file:` sources.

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
pig repo add local -I 192.0.2.10 -u  # use the HTTP repository on the admin node
```

| Option | Description |
|:---|:---|
| `-u, --update` | Refresh package metadata afterwards |
| `-r, --remove` | Back up and remove all existing definitions first |
| `-m, --mirror` | Use the China mirrors; same as `--region china` |
| `--region` | Select a region in the catalog, such as `default`, `china`, or `europe`. PIG detects the region when omitted |
| `-I, --admin-ip` | IPv4 address substituted for `${admin_ip}` in repository URLs. Defaults to `127.0.0.1` |
{.full-width}

`--admin-ip` selects the built-in `local` module’s HTTP server
on port 80 on EL, Debian and Ubuntu.
The default address refers to the machine running PIG. For an offline bundle on disk, use
[`repo boot`](#repo-boot). Both commands write the same `local.repo` or `local.list` file.

### repo set {#repo-set}

Back up all existing definitions, write the selected modules, and refresh metadata. Equivalent to
`repo add -ru`. Alias: `overwrite`.

```bash
pig repo set                     # node + infra + pgsql
pig repo set node,pgsql          # OS, PGDG, and Pigsty extension repositories only
pig repo set all docker -m       # add Docker, using China mirrors
```

`repo set` accepts `--admin-ip`, `--region` and `-m` like `repo add`. On Debian and Ubuntu, the backup includes
`/etc/apt/sources.list`.

### repo rm {#repo-rm}

Preview or remove repository definitions.

```bash
pig repo rm pgdg --plan          # show the path before deleting it
pig repo rm pgdg                 # confirm at the prompt
pig repo rm node pigsty -yu      # delete both files and refresh metadata in a script
pig repo rm                      # move current definitions to the backup directory
```

Named removal deletes matching `.repo` files on EL or `.list` files on Debian and Ubuntu without a backup. `all` selects `node`, `pgsql`, and `infra`. An already absent module succeeds. PIG reports the path of a same-named Deb822 `.sources` file that remains in place.

JSON and YAML execution require `-y` for named removal. A missing confirmation exits 7 and returns commands to preview or confirm the same request. With no operands, `repo rm` uses the same unattended backup as `repo set`. An existing backup of the same name can be overwritten. Use `pig repo rm --plan` to see each source and destination.

### repo update {#repo-update}

Refresh package metadata: `dnf makecache` on EL (`yum makecache` on EL 7), `apt-get update` on
Debian and Ubuntu.

```bash
pig repo update
```

## Repository definitions {#repository-definitions}

PIG's built-in catalog is [`cli/repo/assets/repo.yml`](https://github.com/pgsty/pig/blob/v{{< param source_version >}}/cli/repo/assets/repo.yml).
Each repository lists the OS releases and architectures it supports and a URL per region. `--region`
selects a regional URL and falls back to `default` when a repository has none for that region.

To change a definition, put your own catalog in `~/.pig/repo.yml`, using the file above as the
format reference. PIG uses it instead of the built-in one.
Give each repository a unique name on each supported OS and architecture combination.

Use `${admin_ip}` in an intranet URL to make it configurable with `-I`. A fixed HTTP or
`file:` URL uses the address in the catalog. This also applies to older EL catalogs that
specify `file:///www/pigsty`.

The bundled EL repositories use these DNF settings when selecting packages.

- PGDG, Pigsty, and the `nginx`, `percona`, `mysql`, and `redis` repositories set
  `module_hotfixes=1`, so DNF module streams in AppStream do not hide their packages.
- The `appstream` repository in `node` excludes `postgresql*` and `libpq*`, so the distribution's
  own PostgreSQL never competes with the PGDG packages.
- The managed EPEL repository excludes `pgbouncer`.

On EL 8–10, DNF prefers the lower number when enabled repositories offer the same package.

| DNF priority | Built-in repositories |
| --- | --- |
| 1 | `pigsty-local` when enabled |
| 10 | `pigsty-pgsql` |
| 20 | `pigsty-infra` |
| 40 | `pgdg-common` and the stable PGDG major repositories available on the host |
| 99 (DNF default) | Distribution repositories, EPEL, and optional repositories such as PGDG extras, nonfree and beta |

Set `meta.priority` on a site repository to place it between two rows. For example, 15 precedes
INFRA, 30 precedes PGDG, and 60 precedes the distribution. A site source already set to 15 moves
ahead of INFRA when its priority changes from 12 to 20. On EL 10 this order also selects the PGDG
server under `/usr/pgsql-18` when the distribution's own AppStream is enabled at 99.

To apply the new priorities to an existing node, update any custom catalog in use and run
`pig repo add pgsql infra --region <region>` with the node's region.

### repo reload {#repo-reload}

Fetch the catalog from repo.pigsty.io and repo.pigsty.cc in parallel. PIG saves the first catalog
it can parse to the current user's `~/.pig/repo.yml`. To apply a new URL to an existing PIG-managed
source, run `pig repo add` for that module and region.

```bash
pig repo reload
```

This overwrites `~/.pig/repo.yml`. Keep a copy of local changes before reloading, and delete the
file to go back to the catalog built into your PIG version.

On EL, upgrade the PIG binary before reloading the shared catalog from v1.11.0. With the current catalog, v1.11.0 can write a literal `${admin_ip}` into the local repository URL and omit the key required for TimescaleDB metadata verification.

After upgrading, reload an old catalog cache to pick up the removal of the ClickHouse server source. To delete an existing PIG-managed `click.repo` or `click.list`, run `pig repo rm click --plan` and then `pig repo rm click -y`. The PostgreSQL extension `pg_clickhouse` remains in the extension catalog.

## Signing keys {#repo-key}

`pig repo add pgsql -u` prepares the Pigsty and PGDG keys before writing the sources and
refreshing the indexes.

| Source | Verification |
|:---|:---|
| Debian and Ubuntu archives | PIG normally writes the distribution’s archive keyring under `/usr/share/keyrings/`. When adding the same built-in archive URI and suite as a retained source, PIG uses the retained path to the same keyring, or follows the legacy source’s use of APT’s default trusted keys. |
| Other online APT sources | `signed-by` names the publisher’s key under `/etc/apt/keyrings/pig/`. APT authenticates the Release file and follows its checksums to packages. |
| Online RPM sources | `gpgcheck=1` checks package signatures. `gpgkey` points DNF or Yum to local keys under `/etc/pki/rpm-gpg/pig/`. |
| TimescaleDB on EL | The published configuration uses `repo_gpgcheck=1` and `gpgcheck=0`. DNF authenticates the metadata and checks package digests against it. GitLab enables both checks and supplies both signing keys. |
| `pigsty-local` and `repo boot` | The offline workflow builds unsigned indexes. Selecting this source explicitly trusts the local bundle or intranet serving it. |
{.full-width}

PIG installs keys only for the repositories you select. If a selected repository names an
unknown key, PIG stops before changing any source files. The same publisher signs a repository across regions.
On APT, PIG checks active sources for trust conflicts and skips disabled Deb822 entries.
Refresh follows the package manager’s exit status. If it reports failure during `repo set`,
PIG restores the previous repository files. Installed public keys remain on the host.
DNF can return success after skipping an unavailable repository that has `skip_if_unavailable=1`,
even when it was the only repository selected for replacement.
APT can also return success after a network error. To make such errors trigger rollback, set
`APT::Update::Error-Mode "any";` in the APT configuration before running `repo set`.

**Upgrading an existing installation.** After upgrading PIG, re-add the modules already configured on the host. When `infra`, `pigsty` and `pgsql` share an APT release, update them together with `pig repo add infra pigsty pgsql -u`. A host using only `pgsql` can run `pig repo add pgsql -u`. For a
conflict in an administrator-managed file, PIG reports its path. Align that source’s signing
policy, or use `repo set` when you intend to replace all sources.

**Custom catalogs.** Use `key: pgdg-apt`, for example, to use a bundled signer. A repository
with its own key can specify `meta.signed-by` on APT or `meta.gpgkey` on EL. Choose one
mechanism per entry. On APT, `meta.signed-by` accepts absolute keyring paths and 40-hex OpenPGP
fingerprints separated by commas or spaces. A trailing `!` requires an exact signing key. PIG preserves the order, uppercases fingerprints, and writes comma-separated references. Match the order in existing entries for the same URI and suite. APT’s sandbox user (normally `_apt`) needs read access to the key and search
permission on its parent directories. On EL, separate multiple key references with spaces or commas.
DNF or Yum imports keys when verifying metadata or packages, into the keyring for that check.
A keyless row in an older catalog inherits the bundled policy when its name and canonical upstream
URL match, unless it explicitly disables verification. To opt out, omit `key` and set the native
trust options. A private mirror that re-signs packages or metadata needs its own signing policy.

For a custom repository with `repo_gpgcheck=1` and an explicit `meta.gpgkey`, DNF prompts on the
first metadata key import. DNF 4 reads `assumeyes` from `[main]`. For unattended setup, verify the
key fingerprint and limit approval to the repository ID. Here both the module and the repository ID are `corp`.

```bash
pig repo add corp
sudo dnf -y --disablerepo='*' --enablerepo=corp makecache
```

**Updating keys.** Publishers’ public certificates ship in the PIG binary. Upgrade PIG and
re-add the affected modules to install renewed bytes. `repo reload` updates repository
definitions. Distribution archive keys follow the distribution’s own keyring package. The
[design record](/design/repository-signing-keys/) covers fingerprint review and RPM key rotation.

The bundled `kube` repository tracks Kubernetes v1.36. Its renewed certificate keeps the same fingerprint and expires on 2029-02-22. After upgrading PIG, check `pig repo info kube` and back up any changes to the module file. Run `pig repo add kube -u` with the same region to rewrite the file, install the certificate and refresh metadata. This leaves installed Kubernetes packages unchanged.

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
pig repo boot -d "./weekly repo" # use a directory relative to the current one
```

| Option | Description |
|:---|:---|
| `-p, --path` | Archive to read (default `/var/tmp/pkg.tgz`, then `/tmp/pkg.tgz`) |
| `-d, --dir` | Target directory (default `/www/`) |
{.full-width}

PIG unpacks into a staging directory and moves the repositories into place. It registers
`<target>/pigsty` with an absolute file URL in `/etc/yum.repos.d/local.repo` on EL or
`/etc/apt/sources.list.d/local.list` on Debian and Ubuntu. Run `pig repo update` afterwards.

- If `<target>/pigsty` already holds a complete repository, PIG reuses it.
  Move the old directory away to replace it.
- If an archive entry would overwrite an existing path, PIG stops. After an interrupted run, move the leftovers away and
  retry.
- An archive picked up from a default path must be owned by root (or by you, under `sudo`) and not
  writable by others; otherwise PIG refuses it. An archive passed with `-p` is not checked this way.

## Design records {#design-records}

- [Install the Pigsty Repository Key Automatically](/design/automatic-pigsty-repo-key/)
- [Repository signing keys](/design/repository-signing-keys/)
- [Intranet repository address](/design/intranet-repository-address/)
