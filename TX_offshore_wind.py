# app.py — minimal shapefile viewer with click coordinates
import streamlit as st
import geopandas as gpd
import folium
from streamlit_folium import st_folium
import requests
import json
from io import StringIO
import pandas as pd

st.set_page_config(page_title="SSL RN Wind", layout="wide")
st.title("State Submerged Lands Offshore Wind Explorer")

# 1) Read fixed local shapefile
GDF_PATH = "SubOTLS.geojson"
gdf = gpd.read_file(GDF_PATH)

# 2) Ensure WGS84
if gdf.crs is not None and gdf.crs.to_epsg() != 4326:
    gdf = gdf.to_crs(epsg=4326)

# 3) Build folium map
bounds = gdf.total_bounds
center = [(bounds[1] + bounds[3]) / 2, (bounds[0] + bounds[2]) / 2]

m = folium.Map(location=center, zoom_start=8, tiles="OpenStreetMap")

# Add shapefile layer
fields = [c for c in gdf.columns if c != gdf.geometry.name][:10]
folium.GeoJson(
    gdf,
    name="Layer",
    style_function=lambda _f: {"color": "#3186cc", "weight": 1.5, "fillOpacity": 0.35},
    tooltip=folium.features.GeoJsonTooltip(fields=fields, aliases=fields, sticky=True),
).add_to(m)

# Add click handler
m.add_child(folium.LatLngPopup())

# Fit map to layer bounds
m.fit_bounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])

# Render map
st_data = st_folium(m, width=None, height=720)

# send lat long to renewables ninja


def get_renewable_ninja_data(lat, lon):

    ## renewable ninja stuff
    token = "756b2f66847e70401184358b2adcca3791896b75"
    api_base = "https://www.renewables.ninja/api/"

    s = requests.session()
    # Send token header with each request
    s.headers = {"Authorization": "Token " + token}

    url = api_base + "data/wind"

    args = {
        "lat": lat,
        "lon": lon,
        "date_from": "2022-01-01",
        "date_to": "2022-12-31",
        "capacity": 1.0,
        "height": 200,
        "turbine": "GE 5.3 158",
        "format": "json",
    }

    r = s.get(url, params=args)

    parsed_response = json.loads(r.text)
    data = pd.read_json(StringIO(json.dumps(parsed_response["data"])), orient="index")

    return data


# Display last clicked coordinates (if any)
if st_data and st_data.get("last_clicked"):
    lat = st_data["last_clicked"]["lat"]
    lon = st_data["last_clicked"]["lng"]
    data = get_renewable_ninja_data(lat, lon)
    st.write(
        f"The annual capacity factor for wind power at ({lat:.4f}, {lon:.4f}) is {data.electricity.mean():.2f}%!"
    )
