import streamlit as st
import pandas as pd
import json
from datetime import datetime
import os
from pathlib import Path

# Set page config
st.set_page_config(
    page_title="Agentic Camera Query System",
    page_icon="📹",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load data function
@st.cache_data
def load_data():
    try:
        # Load JSON files
        with open('data/encoder_params.json', 'r') as f:
            encoder_params = json.load(f)
        with open('data/decoder_params.json', 'r') as f:
            decoder_params = json.load(f)
        with open('data/encoder_schema.json', 'r') as f:
            encoder_schema = json.load(f)
        with open('data/decoder_schema.json', 'r') as f:
            decoder_schema = json.load(f)
        
        # Load CSV files
        camera_feeds = pd.read_csv('data/Table_feeds_v2.csv')
        camera_defs = pd.read_csv('data/Table_defs_v2.csv')
        
        return encoder_params, decoder_params, encoder_schema, decoder_schema, camera_feeds, camera_defs
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None, None, None, None, None, None

# Query processing function
def process_simple_query(query, camera_feeds, encoder_params, decoder_params):
    """Simple rule-based query processing for demo purposes"""
    query = query.lower()
    
    if 'pacific' in query and ('clarity' in query or 'resolution' in query):
        feeds = camera_feeds[camera_feeds['THEATER'] == 'PAC']
        feeds = feeds[feeds['RES_W'] * feeds['RES_H'] >= 1920 * 1080]
        feed_ids = feeds['FEED_ID'].tolist()
        return f"Camera IDs capturing the Pacific area with high clarity (≥1920x1080): {', '.join(map(str, feed_ids))}"
    
    elif 'europe' in query and 'latency' in query:
        feeds = camera_feeds[camera_feeds['THEATER'] == 'EUR']
        feeds = feeds[feeds['LAT_MS'] <= 200]
        feed_ids = feeds['FEED_ID'].tolist()
        return f"European camera IDs with low latency (≤200ms): {', '.join(map(str, feed_ids))}"
    
    elif 'encoder' in query and 'bitrate' in query:
        bitrate = encoder_params.get('bitrate_kbps', 'N/A')
        return f"Encoder bitrate: {bitrate} kbps"
    
    elif 'decoder' in query and 'format' in query:
        output_format = decoder_params.get('output_format', 'N/A')
        return f"Decoder output format: {output_format}"
    
    elif 'theater' in query or 'region' in query:
        theater_counts = camera_feeds['THEATER'].value_counts()
        result = "Camera feeds by theater:\n"
        for theater, count in theater_counts.items():
            result += f"- {theater}: {count} cameras\n"
        return result
    
    elif 'resolution' in query:
        avg_resolution = camera_feeds.groupby('THEATER').apply(
            lambda x: (x['RES_W'] * x['RES_H']).mean()
        )
        result = "Average resolution by theater:\n"
        for theater, res in avg_resolution.items():
            result += f"- {theater}: {res:,.0f} pixels\n"
        return result
    
    elif 'latency' in query:
        avg_latency = camera_feeds.groupby('THEATER')['LAT_MS'].mean()
        result = "Average latency by theater:\n"
        for theater, lat in avg_latency.items():
            result += f"- {theater}: {lat:.1f} ms\n"
        return result
    
    elif 'framerate' in query or 'fps' in query:
        avg_fps = camera_feeds.groupby('THEATER')['FRRATE'].mean()
        result = "Average frame rate by theater:\n"
        for theater, fps in avg_fps.items():
            result += f"- {theater}: {fps:.1f} FPS\n"
        return result
    
    else:
        return "Try asking about: Pacific area clarity, European latency, encoder bitrate, decoder format, theater distribution, resolution, latency, or frame rate by region."

# Load query history
def load_query_history():
    history_file = Path('query_history.json')
    if history_file.exists():
        try:
            with open(history_file, 'r') as f:
                return json.load(f)
        except:
            return []
    return []

def save_query_history(history):
    with open('query_history.json', 'w') as f:
        json.dump(history, f, indent=2)

# Main app
def main():
    # Load data
    encoder_params, decoder_params, encoder_schema, decoder_schema, camera_feeds, camera_defs = load_data()
    
    if camera_feeds is None:
        st.error("Failed to load data. Please check if data files exist in the 'data' directory.")
        return

    # Header
    st.title("📹 Agentic Camera Query System")
    st.markdown("Ask questions about camera feeds, encoder/decoder parameters in natural language!")

    # Sidebar
    with st.sidebar:
        st.header("📊 System Overview")
        
        # Data summary
        st.metric("Total Camera Feeds", len(camera_feeds))
        st.metric("Theaters", camera_feeds['THEATER'].nunique())
        st.metric("Avg Resolution", f"{(camera_feeds['RES_W'] * camera_feeds['RES_H']).mean():,.0f} px")
        
        st.markdown("---")
        
        # Quick queries
        st.header("🚀 Quick Queries")
        quick_queries = [
            "What cameras in Pacific area have best clarity?",
            "Which European cameras have low latency?",
            "What is the encoder bitrate?",
            "What is the decoder output format?",
            "Show camera distribution by theater",
            "Show resolution by region",
            "Show latency by theater",
            "Show frame rate by theater"
        ]
        
        selected_query = st.selectbox("Choose a sample query:", [""] + quick_queries)
        
        st.markdown("---")
        
        # Query history
        st.header("📝 Recent Queries")
        history = load_query_history()
        if history:
            for i, entry in enumerate(history[-5:]):  # Show last 5
                if st.button(f"🔄 {entry['query'][:30]}...", key=f"hist_{i}"):
                    st.session_state.selected_history_query = entry['query']

    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Query input
        query_input = st.text_input(
            "🔍 Enter your query:",
            value=selected_query or st.session_state.get('selected_history_query', ''),
            placeholder="e.g., What cameras in Pacific area have the best clarity?"
        )
        
        # Clear history selection after use
        if 'selected_history_query' in st.session_state:
            del st.session_state.selected_history_query
        
        # Custom CSS for black button
        st.markdown("""
        <style>
        .stButton > button {
            background-color: #000000 !important;
            color: white !important;
            border: 2px solid #000000 !important;
            border-radius: 5px !important;
            font-weight: bold !important;
            font-size: 16px !important;
            padding: 10px 20px !important;
            transition: all 0.3s ease !important;
        }
        .stButton > button:hover {
            background-color: #333333 !important;
            border-color: #333333 !important;
            color: white !important;
        }
        .stButton > button:active {
            background-color: #111111 !important;
            border-color: #111111 !important;
        }
        </style>
        """, unsafe_allow_html=True)
        
        if st.button("🚀 Submit Query") and query_input:
            with st.spinner("Processing your query..."):
                # Process query
                response = process_simple_query(query_input, camera_feeds, encoder_params, decoder_params)
                
                # Save to history
                history = load_query_history()
                new_entry = {
                    "query": query_input,
                    "response": response,
                    "timestamp": datetime.now().isoformat()
                }
                history.insert(0, new_entry)  # Add to beginning
                if len(history) > 50:  # Keep only last 50
                    history = history[:50]
                save_query_history(history)
                
                # Display response
                st.success("✅ Query processed!")
                st.markdown("### Response:")
                st.info(response)
    
    with col2:
        # System info
        st.markdown("### 🔧 System Info")
        st.json({
            "Encoder Bitrate": f"{encoder_params.get('bitrate_kbps', 'N/A')} kbps",
            "Decoder Format": decoder_params.get('output_format', 'N/A'),
            "Total Cameras": len(camera_feeds),
            "Theaters": list(camera_feeds['THEATER'].unique())
        })

    # Basic Statistics using Streamlit native charts
    st.markdown("---")
    st.header("📊 Data Analysis")
    
    # Create tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["🌎 Theater Stats", "📺 Resolution", "⚡ Latency", "🎥 Frame Rate"])
    
    with tab1:
        # Theater distribution
        theater_counts = camera_feeds['THEATER'].value_counts()
        st.subheader("Camera Distribution by Theater")
        st.bar_chart(theater_counts)
        
        # Show the data
        st.write("Theater Counts:")
        for theater, count in theater_counts.items():
            st.write(f"- **{theater}**: {count} cameras")
    
    with tab2:
        # Resolution by theater
        camera_feeds['total_pixels'] = camera_feeds['RES_W'] * camera_feeds['RES_H']
        avg_resolution = camera_feeds.groupby('THEATER')['total_pixels'].mean()
        st.subheader("Average Resolution by Theater")
        st.bar_chart(avg_resolution)
        
        st.write("Average Resolution:")
        for theater, res in avg_resolution.items():
            st.write(f"- **{theater}**: {res:,.0f} pixels")
    
    with tab3:
        # Latency overview
        avg_latency = camera_feeds.groupby('THEATER')['LAT_MS'].mean()
        st.subheader("Average Latency by Theater")
        st.bar_chart(avg_latency)
        
        st.write("Average Latency:")
        for theater, lat in avg_latency.items():
            st.write(f"- **{theater}**: {lat:.1f} ms")
    
    with tab4:
        # Frame rate stats
        avg_fps = camera_feeds.groupby('THEATER')['FRRATE'].mean()
        st.subheader("Average Frame Rate by Theater")
        st.bar_chart(avg_fps)
        
        st.write("Average Frame Rate:")
        for theater, fps in avg_fps.items():
            st.write(f"- **{theater}**: {fps:.1f} FPS")

    # Data tables
    st.markdown("---")
    st.header("📋 Data Tables")
    
    table_tab1, table_tab2 = st.tabs(["📹 Camera Feeds", "⚙️ System Parameters"])
    
    with table_tab1:
        st.subheader("Camera Feeds Data")
        st.dataframe(camera_feeds, use_container_width=True)
        
        # Download button
        csv = camera_feeds.to_csv(index=False)
        st.download_button(
            label="📥 Download Camera Data as CSV",
            data=csv,
            file_name="camera_feeds.csv",
            mime="text/csv"
        )
    
    with table_tab2:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("🔧 Encoder Parameters")
            st.json(encoder_params)
        with col2:
            st.subheader("🔧 Decoder Parameters")
            st.json(decoder_params)

if __name__ == "__main__":
    main()
