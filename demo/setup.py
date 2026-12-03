"""Provision the local demo after Superset has initialized its metadata."""
import hashlib
import hmac
import json
import os
from pathlib import Path
from urllib.parse import quote

import clickhouse_connect
import psycopg2
from superset.app import create_app

ROOT = Path(__file__).parent
app = create_app()


def reader_password(source):
    return hmac.new(os.environ["SUPERSET_SECRET_KEY"].encode(), source.encode(), hashlib.sha256).hexdigest()


def seed():
    pg_password = reader_password("sales")
    with psycopg2.connect(host="postgres", dbname="sales", user="postgres",
                          password=os.environ["POSTGRES_PASSWORD"]) as conn, conn.cursor() as cur:
        cur.execute((ROOT / "postgres.sql").read_text())
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname='demo_reader'")
        if not cur.fetchone():
            cur.execute("CREATE ROLE demo_reader LOGIN")
        cur.execute("ALTER ROLE demo_reader PASSWORD %s", (pg_password,))
        cur.execute("GRANT SELECT ON public.demo_orders TO demo_reader")

    ch_password = reader_password("traffic")
    client = clickhouse_connect.get_client(host="clickhouse", username="loader",
                                           password=os.environ["CLICKHOUSE_PASSWORD"])
    client.command((ROOT / "clickhouse.sql").read_text())
    client.command(f"CREATE USER IF NOT EXISTS demo_reader IDENTIFIED WITH sha256_password BY '{ch_password}'")
    client.command(f"ALTER USER demo_reader IDENTIFIED WITH sha256_password BY '{ch_password}'")
    client.command("GRANT SELECT ON analytics.demo_traffic TO demo_reader")
    return pg_password, ch_password


