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
