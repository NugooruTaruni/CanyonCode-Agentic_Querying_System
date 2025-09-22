import pandas as pd
import json
import os
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
# from langchain.chains import LLMChain  # Deprecated
import tkinter as tk
from tkinter import ttk, scrolledtext
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import seaborn as sns
import numpy as np
import pandas as pd
import threading
from PIL import Image, ImageTk
import json
import datetime
from pathlib import Path
from tkinter import filedialog, messagebox
import io
import csv
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.lib.pagesizes import letter

# Load environment variables from .env file
load_dotenv()

# Get API keys from environment variables
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', 'your_anthropic_api_key_here')
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY', 'your_google_api_key_here')

# Load data
def load_json_file(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)

def load_csv_file(file_path):
    return pd.read_csv(file_path)

encoder_params = load_json_file('data/encoder_params.json')
decoder_params = load_json_file('data/decoder_params.json')
encoder_schema = load_json_file('data/encoder_schema.json')
decoder_schema = load_json_file('data/decoder_schema.json')
camera_feeds = load_csv_file('data/Table_feeds_v2.csv')
camera_defs = load_csv_file('data/Table_defs_v2.csv')

# Initialize LLMs
claude_llm = ChatAnthropic(anthropic_api_key=ANTHROPIC_API_KEY, model='claude-3-opus-20240229')
google_llm = ChatGoogleGenerativeAI(google_api_key=GOOGLE_API_KEY, model='gemini-1.5-pro')

# Define prompt template
prompt = PromptTemplate(
    input_variables=['query'],
    template="""You are an assistant for an analyst querying camera feed data, encoder, and decoder parameters. 
    Use the following data to answer the query in a clear and concise manner:
    - Camera Feeds: {camera_feeds_info}
    - Encoder Parameters: {encoder_info}
    - Decoder Parameters: {decoder_info}
    The analyst may use natural language and may not be an expert in video processing. Provide detailed explanations when necessary.
    Answer the following query: {query}"""
)

# Create LLM chains for both models (modern approach)
claude_chain = prompt | claude_llm
google_chain = prompt | google_llm

# Function to categorize query and route to appropriate model
def categorize_query(query):
    query_lower = query.lower()
    if any(keyword in query_lower for keyword in ['explain', 'why', 'how', 'detail', 'description']):
        return 'claude'  # Claude for detailed explanations
    elif any(keyword in query_lower for keyword in ['list', 'what', 'which', 'id', 'data', 'bitrate', 'format']):
        return 'google'  # Google for concise data lookups
    else:
        return 'both'  # Default to both if unclear

# Cache for storing query results
query_cache = {}

# Query History Manager
class QueryHistoryManager:
    def __init__(self):
        self.history_file = Path('query_history.json')
        self.favorites_file = Path('query_favorites.json')
        self.history = self.load_history()
        self.favorites = self.load_favorites()
    
    def load_history(self):
        if self.history_file.exists():
            try:
                with open(self.history_file, 'r') as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def load_favorites(self):
        if self.favorites_file.exists():
            try:
                with open(self.favorites_file, 'r') as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def add_to_history(self, query, model, response_summary):
        entry = {
            'query': query,
            'model': model,
            'timestamp': datetime.datetime.now().isoformat(),
            'response_summary': response_summary[:100] + '...' if len(response_summary) > 100 else response_summary
        }
        self.history.insert(0, entry)  # Add to beginning
        if len(self.history) > 50:  # Keep only last 50 queries
            self.history = self.history[:50]
        self.save_history()
    
    def add_to_favorites(self, query, description=''):
        entry = {
            'query': query,
            'description': description,
            'timestamp': datetime.datetime.now().isoformat()
        }
        if not any(fav['query'] == query for fav in self.favorites):
            self.favorites.append(entry)
            self.save_favorites()
            return True
        return False
    
    def remove_from_favorites(self, query):
        self.favorites = [fav for fav in self.favorites if fav['query'] != query]
        self.save_favorites()
    
    def save_history(self):
        with open(self.history_file, 'w') as f:
            json.dump(self.history, f, indent=2)
    
    def save_favorites(self):
        with open(self.favorites_file, 'w') as f:
            json.dump(self.favorites, f, indent=2)
    
    def get_recent_queries(self, limit=10):
        return self.history[:limit]
    
    def search_history(self, search_term):
        return [entry for entry in self.history if search_term.lower() in entry['query'].lower()]

# Initialize query history manager
history_manager = QueryHistoryManager()

