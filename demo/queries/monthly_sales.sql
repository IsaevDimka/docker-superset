SELECT date_trunc('month', order_date)::date AS month, region,
       SUM(revenue_usd) AS revenue_usd, COUNT(*) AS orders
FROM public.demo_orders
GROUP BY 1, 2
ORDER BY 1, 2
