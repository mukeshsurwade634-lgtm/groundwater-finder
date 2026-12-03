import streamlit as st
import requests
import numpy as np
import folium
from streamlit_folium import st_folium

st.set_page_config(page_title="Groundwater & Slope Finder", layout="wide")
st.title("💧 सॅटेलाइट भूजल आणि उतार तपासणी (Plot Slope Finder)")

col1, col2 = st.columns(2)
with col1:
    center_lat = st.number_input("Latitude (अक्षांश):", value=21.015035, format="%.6f")
with col2:
    center_lon = st.number_input("Longitude (रेखांश):", value=75.896638, format="%.6f")

if st.button("पाण्याचा उतार आणि पॉईंट तपासा (Analyze Plot)"):
    with st.spinner("सॅटेलाइट डेटा तपासत आहे..."):
        grid_size = 5
        step = 0.0004
        lats = np.linspace(center_lat - (grid_size//2)*step, center_lat + (grid_size//2)*step, grid_size)
        lons = np.linspace(center_lon - (grid_size//2)*step, center_lon + (grid_size//2)*step, grid_size)

        lat_list = [round(float(lat), 5) for lat in lats for lon in lons]
        lon_list = [round(float(lon), 5) for lat in lats for lon in lons]

        try:
            url = "https://open-meteo.com"
            query_params = {
                "latitude": ",".join(map(str, lat_list)),
                "longitude": ",".join(map(str, lon_list))
            }
            headers = {"User-Agent": "Mozilla/5.0"}
            
            res = requests.get(url, params=query_params, headers=headers, timeout=15)
            
            if res.status_code == 200 and res.text.strip():
                elevations = res.json()['elevation']
            else:
                # बॅकअप सर्व्हर (OpenTopoData - SRTM30m)
                loc_str = "|".join([f"{lat_list[i]},{lon_list[i]}" for i in range(len(lat_list))])
                backup_url = f"https://opentopodata.org{loc_str}"
                backup_res = requests.get(backup_url, timeout=15).json()
                elevations = [item['elevation'] for item in backup_res['results']]

            results = [
                {"latitude": lat_list[i], "longitude": lon_list[i], "elevation": elevations[i]}
                for i in range(len(lat_list))
            ]

            lowest_point = min(results, key=lambda x: x['elevation'])
            plot_elevation = results[len(results)//2]['elevation']
            
            st.success(f"तुमच्या प्लॉटची उंची: {plot_elevation} मीटर | सर्वात सखल पॉईंट: {lowest_point['latitude']:.5f}, {lowest_point['longitude']:.5f} (उंची: {lowest_point['elevation']} मीटर)")

            m = folium.Map(
                location=[center_lat, center_lon],
                zoom_start=18,
                tiles='https://google.com{x}&y={y}&z={z}',
                attr='Google'
            )

            folium.Marker(
                [center_lat, center_lon],
                popup=f"तुमचा प्लॉट (उंची: {plot_elevation}m)",
                icon=folium.Icon(color="red", icon="home")
            ).add_to(m)

            folium.Marker(
                [lowest_point['latitude'], lowest_point['longitude']],
                popup=f"संभाव्य पाण्याचा उतार (उंची: {lowest_point['elevation']}m)",
                icon=folium.Icon(color="blue", icon="tint")
            ).add_to(m)

            for r in results:
                color = "green" if r['elevation'] <= lowest_point['elevation'] + 1 else "orange"
                folium.CircleMarker(
                    location=[r['latitude'], r['longitude']],
                    radius=7,
                    color=color,
                    fill=True,
                    popup=f"उंची: {r['elevation']}m"
                ).add_to(m)

            st_folium(m, width=700, height=500)

        except Exception as e:
            st.error(f"तांत्रिक अडचण: {e}")
            
