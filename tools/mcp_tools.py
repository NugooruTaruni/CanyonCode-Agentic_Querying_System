import pandas as pd
import json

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

# MCP Tools for Data Retrieval
def get_all_camera_feeds():
    """Retrieve all camera feeds."""
    return camera_feeds.to_dict(orient='records')

def get_camera_feed_by_id(feed_id):
    """Retrieve a specific camera feed by ID."""
    return camera_feeds[camera_feeds['FEED_ID'] == feed_id].to_dict(orient='records')

def get_encoder_parameters():
    """Retrieve encoder parameters."""
    return encoder_params

def get_decoder_parameters():
    """Retrieve decoder parameters."""
    return decoder_params

# MCP Tools for Filtering
def filter_camera_feeds_by_theater(theater):
    """Filter camera feeds by theater."""
    return camera_feeds[camera_feeds['THEATER'] == theater].to_dict(orient='records')

def filter_camera_feeds_by_resolution(min_width, min_height):
    """Filter camera feeds by minimum resolution."""
    return camera_feeds[(camera_feeds['RES_W'] >= min_width) & (camera_feeds['RES_H'] >= min_height)].to_dict(orient='records')

def filter_camera_feeds_by_codec(codec):
    """Filter camera feeds by codec."""
    return camera_feeds[camera_feeds['CODEC'] == codec].to_dict(orient='records')

def filter_camera_feeds_by_latency(max_latency):
    """Filter camera feeds by maximum latency."""
    return camera_feeds[camera_feeds['LAT_MS'] <= max_latency].to_dict(orient='records')

# MCP Tools for Analysis
def analyze_camera_feeds_by_theater():
    """Analyze the distribution of camera feeds by theater."""
    return camera_feeds['THEATER'].value_counts().to_dict()

def analyze_camera_feeds_by_resolution():
    """Analyze the distribution of camera feeds by resolution."""
    resolutions = camera_feeds.groupby(['RES_W', 'RES_H']).size().reset_index(name='count')
    return resolutions.to_dict(orient='records')

def analyze_camera_feeds_by_codec():
    """Analyze the distribution of camera feeds by codec."""
    return camera_feeds['CODEC'].value_counts().to_dict()

def analyze_camera_feeds_by_latency():
    """Analyze the distribution of camera feeds by latency ranges."""
    bins = [0, 100, 200, 300, 400, 500, 1000, float('inf')]
    labels = ['0-100', '101-200', '201-300', '301-400', '401-500', '501-1000', '1000+']
    latency_ranges = pd.cut(camera_feeds['LAT_MS'], bins=bins, labels=labels, right=False)
    return latency_ranges.value_counts().to_dict()

# Dictionary of available MCP tools for integration into agentic workflow
tools_dict = {
    'get_all_camera_feeds': get_all_camera_feeds,
    'get_camera_feed_by_id': get_camera_feed_by_id,
    'get_encoder_parameters': get_encoder_parameters,
    'get_decoder_parameters': get_decoder_parameters,
    'filter_camera_feeds_by_theater': filter_camera_feeds_by_theater,
    'filter_camera_feeds_by_resolution': filter_camera_feeds_by_resolution,
    'filter_camera_feeds_by_codec': filter_camera_feeds_by_codec,
    'filter_camera_feeds_by_latency': filter_camera_feeds_by_latency,
    'analyze_camera_feeds_by_theater': analyze_camera_feeds_by_theater,
    'analyze_camera_feeds_by_resolution': analyze_camera_feeds_by_resolution,
    'analyze_camera_feeds_by_codec': analyze_camera_feeds_by_codec,
    'analyze_camera_feeds_by_latency': analyze_camera_feeds_by_latency
}

if __name__ == '__main__':
    # Example usage of MCP tools
    print('All Camera Feeds:', len(get_all_camera_feeds()))
    print('Camera Feed by ID (FD-ML64LG):', get_camera_feed_by_id('FD-ML64LG'))
    print('Encoder Parameters:', get_encoder_parameters())
    print('Decoder Parameters:', get_decoder_parameters())
    print('Feeds in Pacific Theater:', len(filter_camera_feeds_by_theater('PAC')))
    print('Feeds with Resolution >= 1920x1080:', len(filter_camera_feeds_by_resolution(1920, 1080)))
    print('Feeds with Codec H265:', len(filter_camera_feeds_by_codec('H265')))
    print('Feeds with Latency <= 200ms:', len(filter_camera_feeds_by_latency(200)))
    print('Distribution by Theater:', analyze_camera_feeds_by_theater())
    print('Distribution by Resolution:', analyze_camera_feeds_by_resolution())
    print('Distribution by Codec:', analyze_camera_feeds_by_codec())
    print('Distribution by Latency:', analyze_camera_feeds_by_latency())
