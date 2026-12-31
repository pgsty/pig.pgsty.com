---
title: "Installation"
linkTitle: "Installation"
description: "Install, update, and remove pig on Linux or macOS: install script, package repository, release archive, or source"
weight: 30
icon: fas fa-download
categories: [Task]
tags: [install, repo]
---

PIG is a single executable with no runtime dependencies. The [download page](/download/) provides stable PIG v{{< param version >}}. The installer uses the latest version on the selected mirror. Run `pig version` to check the result. To pin a release, see the [v1.14.1](/v1.14/install/) and [v1.13.0](/v1.13/install/) guides. You can also [build this release from source](#build-from-source).

| Method | Choose it when |
|:---|:---|
| [Install script](#script-installation) | You want PIG on a Linux host now. One command |
| [Package repository](#repository-installation) | You want `apt upgrade` or `dnf update` to keep PIG current |
| [Release archive](#download-release-artifacts) | You are on macOS, or the host cannot run the script |
| [Source](#build-from-source) | You want to modify PIG or build an unreleased commit |
{.full-width}

## Install script {#script-installation}

```bash
curl -fsSL https://repo.pigsty.io/pig | bash  # global
curl -fsSL https://repo.pigsty.cc/pig | bash  # mainland China mirror
```

The script detects the CPU architecture, downloads the matching RPM or DEB package, and installs it
with `rpm` or `dpkg`, so it needs root or `sudo`. Check the result:

```bash
pig version
```

To install a particular release, pass its version:

```bash
curl -fsSL https://repo.pigsty.io/pig | bash -s {{< param version >}}
```

## Package repository {#repository-installation}

PIG is published in the [Pigsty Infra repository](https://pigsty.io/docs/repo/infra/). Add it once
and the system package manager installs and upgrades PIG like any other package. In mainland
China, use `repo.pigsty.cc` as the mirror in the examples below.

Check the repository version with `apt-cache policy pig` or `dnf --showduplicates list pig`. To install v{{< param version >}}, use the [versioned installer command](#script-installation).

If a previous installation used `pigsty-infra.list` or `pigsty-infra.repo`, retire that old
Pigsty Infra entry when enabling the signed definition below. Keep one active definition.

```bash {tab="APT (Debian / Ubuntu)" group="install-pig-repository" value="apt" copy="all"}
(
  set -e
  key=$(mktemp)
  trap 'rm -f "$key"' EXIT
  curl -fsSL https://repo.pigsty.io/key -o "$key"
  printf '%s  %s\n' {{< param pigsty_key_sha256 >}} "$key" | sha256sum -c -
  sudo install -D -m 0644 "$key" /etc/apt/keyrings/pig/pigsty.asc
  sudo tee /etc/apt/sources.list.d/infra.list >/dev/null <<'EOF'
deb [signed-by=/etc/apt/keyrings/pig/pigsty.asc] https://repo.pigsty.io/apt/infra generic main
EOF
  sudo apt-get update
  sudo apt-get install pig
)
```

```bash {tab="DNF (EL)" value="dnf" copy="all"}
(
  set -e
  key=$(mktemp)
  trap 'rm -f "$key"' EXIT
  curl -fsSL https://repo.pigsty.io/key -o "$key"
  printf '%s  %s\n' {{< param pigsty_key_sha256 >}} "$key" | sha256sum -c -
  sudo install -D -m 0644 "$key" /etc/pki/rpm-gpg/pig/pigsty.asc
  sudo tee /etc/yum.repos.d/infra.repo >/dev/null <<'EOF'
[pigsty-infra]
name=Pigsty Infra for $basearch
baseurl=https://repo.pigsty.io/yum/infra/$basearch
enabled=1
gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/pig/pigsty.asc
module_hotfixes=1
EOF
  sudo dnf install pig
)
```

These commands check the public key file before installing it. Its primary fingerprint is
`9592 A7BC 7A68 2E73 3337 6E09 E793 5D8D B9BD 8B20`. Once PIG is installed it can
prepare repository keys itself. [Repository signing keys](/repo/#repo-key)

## Release archive {#download-release-artifacts}

Pick the file for your system on the [download page](/download/#packages) or the
[GitHub release](https://github.com/pgsty/pig/releases/tag/v{{< param version >}}):

| System | Format | Architecture names |
|:---|:---|:---|
| EL | RPM | `x86_64`, `aarch64` |
| Debian, Ubuntu | DEB | `amd64`, `arm64` |
| Linux | tar.gz | `amd64`, `arm64` |
| macOS | tar.gz | `amd64` (Intel), `arm64` (Apple Silicon) |
{.full-width}

Extract the archive and put the `pig` executable in a directory on your `PATH`. On Apple
Silicon, for example:

```bash
curl -fLO https://github.com/pgsty/pig/releases/download/v{{< param version >}}/pig-v{{< param version >}}.darwin-arm64.tar.gz
tar -xzf pig-v{{< param version >}}.darwin-arm64.tar.gz
sudo mkdir -p /usr/local/bin
sudo install -m 0755 pig /usr/local/bin/pig
pig version
```

The current release publishes [SHA-256 checksums](https://github.com/pgsty/pig/releases/download/v{{< param version >}}/checksums.txt).
Compare them with `sha256sum` on Linux or `shasum -a 256` on macOS.

On macOS, PIG queries the extension catalog, edits Pigsty inventories, and runs other commands that
do not install Linux packages. PostgreSQL packages are installed on a
[supported Linux host](/intro/#linux-compatibility).

## Update {#update}

On Linux, `pig update` downloads a standalone RPM or DEB from the mirror. APT and YUM indexes can lag behind. Read the [v{{< param version >}} release notes](/release/pig-{{< param version >}}/) before upgrading.

```bash
sudo pig update            # download and install latest release package
sudo pig update -v {{< param version >}}  # a specific release
sudo pig update -m         # download from the China mirror
pig version
```

On macOS or for an archive installation, download the [release archive](#download-release-artifacts) for your architecture, verify its SHA-256 checksum, replace `pig` and run `pig version`. On macOS, `pig update` in v1.15.0 suggests a `/get` script that downloads Pigsty source and does not upgrade PIG.

The extension catalog has its own update cycle, often faster than PIG releases. Refresh it without
upgrading PIG:

```bash
pig ext reload
```

This downloads catalog metadata to `~/.pig/`; installed packages are not touched.

## Uninstall {#uninstall}

```bash
sudo apt remove pig         # installed as a DEB
sudo dnf remove pig         # installed as an RPM
sudo rm /usr/local/bin/pig  # installed from an archive to this path
```

PostgreSQL and its extensions keep running without PIG. To remove its downloaded catalogs too,
delete `~/.pig/`.

## Build from source {#build-from-source}

To build the current source, use Git, Make and the Go version specified in
[go.mod](https://github.com/pgsty/pig/blob/v{{< param version >}}/go.mod).

```bash
git clone --branch v{{< param version >}} https://github.com/pgsty/pig.git
cd pig
make build
./pig version
```

`make build` produces `./pig` for the current platform. To build the development branch, replace `v{{< param version >}}` with `main` in the clone command. Untagged builds include `-dev` and the commit ID in their version. GoReleaser builds the RPM, DEB and tar.gz files.

Next: [Getting started](/start/) installs PostgreSQL and enables a first extension.
