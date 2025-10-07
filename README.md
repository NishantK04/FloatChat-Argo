## FloatChat ARGO Backend

A FastAPI-based backend for analyzing global ARGO float ocean data, providing REST APIs for temperature, salinity, and regional statistics.

---

## Overview

This backend powers the FloatChat Explorer
 web app.
It loads scientific NetCDF datasets (from ARGO ocean floats), stores them in PostgreSQL, and exposes endpoints for oceanographic analytics — including average temperature/salinity, time series, and natural language queries.

---

## Features

- Extracts ARGO NetCDF profiles using xarray and pandas

- Stores processed data in PostgreSQL via SQLAlchemy ORM

- Exposes FastAPI endpoints for data retrieval and visualization

- Supports natural language queries (/nl_query)

- 🌐 Fully CORS-enabled for frontend integration

- 📈 Handles spatial, temporal, and regional queries

---

## 📁 Project Structure

```sh
float-chat-argo/
│
├── api.py                 # Main FastAPI app with endpoints
├── load_data.py           # Script to process and load NetCDF data into PostgreSQL
├── data/                  # Folder containing ARGO NetCDF files (.nc)
├── requirements.txt       # Python dependencies
└── README.md              # Project documentation

```

---

## Tech Stack

- Layer	Tools
- Backend Framework	FastAPI
- Database	PostgreSQL
- ORM	SQLAlchemy
- Data Processing	xarray, pandas
- Environment	Python 3.10+, Uvicorn, psycopg2
- Setup Instructions
- Clone the repository
- git clone https://github.com/your-username/float-chat-argo.git
- cd float-chat-argo

---

##  Create a virtual environment
```sh
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate

- Install dependencies
pip install -r requirements.txt

- Configure your database

Create a PostgreSQL database:

CREATE DATABASE argo_db;


Then edit your .env file (or update in code):

DATABASE_URL=postgresql+psycopg2://postgres:12345@localhost:5432/argo_db

- Load the NetCDF data
python load_data.py


This extracts and loads all float profile data into PostgreSQL.

- Run the API server
uvicorn api:app --reload


Now open your browser at 👉 http://localhost:8000
```

---
📡 Available Endpoints
| Endpoint                                          | Description                                                                       |
| ------------------------------------------------- | --------------------------------------------------------------------------------- |
| `/`                                               | Root message                                                                      |
| `/profiles/count`                                 | Get total number of profiles                                                      |
| `/profiles/average_temp`                          | Get average ocean temperature                                                     |
| `/profiles/by_location?lat=&lon=`                 | Get profiles near a location                                                      |
| `/profiles/average_by_year?start_year=&end_year=` | Get yearly averages                                                               |
| `/profiles/average_in_region?region=&variable=`   | Get averages for a specific region                                                |
| `/profiles/timeseries?lat=&lon=&variable=`        | Get time series data                                                              |
| `/profiles/map_data?year=`                        | Get map-based averages                                                            |
| `/nl_query?question=`                             | Natural language querying (e.g. “average temperature in north pacific 2015–2020”) |


---

## Example Natural Language Queries

| Example Query                         | What It Does                                                      |
| ------------------------------------- | ----------------------------------------------------------------- |
| “Average temperature in Indian Ocean” | Returns average temperature in Indian Ocean                       |
| “Show map for 2020”                   | Fetches temperature and salinity map points for 2020              |
| “Temperature trend near 10 75”        | Returns year-wise temperature trend near coordinates (10°N, 75°E) |

---

## Example API Response
```

{
  "query": "Average temperature in north atlantic 2015-2020",
  "results": [
    {"year": 2015, "avg_temp": 17.8, "avg_salinity": 35.0},
    {"year": 2016, "avg_temp": 18.1, "avg_salinity": 34.9}
  ],
  "stats": {"temperature": 17.95, "salinity": 34.95},
  "error": null
}

```


