SELECT channel, device, sum(sessions) AS visits,
       round(100.0 * sum(conversions) / sum(sessions), 2) AS conversion_pct
FROM analytics.demo_traffic
GROUP BY channel, device
ORDER BY conversion_pct DESC
