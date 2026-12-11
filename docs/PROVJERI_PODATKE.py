"""Nezavisna kontrola pripremljenog skupa, bez dodatnih biblioteka."""
from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
import csv
root=Path(__file__).resolve().parents[1]/'data'
def read(name):
    with (root/name).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
rows=read('deponije.csv'); groups=read('grupe.csv'); geo=read('orijentiri.csv'); control=read('kontrola_izvora.csv')
ids={r['id'] for r in rows}; assert len(rows)==len(ids)==74
assert len(groups)==len({r['id'] for r in groups})==74 and {r['id'] for r in groups}==ids
assert len(geo)==len({r['id'] for r in geo}) and {r['id'] for r in geo}<=ids
assert all(r['geo_izvor'].startswith('https://') and r['geo_status'] in ('orijentir','podrucje') and 42<float(r['lat'])<43 and 19<float(r['lon'])<20 for r in geo)
assert all(int(r['otpad_m3'])>0 and D(r['trosak_eur'])>=0 and r['id']==f"{r['godina']}-{int(r['redni_broj']):02d}" for r in rows)
for c in control:
    rr=[r for r in rows if r['godina']==c['godina']]; v=sum(int(r['otpad_m3']) for r in rr); cost=sum(D(r['trosak_eur']) for r in rr)
    assert (len(rr),v,cost)==(int(c['zapisi']),int(c['zbir_redova_m3']),D(c['zbir_redova_eur']))
    assert v-int(c['objavljeni_zbir_m3'])==int(c['razlika_m3'])
    assert cost-D(c['objavljeni_zbir_eur'])==D(c['razlika_eur'])
    print(c['godina'],len(rr),v,cost,c['status'])
byid={r['id']:r['grupa_id'] for r in groups}; agg=defaultdict(list)
for r in rows:agg[byid[r['id']]].append(r)
metrics={g:(sum(int(r['otpad_m3']) for r in rr),sum(D(r['trosak_eur']) for r in rr),len({r['godina'] for r in rr})) for g,rr in agg.items()}
excluded={'toranj','pozari_nepoznato'}; mv=max(v for g,(v,c,y) in metrics.items() if g not in excluded); mc=max(c for g,(v,c,y) in metrics.items() if g not in excluded)
for r in read('referentni_rezultati_zarista.csv'):
    g=r['grupa_id']; v,c,y=metrics[g]; assert (v,c,y)==(int(r['otpad_m3']),D(r['trosak_eur']),int(r['godine_evidentirane']))
    if g in excluded: assert not r['rezultat']; continue
    score=50*D(v)/mv+30*D(y)/4+20*c/mc
    assert abs(D(r['rezultat'])-score)<=D('.00005')
    assert r['prioritet']==('visoki' if score>=70 else 'srednji' if score>=40 else 'niži')
print(f'OK: {len(rows)} zapisa, {len(agg)} grupa, {len(geo)} zapisa sa geografskim orijentirom, {len({(r["lat"],r["lon"]) for r in geo})} različitih koordinata.')
