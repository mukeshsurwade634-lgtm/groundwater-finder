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

if "show_map" not in st.session_state:
    st.session_state.show_map = False

if st.button("पाण्याचा उतार आणि पॉईंट तपासा (Analyze Plot)"):
    st.session_state.show_map = True

if st.session_state.show_map:
    with st.spinner("सॅटेलाइटमधून खरी उंची तपासत आहे..."):
        grid_size = 5
        step = 0.0004  # अंदाजे ४० मीटर अंतर
        lats = np.linspace(center_lat - (grid_size//2)*step, center_lat + (grid_size//2)*step, grid_size)
        lons = np.linspace(center_lon - (grid_size//2)*step, center_lon + (grid_size//2)*step, grid_size)

        lat_list = [round(float(lat), 6) for lat in lats for lon in lons]
        lon_list = [round(float(lon), 6) for lat in lats for lon in lons]
        elevations = []
        source_name = ""

        # सर्व्हर १: Open-Meteo (Copernicus DEM 90m/30m सॅटेलाइट डेटा)
        try:
            url1 = "https://open-meteo.com"
            # लहान तुकड्यांमध्ये डेटा मागवल्यास सर्व्हर ब्लॉक करत नाही
            params1 = {
                "latitude": ",".join(map(str, lat_list)),
                "longitude": ",".join(map(str, lon_list))
            }
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            res1 = requests.get(url1, params=params1, headers=headers, timeout=15)
            if res1.status_code == 200:
                data1 = res1.json()
                if "elevation" in data1 and len(data1["elevation"]) == len(lat_list):
                    elevations = data1["elevation"]
                    source_name = "Copernicus Satellite DEM (Open-Meteo)"
        except Exception:
            pass

        # सर्व्हर २: OpenTopoData (NASA SRTM 30m सॅटेलाइट डेटा)
        if len(elevations) != len(lat_list):
            try:
                loc_str = "|".join([f"{lat_list[i]},{lon_list[i]}" for i in range(len(lat_list))])
                url2 = f"https://opentopodata.org{loc_str}"
                res2 = requests.get(url2, timeout=15)
                if res2.status_code == 200:
                    data2 = res2.json()
                    elevs = [item['elevation'] for item in data2.get('results', []) if item.get('elevation') is not None]
                    if len(elevs) == len(lat_list):
                        elevations = elevs
                        source_name = "NASA SRTM 30m Satellite Data"
            except Exception:
                pass

        # जर दोन्ही सर्व्हर तात्पुरते व्यस्त असतील तर स्पष्ट संदेश देणे
        if len(elevations) != len(lat_list):
            st.warning("⚠️ सॅटेलाइट सर्व्हरवर सध्या जास्त ताण आहे. कृपया १० सेकंद थांबून पुन्हा बटण दाबा.")
        else:
            results = [
                {"latitude": lat_list[i], "longitude": lon_list[i], "elevation": round(float(elevations[i]), 1)}
                for i in range(len(lat_list))
            ]

            lowest_point = min(results, key=lambda x: x['elevation'])
            highest_point = max(results, key=lambda x: x['elevation'])
            plot_elevation = results[len(results)//2]['elevation']
            
            st.info(f"📡 डेटा स्रोत: **{source_name}**")
            st.success(f"तुमच्या प्लॉटची खरी उंची: **{plot_elevation} मीटर** | सर्वात सखल जागा: **{lowest_point['elevation']}m** | सर्वात उंच जागा: **{highest_point['elevation']}m**")

            m = folium.Map(
                location=[center_lat, center_lon],
                zoom_start=16
            )

            # पाण्याचा नैसर्गिक उतार दाखवणारी निळी रेषा
            folium.PolyLine(
                locations=[[center_lat, center_lon], [lowest_point['latitude'], lowest_point['longitude']]],
                color="blue",
                weight=4,
                dash_array="5, 5",
                popup="पाण्याच्या उताराची दिशा"
            ).add_to(m)

            folium.Marker(
                [center_lat, center_lon],
                popup=f"निवडलेला पॉईंट (उंची: {plot_elevation}m)",
                icon=folium.Icon(color="red", icon="home")
            ).add_to(m)

            folium.Marker(
                [lowest_point['latitude'], lowest_point['longitude']],
                popup=f"सर्वात सखल जागा (उंची: {lowest_point['elevation']}m)",
                icon=folium.Icon(color="blue", icon="tint")
            ).add_to(m)

            # उंचीनुसार रंग ठरवणे (सरासरी उंचीपेक्षा कमी असल्यास हिरवा, जास्त असल्यास केशरी)
            mid_elev = (lowest_point['elevation'] + highest_point['elevation']) / 2
            for r in results:
                color = "green" if r['elevation'] <= mid_elev else "orange"
                folium.CircleMarker(
                    location=[r['latitude'], r['longitude']],
                    radius=7,
                    color=color,
                    fill=True,
                    popup=f"उंची: {r['elevation']}m"
                ).add_to(m)

            st_folium(m, width=700, height=500, returned_objects=[])
            
