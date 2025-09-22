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

# Simple query processing function without LLM
def process_query(query):
    query = query.lower()
    if 'pacific' in query and 'best clarity' in query:
        feeds = camera_feeds[camera_feeds['THEATER'] == 'PAC']
        feeds = feeds[feeds['RES_W'] * feeds['RES_H'] >= 1920 * 1080]
        feed_ids = feeds['FEED_ID'].tolist()
        return f"Camera IDs capturing the Pacific area with the best clarity (resolution >= 1920x1080) are: {', '.join(feed_ids)}"
    elif 'encoder' in query:
        return f"Encoder Parameters: {encoder_params}"
    elif 'decoder' in query:
        return f"Decoder Parameters: {decoder_params}"
    elif 'camera feeds' in query:
        return f"Total Camera Feeds: {len(camera_feeds)}"
    else:
        return "Sorry, I can't process this query. Please ask about camera feeds, encoder, or decoder parameters."

# Example usage
if __name__ == '__main__':
    example_queries = [
        'What are the camera IDs that are capturing the Pacific area with the best clarity?',
        'Tell me about the encoder parameters.',
        'Tell me about the decoder parameters.',
        'How many camera feeds are there?'
    ]
    for query in example_queries:
        response = process_query(query)
        print('Query:', query)
        print('Response:', response)
        print('---')
