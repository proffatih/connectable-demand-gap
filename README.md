# Connectable Demand Gap of US data centers to 2035

Code and data for the article *Connectable demand gap of US data centers to 2035:
interconnection lead times, firm-service bypass and planning levers* (Fatih Gül,
Artificial Intelligence and Internet of Things Research Laboratory, Recep Tayyip Erdoğan University).

The model estimates how much of the firm capacity needed by new US data-center load
can be in service by 2030 and 2035 (load-connection and supply-adequacy channels in a
stock-flow model), compares firm-service options on an hourly balance, and attributes
uncertainty with grouped Sobol indices.

## Requirements
Python 3.11+, numpy, scipy, pandas, matplotlib; openpyxl for the queue extraction.

## Reproduce
```
python3 code/fetch_pvgis.py              # hourly PV, PVGIS v5.2 (PVGIS-NSRDB, 2011-2015) -> data/pvgis/
python3 -I code/extract_queue_cohorts.py lbnl_ix_queue_data_file_thru2025.xlsx > data/queue_cohorts_lbnl_2010_2020.json
python3 code/model_r1.py                 # -> data/results_r1.json (N = 100,000; fixed seed; ~2 min)
python3 code/run_sobol.py                # -> data/sobol_r1.json (~1 min)
python3 code/figures_r1.py; python3 code/method_diagram.py; python3 code/graphical_abstract.py
python3 code/make_macros.py              # -> manuscript/numbers.tex (every number quoted in the article)
python3 code/make_si.py                  # -> manuscript/supplementary.tex
```
All inputs and their source tags are in `code/params_r1.py`.

## Data sources and licences
- Interconnection queues: LBNL *Queued Up* data file through 2025 (CC BY 4.0),
  https://eta-publications.lbl.gov/sites/default/files/2026-05/lbnl_ix_queue_data_file_thru2025.xlsx
  (not redistributed; the extracted 2010-2020 cohort counts are in `data/queue_cohorts_lbnl_2010_2020.json`).
- Hourly PV: PVGIS (European Commission JRC) with the NSRDB irradiance database.
- All other inputs are public documents cited in the article and in `code/params_r1.py`.

Code is released under the MIT licence.
