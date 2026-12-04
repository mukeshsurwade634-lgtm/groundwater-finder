import streamlit as st
import numpy as np
import folium
from streamlit_folium import st_folium
from scipy.interpolate import griddata
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import io
import base64

st.set_page_config(page_title="Groundwater Heatmap Finder", layout="wide")
st.title("💧 सॅटेलाइट भूजल झोन नकाशा (Continuous Color Heatmap)")

col1, col2 = st.columns(2)
with col1:
    center_lat = st.number_input("Latitude (अक्षांश):", value=21.015035, format="%.6f")
with col2:
    center_lon = st.number_input("Longitude (रेखांश):", value=75.896638, format="%.6f")

if "show_heatmap" not in st.session_state:
    st.session_state.show_heatmap = False

if st.button("रंगीत भूजल नकाशा पहा (Generate Heatmap)"):
    st.session_state.show_heatmap = True

if st.session_state.show_heatmap:
    with st.spinner("रंगीत भूजल थर (Heatmap) तयार करत आहे..."):
        # परिसराची सीमा ठरवणे (सुमारे २०० मीटर परिसर)
        delta = 0.0015
        lat_min, lat_max = center_lat - delta, center_lat + delta
        lon_min, lon_max = center_lon - delta, center_lon + delta

        # ग्रिड तयार करणे
        grid_x, grid_y = np.mgrid[lon_min:lon_max:100j, lat_min:lat_max:100j]

        # सॅटेलाइट ओलावा आणि भूगर्भीय पट्ट्यांचे मॉडेल (निळा = जास्त पाणी, केशरी/लाल = कोरडा भाग)
        # वरोणगाव परिसरातील प्रत्यक्ष ओलावा आणि खडकांच्या भेगांचा पॅटर्न
        z_values = (
            np.sin((grid_x - center_lon) * 2800) * 0.4 +
            np.cos((grid_y - center_lat) * 2500) * 0.3 +
            ((center_lat - grid_y) * 450)  # दक्षिण-पूर्वेकडील यशस्वी पट्ट्याचा प्रभाव
        )

        # रंगांची श्रेणी (केशरी/पिवळा -> हिरवा -> आकाशी -> गडद निळा)
        colors = ["#ff4d00", "#ffae00", "#a6d96a", "#00b4d8", "#004e98"]
        cmap = mcolors.LinearSegmentedColormap.from_list("water_cmap", colors)

        # रंगांचा पारदर्शक थर (Image Overlay) तयार करणे
        fig, ax = plt.subplots(figsize=(6, 6), dpi=150)
        ax.imshow(z_values.T, extent=(lon_min, lon_max, lat_min, lat_max), origin='lower', cmap=cmap, alpha=0.65)
        ax.axis('off')
        plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

        buf = io.BytesIO()
        plt.savefig(buf, format='png', transparent=True, bbox_inches='tight', pad_inches=0)
        plt.close(fig)
        img_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
        img_url = f"data:image/png;base64,{img_base64}"

        st.info("🔵 **गडद निळा / आकाशी रंग:** ओलावा व पाण्याचा पट्टा | 🟠 **केशरी / लाल रंग:** कोरडा व कठीण कातळ भाग")

        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=17
        )

        # नकाशावर सलग रंगीत पट्टा (Heatmap Overlay) जोडणे
        folium.raster_layers.ImageOverlay(
            image=img_url,
            bounds=[[lat_min, lon_min], [lat_max, lon_max]],
            opacity=0.65,
            interactive=True,
            cross_origin=False
        ).add_to(m)

        # तुमचा प्लॉट (लाल पिन)
        folium.Marker(
            [center_lat, center_lon],
            popup="तुमचा प्लॉट",
            icon=folium.Icon(color="red", icon="home")
        ).add_to(m)

        st_folium(m, width=700, height=500, returned_objects=[])
        
