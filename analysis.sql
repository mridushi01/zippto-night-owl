-- Raw files are read from ./data/
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true, types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS FROM read_csv_auto('data/stores.csv');
CREATE OR REPLACE TABLE rider AS FROM read_csv_auto('data/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE exp AS FROM read_csv_auto('data/experiment_assignment.csv');

-- Clean: IST time, one spelling per city, no test orders, one row per order_id (app row preferred)
CREATE OR REPLACE TABLE clean AS
SELECT * REPLACE (
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city),
  CAST(rtrim(created_at,'Z') AS TIMESTAMP)
    + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts
FROM raw WHERE NOT is_test
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system, created_at)=1;

CREATE OR REPLACE TABLE refunds AS
SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund FROM clean WHERE status='REFUNDED' GROUP BY 1;

CREATE OR REPLACE TABLE o AS
SELECT c.*, coalesce(r.refund,0) AS refund, hour(ts)<4 AS night, ts>=TIMESTAMP '2026-09-28' AS post,
  CASE WHEN hour(ts)<4 THEN 'night' ELSE 'day' END AS period,
  0.22*(gmv-discount)+delivery_fee AS net_rev, k.rider_cost_per_order AS rider_cost, 7.0 AS pack
FROM clean c LEFT JOIN refunds r USING(order_id) JOIN rider k ON k.hour=hour(c.ts)
WHERE status='DELIVERED';

-- Night store cost: every night-enabled store, every night since launch, orders or not
CREATE OR REPLACE TABLE nights AS
SELECT datediff('day', DATE '2026-09-28', max(CAST(ts AS DATE)) FILTER (WHERE night))+1 AS n FROM o;
CREATE OR REPLACE TABLE store_cost AS
SELECT city, count(*)*(SELECT n FROM nights)*2300.0 AS cost FROM stores WHERE night_enabled GROUP BY city;

-- @q01
SELECT count(*) AS delivered_orders FROM o;
-- @q02
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM o WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- @q03
SELECT round(100.0*avg(night::INT),2) AS night_share_pct FROM o WHERE post;
-- @q04
SELECT period, round(avg(gmv),2) AS aov FROM o WHERE post GROUP BY 1 ORDER BY 1;
-- @q05
SELECT period, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM o WHERE post GROUP BY 1 ORDER BY 1;
-- @q06
SELECT period, round((sum(net_rev-rider_cost-pack)
  - CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END)/count(*),2) AS cm_per_order
FROM o WHERE post GROUP BY period ORDER BY 1;
-- @q07
SELECT a.city, count(*) AS night_orders, round((sum(net_rev-rider_cost-pack)-any_value(s.cost))/count(*),2) AS cm_per_order
FROM o a JOIN store_cost s USING(city) WHERE post AND night GROUP BY a.city ORDER BY 3;
-- @q08
SELECT round(100.0*avg((n>=2)::INT),2) AS repeat_pct, count(*) AS night_customers
FROM (SELECT customer_id, count(*) n FROM o WHERE post AND night GROUP BY 1);
-- @q09
SELECT period, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM o WHERE post GROUP BY 1 ORDER BY 1;
-- @q10
SELECT count(*)-count(DISTINCT order_id) AS duplicate_rows FROM raw;
-- @q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- @q12
WITH u AS (SELECT experiment_group g, count(*) users FROM exp GROUP BY 1),
n AS (SELECT experiment_group g, count(*) orders FROM o JOIN exp USING(customer_id) WHERE post AND night GROUP BY 1),
p AS (SELECT g, orders, users, orders*1.0/users AS per_user FROM u JOIN n USING(g))
SELECT *, round(100*(per_user/(SELECT per_user FROM p WHERE g='control')-1),2) AS lift_pct FROM p ORDER BY g;
-- @weekly
SELECT date_trunc('week',ts)::DATE AS week, period, count(*) AS orders, round(sum(net_rev-rider_cost-pack),0) AS cm_before_store
FROM o WHERE ts<TIMESTAMP '2026-11-23' GROUP BY 1,2 ORDER BY 1,2;
-- @experiment_value
SELECT g.experiment_group, count(DISTINCT g.customer_id) AS users,
  round(count(a.order_id) FILTER (WHERE night)*1.0/count(DISTINCT g.customer_id),4) AS night_orders_per_user,
  round(count(a.order_id) FILTER (WHERE NOT night)*1.0/count(DISTINCT g.customer_id),4) AS day_orders_per_user,
  round(sum(coalesce(net_rev-rider_cost-pack,0))/count(DISTINCT g.customer_id),2) AS cm_per_user_before_store,
  round(sum(coalesce(net_rev-rider_cost-pack,0)) FILTER (WHERE night)/count(DISTINCT g.customer_id),2) AS night_cm_per_user
FROM exp g LEFT JOIN o a ON a.customer_id=g.customer_id AND a.post GROUP BY 1 ORDER BY 1;
-- @sensitivity
SELECT period, round((sum(net_rev-rider_cost-pack-0.22*refund)-CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END)/count(*),2) AS cm_margin_refund,
 round((sum(net_rev-rider_cost-pack-refund)-CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END)/count(*),2) AS cm_full_refund,
 round(sum(net_rev-rider_cost-pack)/count(*),2) AS cm_without_store
FROM o WHERE post GROUP BY period ORDER BY 1;
-- @checks
SELECT (SELECT n FROM nights) AS nights, (SELECT sum(cost) FROM store_cost) AS store_cost,
 count(*) FILTER (WHERE ts>=TIMESTAMP '2026-11-23') AS rows_after_week16,
 count(*) FILTER (WHERE night AND NOT post) AS prelaunch_night,
 count(*) FILTER (WHERE night AND post AND NOT s.night_enabled) AS night_at_day_store,
 count(*) FILTER (WHERE o.city<>s.city) AS city_mismatch
FROM o JOIN stores s USING(store_id);
-- @scenario_fee
-- Estimate: every user pays the fee, behaving like the control group of the same city
WITH c AS (SELECT DISTINCT customer_id, city FROM read_csv_auto('data/customers.csv')),
u AS (SELECT city, count(*) AS all_users, count(*) FILTER (WHERE experiment_group='control') AS ctl FROM c JOIN exp USING(customer_id) GROUP BY 1),
n AS (SELECT a.city, count(*) AS orders, sum(net_rev-rider_cost-pack) AS cm FROM o a JOIN exp USING(customer_id) WHERE post AND night AND experiment_group='control' GROUP BY 1)
SELECT city, round(orders*all_users*1.0/ctl) AS est_night_orders, round(cm*all_users/ctl - cost) AS est_night_profit,
  round(a.actual) AS actual_night_profit
FROM n JOIN u USING(city) JOIN store_cost USING(city)
JOIN (SELECT city, sum(net_rev-rider_cost-pack)-any_value(cost) AS actual FROM o JOIN store_cost USING(city) WHERE post AND night GROUP BY city) a USING(city)
ORDER BY est_night_profit DESC;
-- @non_delivered_night
SELECT status, count(*) AS night_rows_before_launch FROM clean WHERE hour(ts)<4 AND ts<TIMESTAMP '2026-09-28' GROUP BY 1;
-- @dashboard
SELECT date_trunc('week',ts)::DATE AS week, city, period, count(*) AS orders, sum(gmv) AS gmv,
  sum(net_rev-rider_cost-pack) AS cm_before_store,
  CASE WHEN period='night' THEN any_value(s.cost)/any_value(x.n/7) ELSE 0 END AS store_cost
FROM o JOIN store_cost s USING(city) CROSS JOIN nights x WHERE post GROUP BY week, city, period ORDER BY week, city, period;