# Function to process query using both models or the categorized model
def process_query(query, model='auto', gui_app=None):
    camera_feeds_info = camera_feeds.to_dict(orient='records')
    encoder_info = encoder_params
    decoder_info = decoder_params
    
    print(f'\nProcessing query: {query}\n')
    
    # Check cache first
    cache_key = (query, model)
    if cache_key in query_cache:
        print('Returning cached response.')
        if gui_app:
            gui_app.response_text.insert(tk.END, f'Returning cached response for: {query}\n')
            gui_app.response_text.see(tk.END)
        return query_cache[cache_key]
    
    if model == 'auto':
        model = categorize_query(query)
        print(f'Query categorized for: {model} model')
        if gui_app:
            gui_app.response_text.insert(tk.END, f'Query categorized for: {model} model\n')
            gui_app.response_text.see(tk.END)
    
    claude_response = None
    google_response = None
    
    def run_query():
        nonlocal claude_response, google_response
        if model == 'claude' or model == 'both':
            claude_result = claude_chain.invoke({
                'query': query,
                'camera_feeds_info': camera_feeds_info,
                'encoder_info': encoder_info,
                'decoder_info': decoder_info
            })
            claude_response = claude_result.content if hasattr(claude_result, 'content') else str(claude_result)
            print('Claude Response:', claude_response)
            if gui_app:
                gui_app.root.after(0, lambda: gui_app.response_text.insert(tk.END, f'Claude Response: {claude_response}\n'))
                gui_app.root.after(0, lambda: gui_app.response_text.see(tk.END))
        
        if model == 'google' or model == 'both':
            google_result = google_chain.invoke({
                'query': query,
                'camera_feeds_info': camera_feeds_info,
                'encoder_info': encoder_info,
                'decoder_info': decoder_info
            })
            google_response = google_result.content if hasattr(google_result, 'content') else str(google_result)
            print('Google Response:', google_response)
            if gui_app:
                gui_app.root.after(0, lambda: gui_app.response_text.insert(tk.END, f'Google Response: {google_response}\n'))
                gui_app.root.after(0, lambda: gui_app.response_text.see(tk.END))
        
        # Store result in cache
        query_cache[cache_key] = (claude_response, google_response)
        
        # Add to history
        response_summary = (claude_response or google_response or '')[:100]
        history_manager.add_to_history(query, model, response_summary)
        
        # Check if visualization is relevant
        should_show_viz = (
            any(word in query.lower() for word in ['compare', 'comparison', 'resolution', 'latency', 'area', 'region', 'theater', 'distribution', 'chart', 'graph', 'show']) or
            any(word in query.lower() for word in ['encoder', 'decoder', 'bitrate', 'format', 'parameters', 'settings'])
        )
        
        if gui_app and should_show_viz:
            gui_app.root.after(0, lambda q=query: create_visualization(q, gui_app))
        
        # Hide loading animation
        if gui_app:
            gui_app.root.after(0, gui_app.hide_loading_animation)
    
    # Run query in background thread to keep GUI responsive
    if gui_app:
        gui_app.show_loading_animation()
        gui_app.response_text.insert(tk.END, '🔄 Processing your query... Please wait.\n')
        gui_app.response_text.see(tk.END)
        threading.Thread(target=run_query, daemon=True).start()
    else:
        run_query()
    
    return claude_response, google_response

# Function to create advanced visualizations with multiple chart types
def create_visualization(query, gui_app):
    query_lower = query.lower()
    # Clear previous visualizations and placeholder
    for widget in gui_app.viz_frame.winfo_children():
        widget.destroy()
    
    # Create chart type selector
    chart_controls = ttk.Frame(gui_app.viz_frame)
    chart_controls.pack(pady=5)
    
    chart_type_label = ttk.Label(chart_controls, text='Chart Type:', font=('Helvetica', 9, 'bold'))
    chart_type_label.pack(side=tk.LEFT, padx=5)
    
    chart_type_var = tk.StringVar(value='bar')
    chart_types = ['bar', 'pie', 'line', 'scatter', 'heatmap']
    chart_combo = ttk.Combobox(chart_controls, textvariable=chart_type_var, values=chart_types, width=10)
    chart_combo.pack(side=tk.LEFT, padx=5)
    
    def update_chart():
        create_chart_by_type(query_lower, chart_type_var.get(), gui_app)
    
    update_btn = ttk.Button(chart_controls, text='Update Chart', command=update_chart)
    update_btn.pack(side=tk.LEFT, padx=5)
    
    # Create chart container
    gui_app.chart_container = ttk.Frame(gui_app.viz_frame)
    gui_app.chart_container.pack(fill=tk.BOTH, expand=True, pady=5)
    
    if 'resolution' in query_lower or 'clarity' in query_lower or 'quality' in query_lower:
        create_chart_by_type(query_lower, 'bar', gui_app, metric='resolution')
    elif 'latency' in query_lower or 'speed' in query_lower or 'delay' in query_lower:
        create_chart_by_type(query_lower, 'bar', gui_app, metric='latency')
    elif any(word in query_lower for word in ['encoder', 'decoder', 'bitrate', 'format', 'parameters']):
        create_chart_by_type(query_lower, 'bar', gui_app, metric='encoder_decoder')
    else:
        create_chart_by_type(query_lower, 'bar', gui_app, metric='count')

