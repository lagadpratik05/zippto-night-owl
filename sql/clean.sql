-- 1 UTC stamps (ending Z) to IST (+5:30), city spellings to one name
CREATE TABLE s1 AS SELECT order_id, customer_id, store_id, rider_id,
 CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
  WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
  WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
  WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END city,
 CASE WHEN created_at LIKE '%Z' THEN datetime(created_at,'+330 minutes') ELSE created_at END ist,
 source_system, status, gmv, discount, delivery_fee, promised_minutes, delivered_minutes,
 lower(is_test) is_test FROM raw_orders;
-- 2 one row per order_id (copies agree once time and city are fixed)
CREATE TABLE s2 AS SELECT * FROM s1 WHERE rowid IN (SELECT min(rowid) FROM s1 GROUP BY order_id);
-- 3 drop test orders
CREATE TABLE s3 AS SELECT * FROM s2 WHERE is_test<>'true';
-- 4 refund rows (negative, id ends -R, stamped 6h later) attach to the original order
CREATE TABLE refunds AS SELECT substr(order_id,1,length(order_id)-2) order_id, -gmv refunded
 FROM s3 WHERE status='REFUNDED';
CREATE INDEX ix_r ON refunds(order_id);
-- 5 delivered orders with derived fields
CREATE TABLE orders AS SELECT o.order_id, o.customer_id, o.store_id, o.city, o.ist,
 CAST(strftime('%H',o.ist) AS INT) hour,
 CASE WHEN CAST(strftime('%H',o.ist) AS INT)<4 THEN 'night' ELSE 'day' END period,
 CASE WHEN o.ist>='2026-09-28' THEN 1 ELSE 0 END since_launch,
 date(o.ist,'-6 days','weekday 1') week,
 e.experiment_group grp, o.gmv, o.discount, o.delivery_fee,
 COALESCE(r.refunded,0) refunded,
 CASE WHEN o.delivered_minutes<=o.promised_minutes THEN 1 ELSE 0 END on_time,
 h.rider_cost_per_order rider, 7.0 packaging
 FROM s3 o LEFT JOIN refunds r USING(order_id)
 LEFT JOIN experiment e USING(customer_id)
 JOIN rider_cost h ON h.hour=CAST(strftime('%H',o.ist) AS INT)
 WHERE o.status='DELIVERED';
-- 6 night store cost: 16 night stores x 56 nights, spread by city-week over night orders
CREATE TABLE store_cost AS
 WITH RECURSIVE n(d) AS (SELECT '2026-09-28' UNION ALL SELECT date(d,'+1 day') FROM n WHERE d<'2026-11-22')
 SELECT s.city, date(n.d,'-6 days','weekday 1') week, count(*)*2300.0 cost
 FROM n, stores s WHERE s.night_enabled=1 GROUP BY 1,2;
CREATE TABLE fact AS
 WITH k AS (SELECT city,week,count(*) n FROM orders WHERE period='night' AND since_launch=1 GROUP BY 1,2)
 SELECT o.*, CASE WHEN o.period='night' THEN COALESCE(c.cost/k.n,0) ELSE 0 END store_cost
 FROM orders o LEFT JOIN k USING(city,week) LEFT JOIN store_cost c USING(city,week);
ALTER TABLE fact ADD COLUMN net_revenue REAL;
UPDATE fact SET net_revenue=0.22*(gmv-discount)+delivery_fee;
ALTER TABLE fact ADD COLUMN margin REAL;
UPDATE fact SET margin=net_revenue-rider-packaging-store_cost;
