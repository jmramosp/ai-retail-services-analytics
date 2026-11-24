import pandas as pd, numpy as np
from pathlib import Path
import zipfile
rng=np.random.default_rng(42)
p=Path('/mnt/data/retail_demo');p.mkdir(exist_ok=True)
markets={'Germany':'EUR','France':'EUR','Spain':'EUR','Italy':'EUR','Portugal':'EUR','Netherlands':'EUR','Belgium':'EUR','Austria':'EUR','Sweden':'SEK','Denmark':'DKK','Norway':'NOK','Finland':'EUR','Poland':'PLN','Czechia':'CZK','Slovakia':'EUR','Hungary':'HUF','Romania':'RON','Bulgaria':'BGN','Croatia':'EUR','Slovenia':'EUR','Greece':'EUR','Ireland':'EUR','United Kingdom':'GBP','Switzerland':'CHF','Estonia':'EUR','Latvia':'EUR','Lithuania':'EUR','Iceland':'ISK','Serbia':'RSD','Cyprus':'EUR'}
# All amounts standardized to EUR, no FX assumptions.
stores=pd.DataFrame([(f'S{i:03}',c,f'{c} demo store {j}',cur) for i,(c,j,cur) in enumerate([(c,j,cur) for c,cur in markets.items() for j in range(1,3)],1)],columns=['store_id','country','store_name','market_currency'])
items=[]
for cat,n,lo,hi in [('Living room',25,30,900),('Bedroom',25,20,800),('Kitchen',20,10,600),('Lighting',15,8,150),('Storage',20,10,400),('Textiles',15,5,100),('Dining',15,15,500),('Bathroom',10,5,250)]:
 for j in range(n): items.append(('Product',cat,f'{cat} item {j+1}',round(rng.uniform(lo,hi),2)))
for name,price in [('Home delivery',49),('Furniture assembly',89),('Kitchen planning',39),('Kitchen installation',499),('Click and collect',9),('Furniture removal',59)]:items.append(('Service',name,name,price))
products=pd.DataFrame(items,columns=['item_type','category','item_name','list_price_eur']);products.insert(0,'item_id',[f'I{i:03}' for i in range(1,len(products)+1)]);products['unit_cost_eur']=(products.list_price_eur*rng.uniform(.42,.78,len(products))).round(2)
n=20000
orders=pd.DataFrame({'order_id':[f'O{i:06}' for i in range(1,n+1)],'order_date':pd.Timestamp('2023-01-01')+pd.to_timedelta(rng.integers(0,1096,n),unit='D'),'store_id':rng.choice(stores.store_id,n),'channel':rng.choice(['Store','Online'],n,p=[.65,.35]),'customer_segment':rng.choice(['Consumer','Business'],n,p=[.9,.1])})
lines=[]
for oid in orders.order_id:
 for j in range(int(rng.integers(1,5))):
  idx=int(rng.integers(145)) if rng.random()<.88 else int(rng.integers(145,151)); item=products.iloc[idx]; q=int(rng.integers(1,5)) if item.item_type=='Product' else 1
  lines.append((f'L{len(lines)+1:07}',oid,item.item_id,q,item.list_price_eur,item.unit_cost_eur,float(rng.choice([0,.05,.1,.2],p=[.7,.1,.15,.05]))))
fact=pd.DataFrame(lines,columns=['line_id','order_id','item_id','quantity','unit_price_eur','unit_cost_eur','discount_rate'])
raw=fact.copy(); ix=rng.choice(len(raw),400,replace=False);raw.loc[ix[:100],'unit_price_eur']=np.nan;raw.loc[ix[100:200],'quantity']=-1;raw.loc[ix[200:300],'item_id']='UNKNOWN';raw.loc[ix[300:],'discount_rate']=1.5;raw=pd.concat([raw,fact.sample(100,random_state=42)],ignore_index=True).sample(frac=1,random_state=42)
for name,df in [('dim_store',stores),('dim_item',products),('orders',orders),('sales_lines_clean',fact),('sales_lines_raw',raw)]:df.to_csv(p/f'{name}.csv',index=False)
(p/'README.md').write_text('''# European retail and services — synthetic IKEA-inspired case study\n\nIndependent fictional dataset. Not affiliated with IKEA; no real stores, prices, customers or transactions. Market coverage is illustrative, not an official store footprint. All monetary values are simulated EUR excluding VAT; market currency is descriptive only. No exchange rates, returns or tax modeled.\n\n## Tables\n- dim_store: store_id PK; fictional store, country, market_currency.\n- dim_item: item_id PK; product/service type, category, name, reference price and cost in EUR.\n- orders: order_id PK; order date, store_id FK, channel, customer segment.\n- sales_lines_raw: line_id (expected unique), order_id FK, item_id FK, quantity, unit price and cost EUR, discount_rate (fraction).\n- sales_lines_clean: reference baseline for testing only; do not use as analysis input.\n\n## Quality challenge\nRaw contains 100 duplicate rows, 100 missing prices, 100 invalid negative quantities (returns are not modeled), 100 unknown item IDs and 100 invalid discounts. Errors are on distinct original rows. Quarantine invalid rows and document any repairs; use reference baseline only for validation.\n\n## KPIs\nRevenue = quantity * unit_price_eur * (1-discount_rate); cost = quantity * unit_cost_eur; gross profit = revenue - cost; margin = gross profit / revenue; AOV = revenue / distinct order IDs with valid lines. Round reported monetary totals to cents.\n\nSuggested analyses: product vs service revenue, margin by country, channel performance, monthly trends, service attachment rate (orders containing both types / orders containing products), quality exceptions.\n''')
with zipfile.ZipFile('/mnt/data/ikea_europe_synthetic_dataset.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in p.iterdir():z.write(f,f.name)
 z.write('/mnt/data/generate_retail.py','generate_retail.py')
print(len(fact),len(raw),len(products),len(stores),len(markets),orders.order_date.min(),orders.order_date.max())
