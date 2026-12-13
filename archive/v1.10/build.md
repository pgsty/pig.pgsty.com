---
title: "pig build"
description: "Build RPM and DEB packages for PostgreSQL extensions from source, using the recipes behind the Pigsty repository"
weight: 130
icon: fas fa-hammer
categories: [Reference]
tags: [build, ext]
---

Use `pig build` (alias `b`) on a build host when you need a PostgreSQL extension as an RPM or DEB. The recipe, source tarball and PostgreSQL development files must match the target. If a binary package already exists, install it with [pig ext add](/ext/#ext-add).

## Quick start {#quick-start}

On an EL, Debian or Ubuntu build host, first make sure you have working repositories. Use `pig build repo` only if you intend to replace the existing definitions. Run the recipe and source steps as the account that will own the build tree.

```bash
pig build tool                   # install compilers, packaging tools and PostgreSQL headers
pig build spec                   # prepare recipes and working directories
```

```bash
pig build pkg citus --pg 18      # fetch sources, install dependencies, build for PG 18
```

Look under `~/ext/pkg/` for the packages. RPMs can be in an architecture subdirectory. The separate stages below let you retry only the step you need.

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

`~/ext/src` holds the source archives, `~/ext/pkg` the resulting packages and `~/ext/log` the build logs. `SOURCES` and the package output directory in each platform tree link back into `~/ext`.

## build spec {#build-spec}

`pig build spec` downloads the platform’s recipe tarball, prepares the working directories and synchronizes the recipes with `rsync`. A later run reuses a downloaded tarball. Local edits to files supplied by the recipes can be overwritten.

```bash
pig build spec -f                # download the recipes again
pig build spec -m                # try the China mirror first
```

## build repo {#build-repo}

`pig build repo` backs up the current repository definitions, adds the required OS, PGDG and Pigsty modules, then refreshes the index. Skip this step when suitable build repositories are already active. [Repository replacement](/repo/#repo-set)

```bash
pig build repo -m                # use the release’s mirror route
pig build repo --beta            # include the PG 19 beta repository
```

## build tool {#build-tool}

`pig build tool` installs compilers, common libraries and native packaging tools. EL needs RPM development tools and PGDG headers. Debian and Ubuntu use Debhelper, `devscripts` and the PostgreSQL development packages.

```bash
pig build tool full              # install the default complete toolset
pig build tool mini              # omit PostgreSQL and PGDG packages
pig build tool --beta            # also install PG 19 beta headers
```

The normal build toolset targets stable PostgreSQL 14–18. `--beta` explicitly adds the PG 19 beta dependencies. A mini setup still omits PostgreSQL packages.

## build rust {#build-rust}

Run `pig build rust` as the build user for extensions written in Rust. It uses rustup and skips installation when `~/.cargo/bin/cargo` already exists. Use `-y` to reinstall.

```bash
pig build rust -m                # use rsproxy.cn for rustup and Cargo
```

## build pgrx {#build-pgrx}

`pig build pgrx` installs cargo-pgrx 0.19.3 by default and initializes it against the local PostgreSQL installations. Install Rust and the required `pg_config` files first. `-v` selects the pgrx version, while `--pg` selects PostgreSQL majors.

```bash
pig build pgrx -v 0.19.3 --pg 18,17 # initialize two selected PostgreSQL installations
pig build pgrx --pg init         # run cargo pgrx init without PG arguments
```

## build get {#build-get}

Download source archives by extension name, package alias or source filename. Downloads go to `~/ext/src`. Give actual names for batch downloads, and use `-f` to download an existing file again.

```bash
pig build get citus pgvector     # fetch sources for both packages
pig build get citus -f           # replace the cached source
pig build get citus -m           # prefer the China mirror
```

Source aliases can map to more than one archive. For example, `pig build get pgedge` fetches the PostgreSQL and Spock sources used by the recipe.

### OpenHalo kernel {#openhalo}

The bundled catalog lists `aux_mysql` with the OpenHalo kernel. The build alias `openhalo` selects the `openhalodb` recipe. RPM dependency resolution defaults to PG14 and the source archive is `openhalodb-1.0.tar.gz`.

```bash
pig build pkg openhalo           # fetch sources, install dependencies and run the openhalodb recipe
pig ext add openhalodb -v 14     # or install the PG14 package from the configured repositories
```

## build dep {#build-dep}

Install dependencies declared by one or more recipes. Make sure the recipes and package repositories are in place first. On EL the RPM spec determines the build requirements. Debian and Ubuntu obtain the packages from the Debian control file.

```bash
pig build dep citus              # install dependencies for Citus
pig build dep citus --pg 17      # target this PostgreSQL major
```

A comma-separated `--pg 17,16` expands versioned dependencies for both majors and removes duplicate names before installation.

## build ext {#build-ext}

Compile a package after fetching its sources and preparing its dependencies. Pass the recipe target as an operand.

```bash
pig build ext citus              # compile the named recipe
pig build ext citus --pg 18      # build for one PostgreSQL major
pig build ext citus --nodbg      # omit automatic debug packages
```

Without `--pg` the builder selects targets using extension metadata. Installed PostgreSQL majors also affect a Debian build. Check the build log and package filename for the selected major before installation.

Compiled recipes normally emit RPM debuginfo/debugsource or DEB dbgsym packages. A pure SQL recipe may have no debug payload. `--nodbg` disables automatic debug packages. The older `--symbol` (`-s`) flag is hidden and deprecated.

## build pkg {#build-pkg}

`pig build pkg` runs `get`, `dep` and `ext` for each named package. It expects the general toolset and recipes to be installed already.

```bash
pig build pkg citus pgvector --pg 18 # process both packages for PG 18
pig build pkg citus -m           # prefer the source mirror
```

A failed source download stops that package. Dependency installation errors are warnings because the dependencies may already be present. A build failure is reported to the caller.

For `cloudberry` the pipeline builds the server first, installs the local server package, then builds `cloudberry-backup` and `cloudberry-pxf`. Run that suite on a dedicated build host.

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

PIG builds one package per major. Each major needs its development packages, which `build tool`
installs, and support in the recipe.

### Build for PostgreSQL 19 {#build-for-postgresql-19}

The PG 19 beta is opt-in. On a build host with PGDG beta packages, enable the beta repository and install the beta development files before selecting 19 in the recipe.

```bash
pig build repo --beta            # include the beta module during repository replacement
pig build tool --beta            # prepare beta headers
pig build pgrx --pg 19           # only for a compatible Rust recipe
pig build ext citus --pg 19      # requires a recipe and sources supporting PG 19
```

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
{.full-width}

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

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/build.md)
