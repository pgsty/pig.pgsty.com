---
title: "pig build"
description: "Build RPM and DEB packages for PostgreSQL extensions from source, using the recipes behind the Pigsty repository"
weight: 130
icon: fas fa-hammer
categories: [Reference]
tags: [build, ext]
---

`pig build` turns an extension's source into an RPM or DEB package, using the same recipes that
produce the Pigsty extension repository. You need it when the package you want is not in the
repository yet: a newer upstream release, a PostgreSQL major or platform the catalog does not cover,
a patched build, or a package you maintain yourself. If `pig ext avail NAME` already lists a package
for your platform, install it with [`pig ext add`](/ext/#ext-add) instead.

Each package goes through three stages: download the source tarball, install its build
dependencies, and build the RPM or DEB from its recipe. `pig build pkg` runs all three; the stage commands
`get`, `dep`, and `ext` let you rerun one stage after fixing a problem. Builds run on EL, Debian, and
Ubuntu. The Rust, pgrx, and Xray client setup commands also work on macOS.

## Quick start {#quick-start}

Use a dedicated build host or VM. Run the commands as a regular user with sudo privileges: PIG calls
`sudo` to install packages, and builds the packages under your home directory.

```bash
pig build repo               # replace repos with node, infra, pgsql
pig build tool               # compilers, packagers, PG dev packages
pig build spec               # download the build recipes
pig build pkg citus --pg 18  # fetch, install deps, build for PG 18
ls ~/ext/pkg/                # results; RPMs may be in arch subdirs
```

> [!WARNING]
> `pig build repo` runs [`pig repo set`](/repo/#repo-set): it moves the host's existing repository
> definitions to a backup directory before writing new ones. Skip it on a host whose repository
> configuration you want to keep, and add the PostgreSQL repositories with `pig repo add pgsql -u`
> instead.

To install what you built, see [Build and install a local package](#build-and-install-a-local-package).

| Command | Purpose | Runs as |
|:---|:---|:---|
| `build repo` | Configure the repositories a build needs | sudo |
| `build tool` | Install compilers, packaging tools, and PostgreSQL development packages | sudo |
| `build spec` | Download recipes and create the build directories | current user |
| `build rust` | Install the Rust toolchain | current user |
| `build pgrx` | Install and initialize pgrx for Rust extensions | current user |
| `build get` | Download source tarballs | current user |
| `build dep` | Install a package's build dependencies | sudo |
| `build ext` | Build packages from downloaded sources | current user |
| `build pkg` | Run `get`, `dep`, and `ext` for each package | current user, sudo for `dep` |
| `build proxy` | Set up an Xray proxy for restricted networks | root on Linux, current user on macOS |
{.full-width .wide .expand}

## Build Infrastructure {#build-infrastructure}

### Directory Layout {#directory-layout}

```filetree {title="PIG build directories"}
- ~/ext/
  - pkg/   {open=false}
  - src/   {open=false}
  - log/   {open=false}
  - tmp/   {open=false}
- ~/rpmbuild/
  - RPMS -> ~/ext/pkg
  - SOURCES -> ~/ext/src
  - SPECS/   {open=false}
  - BUILD/   {open=false}
  - BUILDROOT/   {open=false}
  - SRPMS/   {open=false}
- ~/debbuild/
  - DEBS -> ~/ext/pkg
  - SOURCES -> ~/ext/src
  - SPECS/   {open=false}
  - BUILD/   {open=false}
```

`~/ext/` holds everything a build produces: source tarballs in `src`, packages in `pkg`, and one log
per build target in `log`. The recipes live in `~/rpmbuild` on EL or `~/debbuild` on Debian and
Ubuntu, whose `Makefile` defines one target per package. Their `RPMS`/`DEBS` and `SOURCES`
directories link back into `~/ext`.

Source tarballs come from the Pigsty repository (`repo.pigsty.io/ext/src/`, or `repo.pigsty.cc`
with `-m`), not from each upstream project, so the download step does not need access to GitHub or
other upstream hosts.

## build spec {#build-spec}

Download the recipe tarball for this platform and create the directory layout above.

```bash
pig build spec     # set up ~/ext and ~/rpmbuild or ~/debbuild
pig build spec -f  # download the recipe tarball again
pig build spec -m  # download from the pigsty.cc mirror first
```

The tarball is kept in `~/ext/` and synced into the recipe directory with `rsync`. A later run reuses
the downloaded tarball; add `-f` to fetch the current recipes. Syncing overwrites recipe files that
also exist in the tarball and keeps extra recipe files.

> [!WARNING]
> Before using `-f`, check `SOURCES` and `RPMS` or `DEBS` in the build tree. If these are real directories, `-f` removes them and their contents before creating links to `~/ext`. A normal run migrates their contents first.

## build repo {#build-repo}

Configure the repositories needed to build extensions. This is
[`pig repo set`](/repo/#repo-set) with the default `all` module set: back up and remove existing
definitions, add `node`, `infra`, and `pgsql`, then refresh the package cache.

```bash
pig build repo         # node + infra + pgsql
pig build repo -m      # use the China-region mirrors
pig build repo --beta  # also add the PostgreSQL 20 testing repository
```

| Option | Description |
|:---|:---|
| `-b`, `--beta` | Add the `beta` module for PostgreSQL 20 testing packages |
| `-m`, `--mirror` | Use the bundled `china` repository definitions |
{.full-width}

Module names given as arguments replace the default set. `--beta` selects the PGDG testing repository for PostgreSQL 20. Installing or building for 20 requires published packages for your platform. The repository definition exists on EL 9/10,
Debian 12/13, and Ubuntu 22.04/24.04/26.04. On `el8`, PGDG publishes neither PostgreSQL 19 nor 20,
so builds there cover PostgreSQL 15–18.

## build tool {#build-tool}

Install the compilers, libraries, and packaging tools used by the recipes.

```bash
pig build tool         # full toolset (same as: pig build tool full)
pig build tool mini    # toolset without PostgreSQL packages
pig build tool --beta  # request testing packages for PostgreSQL 20 on supported targets
```

The full toolset includes Make, CMake, Ninja, common development libraries, `rpmdevtools` or
`debhelper`/`devscripts`, and PostgreSQL server and development packages for every major the OS
supports: `postgresqlN-server` and `postgresqlN-devel` on EL, `postgresql-all` and
`postgresql-server-dev-all` on Debian and Ubuntu. `mini` leaves out the PostgreSQL and PGDG
packages. Install the Rust toolchain separately with `pig build rust`.

## build rust {#build-rust}

Install the Rust toolchain for the current user. Rust-based extensions, such as those built with
pgrx, need it.

```bash
pig build rust     # install with rustup if ~/.cargo/bin/cargo is absent
pig build rust -y  # reinstall even if Cargo exists
pig build rust -m  # use the rsproxy.cn mirror and write a Cargo mirror config
```

PIG runs the rustup installer without prompting. `-m` also writes the Cargo mirror configuration
when Rust is already installed.

## build pgrx {#build-pgrx}

Install [pgrx](https://github.com/pgcentralfoundation/pgrx), the Rust framework for PostgreSQL
extensions, and initialize it against the local PostgreSQL installations.

```bash
pig build pgrx                # pinned version; init detected majors
pig build pgrx -v 0.16.1      # install the pgrx version a recipe requires
pig build pgrx --pg 19,18,17  # init only these majors
pig build pgrx --pg init      # run cargo pgrx init without arguments
pig build pgrx -b             # also init PostgreSQL 20 beta when present
```

Install Rust and the PostgreSQL development packages first. PIG installs `cargo-pgrx` with
`cargo install --locked`, then runs `cargo pgrx init` with the `pg_config` of each selected major.
Without `--pg`, it uses the installed majors that the OS supports. On Linux, each major given with
`--pg` must have its `pg_config` installed.

## build get {#build-get}

Download source tarballs into `~/ext/src`. Existing files are skipped unless you add `-f`.

```bash
pig build get citus           # one extension
pig build get citus pgvector  # several extensions
pig build get citus -f        # download again
pig build get citus -m        # try the pigsty.cc mirror first
```

Arguments are extension names, package names, or source file names; an unknown name is treated as a
file name. There is no `all` shortcut: list each package you want.

Some recipes need sources that do not map to a single extension name. These aliases download them:
`babelfish`, `agensgraph`, `orioledb`, `cloudberry`, `pgedge`, `pdu`, `pgdog`, `rdkit`, `onesparse`,
and `libpgfeutils`. For example, `pgedge` downloads both the PostgreSQL and Spock sources.

### PGTDE and versioned kernel recipes {#versioned-kernels}

`pig build pkg pgtde --pg 19` fetches the files listed in the PG 19 checksum manifest, prepares the PGTDE dependencies and runs `make pgtde-19`. Use `--pg 18` for the PG 18 recipe. With no selector, PGTDE builds 19 on platforms that supply PG 19 packages and 18 on EL 8. The extension spelling `pg_tde` selects the same kernel build.

To build both, run `pig build pkg pgtde-18 pgtde-19`. To fetch only the PG 19 sources, use `pig build get pgtde-19`. Each versioned kernel goal takes one major. IvorySQL supports 15–19 and defaults to 19 (6.0), or 18 on EL 8. pgEdge (15–19), OrioleDB (16–18) and Babelfish (17–19) default to 18. Select `babelfish-19` explicitly for the alpha build. Source downloads, build dependencies and Make all use that same major. For other standalone Make goals, omit `--pg` and use the recipe's own target name.

IvorySQL 18 and 19 have separate contrib recipes. `pig build get ivorysql-contrib` follows the kernel default. To fetch the PG 19 recipe even on EL 8, use `pig build get ivorysql-19-contrib`. It selects `ivorysql-19-contrib-6.0-sources.tar.gz`.
For PG 18, `pig build pkg ivorysql-contrib --pg 18` selects `ivorysql-18-contrib-5.7-sources.tar.gz`, resolves the `ivorysql-18` build dependency and runs `make ivorysql-18-contrib`. To fetch just the sources, use `pig build get ivorysql-18-contrib`. The matching kernel source is `ivorysql-5.7-aa3bf9e36825.tar.gz`.

### OpenHalo kernel {#openhalo}

`openhalo` builds the OpenHalo kernel together with its bundled `aux_mysql` extension.
`openhalodb`, `openhalodb-19` and `aux_mysql` select the same recipe.
OpenHalo builds only for PostgreSQL 19. Omit `--pg` or pass `--pg 19`.

```bash
pig build pkg openhalo  # build from source
pig install openhalo    # or install the published package
```

## build dep {#build-dep}

Install the build dependencies declared by a package's recipe: the `.spec` file on EL, or
`debian/control.in` on Debian and Ubuntu, falling back to `debian/control`.

```bash
pig build dep citus             # one extension
pig build dep citus pgvector    # several extensions
pig build dep citus --pg 19,18  # dependencies for these PostgreSQL majors
```

| Option | Description |
|:---|:---|
| `--pg` | Comma-separated PostgreSQL majors; each must be supported on this OS |
{.full-width}

On EL, without `--pg`, PIG reads the catalog's ordered `rpm_pg` list and prefers the first installable major for the OS. Recipes without a catalog version can supply `pgmajorversion` in the spec. On Debian and Ubuntu, dependencies containing `PGVERSION` use installed, compatible majors when they overlap the declared targets, otherwise the declared compatible majors.

## build ext {#build-ext}

For a catalog extension on EL, PIG runs `rpmbuild -ba` with its spec for each selected PostgreSQL major. On Debian and Ubuntu it runs `make` in the package's recipe directory under `~/debbuild`. Standalone Makefile targets run in `~/rpmbuild` or `~/debbuild`. Build logs go to `~/ext/log/`.

```bash
pig build ext citus           # one extension
pig build ext citus pgvector  # several extensions
pig build ext citus --pg 18   # build for PostgreSQL 18 only
pig build ext citus --nodbg   # skip debug packages
```

| Option | Description |
|:---|:---|
| `--pg` | Comma-separated PostgreSQL majors to build |
| `--nodbg` | Do not produce debug packages |
{.full-width}

For catalog extensions without `--pg`, the target majors come from the extension's catalog metadata, limited to the majors
the OS supports. On Debian and Ubuntu, when PIG detects local majors, it intersects them with the catalog targets. If no
major remains, the build fails instead of producing nothing. On Debian and Ubuntu, an explicit
`--pg` is passed to the recipe as `PG_VERSIONS`.

Debug packages are built by default: `debuginfo` and `debugsource` RPMs, or a `dbgsym` DEB, when the
build has compiled code to split. `--nodbg` turns them off. A recipe may make its own narrower
choice; PIG does not rewrite spec files or `debian/rules`. The
[design record](/design/debug-packages-by-default/) explains why debug packages are the default.

## build pkg {#build-pkg}

Run the whole pipeline for each package: download the source, install dependencies, and build.

```bash
pig build pkg citus             # one extension
pig build pkg citus pgvector    # several extensions
pig build pkg citus --pg 19,18  # build for two PostgreSQL majors
pig build pkg citus --nodbg     # skip debug packages
pig build pkg citus -m          # download sources from the pigsty.cc mirror first
```

| Option | Description |
|:---|:---|
| `--pg` | Comma-separated PostgreSQL majors to build |
| `--nodbg` | Do not produce debug packages |
| `-m`, `--mirror` | Download sources from the `pigsty.cc` mirror first |
{.full-width}

A failed source download stops that package. A failed dependency installation only prints a
warning and the build continues, since the dependencies may already be present. `build pkg` does not
install the general toolset or download recipes; run `build tool` and `build spec` first.

## Common Workflows {#common-workflows}

### Build and install a local package {#build-and-install-a-local-package}

```bash
pig build pkg pg_partman --pg 18
find ~/ext/pkg -type f -name '*partman*'
```

Pick the file that matches the target PostgreSQL major and architecture, then install it by path.
`pig ext add` installs from repositories, so it would not pick up your local build.

```bash
sudo dnf install /absolute/path/to/package.rpm  # EL
sudo apt install /absolute/path/to/package.deb  # Debian / Ubuntu
```

### Build a Rust extension {#build-a-rust-extension}

```bash
pig build rust
pig build pgrx --pg 18
pig build pkg pgmq --pg 18
```

If the recipe pins a pgrx version, install that one with `pig build pgrx -v VERSION --pg 18`.

### Build for multiple PostgreSQL versions {#build-for-multiple-postgresql-versions}

```bash
pig build pkg citus --pg 15,16,17
```

EL builds each selected major separately. On Debian and Ubuntu one recipe invocation handles the selected majors. The recipe determines the packages produced and requires development files for its target versions.

### Build for PostgreSQL 19 {#build-for-postgresql-19}

```bash
pig build repo
pig build tool
pig build pgrx --pg 19  # only for Rust/pgrx extensions
pig build pkg EXTENSION --pg 19
```

Use EL 9/10, Debian 12/13, or Ubuntu 22.04/24.04/26.04 for PostgreSQL 19. Once PGDG publishes PostgreSQL 20 packages for
your platform, request them with `--beta` on `build repo` and
`build tool`. For pgrx extensions, initialize pgrx with `--beta` as well, then pass `--pg 20` to `build pkg`.

## Troubleshooting {#troubleshooting}

| Problem | Action |
|:---|:---|
| Missing build tools | Run `pig build tool`; install any extra compiler the recipe needs |
| Missing extension dependencies | Run `pig build dep NAME --pg MAJOR` and check which packages or repositories are missing |
| PostgreSQL headers not found | Run `pig ext add pg18-devel`, then build with `--pg 18` |
| Wrong pgrx version | Run `pig build pgrx -v VERSION --pg MAJOR` with the version the recipe requires |
| Stale source tarball | Run `pig build get NAME -f`, after checking that the catalog's source version matches the recipe |
| Stale recipes | Run `pig build spec -f` |
{.full-width}

Build logs are in `~/ext/log/`. PostGIS, pg_duckdb, and Rust extensions need noticeably more CPU,
memory, and time than most extensions.

## build proxy {#build-proxy}

Some builds fetch more than the source tarball, such as Rust crates or Go modules from upstream
hosts. On a build host whose network blocks or throttles those hosts, `pig build proxy` sets up an
[Xray](https://github.com/XTLS/Xray-core) proxy client, and can also set up the server it connects
to. Run without arguments, it only installs or verifies Xray. The alias is `pig build x`.

```bash
sudo pig build proxy client --from ./client.uri  # use an existing server
source /etc/profile.d/proxy.sh && po             # proxy this shell
```

The [Xray design record](/design/xray-client-server/) explains the protocol choices.

### Client {#client}

The client command installs Xray when needed, writes its configuration, starts the service, and
checks HTTPS access through both HTTP and SOCKS. Both listen on one local port, `127.0.0.1:12345`
by default. The connection uses VLESS with REALITY and `xtls-rprx-vision`.

```bash
pig build proxy client 'vless://UUID@proxy.example.com:443?encryption=none&security=reality&type=tcp&flow=xtls-rprx-vision&sni=www.sraoss.co.jp&fp=chrome&pbk=PUBLIC_KEY&sid=SHORT_ID&pqv=VERIFY_KEY'
pig build proxy client --server proxy.example.com:443 --id UUID --sni www.sraoss.co.jp --public-key PUBLIC_KEY --short-id SHORT_ID --pqv VERIFY_KEY
pig build proxy client --from ./client.uri                          # URI from a file
pig build proxy client --from ./client.uri --listen 127.0.0.1:8888  # other local port
pig build proxy client --from ./client.uri --plan                   # preview only
```

Give the connection in one way only: a `vless://` URI argument, the connection flags, or
`--from FILE` (`--from -` reads stdin). A URI file holds a single `vless://` line. `--pqv` is the
ML-DSA-65 verification key, needed when the server enables it.

| Platform | Requirements | Files |
|:---|:---|:---|
| Linux | root or `sudo`, systemd, and a repository that provides the `xray` package, such as `sudo pig repo add infra -u` | `/etc/xray.json`, `/etc/profile.d/proxy.sh` |
| macOS | Regular user with Homebrew | `~/.config/xray/pig-proxy.json`, `~/.config/xray/proxy.sh`, LaunchAgent `com.pigsty.xray-proxy` |
{.full-width .wide .expand}

The check requests `https://www.google.com/generate_204` through both protocols. If it fails, PIG
restores the previous configuration and service state; an Xray package it installed stays.
Running the command again with the same settings changes nothing, and without `--listen` it keeps
the existing listener. To replace a different client configuration, add `--replace --yes`.

The generated shell file defines three aliases: `po` sets the proxy environment variables, `px`
clears them, and `pck` tests access.

```bash
source /etc/profile.d/proxy.sh  # Linux
source ~/.config/xray/proxy.sh  # macOS
po                              # enable the proxy in this shell
```

To connect to a server you already run, export its connection on the server and pipe it in:

```bash
ssh root@proxy.example.com 'pig build proxy server --host proxy.example.com --export-only --export -' | sudo pig build proxy client --from -
```

On macOS, drop `sudo`. `--export-only` reads the existing server configuration without changing it.

### Server {#server}

The server runs on Linux, with the same root, systemd, and package requirements as the client. It
needs the public address clients use (`--host`) and a REALITY camouflage target (`--target
host:port`) that supports TLS 1.3 and HTTP/2.

```bash
# Listen directly on 0.0.0.0:443 and write the client URI to a file
sudo pig build proxy server --host proxy.example.com --target www.sraoss.co.jp:443 --export ./client.uri
# Listen on 127.0.0.1:9443 behind an existing ingress that sends the PROXY protocol
sudo pig build proxy server --host proxy.example.com --target www.sraoss.co.jp:443 --proxy-protocol --export ./client.uri
# Print the connection of an existing server without changing it
sudo pig build proxy server --host proxy.example.com --export-only --export -
```

The first setup generates the client UUID, REALITY key pair, short ID, and ML-DSA-65 keys; SNI
defaults to the target's host name. Later runs keep these credentials and the listener, so existing
clients keep working; pass `--listen` to change the listener. `--port` sets the public port clients
connect to, which is also the direct listener's port.

| Option | Purpose |
|:---|:---|
| `--export FILE` | Write the client URI to a file with mode `0600`; if the file exists with different content, the command fails and leaves it unchanged |
| `--export -` | Print the client URI on stdout |
| `--export-only` | Export the existing configuration without changing files or services; requires `--export` |
| `--plan` | Preview the setup |
{.full-width}

The exported URI contains client credentials, but not the server's private key. Export works only
with text output. After setup, open the port in the firewall or cloud security group and test from a
real client. PIG does not stop another service that holds the port, and does not remove an existing
V2Ray installation.

### Historical VMess form {#historical-vmess-form}

The older form `pig build proxy ID@HOST:PORT [LOCAL]` still configures a V2Ray VMess client on Linux,
listening on `127.0.0.1:12345` unless you give `LOCAL`. It needs root and a repository that provides
the `vray` package, and writes `/etc/v2ray.json` and `/etc/profile.d/proxy.sh`. Use `client` for new
setups.

```bash
pig build proxy user@host:8080
pig build proxy user@host:8080 127.0.0.1:1080
```
