---
title: "Getting Started"
linkTitle: "Getting Started"
description: "Install PostgreSQL 18 and pgvector with pig, start a test instance, and run your first vector query"
weight: 10
icon: fas fa-rocket
categories: [Tutorial]
tags: [install, repo, ext]
---

In about ten minutes you will install PostgreSQL 18 and the pgvector extension, start a test
instance next to anything already running on the host, and run a vector query. Along the way you
will see the three things PIG does: configure repositories, translate extension names into
packages, and run PostgreSQL tools as the right user.

You need a [supported Linux host](/intro/#linux-compatibility) with internet access, `curl`, and
root or `sudo`. A disposable VM is ideal. Run the commands in order.

## Install PIG {#installation}

```bash
curl -fsSL https://repo.pigsty.io/pig | bash -s {{< param version >}}
pig version
```

In mainland China, use `https://repo.pigsty.cc/pig` instead. The script installs the RPM or DEB
package that matches the host. If `pig version` reports 1.11, follow the [v1.11 tutorial](/v1.11/start/). [Installation](/install/) lists other methods.

## Check the host {#check-environment}

```bash
pig status
```

The output shows what PIG detected: the OS code (such as `el9` or `u24`), the CPU architecture,
detected PostgreSQL installations, and connectivity to the Pigsty download mirrors. The repository metadata refresh in the next step tests the configured package sources.

## Add repositories {#add-repositories}

PostgreSQL itself comes from the PGDG repository; many extensions come from the Pigsty repository.
Add both and refresh the package index:

```bash
sudo pig repo add pgsql --update
```

In mainland China, add `--mirror` to use domestic mirrors. `repo add pgsql` writes the `pgsql` module file, replacing its previous contents if present. Other repository files stay in place. See [repository configuration](/repo/#trust-and-configuration-ownership).

## Install PostgreSQL and pgvector {#install-pg}

First, look at what PIG is about to install:

```bash
pig install -v 18 pg18 vector --plan
```

The plan lists the real package names: `pg18` expands to the PostgreSQL 18 server, client, and
contrib packages, and `vector` becomes `pgvector_18` on EL or `postgresql-18-pgvector` on Debian
and Ubuntu. `-v 18` tells PIG which PostgreSQL version the extension is for. Now install:

```bash
sudo pig install -v 18 pg18 vector
```

Review the package manager's transaction and confirm. Then check that pgvector's files are in
place:

```bash
pig ext status -v 18
```

## Start a test instance {#start-a-test-instance}

On Debian and Ubuntu, `postgresql-common` may already have created a `main` cluster on port
`5432`. Give the test instance its own empty directory and unused port. The examples use
`/pg/data-demo` and `15432`. If either is in use, choose another and use it throughout.

```bash
sudo install -d -m 700 -o postgres -g postgres /pg/data-demo  # owned by postgres
sudo pig pg init -v 18 -D /pg/data-demo                       # initdb, checksums on
sudo pig pg start -v 18 -D /pg/data-demo -O '-p 15432'        # -O: postgres options
sudo pig pg status -v 18 -D /pg/data-demo
```

You run these as root, but PostgreSQL refuses to run as root: PIG switches to the `postgres` user
for you. `pig pg status` should report that the server is running.

## Enable and test pgvector {#enable-and-test-pgvector}

Connect to the test instance:

```bash
sudo pig pg psql -v 18 -D /pg/data-demo
```

PIG finds the instance's port and socket from its data directory, so you do not pass `-p 15432`
again. At the `psql` prompt:

```sql
CREATE EXTENSION vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT '[1,2,3]'::vector <-> '[4,5,6]'::vector AS distance;
```

The first query shows the installed pgvector version; the second returns a Euclidean distance of
about `5.196`. Type `\q` to leave `psql`.

`CREATE EXTENSION` enables the extension in the current database only. Run it again in every
database that needs pgvector.

## Clean up {#clean-up}

Stop the instance when you are done:

```bash
sudo pig pg stop -v 18 -D /pg/data-demo
```

The start command reuses the data in `/pg/data-demo`. If you created this directory for the
tutorial and have stopped the instance, you can remove it:

```bash
sudo rm -rf /pg/data-demo
```

## Find more extensions {#list-extensions}

```bash
pig ext list             # the whole catalog
pig ext list duckdb      # search names and descriptions
pig ext info pg_duckdb   # what it needs: preloading, dependencies, package names
pig ext avail pg_duckdb  # which OS / arch / PG have packages
```

Read `pig ext info` before installing anything new. pg_duckdb, for example, must be added to
`shared_preload_libraries` and needs a restart before `CREATE EXTENSION` works.

## Use another PostgreSQL version {#alias-translation}

Replace `18` with another supported version, such as `17`, in every command above: `pg17` selects
the PostgreSQL 17 packages and `-v 17` selects extensions built for it.
[Installing extensions](/ext/#ext-add) lists the other package aliases, such as `pg18-client` for
client tools only.

## See what is installed {#show-extensions}

`pig ext status -v 18` lists the extensions whose files are installed for PostgreSQL 18. To see
which are enabled in a database, run `\dx` in `psql`. When a new extension version is released,
[`pig ext update`](/ext/#ext-update) upgrades the package; you then run `ALTER EXTENSION ... UPDATE`
in each database.

Next, read [`pig pg`](/pg/) to run PostgreSQL as a service, or the [introduction](/intro/) for
everything else PIG does.
