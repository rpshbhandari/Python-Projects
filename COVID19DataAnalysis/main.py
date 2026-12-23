## Import the necessary module
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

FOLDER = Path(__file__).parent

## Reading the dataset 
df = pd.read_csv(FOLDER / 'Covid19 India (Jan 20 - Mar 20).csv')

## Preview the dataset 
df.head()
df.tail()

## Shape of the dataset
df.shape

## Info of the dataset
# df.info()

## Identify null values if any:
df.isnull().sum()

## Grouping data as per date
df1 = df.drop(columns=['Sno', 'State/UnionTerritory']).groupby(by=['Date'], sort=False, as_index=False)
df1 = df1.sum(numeric_only=True)
df1.head()

## Adding new columns to existing dataset
# The confirmed columns already include people who were later cured or died
df1['Total_cases'] = df1['ConfirmedIndianNational'] + df1['ConfirmedForeignNational']
df1.tail()

## Rate of increase of cases on each day
rate_of_change = 0.0
start_date = df1.index[df1['Date'] == '04-03-2020'][0]
end_date = df1.index[df1['Date'] == '21-03-2020'][0]

for i in range(start_date, end_date):
    current_day_cases = df1.iloc[i]['Total_cases']
    next_day_cases = df1.iloc[i+1]['Total_cases']
    daily_rate = ((next_day_cases - current_day_cases) / current_day_cases)
    rate_of_change = rate_of_change + daily_rate

rate_of_change = rate_of_change / (end_date - start_date)
print(f"Average daily increase, 4 to 21 March 2020: {rate_of_change:.1%}")


## Trend Analysis grouped by citizen's residence
size = (16, 15)
fig, ax = plt.subplots(figsize = size)
ax = plt.plot(df1['Date'], df1['Total_cases'], label = "Total")
ax = plt.plot(df1['Date'], df1['ConfirmedIndianNational'], label = "Local Citizen")
ax = plt.plot(df1['Date'], df1['ConfirmedForeignNational'], label = "Foreign National")
plt.xticks(rotation = 90)
plt.xlabel('Date', fontsize = 10)
plt.ylabel('Total Cases', fontsize = 10)
plt.legend()
plt.savefig(FOLDER / 'as.png')
