-- Q1 delivered orders after cleaning
SELECT count(*) orders FROM fact;
-- Q2 net GMV by city since launch
SELECT city, round(sum(gmv-refunded),2) net_gmv FROM fact WHERE since_launch=1 GROUP BY 1 ORDER BY 2 DESC;
-- Q3 night share %
SELECT round(100.0*avg(period='night'),2) night_share_pct FROM fact WHERE since_launch=1;
-- Q4 AOV
SELECT period, round(avg(gmv),2) aov FROM fact WHERE since_launch=1 GROUP BY 1;
-- Q5 on-time %
SELECT period, round(100.0*avg(on_time),2) on_time_pct FROM fact WHERE since_launch=1 GROUP BY 1;
-- Q6 contribution margin per order
SELECT period, round(avg(margin),2) cm_per_order FROM fact WHERE since_launch=1 GROUP BY 1;
-- Q7 night margin per order by city, worst first
SELECT city, round(avg(margin),2) cm_per_order FROM fact WHERE since_launch=1 AND period='night' GROUP BY 1 ORDER BY 2;
-- Q8 night repeat rate %
SELECT round(100.0*avg(n>=2),2) repeat_pct FROM (SELECT customer_id,count(*) n FROM fact WHERE since_launch=1 AND period='night' GROUP BY 1);
-- Q9 refund rate %
SELECT period, round(100.0*sum(refunded)/sum(gmv),3) refund_pct FROM fact WHERE since_launch=1 GROUP BY 1;
-- Q10 duplicate rows removed
SELECT count(*)-count(DISTINCT order_id) duplicates FROM raw_orders;
-- Q11 raw rows stamped in UTC
SELECT count(*) utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
-- Q12 night orders per assigned user
WITH x AS (SELECT e.experiment_group grp, count(DISTINCT e.customer_id) users, count(f.order_id) night_orders
 FROM experiment e LEFT JOIN fact f ON f.customer_id=e.customer_id AND f.period='night' AND f.since_launch=1 GROUP BY 1)
SELECT grp, users, night_orders, round(1.0*night_orders/users,4) per_user,
 round(100*((1.0*night_orders/users)/(SELECT 1.0*night_orders/users FROM x WHERE grp='control')-1),2) lift_pct FROM x;
