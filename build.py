"""Generate an offline page from aggregate estimates only."""
import csv, json
from pathlib import Path
base = Path(__file__).resolve().parent
rows = []
with (base / 'studies/blood-pressure/results.csv').open() as data:
    for r in csv.DictReader(data):
        model = dict(outcome=r["outcome"], min_reads=int(r["min_reads"]),
                     adjusted={"True":True, "False":False}[r["adjusted"]], n=int(r["n"]))
        for k in ('beta','low','high'):
            model[k] = float(r[k])
        limit = {"CFDCSR": .2, "CFDDS": 2.2}[model["outcome"]]
        if not (-limit <= model['low'] <= model['beta'] <= model['high'] <= 0):
            raise ValueError("Estimates exceed plot range. Review scale before rebuilding.")
        rows.append(model)
keys = {(r['outcome'],r['min_reads'],r['adjusted']) for r in rows}
assert len(rows)==8 and keys=={(o,n,a) for o in ('CFDCSR','CFDDS') for n in (1,2) for a in (True,False)}
rows.sort(key=lambda r: r['adjusted'])
view = (base/'study-view.html').read_text().replace('/*STUDY_DATA*/[]', json.dumps(rows))
(base/'work').mkdir(exist_ok=True)
(base/'work/memory-study.html').write_text(view)
shell = (base/'page.html').read_text()
(base/'index.html').write_text(shell.replace('<!-- VIEW -->',view))
