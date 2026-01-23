''''
This creates a dataset of 2 minllion users and 20 million incidence tickets over 4 years from 
January 2022 to December 2025 and then for the year 2026 I will create tickets to feed into 
the system gradually to make sure the system can work with incremental updates!
'''

import os
import numpy as np
from datetime import datetime , timedelta
import polars as pl

nest="gaemo_bigdata"

try:
    os.mkdir(nest+ "/history")
    os.mkdir(nest+ "/future")
except:
    pass

np.random.seed (42)
customer_count = 2000000 # This used to be 1 milion people but changed it to 2 so the tickets per person becomes more realistic
incidents_count= 20000000
start_date = datetime (2022,1,1)
end_date = datetime (2026,12,31)

# let's create the customers:
customer_id= np.arange (1,customer_count+1)

tier=["Basic","Premium","Enterprise"]
region=["Helsinki","Espoo","Tampere","Turku","Oulu"]
network=["5G","LTE","Fiber","DSL"]
severity=["Critical","High","Medium","Low"]

# most customers are basic and only 0.05 are Enterprise
customer_tier = np.random.choice (tier, customer_count, [0.75, 0.2, 0.05])

df_customers = pl.DataFrame ({"customer_id":customer_id, "tier":customer_tier, "valid_from": start_date})
df_customers.write_parquet (nest+"/dim_customers.parquet")

print ("\n Customers are saved!")


part=2500000
part_count = incidents_count/part

#only a smal proportion of customers make most of the tickets.
scores = np.random.gamma (shape = 0.5, scalse = 0.5, size=customer_count)
prob_customer = scores/scores.sum()
days = (end_date-start_date).days



# let's not be fair towards days! Mon-Fri: busy. / Sat-Sun: quite
days_weight = np.zeros (days)

for idx in range (days):
    current_day = start_date + timedelta (days=idx)
    current_weekday = current_day.weekday
    if current_weekday < 4 : 
        days_weight [idx] = 0.2
    elif current_weekday == 4:
        days_weight [idx] = 0.18
    elif current_weekday == 5:
        days_weight [idx] = 0.15
    else:
        days_weight [idx] = 0.13
days_weight = days_weight/days_weight.sum()

# not all hours are busy. day time: busy  after midnight: more silent
hours_weight=[0.01,0.01,0.01,0.01,0.01,0.03,
              0.07,0.11,0.10,0.08,0.07,0.06, 
              0.06,0.06,0.05,0.05,0.06,0.07, 
              0.08,0.09,0.08,0.05,0.03,0.01]
hours_weight_arr=np.array(hours_weight)
hours_weight_arr=hours_weight_arr/np.sum(hours_weight_arr)

for i in range (part_count):
    print ("creating chunk:", i+1)

    #choosing 2.5 m incidents:
    ids = np.random.choice (cutomer_id, size = part, p= prob_customer)
    city=np.random.choice(region, part, p=[0.3,0.25,0.15,0.15,0.15])
    technology=np.random.choice(network, part, p=[0.5,0.3,0.15,0.05])

    # now, let's deal with the time

    rand_day = np.random.choice (days, part,p=days_weight)
    rand_hour = np.random.choice (24, part, p=hours_weight_arr)
    rand_min = np.random.randint (0,60,part)
    rand_sec = np.random.randint (0,60,part)
    
    # Now that I have created all the random parts of time, i create a time in seconds 
    # for us to use in the future for referencing to different dates.
    time_seconds = (rand_day * 86400) + (rand_hour * 3600) + (rand_min * 60) + rand_sec




    




