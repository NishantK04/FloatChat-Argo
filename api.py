import os
import re
from fastapi import FastAPI, Query
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv


load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:12345@localhost:5432/argo_db")


app = FastAPI(title="FloatChat API")
engine = create_engine(DATABASE_URL)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REGION_BOUNDS = {
    "north atlantic": {"lat_min": 0, "lat_max": 70, "lon_min": -80, "lon_max": 20},
    "south atlantic": {"lat_min": -60, "lat_max": 0, "lon_min": -70, "lon_max": 20},
    "north pacific": {"lat_min": 0, "lat_max": 65, "lon_min": -180, "lon_max": -100},
    "south pacific": {"lat_min": -60, "lat_max": 0, "lon_min": -180, "lon_max": -70},
    "indian ocean": {"lat_min": -40, "lat_max": 30, "lon_min": 20, "lon_max": 120},
    "southern ocean": {"lat_min": -90, "lat_max": -40, "lon_min": -180, "lon_max": 180},
    "arctic ocean": {"lat_min": 65, "lat_max": 90, "lon_min": -180, "lon_max": 180},
}


def get_ocean_name(lat: float, lon: float) -> str:
    """Return the ocean/region name given lat/lon."""
    for name, bounds in REGION_BOUNDS.items():
        if (
            bounds["lat_min"] <= lat <= bounds["lat_max"]
            and bounds["lon_min"] <= lon <= bounds["lon_max"]
        ):
            return name.title()
    return "Unknown Ocean"


@app.get("/")
def home():
    return {"message": "Welcome to FloatChat ARGO API 🚀"}

@app.get("/profiles/count")
def count_profiles():
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM argo_profiles"))
            return {"total_rows": result.scalar()}
    except SQLAlchemyError as e:
        return {"error": str(e)}

@app.get("/profiles/average_temp")
def average_temp():
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT AVG(temperature) FROM argo_profiles"))
            return {"average_temperature": float(result.scalar() or 0)}
    except SQLAlchemyError as e:
        return {"error": str(e)}

@app.get("/profiles/by_location")
def profiles_by_location(lat: float = Query(...), lon: float = Query(...)):
    try:
        query = text("""
            SELECT profile_id, latitude, longitude, temperature, salinity, year
            FROM argo_profiles
            WHERE ABS(latitude - :lat) < 1 AND ABS(longitude - :lon) < 1
            LIMIT 50
        """)
        with engine.connect() as conn:
            result = conn.execute(query, {"lat": lat, "lon": lon})
            rows = [dict(r._mapping) for r in result]
            for r in rows:
                r["ocean_name"] = get_ocean_name(r["latitude"], r["longitude"])
            return {"matches": rows}
    except SQLAlchemyError as e:
        return {"error": str(e)}

@app.get("/profiles/average_by_year")
def average_by_year(start_year: int, end_year: int):
    try:
        query = text("""
            SELECT year, AVG(temperature) AS avg_temp, AVG(salinity) AS avg_salinity
            FROM argo_profiles
            WHERE year BETWEEN :start AND :end
            GROUP BY year
            ORDER BY year
        """)
        with engine.connect() as conn:
            result = conn.execute(query, {"start": start_year, "end": end_year})
            rows = [dict(r._mapping) for r in result]
            return {"averages": rows}
    except SQLAlchemyError as e:
        return {"error": str(e)}

@app.get("/profiles/average_in_region")
def average_in_region(region: str, variable: str = "temperature"):
    region = region.lower()
    if region not in REGION_BOUNDS:
        return {"error": f"Region '{region}' not recognized. Available: {list(REGION_BOUNDS.keys())}"}
    
    bounds = REGION_BOUNDS[region]
    try:
        query = text(f"""
            SELECT AVG({variable}) as avg_value
            FROM argo_profiles
            WHERE latitude BETWEEN :lat_min AND :lat_max
            AND longitude BETWEEN :lon_min AND :lon_max
        """)
        with engine.connect() as conn:
            result = conn.execute(query, bounds).scalar()
        return {"region": region, "variable": variable, "average": float(result or 0)}
    except SQLAlchemyError as e:
        return {"error": str(e)}

@app.get("/profiles/timeseries")
def timeseries(lat: float, lon: float, variable: str = "temperature"):
    if variable not in ["temperature", "salinity"]:
        return {"error": "Invalid variable. Use 'temperature' or 'salinity'."}
    
    try:
        tolerance = 1.0
        max_tolerance = 20.0
        found_rows = []

        with engine.connect() as conn:
            while tolerance <= max_tolerance:
                query = text(f"""
                    SELECT year, AVG({variable}) as avg_value
                    FROM argo_profiles
                    WHERE ABS(latitude - :lat) < :tol AND ABS(longitude - :lon) < :tol
                    GROUP BY year
                    ORDER BY year
                """)
                result = conn.execute(query, {"lat": lat, "lon": lon, "tol": tolerance})
                found_rows = [dict(r._mapping) for r in result]
                if found_rows:
                    break
                tolerance *= 2

        if not found_rows:
            return {"timeseries": [], "message": "No data found even after expanding search."}

        return {"timeseries": found_rows, "used_tolerance": tolerance}
    except SQLAlchemyError as e:
        return {"error": str(e)}

