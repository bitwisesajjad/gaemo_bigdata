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
cutomer_id= np.arange (1,customer_count+1)

tiers=["Basic","Premium","Enterprise"]
cities=["Helsinki","Espoo","Tampere","Turku","Oulu"]
technology=["5G","LTE","Fiber","DSL"]
severity=["Critical","High","Medium","Low"]

scores = np.random.gamma (shape = 0.5, scalse = 0.5, size=customer_count)
probabilities = scores/scores.sum()

# most customers are basic and only 0.05 are Enterprise
customer_tier = np.random.choice (tiers, customer_count, [0.75, 0.2, 0.05])

df_customers = pl.DataFrame ({"customer_id":customer_id, "tier":customer_tier, "valid_from": start_date})
df_customers.write_parquet (nest+"/dim_customers.parquet")

print ("\n Customers are saved!")

part=2500000
part_count = incidents_count/part

for i in range (part_count):
    




