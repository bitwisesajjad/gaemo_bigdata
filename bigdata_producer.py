''''
This creates a dataset of 2 minllion users and 20 million incidence tickets over 4 years from 
January 2022 to December 2025 and then for the year 2026 I will create tickets to feed into 
the system gradually to make sure the system can work with incremental updates!
'''

import os
import numpy as np
from datetime import datetime , timedelta

nest="gaemo_bigdata"

try:
    os.mkdir(nest+ "/history")
    os.mkdir(nest+ "/future")
except:
    pass

np.random.seed (42)
customer_count = 2000000 # This used to be 1 milion people but changed it to 2 so the tickets per person becomes more realistic
incidents_count = 20000000
start_date = datetime (2022,1,1)
end_date = datetime (2026,12,31)







