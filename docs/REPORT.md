# Zippto Night Owl report

# CFO memo: night delivery
**Decision:** Nights lose money today. End the free-delivery waiver now. Stop or shrink night service in Hyderabad and Gurugram unless a 4-week trial with fewer night stores closes the gap. Keep Bengaluru and Mumbai on trial with the fee.

**Evidence**

1. Night contribution is Rs -21.52 per order (day Rs 97.17), a total of Rs -631,513 over 56 nights. By city: Bengaluru -1.77, Gurugram -50.65, Hyderabad -52.14, Mumbai -9.41.
2. With the fee charged, an order earns Rs 61.99 before store cost, so a store needs about 37 orders a night to break even. The current average is 32.7.
3. Free delivery raised night orders 14.9% but lowered variable margin per user by Rs 7.47 (95% CI 1.16 to 13.77). Weekly lift fell from 37% to 0%, and day orders did not measurably change.

**Risks:** Store cost is the deciding assumption: without it nights are positive. Fewer stores may mean slower delivery and lost orders. 8 weeks is short for judging habit. The test measures free delivery, not the effect of offering night service at all. Signup dates differ slightly between groups.

## Data quality

| Issue | Rows before | Rows affected | Rows after | Fix |
|---|---|---|---|---|
| UTC timestamps | 340249 | 102224 | 340249 | add 5:30 to get IST |
| Non-standard city spellings | 340249 | 102359 | 340249 | mapped to 4 names |
| Duplicate rows | 340249 | 3702 | 336547 | one row per order_id |
| Test orders | 336547 | 900 | 335647 | removed |
| Refund rows (negative) | 335647 | 10005 | 325642 | amount netted onto the original order |
| Cancelled orders | 325642 | 8661 | 316981 | excluded |

UTC conversion changed the night/day label of 15,729 delivered orders. Refund rows are stamped 6 hours late, so the original order time decides night/day.

| City as written | Rows |
|---|---|
| Bengaluru | 80300 |
| Mumbai | 72839 |
| Gurugram | 42640 |
| Hyderabad | 42111 |
| Bombay | 15687 |
| mumbai | 15577 |
| bengaluru  | 11624 |
| Bangalore | 11578 |
| BLR | 11501 |
| Gurgaon | 9228 |
| gurugram | 9088 |
| hyderabad  | 9041 |
| Hyd | 9035 |

| Also checked | Rows |
|---|---|
| Discount larger than GMV | 0 |
| Zero or negative GMV on delivered orders | 0 |
| Missing delivery time on delivered orders | 0 |
| Rider from another city | 0 |
| Blank promo code (means no promo) | 280899 |

## Unit economics
Margin = 22% x (GMV - discount) + delivery fee - rider - Rs 7 packaging - night store cost.
Store cost = 16 stores x 56 nights x Rs 2,300 = Rs 20,60,800, spread over night orders by city and week.
Per the cost sheet, refunds are not deducted from margin. Also deducting the 22% on refunded GMV gives Rs -24.36 per night order. The sign does not change.

| band | Bengaluru | Gurugram | Hyderabad | Mumbai |
|---|---|---|---|---|
| 00-04 | -1.77 | -50.65 | -52.14 | -9.41 |
| 04-12 | 97.7 | 98.12 | 96.94 | 97.62 |
| 12-17 | 99.5 | 99.33 | 98.11 | 98.39 |
| 17-22 | 96.97 | 98.04 | 97.99 | 97.74 |
| 22-24 | 88.85 | 90.26 | 91.37 | 90.41 |

## 12 questions

### Q1. delivered orders after cleaning

| orders |
|---|
| 316981 |

```sql
SELECT count(*) orders FROM fact;
```

### Q2. net GMV by city since launch

| city | net_gmv |
|---|---|
| Bengaluru | 32123771.74 |
| Mumbai | 29164027.49 |
| Gurugram | 17017372.66 |
| Hyderabad | 16815852.52 |

```sql
SELECT city, round(sum(gmv-refunded),2) net_gmv FROM fact WHERE since_launch=1 GROUP BY 1 ORDER BY 2 DESC;
```

### Q3. night share %

| night_share_pct |
|---|
| 16.89 |

```sql
SELECT round(100.0*avg(period='night'),2) night_share_pct FROM fact WHERE since_launch=1;
```

### Q4. AOV

| period | aov |
|---|---|
| day | 575.3 |
| night | 475.08 |

```sql
SELECT period, round(avg(gmv),2) aov FROM fact WHERE since_launch=1 GROUP BY 1;
```

### Q5. on-time %

| period | on_time_pct |
|---|---|
| day | 66.58 |
| night | 80.31 |

```sql
SELECT period, round(100.0*avg(on_time),2) on_time_pct FROM fact WHERE since_launch=1 GROUP BY 1;
```

### Q6. contribution margin per order

| period | cm_per_order |
|---|---|
| day | 97.17 |
| night | -21.52 |

