## 6. Connect and verify

The CLI and the application can load different environment files. Load the intended environment for each without printing secrets, and keep credentials in ignored environment files or the host's secret configuration. For SQL adapters, make the adapter's runtime options address the same database as the CLI connection URL.

For an existing app, preserve schema, migrations, and generator configuration unless the requested work requires changes. Diagnose the connection before running schema-changing commands. If there is no database to connect to, see [No working database](#no-working-database).

Run the project's relevant checks and a read-only query through the application's client against the intended database. Report the ORM version, the loaded `prisma-8` skill version where applicable, and the query result. Package installation or a successful skill sync alone is not a completed setup.

### No working database

Use this only when the application has no database it can reach. Confirm that first, in the environment file the failing command actually loads, without printing secrets:

- `DATABASE_URL` is unset or empty;
- it still holds a placeholder, such as `postgresql://user:password@localhost:5432/mydb`, which `prisma orm init` (Prisma 8) and `prisma init` (Prisma 7) write;
- or it names a server that cannot be reached, such as `localhost:5432` with no PostgreSQL running.

If it names a database the user set up, such as a hosted server or a local one they run, repair that connection instead of offering a new database. When there is no database, tell the user and offer these PostgreSQL options, in this order, and ask before creating anything:

1. `npx create-db@latest`: a temporary Prisma Postgres database with no account and nothing to install. It prints a connection string and a claim URL. The database is deleted after 72 hours unless claimed with a free Prisma account; the output gives the exact deletion time. The create-db section of [provisioning](../prisma-postgres-setup/references/provisioning.md) has the details.
2. A local PostgreSQL. **Prisma 8:** PostgreSQL in Docker, as in [A database on your machine](https://www.prisma.io/docs/prisma-orm/local-database). In Prisma 8, `npx prisma dev` runs a Prisma Composer app, so do not offer it as a database. **Prisma 6 and 7:** `npx prisma dev` starts a local Prisma Postgres (on Prisma 6, only releases whose `prisma --help` lists `dev`). With a Prisma 7 driver adapter, use the TCP `postgres://` URL it prints.
3. The user's own PostgreSQL server or hosting provider: set `DATABASE_URL` to its connection string.

A user who already has a Prisma account can also get a persistent database through `prisma-postgres-setup`. For a provider other than PostgreSQL, ask the user for a database of that provider.

Write the connection string and claim URL only where the user asks, for example `.env`, kept out of Git. Never put them in source code, commits, or logs. The user needs the claim URL to keep a `create-db` database, so give it to them with the deletion time.
