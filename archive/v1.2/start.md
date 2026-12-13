---
title: "Getting Started"
description: "Install PostgreSQL 18 and pgvector, start a private test instance, and run a vector query"
weight: 10
icon: "fas fa-rocket"
categories: ["Tutorial"]
tags: ["install", "repo", "ext"]
---

Install PostgreSQL 18 and pgvector, start an instance on a private Unix socket, then run a vector query. Use a disposable Debian 13 host (amd64 or arm64) with internet access, `curl` and `sudo`. Run the commands in one shell so the test directory stays in scope.

## Install PIG {#installation}

```bash
deb="pig_1.2.0-1_$(dpkg --print-architecture).deb"
curl -fLO "https://github.com/pgsty/pig/releases/download/v1.2.0/$deb"
sudo dpkg -i "./$deb"
pig version  # on arm64: pig version 1.2.0 linux/arm64
```

For another system, choose the matching [release file](/download/) and follow [Installation](/install/).

## Check the host {#check-environment}

```bash
pig status      # OS, CPU architecture, PostgreSQL installations and network checks
```

Look for `d13` and your architecture in the OS section.

## Add repositories {#add-repositories}

```bash
sudo pig repo add pgsql --update  # add PGDG and Pigsty sources, then refresh APT
```

For the China mirrors, add `--region=china`. Once APT has read the new package indexes, continue with installation. See [repository management](/repo/).

## Install PostgreSQL and pgvector {#install-pg}

```bash
pig install -v 18 pg18 vector --plan  # preview the translated package-manager action
```

```bash
sudo pig install -v 18 pg18 vector  # review the APT transaction and confirm
pig ext status -v 18  # look for the installed vector files
```

`pg18` selects the PostgreSQL 18 package group. With `-v 18`, `vector` becomes `postgresql-18-pgvector` on Debian.

## Start a test instance {#start-a-test-instance}

Give the instance a fresh data directory and a private Unix socket. It will listen only on that socket, on port `15432`.

```bash
demo=$(sudo -u postgres mktemp -d /var/tmp/pig-demo.XXXXXX)
sudo pig pg init -v 18 -D "$demo/data" -k        # enable data checksums
sudo pig pg start -v 18 -D "$demo/data" -l "$demo/postgres.log" -O "-p 15432 -k $demo -c listen_addresses="
sudo pig pg status -v 18 -D "$demo/data"         # pg_ctl: server is running
```

## Enable and test pgvector {#enable-and-test-pgvector}

Run the client as `postgres` and pass it the test socket and port explicitly. `-D` on `pig pg psql` selects PostgreSQL binaries and does not set the connection address.

```bash
sudo -u postgres env PGHOST="$demo" PGPORT=15432 pig pg psql -v 18 postgres
```

```sql
CREATE EXTENSION vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT '[1,2,3]'::vector <-> '[4,5,6]'::vector AS distance;
```

The first query shows the version enabled in this database. The second returns a Euclidean distance of `5.196152422706632`. Type `\q` to leave `psql`.

## Clean up {#clean-up}

```bash
sudo pig pg stop -v 18 -D "$demo/data"  # stop the test server
```

The data stays in `$demo/data`. Run the same start command to use it again.

## Find more extensions {#list-extensions}

```bash
pig ext list duckdb  # search the catalog
pig ext info pg_duckdb  # inspect package names and preloading requirements
pig ext avail pg_duckdb  # check packages by OS, architecture and PG major
```

Check the extension’s setup requirements before enabling it. For example, pg_duckdb needs `pg_duckdb` in `shared_preload_libraries` and a server restart.

## Use another PostgreSQL version {#alias-translation}

To run this exercise with PostgreSQL 17, use `pg17` and `-v 17` together. The `pg17-client` alias selects just the client. Start with a fresh data directory and the matching binaries.

## Install a particular package version {#pin-a-package}

First ask APT which versions of the pgvector package it currently has for PostgreSQL 18. Run this after refreshing the package index.

```bash
apt-cache madison postgresql-18-pgvector  # read the versions in the middle column
version=$(apt-cache madison postgresql-18-pgvector | awk 'NR == 1 {print $3}')
test -n "$version" && sudo pig install -v 18 "vector=$version"
```

To reproduce an earlier package build, select its complete version from the list. An embedded catalog version describes the release snapshot. A repository can age out that build.

## Practise in a container {#container-practice}

For a disposable packaging exercise, start a Debian container on a machine with Docker. Inside the container you are root. Install the release DEB and try the catalog query in the container shell.

```bash
docker run --rm -it debian:13 bash  # start a clean Debian 13 shell
```

```bash
apt-get update && apt-get install -y ca-certificates curl
deb="pig_1.2.0-1_$(dpkg --print-architecture).deb"
curl -fLO "https://github.com/pgsty/pig/releases/download/v1.2.0/$deb"
dpkg -i "./$deb"
pig ext info vector  # inspect the embedded catalog
```

Type `exit` to remove the container. For database or service operations, use the VM exercise above.

## See what is installed {#show-extensions}

```bash
pig ext scan -v 18  # inspect the extension files in this installation
```

In `psql`, `\dx` lists extensions enabled in the connected database. When you upgrade pgvector, update the package first and run `ALTER EXTENSION vector UPDATE;` in each database that uses it. See the [extension reference](/ext/).

For host operations, use [`pig pg`](/pg/). To inspect backups, use [`pig pb`](/pb/). For recovery that also stops and starts services, see [`pig pitr`](/pitr/).

---

[PIG v1.2.0](https://github.com/pgsty/pig/tree/a7dad6ba51eb60fe512d83cfd7d713189b2e3c06) · [Original manual](https://github.com/pgsty/pigsty.io/blob/7ac21780a47f99a0d12e450d64baf5221c41aec8/content/docs/pig/start.md)
