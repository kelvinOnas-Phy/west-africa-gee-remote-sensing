# NAPS Aerosol and Cloud Analysis: Harmattan vs Monsoon
# Google Colab notebook

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import ee
from google.colab import drive

drive.mount('/content/drive')

base_folder = '/content/drive/MyDrive/NAPS_Aerosol_2020'
os.makedirs(base_folder + '/tables', exist_ok=True)
os.makedirs(base_folder + '/charts', exist_ok=True)

ee.Authenticate()
ee.Initialize(project='your-earth-engine-project-id')

print('Setup complete')


# Study locations
cities = {
    'Port Harcourt': [7.00, 4.85],
    'Warri': [5.75, 5.52],
    'Yenagoa': [6.33, 4.92],
    'Bonny Island': [7.17, 4.42]
}

city_buffers = {}
for city, coords in cities.items():
    point = ee.Geometry.Point(coords)
    city_buffers[city] = point.buffer(10000)   # 10 km buffer

region = ee.Geometry.Rectangle([4.5, 3.8, 8.0, 6.2])

harmattan_months = [12, 1, 2]
monsoon_months = [6, 7, 8, 9]

print('Locations ready')


# Monthly AOD from MODIS MCD19A2 (MAIAC)
aod_collection = ee.ImageCollection('MODIS/061/MCD19A2_GRANULES')

months = [
    (2019, 12),
    (2020, 1), (2020, 2), (2020, 3), (2020, 4), (2020, 5),
    (2020, 6), (2020, 7), (2020, 8), (2020, 9), (2020, 10),
    (2020, 11), (2020, 12)
]

aod_records = []

for year, month in months:
    start = f'{year}-{month:02d}-01'
    if month == 12:
        end = f'{year+1}-01-01'
    else:
        end = f'{year}-{month+1:02d}-01'

    monthly = (aod_collection
               .filterDate(start, end)
               .filterBounds(region)
               .select('Optical_Depth_055'))

    n = monthly.size().getInfo()
    if n == 0:
        print('No images for', start)
        continue

    mean_img = monthly.mean().multiply(0.001)   # scale factor

    for city, buffer in city_buffers.items():
        stats = mean_img.reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True),
            geometry=buffer,
            scale=1000,
            maxPixels=1e8
        ).getInfo()

        aod_records.append({
            'year': year,
            'month': month,
            'city': city,
            'AOD_mean': stats.get('Optical_Depth_055_mean'),
            'AOD_std': stats.get('Optical_Depth_055_stdDev'),
            'image_count': n
        })

df_aod = pd.DataFrame(aod_records)

if df_aod.empty:
    raise ValueError('No AOD data returned')

df_aod.to_csv(base_folder + '/tables/monthly_AOD.csv', index=False)
print('AOD extraction done')
print(df_aod.head())


# Daily cloud fraction from MOD09GA
# state_1km bits 0-1: 0=clear, 1=cloudy, 2=mixed, 3=not set
cloud_collection = ee.ImageCollection('MODIS/061/MOD09GA')

cloud_records = []

season_periods = [
    ('2019-12-01', '2020-03-01', 'Harmattan'),
    ('2020-06-01', '2020-10-01', 'Monsoon')
]

for city, buffer in city_buffers.items():
    for start, end, season in season_periods:

        daily = (cloud_collection
                 .filterDate(start, end)
                 .filterBounds(buffer)
                 .select('state_1km'))

        def calc_cloud(img):
            state = img.select('state_1km').bitwiseAnd(3)
            valid = state.neq(3)
            cloudy = state.eq(1).updateMask(valid)

            frac = cloudy.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=buffer,
                scale=1000,
                maxPixels=1e8
            ).get('state_1km')

            return ee.Feature(None, {
                'date': img.date().format('YYYY-MM-dd'),
                'city': city,
                'season': season,
                'cloud_frac': frac
            })

        results = ee.FeatureCollection(daily.map(calc_cloud)).getInfo()

        for f in results['features']:
            props = f['properties']
            if props.get('cloud_frac') is not None:
                cloud_records.append(props)

df_cloud = pd.DataFrame(cloud_records)

if df_cloud.empty:
    raise ValueError('No cloud data returned')