def provision():
    from superset import db, security_manager as sm
    from superset.connectors.sqla.models import SqlaTable, SqlMetric
    from superset.models.core import Database
    from superset.models.dashboard import Dashboard
    from superset.models.slice import Slice
    from superset.models.sql_lab import SavedQuery

    pg, ch = seed()
    presenter = sm.find_user(username="demo")
    if not presenter:
        presenter = sm.add_user("demo", "Demo", "Presenter", "demo@localhost.test",
                                [sm.find_role("Gamma"), sm.find_role("sql_lab")],
                                password=os.environ["DEMO_PASSWORD"])
    if not presenter:
        raise RuntimeError("Could not provision demo presenter")
    sm.reset_password(presenter.id, os.environ["DEMO_PASSWORD"])
    role = sm.add_role("Local Demo Sources")
    if role not in presenter.roles:
        presenter.roles.append(role)

    def get(model, **keys):
        obj = db.session.query(model).filter_by(**keys).one_or_none()
        if obj is None:
            obj = model(**keys)
            db.session.add(obj)
        return obj

    def source(name, uri, schema, table, time_col, saved, filename):
        database = get(Database, database_name=name)
        database.set_sqlalchemy_uri(uri)
        database.expose_in_sqllab = True
        db.session.flush()
        dataset = get(SqlaTable, database_id=database.id, schema=schema, table_name=table)
        dataset.database = database
        dataset.main_dttm_col = time_col
        db.session.flush()
        dataset.fetch_metadata()
        sm.add_permission_view_menu("database_access", database.perm)
        sm.add_permission_role(role, sm.find_permission_view_menu("database_access", database.perm))
        query = get(SavedQuery, db_id=database.id, user_id=presenter.id, label=saved)
        query.created_by = presenter
        query.schema = schema
        query.sql = (ROOT / "queries" / filename).read_text()
        return dataset

    sales = source("Demo Sales (PostgreSQL)", f"postgresql+psycopg2://demo_reader:{quote(pg)}@postgres/sales",
                   "public", "demo_orders", "order_date", "Monthly sales by region", "monthly_sales.sql")
    traffic = source("Demo Traffic (ClickHouse)", f"clickhousedb://demo_reader:{quote(ch)}@clickhouse:8123/analytics",
                     "analytics", "demo_traffic", "event_date", "Conversion by channel and device", "channel_conversion.sql")

    def chart(dataset, title, viz, metric, expression, dimension=None):
        measure = get(SqlMetric, table_id=dataset.id, metric_name=metric)
        measure.expression = expression
        obj = get(Slice, slice_name=title, datasource_id=dataset.id, datasource_type="table")
        params = dict(viz_type=viz, datasource=f"{dataset.id}__table", time_range="No filter",
                      row_limit=1000, adhoc_filters=[], metric=metric, metrics=[metric],
                      groupby=[dimension] if dimension else [])
        if viz == "echarts_timeseries_line":
            params.update(x_axis=dataset.main_dttm_col, granularity_sqla=dataset.main_dttm_col,
                          time_grain_sqla="P1M", show_legend=True)
        obj.viz_type = viz
        obj.params = json.dumps(params)
        db.session.flush()
        return obj

    revenue = chart(sales, "Revenue (USD)", "big_number_total", "Revenue", "SUM(revenue_usd)")
    trend = chart(sales, "Monthly revenue by region", "echarts_timeseries_line", "Revenue", "SUM(revenue_usd)", "region")
    mix = chart(sales, "Revenue by category", "pie", "Revenue", "SUM(revenue_usd)", "category")
    visits = chart(traffic, "Sessions by channel", "pie", "Sessions", "SUM(sessions)", "channel")
    rates = chart(traffic, "Conversion rate (%) by device", "table", "Conversion (%)",
                  "ROUND(100.0 * SUM(conversions) / SUM(sessions), 2)", "device")

    def dashboard(slug, title, rows):
        dash = get(Dashboard, slug=slug)
        dash.dashboard_title = title
        dash.published = True
        dash.slices = [item for row in rows for item in row]
        layout = {"DASHBOARD_VERSION_KEY": "v2"}
        def node(key, kind, children, parents, **meta):
            layout[key] = dict(id=key, type=kind, children=children, parents=parents, meta=meta)
        node("ROOT_ID", "ROOT", ["GRID_ID"], [])
        node("GRID_ID", "GRID", [], ["ROOT_ID"])
        for i, row in enumerate(rows):
            key = f"ROW-{i}"
            layout["GRID_ID"]["children"].append(key)
            node(key, "ROW", [], ["ROOT_ID", "GRID_ID"], background="BACKGROUND_TRANSPARENT")
            for item in row:
                chart_key = f"CHART-{item.id}"
                layout[key]["children"].append(chart_key)
                node(chart_key, "CHART", [], ["ROOT_ID", "GRID_ID", key], chartId=item.id,
                     sliceName=item.slice_name, width=12 // len(row), height=46)
        dash.position_json = json.dumps(layout)
        # Match both the KPI and the time series to the selected sales region.
        filter_id = "NATIVE_FILTER-sales-region"
        dash.json_metadata = json.dumps({"native_filter_configuration": [{
            "id": filter_id, "name": "Sales region", "filterType": "filter_select",
            "type": "NATIVE_FILTER", "description": "Filter PostgreSQL sales charts by region",
            "targets": [{"datasetId": sales.id, "column": {"name": "region"}}],
            "controlValues": {"multiSelect": True, "enableEmptyFilter": False},
            "defaultDataMask": {"extraFormData": {}, "filterState": {}, "ownState": {}},
            "cascadeParentIds": [],
            "scope": {"rootPath": ["ROOT_ID"], "excluded": [
                item.id for item in dash.slices if item.datasource_id != sales.id
            ]},
        }]})

    dashboard("demo-sales", "Sales overview", [[revenue, mix], [trend]])
    dashboard("demo-acquisition", "Acquisition and sales", [[visits, rates], [trend]])
    db.session.commit()


with app.app_context():
    provision()
