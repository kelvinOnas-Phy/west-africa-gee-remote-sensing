# NAPS Aerosol and Cloud Analysis: Harmattan vs Monsoon
# Run in Google Colab, from top to bottom.

# 1. Import libraries and connect to Google Drive

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import ee
from google.colab import drive

drive.mount('/content/drive')

# Create folders for the results
base_folder = '/content/drive/MyDrive/NAPS_Aerosol_2020'
os.makedirs(base_folder + '/tables', exist_ok=True)
os.makedirs(base_folder + '/charts', exist_ok=True)

# Connect to Google Earth Engine
ee.Authenticate()
ee.Initialize(project='your-earth-engine-project-id')

print('Setup complete')


# 2. Define the study area and city locations

cities = {
    'Port Harcourt': [7.00, 4.85],
    'Warri': [5.75, 5.52],
    'Yenagoa': [6.33, 4.92],
    'Bonny Island': [7.17, 4.42]
}

# A 10 km buffer is used around each city
city_buffers = {}

for city, coordinates in cities.items():
    point = ee.Geometry.Point(coordinates)
    city_buffers[city] = point.buffer(10000)

# Niger Delta study region
region = ee.Geometry.Rectangle([4.5, 3.8, 8.0, 6.2])

harmattan_months = [12, 1, 2]
monsoon_months = [6, 7, 8, 9]

print('Study locations are ready')


# 3. Extract monthly AOD from MODIS MCD19A2 MAIAC

# The study starts in December 2019 and continues through December 2020.
# The end date in filterDate is exclusive, so each month ends at the
# first day of the following month.

aod_collection = ee.ImageCollection('MODIS/061/MCD19A2_GRANULES')

months = [
    (2019, 12),
    (2020, 1), (2020, 2), (2020, 3), (2020, 4), (2020, 5),
    (2020, 6), (2020, 7), (2020, 8), (2020, 9), (2020, 10),
    (2020, 11), (2020, 12)
]

aod_records = []

for year, month in months:
    start_date = f'{year}-{month:02d}-01'

    if month == 12:
        end_date = f'{year + 1}-01-01'
    else:
        end_date = f'{year}-{month + 1:02d}-01'

    monthly_images = (
        aod_collection
        .filterDate(start_date, end_date)
        .filterBounds(region)
        .select('Optical_Depth_055')
    )

    image_count = monthly_images.size().getInfo()

    if image_count == 0:
        print('No AOD images for', start_date)
        continue

    # Convert the stored AOD values to physical AOD units
    monthly_mean = monthly_images.mean().multiply(0.001)

    for city, buffer in city_buffers.items():
        statistics = monthly_mean.reduceRegion(
            reducer=ee.Reducer.mean().combine(
                ee.Reducer.stdDev(), sharedInputs=True
            ),
            geometry=buffer,
            scale=1000,
            maxPixels=1e8
        ).getInfo()

        aod_records.append({
            'year': year,
            'month': month,
            'city': city,
            'AOD_mean': statistics.get('Optical_Depth_055_mean'),
            'AOD_std': statistics.get('Optical_Depth_055_stdDev'),
            'image_count': image_count
        })

df_aod = pd.DataFrame(aod_records)

if df_aod.empty:
    raise ValueError('No AOD data were returned. Check the Earth Engine connection and dates.')

df_aod.to_csv(base_folder + '/tables/monthly_AOD.csv', index=False)

print('Monthly AOD extraction complete')
print(df_aod.head())


# 4. Extract daily cloud fraction from MODIS MOD09GA

# In the state_1km quality band, bits 0 and 1 describe cloud state:
# 0 = clear, 1 = cloudy, 2 = mixed, 3 = not set.
# We calculate the fraction of valid pixels classified as cloudy.
# Pixels marked 'not set' are excluded.

cloud_collection = ee.ImageCollection('MODIS/061/MOD09GA')

cloud_records = []

# Only dates in the two seasons are needed
season_periods = [
    ('2019-12-01', '2020-03-01', 'Harmattan'),
    ('2020-06-01', '2020-10-01', 'Monsoon')
]

for city, buffer in city_buffers.items():
    for start_date, end_date, season in season_periods:

        daily_images = (
            cloud_collection
            .filterDate(start_date, end_date)
            .filterBounds(buffer)
            .select('state_1km')
        )

        def calculate_daily_cloud(image):
            image = ee.Image(image)
            state = image.select('state_1km').bitwiseAnd(3)

            valid_pixels = state.neq(3)
            cloudy_pixels = state.eq(1)

            cloudy_pixels = cloudy_pixels.updateMask(valid_pixels)

            cloud_fraction = cloudy_pixels.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=buffer,
                scale=1000,
                maxPixels=1e8
            ).get('state_1km')

            return ee.Feature(None, {
                'date': image.date().format('YYYY-MM-dd'),
                'city': city,
                'season': season,
                'cloud_frac': cloud_fraction
            })

        daily_results = ee.FeatureCollection(
            daily_images.map(calculate_daily_cloud)
        )

        result_info = daily_results.getInfo()

        for feature in result_info['features']:
            properties = feature['properties']

            if properties.get('cloud_frac') is not None:
                cloud_records.append(properties)

df_cloud = pd.DataFrame(cloud_records)

if df_cloud.empty:
    raise ValueError('No cloud data were returned. Check the MOD09GA collection and dates.')

