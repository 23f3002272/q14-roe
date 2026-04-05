import pandas as pd
from fastapi import FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware

# Load CSV data
df = pd.read_csv("q-fastapi-timeseries-cache.csv")

# Convert timestamp column to datetime
df["timestamp"] = pd.to_datetime(df["timestamp"])

# Initialize FastAPI app
app = FastAPI()

# Enable CORS for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple in-memory cache
cache = {}

@app.get("/stats")
def get_stats(
    response: Response,
    location: str = Query(None),
    sensor: str = Query(None),
    start_date: str = Query(None),
    end_date: str = Query(None),
):
    # Create a unique cache key
    key = (location, sensor, start_date, end_date)

    # Check cache
    if key in cache:
        response.headers["X-Cache"] = "HIT"
        return cache[key]

    # Start with full dataset
    filtered = df.copy()

    # Apply filters if provided
    if location:
        filtered = filtered[filtered["location"] == location]

    if sensor:
        filtered = filtered[filtered["sensor"] == sensor]

    if start_date:
        filtered = filtered[filtered["timestamp"] >= pd.to_datetime(start_date)]

    if end_date:
        filtered = filtered[filtered["timestamp"] <= pd.to_datetime(end_date)]

    # Compute statistics
    if len(filtered) == 0:
        stats = {
            "count": 0,
            "avg": 0,
            "min": 0,
            "max": 0
        }
    else:
        stats = {
            "count": int(filtered["value"].count()),
            "avg": float(filtered["value"].mean()),
            "min": float(filtered["value"].min()),
            "max": float(filtered["value"].max()),
        }

    result = {"stats": stats}

    # Store in cache
    cache[key] = result

    # Mark as cache miss
    response.headers["X-Cache"] = "MISS"

    return result

import os

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port)
