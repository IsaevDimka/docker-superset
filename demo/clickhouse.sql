CREATE TABLE IF NOT EXISTS analytics.demo_traffic
ENGINE = MergeTree ORDER BY (event_date, channel, device)
AS SELECT
    addDays(toDate('2025-01-01'), intDiv(number, 12)) AS event_date,
    ['Organic','Paid','Referral','Direct'][1 + number % 4] AS channel,
    ['Mobile','Desktop','Tablet'][1 + intDiv(number, 4) % 3] AS device,
    60 + cityHash64(number) % 480 AS sessions,
    toUInt64(sessions * (2 + number % 7) / 100) AS conversions
FROM numbers(4380)