df_cloud['date'] = pd.to_datetime(df_cloud['date'])
df_cloud.to_csv(base_folder + '/tables/daily_cloud_fraction.csv', index=False)

print('Daily cloud extraction complete')
print(df_cloud.head())


# 5. Calculate seasonal AOD and cloud summaries

def find_season(month, year):
    if (year == 2019 and month == 12) or (year == 2020 and month in [1, 2]):
        return 'Harmattan'
    if year == 2020 and month in [6, 7, 8, 9]:
        return 'Monsoon'
    return None

df_aod['season'] = df_aod.apply(
    lambda row: find_season(row['month'], row['year']), axis=1
)

# Each AOD value represents one monthly mean.
aod_season = (
    df_aod.dropna(subset=['season', 'AOD_mean'])
    .groupby(['city', 'season'])['AOD_mean']
    .agg(['mean', 'std', 'count'])
    .reset_index()
)

aod_season.columns = ['city', 'season', 'AOD_mean', 'AOD_std', 'AOD_months']

# Each cloud value represents one daily cloud fraction.
cloud_season = (
    df_cloud.groupby(['city', 'season'])['cloud_frac']
    .agg(['mean', 'std', 'count'])
    .reset_index()
)

cloud_season.columns = ['city', 'season', 'cloud_mean', 'cloud_std', 'cloud_days']

print('Seasonal AOD')
print(aod_season.round(3).to_string(index=False))

print('\nSeasonal cloud fraction')
print(cloud_season.round(3).to_string(index=False))


# 6. Plot seasonal mean AOD for each city

city_order = list(cities.keys())
x = np.arange(len(city_order))
bar_width = 0.35

fig, ax = plt.subplots(figsize=(9, 5))

for i, season in enumerate(['Harmattan', 'Monsoon']):
    season_data = aod_season[aod_season['season'] == season]
    season_data = season_data.set_index('city').reindex(city_order)

    positions = x + (i - 0.5) * bar_width

    ax.bar(
        positions,
        season_data['AOD_mean'],
        bar_width,
        yerr=season_data['AOD_std'],
        capsize=4,
        label=season
    )

ax.set_xticks(x)
ax.set_xticklabels(city_order)
ax.set_ylabel('AOD at 550 nm')
ax.set_title('Seasonal mean AOD: Harmattan and monsoon')
ax.legend()
ax.grid(axis='y', alpha=0.3)

plt.tight_layout()
plt.savefig(base_folder + '/charts/seasonal_AOD.png', dpi=300)
plt.show()


# 7. Plot seasonal cloud fraction for each city

x = np.arange(len(city_order))
bar_width = 0.35

fig, ax = plt.subplots(figsize=(9, 5))

for i, season in enumerate(['Harmattan', 'Monsoon']):
    season_data = cloud_season[cloud_season['season'] == season]
    season_data = season_data.set_index('city').reindex(city_order)

    ax.bar(
        x + (i - 0.5) * bar_width,
        season_data['cloud_mean'],
        bar_width,
        yerr=season_data['cloud_std'],
        capsize=4,
        label=season
    )

ax.set_xticks(x)
ax.set_xticklabels(city_order)
ax.set_ylabel('Daily cloudy-pixel fraction')
ax.set_ylim(0, 1.05)
ax.set_title('Daily cloud fraction: Harmattan and monsoon')
ax.legend()
ax.grid(axis='y', alpha=0.3)

plt.tight_layout()
plt.savefig(base_folder + '/charts/seasonal_cloud_fraction.png', dpi=300)
plt.show()


# 8. Create the combined seasonal summary table

summary = pd.merge(
    aod_season,
    cloud_season,
    on=['city', 'season'],
    how='inner'
)

summary = summary.sort_values(
    by=['city', 'season']
).reset_index(drop=True)

# Make a readable version for reports
report_table = summary.copy()

report_table['AOD mean ± SD'] = report_table.apply(
    lambda row: f"{row['AOD_mean']:.2f} ± {row['AOD_std']:.2f}"
    if pd.notna(row['AOD_std']) else f"{row['AOD_mean']:.2f} ± NA",
    axis=1
)

report_table['Cloud mean ± SD'] = report_table.apply(
    lambda row: f"{row['cloud_mean']:.2f} ± {row['cloud_std']:.2f}"
    if pd.notna(row['cloud_std']) else f"{row['cloud_mean']:.2f} ± NA",
    axis=1
)

report_table = report_table[
    ['city', 'season', 'AOD mean ± SD', 'AOD_months',
     'Cloud mean ± SD', 'cloud_days']
]

report_table.columns = [
    'City', 'Season', 'AOD mean ± SD', 'AOD months',
    'Cloud mean ± SD', 'Cloud days'
]

print(report_table.to_string(index=False))

summary.to_csv(base_folder + '/tables/combined_summary.csv', index=False)
report_table.to_csv(base_folder + '/tables/combined_summary_report.csv', index=False)

print('\nTables and charts saved in:', base_folder)


# Enter verified figures below.
# Leave the list empty if you do not have confirmed records.

training_data = [
    # {'group': 'Cohort 1', 'participants': 0, 'completed': 0}
]

if len(training_data) > 0:
    training_df = pd.DataFrame(training_data)
    print(training_df.to_string(index=False))

    training_df.to_csv(
        base_folder + '/tables/training_impact.csv',
        index=False
    )
else:
    print('No verified training figures entered. No training chart was created.')
