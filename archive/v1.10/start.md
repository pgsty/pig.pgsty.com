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
deb="pig_1.10.4-1_$(dpkg --print-architecture).deb"
curl -fLO "https://github.com/pgsty/pig/releases/download/v1.10.4/$deb"
sudo dpkg -i "./$deb"
pig version  # on arm64: pig version 1.10.4 linux/arm64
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

For the China mirrors, add `--mirror`. Once APT has read the new package indexes, continue with installation. See [repository management](/repo/).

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
sudo pig pg init -v 18 -D "$demo/data"           # checksums on by default
sudo pig pg start -v 18 -D "$demo/data" -l "$demo/postgres.log" -O "-p 15432 -k $demo -c listen_addresses="
sudo pig pg status -v 18 -D "$demo/data"         # pg_ctl: server is running
```

## Enable and test pgvector {#enable-and-test-pgvector}

```bash
sudo pig pg psql -v 18 -D "$demo/data" postgres  # connect using the socket and port in postmaster.pid
```

At the `psql` prompt, enable the extension in this database and check the distance between two vectors.

```sql
CREATE EXTENSION vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT '[1,2,3]'::vector <-> '[4,5,6]'::vector AS distance;
```

The first query prints the installed extension version. The distance is `5.196152422706632`. Type `\q` to leave `psql`.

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

## See what is installed {#show-extensions}

```bash
pig ext scan -v 18  # inspect the extension files in this installation
```

In `psql`, `\dx` lists extensions enabled in the connected database. When you upgrade pgvector, update the package first and run `ALTER EXTENSION vector UPDATE;` in each database that uses it. See the [extension reference](/ext/).

For host operations, use [`pig pg`](/pg/). To inspect backups, use [`pig pb`](/pb/). For recovery that also stops and starts services, see [`pig pitr`](/pitr/).

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [Original manual](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/start.md)
