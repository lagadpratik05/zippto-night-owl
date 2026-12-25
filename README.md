# Zippto Night Owl
Run: `pip install -r requirements.txt` then `streamlit run app.py`
Rebuild docs: `pip install reportlab`, then `python report.py && python extra.py && python make_pdf.py`
Deploy: push to a new public GitHub repo, then on share.streamlit.io create an app with main file `app.py`.
Code: `sql/clean.sql` (cleaning, margin), `sql/questions.sql` (12 answers), `core.py` (experiment, forecast, bonus), `app.py` (dashboard).
Docs: `docs/REPORT.pdf`, `docs/CFO_MEMO.pdf`.



# 🦉 Zippto Night Owl
Are late-night (00:00–04:00 IST) grocery orders making or losing money?

**Live dashboard:** https://zippto-night-owl-bsndpvgu4bf8tfbca24cqb.streamlit.app
**Report:** [docs/REPORT.pdf](docs/REPORT.pdf) | **CFO memo:** [docs/CFO_MEMO.pdf](docs/CFO_MEMO.pdf)

## Key findings
- Night orders lose Rs 21.52 each; day orders earn Rs 97.17.
- Free delivery raised night orders by 14.9% but lowered margin per user.
- The order lift faded to zero by week 8.

## What is inside
- Data cleaning: UTC to IST, city spellings, duplicates, test orders, refunds
- Unit economics by hour band and city
- Answers to 12 business questions
- Free delivery experiment analysis
- Bonus: night demand forecast, day-ordering check, ask-the-data tab

## Files
- `sql/clean.sql`: cleaning and margin
- `sql/questions.sql`: 12 answers
- `core.py`: experiment, forecast, bonus
- `app.py`: Streamlit dashboard

## Run
    pip install -r requirements.txt
    streamlit run app.py

## Tools
SQL (SQLite), Python, pandas, SciPy, Streamlit. AI (Claude) wrote the code and report drafts.
