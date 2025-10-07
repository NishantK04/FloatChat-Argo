import xarray as xr
import pandas as pd
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, Float


DATABASE_URL = "postgresql+psycopg2://postgres:12345@localhost:5432/argo_db"
engine = create_engine(DATABASE_URL)
metadata = MetaData()


argo_profiles = Table(
    "argo_profiles", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("profile_id", Integer),
    Column("level", Integer),
    Column("latitude", Float),
    Column("longitude", Float),
    Column("temperature", Float),
    Column("salinity", Float),
    Column("year", Integer),  
)


metadata.create_all(engine)

print("Loading NetCDF file...")
ds = xr.open_dataset("data/D20250605_prof_0.nc")

n_prof = ds.sizes["N_PROF"]
n_levels = ds.sizes["N_LEVELS"]


time_index = pd.to_datetime(ds["JULD"].values)


years = pd.Series(time_index.year).repeat(n_levels).values

df = pd.DataFrame({
    "profile_id": ds["CYCLE_NUMBER"].values.repeat(n_levels),
    "level": list(range(n_levels)) * n_prof,
    "latitude": ds["LATITUDE"].values.repeat(n_levels),
    "longitude": ds["LONGITUDE"].values.repeat(n_levels),
    "temperature": ds["TEMP"].values.flatten(),
    "salinity": ds["PSAL"].values.flatten(),
    "year": years,  
})

print(f"Extracted {len(df)} rows from NetCDF")


df.to_sql("argo_profiles", engine, if_exists="append", index=False)
print(" Data with year loaded into PostgreSQL!")
