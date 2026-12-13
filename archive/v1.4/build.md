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

## build tool {#build-tool}

`pig build tool` installs compilers, common libraries and native packaging tools. EL needs RPM development tools and PGDG headers. Debian and Ubuntu use Debhelper, `devscripts` and the PostgreSQL development packages.

```bash
pig build tool full              # install the default complete toolset
pig build tool mini              # omit PostgreSQL and PGDG packages
```

## build rust {#build-rust}

Run `pig build rust` as the build user for extensions written in Rust. It uses rustup and skips installation when `~/.cargo/bin/cargo` already exists. Use `-y` to reinstall.

## build pgrx {#build-pgrx}

`pig build pgrx` installs cargo-pgrx 0.18.1 by default and initializes it against the local PostgreSQL installations. Install Rust and the required `pg_config` files first. `-v` selects the pgrx version, while `--pg` selects PostgreSQL majors.

```bash
pig build pgrx -v 0.18.1 --pg 18,17 # initialize two selected PostgreSQL installations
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

Use the recipe name `openhalodb`. Prepare the build tree before fetching sources and check that the platform Makefile contains the matching target.

```bash
pig build get openhalodb         # fetch openhalodb-1.0.tar.gz into ~/ext/src
pig build ext openhalodb         # run the openhalodb target in the platform Makefile
```

## build dep {#build-dep}

Install dependencies declared by one or more recipes. Make sure the recipes and package repositories are in place first. On EL the RPM spec determines the build requirements. Debian and Ubuntu obtain the packages from the Debian control file.

```bash
pig build dep citus              # install dependencies for Citus
pig build dep citus --pg 17      # target this PostgreSQL major
```

## build ext {#build-ext}

Compile a package after fetching its sources and preparing its dependencies. Pass the recipe target as an operand.

```bash
pig build ext citus              # compile the named recipe
pig build ext citus --pg 18      # build for one PostgreSQL major
pig build ext citus --symbol     # request RPM debug symbols
```

Without `--pg` the builder selects targets using extension metadata. Installed PostgreSQL majors also affect a Debian build. Check the build log and package filename for the selected major before installation.

For an RPM build, `--symbol` (`-s`) allows the spec to produce debuginfo. The default disables the RPM debug package. DEB debug output depends on the Debian recipe.

## build pkg {#build-pkg}

`pig build pkg` runs `get`, `dep` and `ext` for each named package. It expects the general toolset and recipes to be installed already.

```bash
pig build pkg citus pgvector --pg 18 # process both packages for PG 18
pig build pkg citus -m           # prefer the source mirror
```

A failed source download stops that package. Dependency installation errors are warnings because the dependencies may already be present. A build failure is reported to the caller.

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

A build that needs external Rust crates or Go modules can use an existing VMess proxy. Supply the remote user ID, host and port and, optionally, a local listener. This configures a Linux build host and requires root or sudo.

```bash
pig build proxy                  # install or check the proxy program only
pig build proxy ID@proxy.example.org:8080 127.0.0.1:1080 # replace ID and host with your connection details
. /etc/profile.d/proxy.sh
po
```

The default listener is `127.0.0.1:12345`. The positional form writes `/etc/v2ray.json` and `/etc/profile.d/proxy.sh` and restarts the V2Ray service. In the calling shell, `po` enables the proxy variables and `px` clears them.

---

[PIG v1.4.2](https://github.com/pgsty/pig/tree/1fb1aa33e45e7baa00791197115513c5fd5cb36e) · [Original manual](https://github.com/pgsty/pigsty.io/blob/e97f47b21041c3b7fea75f5ab17390fd4d3a01e0/content/docs/pig/build.md)
