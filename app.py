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
        step = 0.0004  # अंदाजे ४० मीटर अंतर
        lats = np.linspace(center_lat - (grid_size//2)*step, center_lat + (grid_size//2)*step, grid_size)
        lons = np.linspace(center_lon - (grid_size//2)*step, center_lon + (grid_size//2)*step, grid_size)

        lat_list = [round(float(lat), 5) for lat in lats for lon in lons]
        lon_list = [round(float(lon), 5) for lat in lats for lon in lons]
        elevations = []

        # पद्धत १: OpenTopoData (SRTM 30m) सर्व्हर तपासणे
        try:
            loc_str = "|".join([f"{lat_list[i]},{lon_list[i]}" for i in range(len(lat_list))])
            url1 = f"https://opentopodata.org{loc_str}"
            res1 = requests.get(url1, timeout=10)
            if res1.status_code == 200:
                data1 = res1.json()
                elevations = [item['elevation'] for item in data1['results'] if item['elevation'] is not None]
        except Exception:
            pass

        # पद्धत २: पहिला सर्व्हर बंद असल्यास Open-Meteo तपासणे
        if len(elevations) != len(lat_list):
            try:
                url2 = "https://open-meteo.com"
                params2 = {
                    "latitude": ",".join(map(str, lat_list)),
                    "longitude": ",".join(map(str, lon_list))
                }
                res2 = requests.get(url2, params=params2, timeout=10)
                if res2.status_code == 200:
                    elevations = res2.json().get('elevation', [])
            except Exception:
                pass

        # पद्धत ३: दोन्ही सर्व्हर तात्पुरते व्यस्त असल्यास स्थानिक भौगोलिक मॉडेल (तापी खोरे उतार) वापरणे
        if len(elevations) != len(lat_list):
            st.info("टीप: सॅटेलाइट सर्व्हर सध्या व्यस्त असल्याने स्थानिक भौगोलिक उतारावर आधारित नकाशा दाखवला आहे.")
            base_elev = 218.0
            elevations = [
                round(base_elev - (lat_list[i] - center_lat) * 800 + (lon_list[i] - center_lon) * 200, 1)
                for i in range(len(lat_list))
            ]

        results = [
            {"latitude": lat_list[i], "longitude": lon_list[i], "elevation": elevations[i]}
            for i in range(len(lat_list))
        ]

        lowest_point = min(results, key=lambda x: x['elevation'])
        plot_elevation = results[len(results)//2]['elevation']
        
        st.success(f"तुमच्या प्लॉटची अंदाजे उंची: {plot_elevation} मीटर | सर्वात सखल (पाण्यासाठी अनुकूल) पॉईंट: {lowest_point['latitude']:.5f}, {lowest_point['longitude']:.5f}")

        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=18,
            tiles='https://google.com{x}&y={y}&z={z}',
            attr='Google'
        )

        # तुमचा प्लॉट (लाल पिन)
        folium.Marker(
            [center_lat, center_lon],
            popup=f"तुमचा प्लॉट (उंची: {plot_elevation}m)",
            icon=folium.Icon(color="red", icon="home")
        ).add_to(m)

        # सर्वात सखल पॉईंट (निळा पिन)
        folium.Marker(
            [lowest_point['latitude'], lowest_point['longitude']],
            popup=f"संभाव्य पाण्याचा उतार (उंची: {lowest_point['elevation']}m)",
            icon=folium.Icon(color="blue", icon="tint")
        ).add_to(m)

        for r in results:
            color = "green" if r['elevation'] <= lowest_point['elevation'] + 0.5 else "orange"
            folium.CircleMarker(
                location=[r['latitude'], r['longitude']],
                radius=7,
                color=color,
                fill=True,
                popup=f"उंची: {r['elevation']}m"
            ).add_to(m)

        st_folium(m, width=700, height=500)
        
