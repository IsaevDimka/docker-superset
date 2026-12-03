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