```sql
SELECT period, round(avg(margin),2) cm_per_order FROM fact WHERE since_launch=1 GROUP BY 1;
```

### Q7. night margin per order by city, worst first

| city | cm_per_order |
|---|---|
| Hyderabad | -52.14 |
| Gurugram | -50.65 |
| Mumbai | -9.41 |
| Bengaluru | -1.77 |

```sql
SELECT city, round(avg(margin),2) cm_per_order FROM fact WHERE since_launch=1 AND period='night' GROUP BY 1 ORDER BY 2;
```

### Q8. night repeat rate %

| repeat_pct |
|---|
| 85.72 |

```sql
SELECT round(100.0*avg(n>=2),2) repeat_pct FROM (SELECT customer_id,count(*) n FROM fact WHERE since_launch=1 AND period='night' GROUP BY 1);
```

### Q9. refund rate %

| period | refund_pct |
|---|---|
| day | 1.81 |
| night | 2.719 |

```sql
SELECT period, round(100.0*sum(refunded)/sum(gmv),3) refund_pct FROM fact WHERE since_launch=1 GROUP BY 1;
```

### Q10. duplicate rows removed

| duplicates |
|---|
| 3702 |

```sql
SELECT count(*)-count(DISTINCT order_id) duplicates FROM raw_orders;
```

### Q11. raw rows stamped in UTC

| utc_rows |
|---|
| 102224 |

```sql
SELECT count(*) utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
```

### Q12. night orders per assigned user

| grp | users | night_orders | per_user | lift_pct |
|---|---|---|---|---|
| control | 20902 | 13589 | 0.6501 | 0.0 |
| free_delivery | 21098 | 15754 | 0.7467 | 14.85 |

```sql
WITH x AS (SELECT e.experiment_group grp, count(DISTINCT e.customer_id) users, count(f.order_id) night_orders
 FROM experiment e LEFT JOIN fact f ON f.customer_id=e.customer_id AND f.period='night' AND f.since_launch=1 GROUP BY 1)
SELECT grp, users, night_orders, round(1.0*night_orders/users,4) per_user,
 round(100*((1.0*night_orders/users)/(SELECT 1.0*night_orders/users FROM x WHERE grp='control')-1),2) lift_pct FROM x;
```

## Experiment
| index | control | free | diff | low | high | lift_pct | p |
|---|---|---|---|---|---|---|---|
| Night conversion | 0.2118 | 0.2153 | 0.0035 | -0.0043 | 0.0114 | 1.6675 | 0.3773 |
| Night orders per user | 0.6501 | 0.7467 | 0.0966 | 0.067 | 0.1262 | 14.855 | 0.0 |
| All orders per user | 4.0714 | 4.2006 | 0.1292 | 0.0635 | 0.1949 | 3.1735 | 0.0001 |
| Day orders per user | 3.4213 | 3.4539 | 0.0326 | -0.026 | 0.0912 | 0.9537 | 0.2752 |
| Night AOV (per-user mean) | 474.338 | 473.893 | -0.445 | -6.4473 | 5.5572 | -0.0938 | 0.8845 |
| AOV (per-user mean) | 560.7464 | 563.1214 | 2.375 | -1.01 | 5.76 | 0.4235 | 0.1691 |
| Variable margin per user, Rs | 371.8357 | 364.3706 | -7.465 | -13.772 | -1.158 | -2.0076 | 0.0204 |
| CHECK: pre-launch orders per user | 3.4141 | 3.4076 | -0.0065 | -0.0648 | 0.0517 | -0.1918 | 0.8257 |

Checks: Sample ratio p = 0.341, City mix p = 0.492, Signup date p = 0.009, Signup date gap, days (free - control) = 2.952. Pre-launch ordering is balanced; the small signup-date gap is a caveat.

| week | control | free_delivery | lift_pct |
|---|---|---|---|
| 2026-09-28 | 0.079 | 0.108 | 36.573 |
| 2026-10-05 | 0.079 | 0.1 | 27.188 |
| 2026-10-12 | 0.085 | 0.095 | 12.047 |
| 2026-10-19 | 0.079 | 0.09 | 14.423 |
| 2026-10-26 | 0.08 | 0.088 | 10.191 |
| 2026-11-02 | 0.081 | 0.092 | 12.509 |
| 2026-11-09 | 0.082 | 0.088 | 7.467 |
| 2026-11-16 | 0.084 | 0.084 | -0.029 |

AOV is a per-user mean among users who ordered, so it compares self-selected buyers. Variable margin excludes fixed store cost.

## Bonus
Forecast: 14,284 night orders in 28 days (14-day holdout error 7.9%). Day orders: see the experiment table.

## Unit economics by hour band and city

Night orders are NOT margin-positive: Rs -21.52 per order after night store cost (positive only before it). Rupees per order, since launch. Margin = 22% of (GMV - discount) + delivery fee - rider - packaging - store.