def create_chart_by_type(query_lower, chart_type, gui_app, metric='resolution'):
    # Clear previous chart
    for widget in gui_app.chart_container.winfo_children():
        widget.destroy()
    
    # Set style for better looking charts
    sns.set_style("whitegrid")
    
    # Determine if query is about specific theater/region
    specific_theater = None
    if 'pacific' in query_lower or 'pac' in query_lower:
        specific_theater = 'PAC'
    elif 'europe' in query_lower or 'eur' in query_lower:
        specific_theater = 'EUR'
    elif 'africa' in query_lower or 'afr' in query_lower:
        specific_theater = 'AFR'
    elif 'conus' in query_lower or 'continental' in query_lower:
        specific_theater = 'CONUS'
    elif 'middle east' in query_lower or 'me' in query_lower:
        specific_theater = 'ME'
    elif 'arctic' in query_lower or 'arc' in query_lower:
        specific_theater = 'ARC'
    
    # Prepare data based on specific theater or all theaters
    if specific_theater and ('clarity' in query_lower or 'resolution' in query_lower or 'best' in query_lower):
        # Show individual cameras in the specific theater
        theater_feeds = camera_feeds[camera_feeds['THEATER'] == specific_theater].copy()
        theater_feeds['total_pixels'] = theater_feeds['RES_W'] * theater_feeds['RES_H']
        # Get top cameras by resolution
        top_cameras = theater_feeds.nlargest(10, 'total_pixels')
        theaters = top_cameras['FEED_ID'].values
        data_values = (top_cameras['total_pixels'] / 1000000).values
        title = f'Top 10 Cameras in {specific_theater} Theater by Resolution'
        ylabel = 'Resolution (Megapixels)'
        color_palette = 'Blues'
    elif metric == 'resolution':
        # Default behavior for general queries
        theaters = camera_feeds['THEATER'].unique()
        data_values = []
        for theater in theaters:
            feeds = camera_feeds[camera_feeds['THEATER'] == theater]
            avg_resolution = (feeds['RES_W'] * feeds['RES_H']).mean() / 1000000
            data_values.append(avg_resolution)
        title = 'Camera Resolution by Theater (Megapixels)'
        ylabel = 'Average Resolution (MP)'
        color_palette = 'Blues'
    elif metric == 'latency':
        data_values = []
        for theater in theaters:
            feeds = camera_feeds[camera_feeds['THEATER'] == theater]
            avg_latency = feeds['LAT_MS'].mean()
            data_values.append(avg_latency)
        title = 'Camera Latency by Theater (ms)'
        ylabel = 'Average Latency (ms)'
        color_palette = 'Reds'
    elif metric == 'encoder_decoder':
        # Create visualization for encoder/decoder parameters
        if 'bitrate' in query_lower:
            # Show encoder bitrate information
            encoder_bitrate = encoder_params.get('bitrate_kbps', 0)
            max_bitrate = encoder_params.get('max_bitrate_kbps', 0)
            
            categories = ['Target Bitrate', 'Max Bitrate']
            data_values = [encoder_bitrate, max_bitrate]
            title = 'Encoder Bitrate Configuration (kbps)'
            ylabel = 'Bitrate (kbps)'
            theaters = categories  # Override theaters for this case
            color_palette = 'Purples'
        elif 'format' in query_lower:
            # Show format distribution
            output_format = decoder_params.get('output_format', 'Unknown')
            formats = camera_feeds['CODEC'].value_counts()
            theaters = list(formats.index)
            data_values = list(formats.values)
            title = 'Camera Feed Codec Distribution'
            ylabel = 'Number of Feeds'
            color_palette = 'Oranges'
        else:
            # Default encoder/decoder overview
            framerate_avg = camera_feeds['FRRATE'].mean()
            resolution_avg = (camera_feeds['RES_W'] * camera_feeds['RES_H']).mean() / 1000000
            latency_avg = camera_feeds['LAT_MS'].mean()
            
            categories = ['Avg Framerate', 'Avg Resolution (MP)', 'Avg Latency (ms)']
            data_values = [framerate_avg, resolution_avg, latency_avg]
            title = 'System Performance Overview'
            ylabel = 'Values (Various Units)'
            theaters = categories
            color_palette = 'Viridis'
    else:  # count
        data_values = []
        for theater in theaters:
            feeds = camera_feeds[camera_feeds['THEATER'] == theater]
            data_values.append(len(feeds))
        title = 'Number of Camera Feeds by Theater'
        ylabel = 'Number of Feeds'
        color_palette = 'Greens'
    
    # Create figure - extra small size for better fit
    fig, ax = plt.subplots(figsize=(5, 3), facecolor='#f0f2f5')
    
    if chart_type == 'bar':
        bars = ax.bar(theaters, data_values, color=sns.color_palette(color_palette, len(theaters)))
        ax.set_ylabel(ylabel, fontsize=10, color='#2c3e50')
        ax.set_xlabel('Theater', fontsize=10, color='#2c3e50')
        
    elif chart_type == 'pie':
        colors = sns.color_palette(color_palette, len(theaters))
        wedges, texts, autotexts = ax.pie(data_values, labels=theaters, autopct='%1.1f%%', colors=colors)
        ax.set_ylabel('')  # Remove ylabel for pie chart
        
    elif chart_type == 'line':
        ax.plot(theaters, data_values, marker='o', linewidth=2, markersize=8, color='#3498db')
        ax.set_ylabel(ylabel, fontsize=10, color='#2c3e50')
        ax.set_xlabel('Theater', fontsize=10, color='#2c3e50')
        ax.grid(True, alpha=0.3)
        
    elif chart_type == 'scatter':
        theater_indices = range(len(theaters))
        scatter = ax.scatter(theater_indices, data_values, c=data_values, 
                           cmap=color_palette, s=100, alpha=0.7, edgecolors='black')
        ax.set_xticks(theater_indices)
        ax.set_xticklabels(theaters)
        ax.set_ylabel(ylabel, fontsize=10, color='#2c3e50')
        ax.set_xlabel('Theater', fontsize=10, color='#2c3e50')
        plt.colorbar(scatter, ax=ax)
        
    elif chart_type == 'heatmap':
        # Create correlation matrix for heatmap
        numeric_cols = ['RES_W', 'RES_H', 'LAT_MS', 'FRRATE']
        correlation_data = camera_feeds[numeric_cols].corr()
        sns.heatmap(correlation_data, annot=True, cmap='coolwarm', center=0, ax=ax)
        title = 'Camera Feed Parameters Correlation Matrix'
    
    # Enhanced title styling for better visibility
    ax.set_title(title, fontsize=14, pad=15, color='#ffffff', weight='bold',
                bbox=dict(boxstyle='round,pad=0.8', facecolor='#2c3e50', alpha=1.0, edgecolor='black', linewidth=1))
    ax.set_facecolor('#ffffff')
    
    # Rotate x-axis labels and make them larger and bold
    if chart_type != 'heatmap':
        ax.tick_params(axis='x', rotation=45, labelsize=10, colors='#000000')
        for label in ax.get_xticklabels():
            label.set_ha('right')
            label.set_weight('bold')
    
    plt.tight_layout()
    
    # Add statistical summary
    if metric != 'heatmap':
        stats_text = f'Mean: {np.mean(data_values):.2f}, Std: {np.std(data_values):.2f}, Min: {np.min(data_values):.2f}, Max: {np.max(data_values):.2f}'
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, fontsize=8, 
                verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    # Embed in GUI
    canvas = FigureCanvasTkAgg(fig, master=gui_app.chart_container)
    canvas.draw()
    canvas.get_tk_widget().pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
    
    # Update response text
    chart_info = f'Visualization: {chart_type.capitalize()} chart of {metric} displayed with statistical summary.\n'
    gui_app.response_text.insert(tk.END, chart_info)
    gui_app.response_text.see(tk.END)
    
    # Update scroll region
    gui_app.canvas.update_idletasks()
    gui_app.canvas.configure(scrollregion=gui_app.canvas.bbox("all"))

