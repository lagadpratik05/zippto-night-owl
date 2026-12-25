## AI judgment

- AI (Claude) wrote the SQL, Python, the dashboard and the first drafts of the report and memo.
- Checks: row counts reconcile from raw to clean; an assertion checks total night store cost (Rs 20,60,800); the margin formula was compared line by line with the note in the cost sheet. A second slip: the first code also deducted refunds from net revenue, which the cost sheet does not ask for.
- Where AI was wrong: the first version compared night_enabled with the text true, but it was stored as 1. Store cost silently became zero and nights looked profitable (+Rs 45.87 per order). Printing each cost component exposed it.
- Limit: these checks cannot prove the assumptions match the judging answer key.
