import streamlit as st
import requests
import numpy as np
import folium
from streamlit_folium import st_folium

st.set_page_config(page_title="Groundwater & Slope Finder", layout="wide")
st.title("💧 सॅटेलाइट भूजल आणि उतार तपासणी (Plot Slope Finder)")

# युजरकडून पिन नंबर घेण्यासाठी बॉक्स (डिफॉल्ट तुमचे वरोणगाव लोकेशन)
col1, col2 = st.columns(2)
with col1:
    center_lat = st.number_input("Latitude (अक्षांश):", value=21.015035, format="%.6f")
with col2:
    center_lon = st.number_input("Longitude (रेखांश):", value=75.896638, format="%.6f")

if st.button("पाण्याचा उतार आणि पॉईंट तपासा (Analyze Plot)"):
    with st.spinner("सॅटेलाइट डेटा तपासत आहे..."):
        grid_size = 8
        step = 0.0003  # अंदाजे ३० मीटर (१०० फूट)
        lats = np.linspace(center_lat - (grid_size//2)*step, center_lat + (grid_size//2)*step, grid_size)
        lons = np.linspace(center_lon - (grid_size//2)*step, center_lon + (grid_size//2)*step, grid_size)

        locations = [{"latitude": float(lat), "longitude": float(lon)} for lat in lats for lon in lons]

        try:
            url = "https://open-elevation.com"
            response = requests.post(url, json={"locations": locations}, timeout=15).json()
            results = response['results']

            lowest_point = min(results, key=lambda x: x['elevation'])
            
            st.success(f"सर्वात सखल (पाण्यासाठी अनुकूल) पॉईंट: {lowest_point['latitude']:.6f}, {lowest_point['longitude']:.6f} (उंची: {lowest_point['elevation']} मीटर)")

            m = folium.Map(
                location=[center_lat, center_lon],
                zoom_start=18,
                tiles='https://google.com{x}&y={y}&z={z}',
                attr='Google'
            )

            # तुमचा प्लॉट (लाल पिन)
            folium.Marker(
                [center_lat, center_lon],
                popup="तुमचा प्लॉट",
                icon=folium.Icon(color="red", icon="home")
            ).add_to(m)

            # सर्वात सखल पॉईंट (निळा पिन)
            folium.Marker(
                [lowest_point['latitude'], lowest_point['longitude']],
                popup=f"संभाव्य पाण्याचा उतार (उंची: {lowest_point['elevation']}m)",
                icon=folium.Icon(color="blue", icon="tint")
            ).add_to(m)

            for r in results:
                color = "green" if r['elevation'] <= lowest_point['elevation'] + 1 else "orange"
                folium.CircleMarker(
                    location=[r['latitude'], r['longitude']],
                    radius=5,
                    color=color,
                    fill=True,
                    popup=f"उंची: {r['elevation']}m"
                ).add_to(m)

            st_folium(m, width=700, height=500)

        except Exception as e:
            st.error("सर्व्हर व्यस्त आहे, कृपया थोड्या वेळाने पुन्हा प्रयत्न करा.")
          
