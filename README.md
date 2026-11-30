# Aerosol and Cloud Seasonality over the Niger Delta (Harmattan vs Monsoon)

Reproducible Google Earth Engine + Python workflow for comparing clear-sky aerosol optical depth (AOD) and cloud cover over Port Harcourt, Warri, Yenagoa and Bonny Island, Nigeria. Developed for the Nigerian Association of Physics Students (NAPS) GEE/Python training series.

**Research question:** How do aerosol loading and cloud cover change between the Harmattan and the West African monsoon, and how much does persistent cloud limit satellite aerosol retrievals?

## Key results (single case-year)

| City | Season | AOD mean ± SD | AOD n (months) | Cloud fraction mean ± SD | Cloud n (days) |
|---|---|---|---|---|---|
| Port Harcourt | Harmattan | 0.58 ± 0.36 | 3 | 0.52 ± 0.45 | 80 |
| Port Harcourt | Monsoon | 0.25 ± 0.05 | 4 | 0.98 ± 0.08 | 107 |
| Warri | Harmattan | 0.73 ± 0.42 | 3 | 0.58 ± 0.39 | 80 |
| Warri | Monsoon | 0.30 ± 0.04 | 4 | 0.97 ± 0.09 | 107 |
| Yenagoa | Harmattan | 0.61 ± 0.43 | 3 | 0.68 ± 0.38 | 80 |
| Yenagoa | Monsoon | 0.22 ± 0.05 | 4 | 0.98 ± 0.08 | 107 |
| Bonny Island | Harmattan | 0.77 ± 0.43 | 3 | 0.69 ± 0.31 | 80 |
| Bonny Island | Monsoon | 0.35 ± 0.12 | 4 | 0.94 ± 0.16 | 107 |

Harmattan = Dec 2019 to Feb 2020. Monsoon = Jun to Sep 2020.
AOD: MAIAC (MCD19A2) at 550 nm, clear-sky retrievals only; mean ± SD across monthly means.
Cloud: MOD09GA 1 km cloudy-pixel fraction; mean ± SD across days.

- Mean cloudy-pixel fraction is 0.52 to 0.69 in Harmattan and 0.94 to 0.98 in the monsoon.
- Mean clear-sky AOD is 0.58 to 0.77 in Harmattan and 0.22 to 0.35 in the monsoon.
- Differences between cities are within the spread across months, so cities are not ranked.
- Monsoon AOD comes only from the few clear days and is biased toward cloud-free conditions. Persistent cloud blocks most monsoon retrievals.

## Figures

### AOD maps: Harmattan vs monsoon

![Harmattan vs monsoon AOD maps](Figures/Map/aod_harmattan_vs_monsoon.png)

*Seasonal mean AOD at 5 km. Grey = no valid retrieval.*

### Seasonal mean AOD

![Seasonal mean AOD by city](Figures/Charts/seasonal_mean_aod_bar.png)

*Grouped bars with n and error bars.*

### Daily cloudy-pixel fraction per city

![Daily cloud fraction per city (MOD09GA)](Figures/Charts/cloud_fraction_MOD09GA_per_city.png)

*MOD09GA 1 km cloudy-pixel fraction, computed per city per day.*

### Seasonal cloud fraction (proxy)

![Seasonal cloud fraction (proxy)](Figures/Charts/cloud_fraction_seasonal_PROXY.png)

*Seasonal cloud fraction by city (proxy estimate).*

<!--
Figures below are described in the analysis but are not yet in the repo.
Add the PNG files, then move each one up as an image, e.g.
![Study area](Figures/Charts/fig01_study_area.png)

fig01_study_area             Study cities (10 km radius)
fig02_aod_by_season          Daily AOD boxplots by city and season, with n
fig04_monthly_variation      Monthly mean AOD and cloud fraction (months with data only)
fig05_aod_vs_cloud           AOD vs cloud fraction, Spearman rho (association, not causation)
fig06_sentinel2_reflectance  Sentinel-2 surface reflectance context (not AOD)
fig07_mod08_annual_cycle     MOD08 12-month cycle (1-degree pixels, regional context)
-->

## Methods (short)

- **AOD:** MCD19A2 `Optical_Depth_055` x 0.001, clear-sky retrievals only.
- **Maps:** seasonal mean at 5 km; pixels with fewer than 5 valid days are blank; ocean masked with MCD12Q1 land cover.
- **Cloud fraction:** MOD09GA `state_1km` cloud bits, computed per city per day.
- **Summary table:** built from the AOD monthly table and the daily cloud table by `summary_table.ipynb`.

Full details and thresholds: see `METHODS.md`.

## Limitations

- Single year (Dec 2019 to Feb 2020, Jun to Sep 2020): case-year values, not a climatology.
- AOD n is 3 (Harmattan) and 4 (monsoon) monthly means. The Harmattan SD (0.36 to 0.43) mostly reflects the seasonal rise from December to February, not noise.
- Cloud SD is across days. Cloud fraction is capped at 1, so the monsoon SD is approximate.
- Monsoon AOD describes cloud-free days only.
- MAIAC retrievals near the coast and over bright surfaces may be less reliable.
- MOD08 pixels are 1 degree, so the four cities share pixels.

## Training impact (NAPS GEE/Python series)

![Training impact](Figures/Charts/training_impact.png)

- 78 students trained, 69 certified (88%). Certified = completed the final exercise (MAIAC AOD map and time series).
- Participants: Port Harcourt 25, Warri 20, Yenagoa 18, Bonny Island 15. *(Keep only if participants came from those cities; otherwise group by cohort/year.)*
- The workflow was used in [N] final-year aerosol-radiation projects (named only with student consent).
- The sessions now run as an annual training series ([years]).

## Reproduce

```bash
pip install -r requirements.txt
earthengine authenticate
jupyter notebook notebooks/
```

Run the notebooks in order: `01_extract_aod`, `02_extract_cloud`, `03_maps`, `04_summary_table`.

## Data sources

- MCD19A2 (MAIAC AOD), MOD09GA, MOD08_M3, MCD12Q1: NASA, via Google Earth Engine
- Sentinel-2 L2A: ESA, via Google Earth Engine

## Author

Kelvin Onas, Federal University Otuoke.

## License

[MIT or CC-BY 4.0].
