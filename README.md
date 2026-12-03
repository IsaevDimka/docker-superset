# Apache Superset

Run Apache Superset locally with the official 6.1.0 image. Install Docker with Docker Compose, Make, and OpenSSL, then start the stack:

```sh
make init
```

Open [Superset](http://localhost:8088) and sign in as `admin`. To see the password generated on first startup, run:

```sh
grep '^ADMIN_PASSWORD=' .env
```

Back up `.env` alongside your data. It contains the Superset encryption key as well as the admin password.

Superset stores metadata, including users and dashboards, in a SQLite database on the `superset_home` Docker volume. Both `make docker-stop` and `make docker-down` preserve the volume. Run `make docker-start` to start the stack again or `make logs` to follow the application logs.

To change the local port, set `SUPERSET_PORT` in `.env` and run `make docker-up`.

## Demo tour

Use the following credentials for the local demo. The initialization script sets the same password on every installation.

- Username: `demo`
- Password: `1805f914b2041bb0911c9073b24b7376a13098560fe74fb5`

1. Open [Sales overview](http://localhost:8088/superset/dashboard/demo-sales/). Start with total revenue, inspect the category mix, then hover over the monthly chart to compare four regions. Use the **Sales region** dashboard filter to narrow all three charts to one or more regions. The PostgreSQL dataset contains 12,000 synthetic orders from 2025.
2. Open [Acquisition and sales](http://localhost:8088/superset/dashboard/demo-acquisition/). Compare sessions by channel and conversion by device with the PostgreSQL sales trend on the same dashboard. ClickHouse contains 4,380 daily channel/device aggregates for the same year. Conversion is total conversions divided by total sessions.
3. In **SQL → Saved queries**, open **Monthly sales by region** or **Conversion by channel and device** in SQL Lab. Run the query, change a grouping, and compare the results. The source SQL is also available in [demo/queries](demo/queries).
4. Open a dataset in Explore, select a metric and change the grouping or visualization. Use the admin account for managing users, roles and database connections.

Both database services are internal to the Compose network. Superset connects with dedicated read-only database users. Each database has its own persistent volume. The samples use fixed dates so the presentation stays reproducible.