# GUI Application
class QuerySystemApp:
    def __init__(self, root):
        self.root = root
        self.root.title('Agentic Querying System')
        self.root.geometry('1400x900')  # Increased window size for sidebar
        self.root.configure(bg='#f0f2f5')
        self.current_theme = 'light'

        # Style configuration
        style = ttk.Style()
        style.configure('TLabel', background='#f0f2f5', font=('Helvetica', 10))
        style.configure('TButton', font=('Helvetica', 10, 'bold'))
        style.configure('TEntry', font=('Helvetica', 10))
        
        # Configure custom button style
        style.configure('Accent.TButton', 
                       font=('Helvetica', 12, 'bold'),
                       foreground='white',
                       background='#000000',
                       relief='raised',
                       borderwidth=2,
                       focuscolor='none')
        style.map('Accent.TButton',
                 background=[('active', '#333333'),
                           ('pressed', '#111111')],
                 foreground=[('active', 'white'),
                           ('pressed', 'white'),
                           ('disabled', '#bdc3c7')],
                 relief=[('pressed', 'sunken')])

        # Create main container with sidebar
        self.main_container = ttk.Frame(root)
        self.main_container.pack(fill=tk.BOTH, expand=True)
        
        # Sidebar for history and favorites
        self.sidebar = ttk.Frame(self.main_container, width=300, relief='solid', borderwidth=1)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(5, 0), pady=5)
        self.sidebar.pack_propagate(False)
        
        # Main content area
        self.content_area = ttk.Frame(self.main_container)
        self.content_area.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 5), pady=5)
        
        # Setup sidebar
        self.setup_sidebar()
        
        # Main frame with scrollable canvas
        self.canvas = tk.Canvas(self.content_area, bg='#f0f2f5')
        self.scrollbar = ttk.Scrollbar(self.content_area, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self._update_scroll_region()
        )

        # Create window for content (will be centered by configure event)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="n")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Main content frame - centered with max width
        self.main_frame = ttk.Frame(self.scrollable_frame, padding='20')
        self.main_frame.pack(expand=True)
        
        # Bind canvas resize to center content
        self.canvas.bind('<Configure>', self._on_canvas_configure)

        # Bind mousewheel for scrolling
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.scrollable_frame.bind("<MouseWheel>", self._on_mousewheel)
        self.main_frame.bind("<MouseWheel>", self._on_mousewheel)
        
        # Header - centered
        self.header_label = ttk.Label(self.main_frame, text='Agentic Querying System', font=('Helvetica', 18, 'bold'), foreground='#2c3e50')
        self.header_label.pack(pady=15)

        # Query input frame - centered with max width
        self.query_frame = ttk.Frame(self.main_frame)
        self.query_frame.pack(pady=10)
        
        # Query input sub-frame for proper alignment
        self.query_input_frame = ttk.Frame(self.query_frame)
        self.query_input_frame.pack()
        
        self.query_label = ttk.Label(self.query_input_frame, text='Enter your query:', font=('Helvetica', 11, 'bold'))
        self.query_label.pack(side=tk.LEFT, padx=(0, 10))
        self.query_entry = ttk.Entry(self.query_input_frame, width=60, font=('Helvetica', 10))
        self.query_entry.pack(side=tk.LEFT, padx=(0, 10))

        # Model selection frame - centered
        self.model_frame = ttk.Frame(self.main_frame)
        self.model_frame.pack(pady=10)
        
        self.model_input_frame = ttk.Frame(self.model_frame)
        self.model_input_frame.pack()
        
        self.model_label = ttk.Label(self.model_input_frame, text='Choose model:', font=('Helvetica', 11, 'bold'))
        self.model_label.pack(side=tk.LEFT, padx=(0, 10))
        self.model_var = tk.StringVar(value='auto')
        self.model_menu = ttk.OptionMenu(self.model_input_frame, self.model_var, 'auto', 'claude', 'google', 'both', 'auto')
        self.model_menu.pack(side=tk.LEFT)

        # Submit button - centered with custom styling
        self.button_frame = ttk.Frame(self.main_frame)
        self.button_frame.pack(pady=20)
        
        self.submit_button = tk.Button(self.button_frame, 
                                     text='🚀 Submit Query', 
                                     command=self.submit_query,
                                     bg='#000000',
                                     fg='white',
                                     font=('Helvetica', 12, 'bold'),
                                     relief='raised',
                                     borderwidth=2,
                                     activebackground='#333333',
                                     activeforeground='white',
                                     cursor='hand2')
        self.submit_button.pack(padx=20, pady=10)

        # Response frame - centered with fixed width
        self.response_frame = ttk.Frame(self.main_frame)
        self.response_frame.pack(pady=10)
        self.response_label = ttk.Label(self.response_frame, text='📝 Responses:', font=('Helvetica', 12, 'bold'), foreground='#2c3e50')
        self.response_label.pack(pady=5)
        self.response_text = scrolledtext.ScrolledText(self.response_frame, width=100, height=15, wrap=tk.WORD, font=('Helvetica', 9), bg='#ffffff', fg='#2c3e50', borderwidth=2, relief='solid')
        self.response_text.pack(pady=5)

        # Visualization frame - centered with fixed width
        self.viz_label = ttk.Label(self.main_frame, text='📊 Data Visualization:', font=('Helvetica', 12, 'bold'), foreground='#2c3e50')
        self.viz_label.pack(pady=(20, 5))
        
        self.viz_frame = ttk.Frame(self.main_frame, relief='solid', borderwidth=2, width=800, height=400)
        self.viz_frame.pack(pady=10)
        self.viz_frame.pack_propagate(False)  # Maintain fixed size

        # Default message in visualization area
        self.viz_placeholder = ttk.Label(self.viz_frame, text='Visualizations will appear here when you ask questions about camera feeds, resolution, or latency.',
                                       font=('Helvetica', 10), foreground='#7f8c8d', background='#ecf0f1')
        self.viz_placeholder.pack(pady=50)
        
        # Bind Enter key to submit query
        self.query_entry.bind('<Return>', lambda event: self.submit_query())
        
        # Add progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.main_frame, variable=self.progress_var, 
                                          mode='indeterminate', length=400)
        
        # Loading animation variables
        self.loading_dots = 0
        self.loading_animation_running = False

    def _update_scroll_region(self):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def setup_sidebar(self):
        # Sidebar title
        sidebar_title = ttk.Label(self.sidebar, text='📚 Query Assistant', font=('Helvetica', 12, 'bold'), foreground='#2c3e50')
        sidebar_title.pack(pady=10)
        
        # Theme toggle button
        self.theme_button = ttk.Button(self.sidebar, text='🌙 Dark Mode', command=self.toggle_theme)
        self.theme_button.pack(pady=5, padx=10, fill=tk.X)
        
        # Favorites section
        favorites_label = ttk.Label(self.sidebar, text='⭐ Favorites', font=('Helvetica', 10, 'bold'))
        favorites_label.pack(pady=(15, 5), padx=10, anchor='w')
        
        # Favorites listbox
        self.favorites_frame = ttk.Frame(self.sidebar)
        self.favorites_frame.pack(fill=tk.BOTH, padx=10, pady=5)
        
        self.favorites_listbox = tk.Listbox(self.favorites_frame, height=6, font=('Helvetica', 9))
        self.favorites_scrollbar = ttk.Scrollbar(self.favorites_frame, orient='vertical', command=self.favorites_listbox.yview)
        self.favorites_listbox.configure(yscrollcommand=self.favorites_scrollbar.set)
        
        self.favorites_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.favorites_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.favorites_listbox.bind('<Double-Button-1>', self.load_favorite_query)
        
        # Favorite buttons
        fav_buttons_frame = ttk.Frame(self.sidebar)
        fav_buttons_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.add_favorite_btn = ttk.Button(fav_buttons_frame, text='⭐ Add', command=self.add_to_favorites)
        self.add_favorite_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.remove_favorite_btn = ttk.Button(fav_buttons_frame, text='🗑️ Remove', command=self.remove_from_favorites)
        self.remove_favorite_btn.pack(side=tk.LEFT)
        
        # Recent queries section
        history_label = ttk.Label(self.sidebar, text='🕒 Recent Queries', font=('Helvetica', 10, 'bold'))
        history_label.pack(pady=(15, 5), padx=10, anchor='w')
        
        # History listbox
        self.history_frame = ttk.Frame(self.sidebar)
        self.history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.history_listbox = tk.Listbox(self.history_frame, font=('Helvetica', 9))
        self.history_scrollbar = ttk.Scrollbar(self.history_frame, orient='vertical', command=self.history_listbox.yview)
        self.history_listbox.configure(yscrollcommand=self.history_scrollbar.set)
        
        self.history_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.history_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.history_listbox.bind('<Double-Button-1>', self.load_history_query)
        
        # Query suggestions
        suggestions_label = ttk.Label(self.sidebar, text='💡 Quick Queries', font=('Helvetica', 10, 'bold'))
        suggestions_label.pack(pady=(15, 5), padx=10, anchor='w')
        
        self.suggestions = [
            "What is the encoder bitrate?",
            "Which cameras have the highest resolution?",
            "Show latency by theater",
            "Compare resolution across regions",
            "What is the decoder output format?"
        ]
        
        for suggestion in self.suggestions:
            btn = ttk.Button(self.sidebar, text=suggestion, 
                           command=lambda q=suggestion: self.load_suggestion(q))
            btn.pack(fill=tk.X, padx=10, pady=2)
        
        # Export section
        export_label = ttk.Label(self.sidebar, text='📤 Export', font=('Helvetica', 10, 'bold'))
        export_label.pack(pady=(15, 5), padx=10, anchor='w')
        
        export_buttons_frame = ttk.Frame(self.sidebar)
        export_buttons_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.export_chart_btn = ttk.Button(export_buttons_frame, text='📊 Chart', command=self.export_chart)
        self.export_chart_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.export_response_btn = ttk.Button(export_buttons_frame, text='📝 Response', command=self.export_response)
        self.export_response_btn.pack(side=tk.LEFT)
        
        self.export_data_btn = ttk.Button(self.sidebar, text='📋 Export Data as CSV', command=self.export_data_csv)
        self.export_data_btn.pack(fill=tk.X, padx=10, pady=2)
        
        # Refresh sidebar data
        self.refresh_sidebar()
    
    def refresh_sidebar(self):
        # Refresh favorites
        self.favorites_listbox.delete(0, tk.END)
        for fav in history_manager.favorites:
            display_text = fav['query'][:40] + '...' if len(fav['query']) > 40 else fav['query']
            self.favorites_listbox.insert(tk.END, display_text)
        
        # Refresh history
        self.history_listbox.delete(0, tk.END)
        for entry in history_manager.get_recent_queries(15):
            display_text = entry['query'][:35] + '...' if len(entry['query']) > 35 else entry['query']
            self.history_listbox.insert(tk.END, display_text)
    
    def toggle_theme(self):
        if self.current_theme == 'light':
            self.apply_dark_theme()
            self.current_theme = 'dark'
            self.theme_button.configure(text='☀️ Light Mode')
        else:
            self.apply_light_theme()
            self.current_theme = 'light'
            self.theme_button.configure(text='🌙 Dark Mode')
    
    def apply_dark_theme(self):
        # Dark theme colors
        dark_bg = '#2c3e50'
        dark_fg = '#ecf0f1'
        dark_entry_bg = '#34495e'
        
        self.root.configure(bg=dark_bg)
        self.canvas.configure(bg=dark_bg)
        
        # Update response text
        self.response_text.configure(bg=dark_entry_bg, fg=dark_fg, insertbackground=dark_fg)
        
        # Update listboxes
        self.favorites_listbox.configure(bg=dark_entry_bg, fg=dark_fg, selectbackground='#3498db')
        self.history_listbox.configure(bg=dark_entry_bg, fg=dark_fg, selectbackground='#3498db')
    
    def apply_light_theme(self):
        # Light theme colors
        light_bg = '#f0f2f5'
        light_fg = '#2c3e50'
        light_entry_bg = '#ffffff'
        
        self.root.configure(bg=light_bg)
        self.canvas.configure(bg=light_bg)
        
        # Update response text
        self.response_text.configure(bg=light_entry_bg, fg=light_fg, insertbackground=light_fg)
        
        # Update listboxes
        self.favorites_listbox.configure(bg=light_entry_bg, fg=light_fg, selectbackground='#3498db')
        self.history_listbox.configure(bg=light_entry_bg, fg=light_fg, selectbackground='#3498db')
    
    def add_to_favorites(self):
        current_query = self.query_entry.get().strip()
        if current_query:
            if history_manager.add_to_favorites(current_query):
                self.refresh_sidebar()
                self.response_text.insert(tk.END, f'Added to favorites: {current_query}\n')
                self.response_text.see(tk.END)
            else:
                self.response_text.insert(tk.END, f'Query already in favorites: {current_query}\n')
                self.response_text.see(tk.END)
    
    def remove_from_favorites(self):
        selection = self.favorites_listbox.curselection()
        if selection:
            index = selection[0]
            if index < len(history_manager.favorites):
                query = history_manager.favorites[index]['query']
                history_manager.remove_from_favorites(query)
                self.refresh_sidebar()
                self.response_text.insert(tk.END, f'Removed from favorites: {query}\n')
                self.response_text.see(tk.END)
    
    def load_favorite_query(self, event=None):
        selection = self.favorites_listbox.curselection()
        if selection:
            index = selection[0]
            if index < len(history_manager.favorites):
                query = history_manager.favorites[index]['query']
                self.query_entry.delete(0, tk.END)
                self.query_entry.insert(0, query)
    
    def load_history_query(self, event=None):
        selection = self.history_listbox.curselection()
        if selection:
            index = selection[0]
            recent_queries = history_manager.get_recent_queries(15)
            if index < len(recent_queries):
                query = recent_queries[index]['query']
                self.query_entry.delete(0, tk.END)
                self.query_entry.insert(0, query)
    
    def load_suggestion(self, query):
        self.query_entry.delete(0, tk.END)
        self.query_entry.insert(0, query)
    
    def export_chart(self):
        """Export the current visualization as PNG or PDF"""
        # Check if there's a chart to export
        chart_widgets = [widget for widget in self.viz_frame.winfo_children() 
                        if hasattr(widget, 'figure')]
        
        if not chart_widgets:
            messagebox.showwarning("No Chart", "No visualization available to export.")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="Export Chart",
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                chart_widget = chart_widgets[0]
                fig = chart_widget.figure
                
                if file_path.lower().endswith('.pdf'):
                    fig.savefig(file_path, format='pdf', bbox_inches='tight', dpi=300)
                else:
                    fig.savefig(file_path, format='png', bbox_inches='tight', dpi=300)
                
                messagebox.showinfo("Export Successful", f"Chart exported to {file_path}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export chart: {str(e)}")
    
    def export_response(self):
        """Export the response text as TXT or PDF"""
        response_content = self.response_text.get(1.0, tk.END).strip()
        
        if not response_content:
            messagebox.showwarning("No Response", "No response content to export.")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="Export Response",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                if file_path.lower().endswith('.pdf'):
                    self.create_response_pdf(response_content, file_path)
                else:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(response_content)
                
                messagebox.showinfo("Export Successful", f"Response exported to {file_path}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export response: {str(e)}")
    
    def create_response_pdf(self, content, file_path):
        """Create a PDF from response content"""
        c = pdf_canvas.Canvas(file_path, pagesize=letter)
        width, height = letter
        
        # Title
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, height - 50, "Agentic Query System - Response Export")
        
        # Date
        c.setFont("Helvetica", 10)
        c.drawString(50, height - 70, f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Content
        c.setFont("Helvetica", 10)
        lines = content.split('\n')
        y_position = height - 100
        
        for line in lines:
            if y_position < 50:  # Start new page
                c.showPage()
                y_position = height - 50
            
            # Wrap long lines
            if len(line) > 80:
                words = line.split(' ')
                current_line = ''
                for word in words:
                    if len(current_line + word) > 80:
                        c.drawString(50, y_position, current_line)
                        y_position -= 15
                        current_line = word + ' '
                    else:
                        current_line += word + ' '
                if current_line.strip():
                    c.drawString(50, y_position, current_line)
                    y_position -= 15
            else:
                c.drawString(50, y_position, line)
                y_position -= 15
        
        c.save()
    
    def export_data_csv(self):
        """Export camera feed data as CSV"""
        file_path = filedialog.asksaveasfilename(
            title="Export Data",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                camera_feeds.to_csv(file_path, index=False)
                messagebox.showinfo("Export Successful", f"Data exported to {file_path}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export data: {str(e)}")
    
    def show_loading_animation(self):
        """Show loading progress bar and start animation"""
        self.progress_bar.pack(pady=10)
        self.progress_bar.start(10)
        self.loading_animation_running = True
        self.submit_button.configure(state='disabled', text='⏳ Processing...')
        self.animate_loading_text()
    
    def hide_loading_animation(self):
        """Hide loading progress bar and stop animation"""
        self.progress_bar.stop()
        self.progress_bar.pack_forget()
        self.loading_animation_running = False
        self.submit_button.configure(state='normal', text='🚀 Submit Query')
    
    def animate_loading_text(self):
        """Animate loading dots in button text"""
        if self.loading_animation_running:
            dots = '.' * (self.loading_dots % 4)
            self.submit_button.configure(text=f'⏳ Processing{dots}')
            self.loading_dots += 1
            self.root.after(500, self.animate_loading_text)

    def _on_canvas_configure(self, event):
        # Center the scrollable frame in the canvas
        canvas_width = event.width
        frame_width = self.scrollable_frame.winfo_reqwidth()
        if frame_width < canvas_width:
            x_offset = (canvas_width - frame_width) // 2
        else:
            x_offset = 0
        self.canvas.coords(self.canvas_window, x_offset, 0)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def submit_query(self):
        query = self.query_entry.get()
        model = self.model_var.get()
        if query:
            self.response_text.insert(tk.END, f'\nQuery: {query}\n')
            # Clear previous visualizations and placeholder
            for widget in self.viz_frame.winfo_children():
                widget.destroy()
            claude_resp, google_resp = process_query(query, model, self)
            self.response_text.see(tk.END)
            self.query_entry.delete(0, tk.END)
            
            # Refresh sidebar to show new history
            self.refresh_sidebar()
            
            # Update canvas scroll region after adding content
            self.canvas.update_idletasks()
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

# Run the GUI
if __name__ == '__main__':
    root = tk.Tk()
    app = QuerySystemApp(root)
    root.mainloop()
