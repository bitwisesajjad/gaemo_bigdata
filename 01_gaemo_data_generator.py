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
    os.makedirs(nest+ "/history",exist_ok=True)
    os.makedirs(nest+ "/future",existy_ok=True)
except Exception as e:
    print(f"Folder creation error: {e}")

np.random.seed (42)
customer_count = 2000000 # This used to be 1 milion people but changed it to 2 so the tickets per person becomes more realistic
incidents_count= 20000000
start_date = datetime (2022,1,1)
end_date = datetime (2026,12,31)

# let's create the customers:
customer_id= np.arange (1,customer_count+1)

tier_opt=["Basic","Premium","Enterprise"]
region_opt=["Helsinki","Espoo","Tampere","Turku","Oulu"]
network_opt=["5G","LTE","Fiber","DSL"]
severity_opt=["Critical","High","Medium","Low"]
cause_opt = ["Hardware","Software","Config","Weather"]

# most customers are basic and only 0.05 are Enterprise
customer_tier = np.random.choice (tier_opt, customer_count, p=[0.75, 0.2, 0.05])

df_customers = pl.DataFrame ({"customer_id":customer_id, "tier":customer_tier, "valid_from": start_date})
df_customers.write_parquet (nest+"/dim_customers.parquet")
print("\n Customers are saved!")

#only a smal proportion of customers make most of the tickets.
scores = np.random.gamma (shape = 0.5, scale = 0.5, size=customer_count)
prob_customer = scores / scores.sum()

# let's not be fair towards days! Mon-Fri: busy. / Sat-Sun: quite
days = (end_date-start_date).days
days_weight = np.zeros (days)

for idx in range (days):
    current_day = start_date + timedelta (days=idx)
    current_weekday = current_day.weekday()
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

print ("\n Creating Incidents. ... ")

ids = np.random.choice (customer_id, size = incidents_count, p= prob_customer)
region=np.random.choice(region_opt, size = incidents_count, p=[0.3,0.25,0.15,0.15,0.15])
technology=np.random.choice(network_opt, size = incidents_count, p=[0.5,0.3,0.15,0.05])
cause = np.random.choice(cause_opt, incidents_count)
severity = np.random.choice(severity_opt, incidents_count, p=[0.05, 0.15, 0.30, 0.50])

# now, let's deal with the time
rand_day = np.random.choice (days, incidents_count,p=days_weight)
rand_hour = np.random.choice (24, incidents_count, p=hours_weight_arr)
rand_min = np.random.randint (0,60,incidents_count)
rand_sec = np.random.randint (0,60,incidents_count)

# Now that I have created all the random parts of time, i create a time in seconds 
# for us to use in the future for referencing to different dates.
time_seconds = (rand_day * 86400) + (rand_hour * 3600) + (rand_min * 60) + rand_sec


# 1. we create table without id column 2. sort it based on time of occurence 
# 3. create incident_id row.   4. add this column to the beginning of that incident table
# why? to make sure incident tickets are chronologically sane!

df_incidents = pl.DataFrame({"customer_id":ids,
                            "seconds":time_seconds,
                            "region":region,
                            "technology":technology,
                            "cause_category": cause,
                            "severity":severity
                            })
# now an `opened_date` for sorting and future use in dashboard
df_incidents = df_incidents.with_columns((pl.lit(start_date) + pl.duration(seconds=pl.col("seconds"))).alias("opened_date"))
df_incidents = df_incidents.sort("seconds")
df_incidents = df_incidents.with_row_index("incident_id", offset=1)
# now we add 4 special occasions just because we are sick about details! there are 4 events:
# hockey wc in tampere (may 22 and 23) -> med severity due to traffic
df_incidents=df_incidents.with_columns(pl.when((pl.col("opened_date").dt.month()==5) & (pl.col("opened_date").dt.year().is_in([2022,2023])) & (pl.col("region")=="Tampere")).then(pl.lit("Medium")).otherwise(pl.col("severity")).alias("severity"))

# storm varpu sep 2023 -> high sev everywhere
df_incidents=df_incidents.with_columns(pl.when((pl.col("opened_date").dt.year()==2023) & (pl.col("opened_date").dt.month()==9) & (pl.col("opened_date").dt.day().is_in([19,20]))).then(pl.lit("High")).otherwise(pl.col("severity")).alias("severity"))

# storm lyly nov 2024 west coast -> critical outage
df_incidents=df_incidents.with_columns(pl.when((pl.col("opened_date").dt.year()==2024) & (pl.col("opened_date").dt.month()==11) & (pl.col("opened_date").dt.day().is_in([1,2])) & (pl.col("region").is_in(["Turku","Oulu"]))).then(pl.lit("Critical")).otherwise(pl.col("severity")).alias("severity"))

# future hypothetical event for ml: oulu config issues in dec 2026
df_incidents=df_incidents.with_columns(pl.when((pl.col("opened_date").dt.year()==2026) & (pl.col("opened_date").dt.month()==12) & (pl.col("region")=="Oulu")).then(pl.lit("Config")).otherwise(pl.col("cause_category")).alias("cause_category"))

resolution_time = (np.random.lognormal(mean=2.2, sigma=0.85, size=incidents_count) ) * 7 
df_incidents = df_incidents.with_columns (pl.Series(resolution_time).alias("resolution_time_min"))

#Now we need to define the resolution time targets for each status of severity.
df_incidents=df_incidents.with_columns(pl.when(pl.col("severity")=="Critical").then(60).when(pl.col("severity")=="High").then(480).when(pl.col("severity")=="Medium").then(1440).otherwise(2880).alias("expected_res_time"))

#the breach, finally!
df_incidents=df_incidents.with_columns((pl.col("resolution_time_min")>pl.col("expected_res_time")).cast(pl.Int8).alias("breached"))

print ("We are saving ... fingures crossed and do not touch anything!")
print ('History:')
df_incidents_history = df_incidents.filter (pl.col("opened_date").dt.year() <=2025)
history_rows = df_incidents_history.height
chunk_size = 2500000
chunk_count = history_rows // chunk_size

for i in range (chunk_count+1):
    start = chunk_size * i
    d_slice = df_incidents_history.slice(start, chunk_size)
    if not d_slice.is_empty():
        d_slice.write_parquet(nest+"/history/incident_chunk_"+str(i)+".parquet")
        print (f"saved history chunk {i} out of {chunk_count}")

print ("\n Future:")

df_incidents_future = df_incidents.filter (pl.col("opened_date").dt.year() == 2026)
if not df_incidents_future.is_empty():
    months=df_incidents_future.select(pl.col("opened_date").dt.month()).unique().to_series()
    for m in months:
        month_str=f"{m:02d}"
        df_incidents_future_month=df_incidents_future.filter(pl.col("opened_date").dt.month()==m)
        
        p_dir=nest+"/future/2026_"+month_str
        try:
            os.makedirs(p_dir)
        except:
            pass
        
        # just write one file per month to keep it simple
        df_incidents_future_month.write_parquet(p_dir+"/incidents_2026_"+month_str+".parquet")
        print("saved future month", month_str)

print("all done")

