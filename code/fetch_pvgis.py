#!/usr/bin/env python3
"""Fetch hourly PV output (kW per kWp, single-axis N-S tracker, 14% losses) from the
EU JRC PVGIS v5.2 API (PVGIS-NSRDB radiation database, 2011-2015) for one representative
data-center hub per ISO. Output: data/pvgis/pv_hourly.npz (float32, kW/kWp) + meta json."""
import json, os, urllib.request, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "data", "pvgis")
os.makedirs(OUT, exist_ok=True)
SITES = {"PJM": (38.95, -77.45, "Loudoun County, VA"), "ERCOT": (32.45, -99.73, "Abilene, TX"),
         "MISO": (41.59, -93.62, "Des Moines, IA"), "CAISO": (36.75, -119.77, "Fresno, CA"),
         "SPP": (35.47, -97.52, "Oklahoma City, OK")}
URL = ("https://re.jrc.ec.europa.eu/api/v5_2/seriescalc?lat={lat}&lon={lon}&pvcalculation=1&peakpower=1"
       "&loss=14&trackingtype=1&raddatabase=PVGIS-NSRDB&startyear=2011&endyear=2015&outputformat=json")
arr, meta = {}, {}
for iso, (lat, lon, name) in SITES.items():
    with urllib.request.urlopen(URL.format(lat=lat, lon=lon), timeout=180) as r:
        d = json.load(r)
    P = np.array([h["P"] for h in d["outputs"]["hourly"]], dtype=np.float32) / 1000.0  # W -> kW per kWp
    arr[iso] = P
    meta[iso] = dict(site=name, lat=lat, lon=lon, hours=int(P.size), cf=float(P.mean()),
                     db=d["inputs"]["meteo_data"]["radiation_db"], mounting=list(d["inputs"]["mounting_system"].keys()),
                     years="2011-2015", source="EU JRC PVGIS v5.2 seriescalc API")
np.savez_compressed(os.path.join(OUT, "pv_hourly.npz"), **arr)
json.dump(meta, open(os.path.join(OUT, "pv_meta.json"), "w"), indent=2)
print(json.dumps(meta, indent=1))