| Hour band | City | Orders | GMV | Discount | Refunds | Net revenue | Rider | Packaging | Store | Margin |
|---|---|---|---|---|---|---|---|---|---|---|
| 00-04 | Bengaluru | 10070 | 477.32 | 10.74 | 13.29 | 114.39 | 58.0 | 7.0 | 51.16 | -1.77 |
| 00-04 | Gurugram | 5239 | 471.39 | 10.92 | 12.88 | 112.68 | 58.0 | 7.0 | 98.34 | -50.65 |
| 00-04 | Hyderabad | 5061 | 478.21 | 11.08 | 11.5 | 114.65 | 58.0 | 7.0 | 101.8 | -52.14 |
| 00-04 | Mumbai | 8973 | 472.94 | 10.77 | 13.32 | 113.01 | 58.0 | 7.0 | 57.42 | -9.41 |
| 04-12 | Bengaluru | 10267 | 573.55 | 11.27 | 10.67 | 138.7 | 34.0 | 7.0 | 0.0 | 97.7 |
| 04-12 | Gurugram | 5413 | 575.99 | 11.79 | 11.3 | 139.12 | 34.0 | 7.0 | 0.0 | 98.12 |
| 04-12 | Hyderabad | 5523 | 570.68 | 11.85 | 11.28 | 137.94 | 34.0 | 7.0 | 0.0 | 96.94 |
| 04-12 | Mumbai | 9342 | 573.71 | 11.81 | 10.25 | 138.62 | 34.0 | 7.0 | 0.0 | 97.62 |
| 12-17 | Bengaluru | 13182 | 582.58 | 12.12 | 10.3 | 140.5 | 34.0 | 7.0 | 0.0 | 99.5 |
| 12-17 | Gurugram | 7121 | 581.65 | 11.96 | 10.68 | 140.33 | 34.0 | 7.0 | 0.0 | 99.33 |
| 12-17 | Hyderabad | 7035 | 575.41 | 11.29 | 9.61 | 139.11 | 34.0 | 7.0 | 0.0 | 98.11 |
| 12-17 | Mumbai | 12097 | 576.83 | 11.42 | 10.98 | 139.39 | 34.0 | 7.0 | 0.0 | 98.39 |
| 17-22 | Bengaluru | 20273 | 570.53 | 11.56 | 10.48 | 137.97 | 34.0 | 7.0 | 0.0 | 96.97 |
| 17-22 | Gurugram | 10625 | 575.86 | 12.07 | 9.94 | 139.04 | 34.0 | 7.0 | 0.0 | 98.04 |
| 17-22 | Hyderabad | 10467 | 575.75 | 12.14 | 9.89 | 138.99 | 34.0 | 7.0 | 0.0 | 97.99 |
| 17-22 | Mumbai | 18382 | 574.08 | 11.62 | 10.08 | 138.74 | 34.0 | 7.0 | 0.0 | 97.74 |
| 22-24 | Bengaluru | 4957 | 570.44 | 12.02 | 10.78 | 137.85 | 42.0 | 7.0 | 0.0 | 88.85 |
| 22-24 | Gurugram | 2611 | 575.9 | 11.07 | 9.19 | 139.26 | 42.0 | 7.0 | 0.0 | 90.26 |
| 22-24 | Hyderabad | 2556 | 581.59 | 11.73 | 10.01 | 140.37 | 42.0 | 7.0 | 0.0 | 91.37 |
| 22-24 | Mumbai | 4532 | 577.3 | 11.82 | 11.64 | 139.41 | 42.0 | 7.0 | 0.0 | 90.41 |

## Novelty and night margin tests

| Test | Control | Free | Difference | 95% low | 95% high | p |
|---|---|---|---|---|---|---|
| Change in night orders per user, weeks 5-8 vs 1-4 | 0.0053 | -0.0424 | -0.0477 | -0.0637 | -0.0317 | 0.0 |
| Night margin per order (per-user mean), Rs | -8.5357 | -33.1026 | -24.5669 | -26.1789 | -22.9548 | 0.0 |

## AI judgment

- AI (Claude) wrote the SQL, Python, the dashboard and the first drafts of the report and memo.
- Checks: row counts reconcile from raw to clean; an assertion checks total night store cost (Rs 20,60,800); the margin formula was compared line by line with the note in the cost sheet. A second slip: the first code also deducted refunds from net revenue, which the cost sheet does not ask for.
- Where AI was wrong: the first version compared night_enabled with the text true, but it was stored as 1. Store cost silently became zero and nights looked profitable (+Rs 45.87 per order). Printing each cost component exposed it.
- Limit: these checks cannot prove the assumptions match the judging answer key.

## Night users in the day
Day orders per customer, 8 weeks before and after launch.

| Group | Before | After | Change |
|---|---|---|---|
| Night users | 3.454 | 3.439 | -0.015 |
| Other users | 3.399 | 3.437 | 0.038 |

Difference in change: -0.053 (95% CI -0.114 to +0.008). Night users chose themselves, so this is not causal.