@app.get("/profiles/map_data")
def map_data(year: int, lat: float = None, lon: float = None):
    try:
        tolerance = 0.5
        max_tolerance = 10.0
        rows = []

        with engine.connect() as conn:
            if lat is not None and lon is not None:
                while tolerance <= max_tolerance:
                    query = text("""
                        SELECT latitude, longitude, AVG(temperature) as avg_temp, AVG(salinity) as avg_salinity
                        FROM argo_profiles
                        WHERE year = :year
                        AND ABS(latitude - :lat) <= :tol
                        AND ABS(longitude - :lon) <= :tol
                        GROUP BY latitude, longitude
                        LIMIT 500
                    """)
                    result = conn.execute(query, {"year": year, "lat": lat, "lon": lon, "tol": tolerance})
                    rows = [dict(r._mapping) for r in result]
                    if rows:
                        break
                    tolerance *= 2
            else:
                query = text("""
                    SELECT latitude, longitude, AVG(temperature) as avg_temp, AVG(salinity) as avg_salinity
                    FROM argo_profiles
                    WHERE year = :year
                    GROUP BY latitude, longitude
                    LIMIT 500
                """)
                result = conn.execute(query, {"year": year})
                rows = [dict(r._mapping) for r in result]

        for r in rows:
            r["ocean_name"] = get_ocean_name(r["latitude"], r["longitude"])

        return {"map_points": rows}

    except SQLAlchemyError as e:
        return {"error": str(e)}


def parse_nl_query(query: str):
    query = query.lower()

    for region in REGION_BOUNDS.keys():
        if region in query and "average" in query:
            variable = "temperature" if "temperature" in query else "salinity"
            return "average_in_region", {"region": region, "variable": variable}
    
    if "average" in query:
        years = re.findall(r"\b(20\d{2})\b", query)
        if len(years) == 2:
            return "average_by_year", {"start_year": int(years[0]), "end_year": int(years[1])}
        elif len(years) == 1:
            return "average_by_year", {"start_year": int(years[0]), "end_year": int(years[0])}

    if "trend" in query or "time series" in query:
        variable = "temperature" if "temperature" in query else "salinity"
        coords = re.findall(r"([-+]?\d*\.\d+|\d+)", query)
        if len(coords) >= 2:
            return "timeseries", {"lat": float(coords[0]), "lon": float(coords[1]), "variable": variable}

    if "map" in query or "show points" in query:
        year = re.findall(r"\b(20\d{2})\b", query)
        if year:
            return "map_data", {"year": int(year[0])}

    return None, None

@app.get("/nl_query")
def nl_query(question: str):
    endpoint, params = parse_nl_query(question)

    if not endpoint:
        return {"query": question, "results": [], "stats": {}, "error": "Could not understand query."}

    try:
        if endpoint == "average_by_year":
            data = average_by_year(**params)
            results = data.get("averages", [])
            stats = {}
            if results:
                import pandas as pd
                df = pd.DataFrame(results)
                stats = {
                    "temperature": float(df["avg_temp"].mean()),
                    "salinity": float(df["avg_salinity"].mean()),
                }
            return {"query": question, "results": results, "stats": stats, "error": None}

        if endpoint == "average_in_region":
            data = average_in_region(**params)
            results = [data] if isinstance(data, dict) else []
            stats = {data["variable"]: data.get("average", None)} if "average" in data else {}
            return {"query": question, "results": results, "stats": stats, "error": None}

        if endpoint == "timeseries":
            data = timeseries(**params)
            results = data.get("timeseries", [])
            stats = {}
            if results:
                import pandas as pd
                df = pd.DataFrame(results)
                stats = {params["variable"]: float(df["avg_value"].mean())}
            return {"query": question, "results": results, "stats": stats, "error": None}

        if endpoint == "map_data":
            data = map_data(**params)
            results = data.get("map_points", [])
            stats = {}
            if results:
                import pandas as pd
                df = pd.DataFrame(results)
                stats = {
                    "temperature": float(df["avg_temp"].mean()),
                    "salinity": float(df["avg_salinity"].mean()),
                }
            return {"query": question, "results": results, "stats": stats, "error": None}

    except Exception as e:
        return {"query": question, "results": [], "stats": {}, "error": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
