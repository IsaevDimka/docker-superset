CREATE TABLE IF NOT EXISTS demo_orders AS
SELECT n AS order_id, DATE '2025-01-01' + ((n-1) % 365) AS order_date,
       (ARRAY['North','South','West','East'])[1 + n % 4] AS region,
       (ARRAY['Hardware','Software','Services'])[1 + n % 3] AS category,
       (20 + ((n * 37) % 380) + ((n-1) % 365) / 3)::integer AS revenue_usd
FROM generate_series(1,12000) AS n;
