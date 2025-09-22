# CanyonCode - Agentic Querying System for Camera Feed Analysis

## Introduction

This project is an agentic querying system designed to answer questions about a table of camera feeds, as well as their encoder and decoder parameters. It demonstrates the use of advanced AI tools and agentic workflows to solve real-world problems in video infrastructure management. The system features both a desktop GUI (Tkinter) and a web application (Streamlit), powered by dual large language models (Claude and Google Gemini). It is designed for analysts who are not video experts, enabling them to use natural language to query complex technical data and receive instant, context-aware answers and visualizations.

## Problem Statement

Build an agentic querying system that can answer questions about the Table, the encoder and the decoder. This real-world application will demonstrate your ability to work with cutting-edge AI tools, agentic workflows.

Core Problem: The table represents the parameters for each one of a total of 100 camera feeds that are being processed by an analyst. The feeds are encoded and decoded based on the Encoder Parameters and Decoder Parameters respectively. The parameters are defined in the Encoder Scheme and Decoder Schema respectively.

You are developing an agentic system for the analyst to answer basic questions about the camera feeds. The analyst is NOT an expert on video, so will use normal and natural language to query the feed.

Eg: What are the camera IDs that are capturing the pacific area with the best clarity?

## Solution Overview

This system provides a natural language interface for querying camera feed data, encoder and decoder parameters. It leverages dual LLM integration (Claude and Google Gemini) for robust, accurate answers, and generates automatic, context-aware visualizations. The system is accessible via both a desktop GUI and a web application, and maintains a query history for workflow continuity. No database is required; all data is handled via CSV and JSON files for simplicity and portability.

## Features

### Desktop GUI Application
- Dual LLM responses (Claude and Google Gemini)
- Sidebar with query history and quick actions
- Context-aware visualizations (bar, pie, heatmap, etc.)
- PDF export of results

**Screenshot: Main GUI Window**
![Main GUI Window](docs/images/gui/main_page.png)


**Screenshot: Query and Response Example**
![Query Visualization](docs/images/gui/response.png)


**Screenshot: Query and Visualization Example**
![Query Visualization](docs/images/gui/visualization.png)

### Web Application
- Streamlit-based, browser-accessible interface
- Supports the same query and visualization features as the GUI
- Responsive design for desktop and mobile

**Screenshot: Web App Main Page**
![Web App Main](docs/images/web/main_page.png)

**Screenshot: Web App Response**
![Web App Visualization](docs/images/web/query.png)

## Demo Videos

- [GUI Application Demo](<docs/videos/gui-demo.mp4>)
  - Demonstrates the desktop application's main features, including querying, dual LLM responses, and visualizations.
- [Web Application Demo](<docs/videos/web-demo>)
  - Shows the web application's interface, query processing, and visualization capabilities.

## How to Run

### Prerequisites
- Python 3.10 or higher
- API keys for Anthropic Claude and Google Generative AI
- All dependencies listed in `requirements.txt`

### Setup
1. Clone the repository:
   ```
   git clone <your-github-repo-url>
   cd CanyonCode
   ```
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Configure your API keys in a `.env` file (see `env_template.txt`).
4. Run the GUI:
   ```
   python src/query_system_dual_model.py
   ```
5. Run the web app:
   ```
   streamlit run web_app_simple.py --server.port=8502
   ```

### Troubleshooting
- If you see a `ModuleNotFoundError`, ensure all dependencies are installed.
- For API errors, check your `.env` file and API key validity.

## Project Structure

```
CanyonCode/
├── src/                  # Source code (GUI, data loader, etc.)
├── data/                 # Camera feed and parameter data
├── docs/
│   ├── images/           # Screenshots for documentation
│   └── videos/           # Demo recordings
├── web_app_simple.py     # Streamlit web application
├── requirements.txt      # Python dependencies
├── README.md             # This documentation
```

## Technical Details

- **Dual LLM System:** Queries are routed to Claude, Gemini, or both, based on content and intent.
- **Visualization Logic:** The system detects keywords and query context to generate relevant charts automatically.
- **Query History:** Stored in a local JSON file for easy retrieval and export.
- **No database required:** All data is handled via CSV/JSON for simplicity.
- **Extensible:** Easily add new data sources or models as needed.

## License

This project is licensed under the MIT License. See the LICENSE file for details.
