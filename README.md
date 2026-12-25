# Zippto Night Owl
Run: `pip install -r requirements.txt` then `streamlit run app.py`
Rebuild docs: `pip install reportlab`, then `python report.py && python extra.py && python make_pdf.py`
Deploy: push to a new public GitHub repo, then on share.streamlit.io create an app with main file `app.py`.
Code: `sql/clean.sql` (cleaning, margin), `sql/questions.sql` (12 answers), `core.py` (experiment, forecast, bonus), `app.py` (dashboard).
Docs: `docs/REPORT.pdf`, `docs/CFO_MEMO.pdf`.
