---
title: "Installation"
description: "Install and verify the v1.0.0 release package or executable, update it, or remove it"
weight: 30
icon: "fas fa-download"
categories: ["Task"]
tags: ["install", "repo"]
---

Install PIG v1.0.0 from its release package. On Debian or Ubuntu use the DEB, on Enterprise Linux use the RPM. Each installs `pig` into `/usr/bin`. The [download page](/download/) lists the files for this release.

## Install the Linux package {#linux-packages}

Run the matching block from a writable directory with `curl` and sudo access.

### Debian or Ubuntu {#deb}

```bash
deb="pig_1.0.0-1_$(dpkg --print-architecture).deb"
curl -fLO "https://github.com/pgsty/pig/releases/download/v1.0.0/$deb"
sudo dpkg -i "./$deb"
dpkg-query -W pig  # installed package version 1.0.0-1
```

### Enterprise Linux {#rpm}

```bash
rpm_file="pig-1.0.0-1.$(uname -m).rpm"
curl -fLO "https://github.com/pgsty/pig/releases/download/v1.0.0/$rpm_file"
sudo rpm -Uvh "./$rpm_file"
rpm -q pig  # on arm64: pig-1.0.0-1.aarch64
```

The release uses `amd64` and `arm64` in DEB filenames, `x86_64` and `aarch64` in RPM filenames.

If a source build reports different package availability, compare its [embedded catalog](/ext/#catalog-count) with the release.

## Install from a release archive {#download-release-artifacts}

Use the tarball for a standalone executable. On Linux ARM64, verify the download, extract into a new directory and install the executable on your `PATH`.

```bash
curl -fLO https://github.com/pgsty/pig/releases/download/v1.0.0/pig-v1.0.0.linux-arm64.tar.gz
printf '%s  %s\n' 08207dfedd6f72745631596a3d3293de65cc12e1544956a643d1da2165d2c876 pig-v1.0.0.linux-arm64.tar.gz | sha256sum -c -
dest=$(mktemp -d)
tar -xzf pig-v1.0.0.linux-arm64.tar.gz -C "$dest"
sudo install -d /usr/local/bin
sudo install -m 0755 "$dest/pig" /usr/local/bin/pig
```

`sha256sum` should print `pig-v1.0.0.linux-arm64.tar.gz: OK`. Run `/usr/local/bin/pig version` to check the executable you just installed.

For another file, compare its digest with the [published SHA-256 checksums](https://github.com/pgsty/pig/releases/download/v1.0.0/checksums.txt). Use `shasum -a 256` on macOS.

### Apple Silicon {#macos}

```bash
curl -fLO https://github.com/pgsty/pig/releases/download/v1.0.0/pig-v1.0.0.darwin-arm64.tar.gz
dest=$(mktemp -d)
tar -xzf pig-v1.0.0.darwin-arm64.tar.gz -C "$dest"
sudo install -d /usr/local/bin
sudo install -m 0755 "$dest/pig" /usr/local/bin/pig
pig ext info vector  # inspect the catalog on macOS
```

Intel Macs use the `darwin-amd64` archive. To install PostgreSQL or extension packages with PIG, use a [supported Linux host](/intro/#linux-compatibility).

## Install script {#script-installation}

The period installer at `https://repo.pigsty.io/pig` (China mirror `https://repo.pigsty.cc/pig`) detects the Linux package format. Running it without a version fetches the current release. Use the fixed package URL above when reproducing this edition.

## Install from an existing repository {#repository-installation}

If Pigsty Infra is already configured, inspect its available versions first. The APT channel is `https://repo.pigsty.io/apt/infra generic main` and the RPM channel is `https://repo.pigsty.io/yum/infra/$basearch`. Run the install command only if the corresponding version appears in the list.

```bash
apt-cache madison pig  # list Debian package versions
sudo apt-get install pig=1.0.0-1
```

```bash
dnf --showduplicates list pig  # list RPM versions
sudo dnf install pig-1.0.0-1
```

To configure Pigsty Infra on a fresh host, use the repository definition for your package manager. The period manual uses `trusted=yes` for APT and `gpgcheck=0` for DNF. These definitions trust packages from the mirror without checking package signatures.

### Configure APT {#apt-repository}

```bash
echo 'deb [trusted=yes] https://repo.pigsty.io/apt/infra generic main' | sudo tee /etc/apt/sources.list.d/pigsty-infra.list
sudo apt-get update
```

### Configure DNF {#rpm-repository}

```bash
sudo tee /etc/yum.repos.d/pigsty-infra.repo >/dev/null <<'EOF'
[pigsty-infra]
name=Pigsty Infra
baseurl=https://repo.pigsty.io/yum/infra/$basearch
enabled=1
gpgcheck=0
module_hotfixes=1
EOF
sudo dnf makecache
```

If a repository no longer offers the required version, install the fixed release file above.

## Update PIG or its catalog {#update}

```bash
sudo pig update -v 1.0.0  # request this PIG version from the package mirror
```

On Linux, `pig update` downloads the RPM or DEB and runs the package installer. Omitting `-v` selects the latest release. Add `--region china` to select the China mirror. For a tarball installation, replace the executable using the archive procedure above.

`pig ext reload` downloads a new extension catalog to `~/.pig/extension.csv`. To reproduce a lookup in the release catalog, use a user directory without a downloaded copy.

## Uninstall PIG {#uninstall}

```bash
sudo apt remove pig  # DEB installation
sudo dnf remove pig  # RPM installation
sudo rm /usr/local/bin/pig  # only for the archive path used above
```

Choose the line for your installation. PostgreSQL instances and extension packages stay installed. User settings live in `~/.pig/`.

## Build from source {#build-from-source}

Use Git, Make and the Go toolchain specified in the [release go.mod](https://github.com/pgsty/pig/blob/dc8f34366373bd913182ecb71c6eee09ed589e92/go.mod).

```bash
git clone --branch v1.0.0 --depth 1 https://github.com/pgsty/pig.git
cd pig
git rev-parse HEAD  # dc8f34366373bd913182ecb71c6eee09ed589e92
GOWORK=off make build
./pig version
```

[Getting started](/start/) installs PostgreSQL and enables an extension in a test database.

---

[PIG v1.0.0](https://github.com/pgsty/pig/tree/dc8f34366373bd913182ecb71c6eee09ed589e92) · [Original manual](https://github.com/pgsty/pigsty.io/blob/436c6cbd96af8c424d37925b5c09e6c213efc56c/content/docs/pig/install.md)
