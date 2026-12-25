"""docs/REPORT.md -> docs/REPORT.pdf, with the bonus halo result added."""
import re
from core import *
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
g,w=halo(build())
text=(ROOT/'docs/REPORT.md').read_text().split('\n## Night users in the day')[0]
text+=f"\n## Night users in the day\nDay orders per customer, 8 weeks before and after launch.\n\n| Group | Before | After | Change |\n|---|---|---|---|\n"
text+=''.join(f"| {i} | {r.before} | {r.after} | {r.change:.3f} |\n" for i,r in g.iterrows())
text+=f"\nDifference in change: {w['diff']:+.3f} (95% CI {w['low']:+.3f} to {w['high']:+.3f}). Night users chose themselves, so this is not causal.\n"
(ROOT/'docs/REPORT.md').write_text(text)
s=getSampleStyleSheet(); out=[]; table=[]; code=None
def inline(t): return re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',t.replace('&','&amp;').replace('<','&lt;'))
def flush():
    if table:
        cell=s['BodyText'].clone('c',fontSize=7,leading=9)
        t=Table([[Paragraph(inline(c),cell) for c in r] for r in table],repeatRows=1)
        t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#FFE680'))]))
        out.extend([t,Spacer(1,8)]); table.clear()
for l in text.split('\n'):
    if l.startswith('```'):
        if code is None: flush(); code=[]
        else: out.append(Preformatted('\n'.join(code),s['Code'])); code=None
    elif code is not None: code.append(l)
    elif l.startswith('|'):
        if not l.startswith('|---'): table.append([c.strip() for c in l.strip('|').split('|')])
    else:
        flush()
        if l.startswith('#'): out.append(Paragraph(inline(l.lstrip('# ')),s['Heading%d'%min(len(l)-len(l.lstrip('#')),3)]))
        elif l.strip(): out.append(Paragraph(inline(l),s['BodyText']))
flush()
SimpleDocTemplate(str(ROOT/'docs/REPORT.pdf'),pagesize=landscape(A4)).build(out)
