import pandas as pd
import json

# Load JSON files
def load_json_file(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)

# Load CSV files
def load_csv_file(file_path):
    return pd.read_csv(file_path)

# Load data
encoder_params = load_json_file('data/encoder_params.json')
decoder_params = load_json_file('data/decoder_params.json')
encoder_schema = load_json_file('data/encoder_schema.json')
decoder_schema = load_json_file('data/decoder_schema.json')
camera_feeds = load_csv_file('data/Table_feeds_v2.csv')
camera_defs = load_csv_file('data/Table_defs_v2.csv')

# Preprocess data if needed
# For now, just print to verify loading
print('Encoder Parameters:', encoder_params)
print('Decoder Parameters:', decoder_params)
print('Encoder Schema:', encoder_schema)
print('Decoder Schema:', decoder_schema)
print('Camera Feeds:', camera_feeds.head())
print('Camera Definitions:', camera_defs.head())

# Save processed data if necessary
camera_feeds.to_csv('data/processed_camera_feeds.csv', index=False)