df_cloud['date'] = pd.to_datetime(df_cloud['date'])
df_cloud.to_csv(base_folder + '/tables/daily_cloud_fraction.csv', index=False)
print('Cloud extraction done')
print(df_cloud.head())


# Seasonal summaries
def get_season(month, year):
    if (year == 2019 and month == 12) or (year == 2020 and month in [1, 2]):
        return 'Harmattan'
    if year == 2020 and month in [6, 7, 8, 9]:
        return 'Monsoon'
    return None

df_aod['season'] = df_aod.apply(lambda r: get_season(r['month'], r['year']), axis=1)

aod_season = (df_aod.dropna(subset=['season', 'AOD_mean'])
              .groupby(['city', 'season'])['AOD_mean']
              .agg(['mean', 'std', 'count'])
              .reset_index())
aod_season.columns = ['city', 'season', 'AOD_mean', 'AOD_std', 'AOD_months']

cloud_season = (df_cloud.groupby(['city', 'season'])['cloud_frac']
                .agg(['mean', 'std', 'count'])
                .reset_index())
cloud_season.columns = ['city', 'season', 'cloud_mean', 'cloud_std', 'cloud_days']

print('Seasonal AOD')
print(aod_season.round(3).to_string(index=False))
print('\nSeasonal cloud fraction')
print(cloud_season.round(3).to_string(index=False))


# Seasonal AOD plot
city_order = list(cities.keys())
x = np.arange(len(city_order))
width = 0.35

fig, ax = plt.subplots(figsize=(9, 5))

for i, season in enumerate(['Harmattan', 'Monsoon']):
    data = aod_season[aod_season['season'] == season].set_index('city').reindex(city_order)
    ax.bar(x + (i - 0.5) * width,
           data['AOD_mean'],
           width,
           yerr=data['AOD_std'],
           capsize=4,
           label=season)

ax.set_xticks(x)
ax.set_xticklabels(city_order)
ax.set_ylabel('AOD at 550 nm')
ax.set_title('Seasonal mean AOD')
ax.legend()
ax.grid(axis='y', alpha=0.3)
plt.tight_layout()
plt.savefig(base_folder + '/charts/seasonal_AOD.png', dpi=300)
plt.show()


# Seasonal cloud fraction plot
fig, ax = plt.subplots(figsize=(9, 5))

for i, season in enumerate(['Harmattan', 'Monsoon']):
    data = cloud_season[cloud_season['season'] == season].set_index('city').reindex(city_order)
    ax.bar(x + (i - 0.5) * width,
           data['cloud_mean'],
           width,
           yerr=data['cloud_std'],
           capsize=4,
           label=season)

ax.set_xticks(x)
ax.set_xticklabels(city_order)
ax.set_ylabel('Daily cloudy-pixel fraction')
ax.set_ylim(0, 1.05)
ax.set_title('Daily cloud fraction')
ax.legend()
ax.grid(axis='y', alpha=0.3)
plt.tight_layout()
plt.savefig(base_folder + '/charts/seasonal_cloud_fraction.png', dpi=300)
plt.show()


# Combined summary table
summary = pd.merge(aod_season, cloud_season, on=['city', 'season'], how='inner')
summary = summary.sort_values(['city', 'season']).reset_index(drop=True)

report = summary.copy()
report['AOD mean ± SD'] = report.apply(
    lambda r: f"{r['AOD_mean']:.2f} ± {r['AOD_std']:.2f}" if pd.notna(r['AOD_std']) else f"{r['AOD_mean']:.2f}",
    axis=1)
report['Cloud mean ± SD'] = report.apply(
    lambda r: f"{r['cloud_mean']:.2f} ± {r['cloud_std']:.2f}" if pd.notna(r['cloud_std']) else f"{r['cloud_mean']:.2f}",
    axis=1)

report = report[['city', 'season', 'AOD mean ± SD', 'AOD_months', 'Cloud mean ± SD', 'cloud_days']]
report.columns = ['City', 'Season', 'AOD mean ± SD', 'AOD months', 'Cloud mean ± SD', 'Cloud days']

print(report.to_string(index=False))

summary.to_csv(base_folder + '/tables/combined_summary.csv', index=False)
report.to_csv(base_folder + '/tables/combined_summary_report.csv', index=False)

print('\nSaved to:', base_folder)
