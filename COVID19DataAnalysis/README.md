# COVID Data Analysis 
![Chart](as.png)

## Run it

```bash
pip install -r requirements.txt
python main.py
```

It prints the average daily increase and redraws the chart.

## Import the necessary module

```python
import pandas as pd
import matplotlib.pyplot as plt
```

## Reading the dataset

```python
df = pd.read_csv('Covid19 India (Jan 20 - Mar 20).csv')
```

## Preview the dataset

```python
df.head()
df.tail()
```

## Shape of the dataset

```python
df.shape
```

## Info of the dataset

```python
df.info()
```

## Identify null values(if any)

```python
df.isnull().sum()
```

## Grouping data as per date

```python
df1 = df.drop(columns=['Sno', 'State/UnionTerritory']).groupby(by=['Date'], sort=False, as_index=False)
df1 = df1.sum(numeric_only=True)
df1.head()
```

## Adding new columns to existing dataset

```python
# The confirmed columns already include people who were later cured or died
df1['Total_cases'] = df1['ConfirmedIndianNational'] + df1['ConfirmedForeignNational']
df1.tail()
```

## Rate of increase of cases on each day

```python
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
```

## Trend Analysis grouped by citizen's residence

```python
size = (16, 10)
fig, ax = plt.subplots(figsize = size)
ax = plt.plot(df1['Date'], df1['Total_cases'], label = "Total")
ax = plt.plot(df1['Date'], df1['ConfirmedIndianNational'], label = "Local Citizen")
ax = plt.plot(df1['Date'], df1['ConfirmedForeignNational'], label = "Foreign National")
plt.xticks(rotation = 90)
plt.xlabel('Date', fontsize = 10)
plt.ylabel('Total Cases', fontsize = 10)
plt.legend()
```

Reference:

- <https://www.kaggle.com/aditeloo/india-s-covid-19-small-data-analysis>
