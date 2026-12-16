#!/usr/bin/env python3
"""Queue-cohort extraction for the supply channel (Table 2).
Usage: python3 -I extract_queue_cohorts.py lbnl_ix_queue_data_file_thru2025.xlsx
Input: LBNL 'Queued Up' data file through 2025 (CC BY 4.0), sheet '03. Complete Queue Data'.
Output (stdout, JSON): per region, cohort of requests filed 2010-2020: n, k_operational,
k_dated (operational with valid dates), k_within3y, k_within5y.
params_r1.QUEUE uses k3 = k_within3y * k_operational / k_dated (same for k5), i.e. the
time-bounded counts scaled to all operational projects."""
import sys, json, openpyxl, datetime as dt
wb=openpyxl.load_workbook(sys.argv[1],read_only=True,data_only=True)
ws=wb['03. Complete Queue Data']; rows=ws.iter_rows(values_only=True); next(rows); hdr=list(next(rows))
recs=[dict(zip(hdr,r)) for r in rows]; recs=[d for d in recs if d.get('q_status')]
out={}
for reg in ['CAISO','ERCOT','ISO-NE','MISO','NYISO','PJM','SPP','Southeast','West','ALL']:
    K=[d for d in recs if (reg=='ALL' or d['region']==reg) and isinstance(d['q_year'],(int,float)) and 2010<=d['q_year']<=2020]
    op=[d for d in K if d['q_status']=='operational']
    dated=[d for d in op if isinstance(d['on_date'],dt.datetime) and isinstance(d['q_date'],dt.datetime)]
    k3=sum(1 for d in dated if (d['on_date']-d['q_date']).days/365.25<=3)
    k5=sum(1 for d in dated if (d['on_date']-d['q_date']).days/365.25<=5)
    out[reg]=dict(n=len(K),k_operational=len(op),k_dated=len(dated),k_within3y=k3,k_within5y=k5)
json.dump(out,sys.stdout)
# scaled p(<=H) = k_operational * (kH/k_dated) / n ; capacity version sums mw_1+mw_2+mw_3
# final completion 2000-2020 and median IR->COD by COD-year window use the same fields
# (q_year 2000-2020, q_status=='operational'; months=(on_date-q_date)/30.44)
