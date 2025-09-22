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

# Simple query processing function for demonstration
def process_query(query):
    query = query.lower()
    if 'pacific' in query and 'best clarity' in query:
        feeds = camera_feeds[camera_feeds['THEATER'] == 'PAC']
        feeds = feeds[feeds['RES_W'] * feeds['RES_H'] >= 1920 * 1080]
        feed_ids = feeds['FEED_ID'].tolist()
        return f"Camera IDs capturing the Pacific area with the best clarity (resolution >= 1920x1080) are: {', '.join(feed_ids)}"
    elif 'low latency' in query and 'europe' in query:
        feeds = camera_feeds[camera_feeds['THEATER'] == 'EUR']
        feeds = feeds[feeds['LAT_MS'] <= 200]
        feed_ids = feeds['FEED_ID'].tolist()
        return f"Camera IDs in Europe with low latency (<= 200ms) are: {', '.join(feed_ids)}"
    elif 'encoder' in query and 'bitrate' in query:
        bitrate = encoder_params.get('bitrate_kbps', 'N/A')
        return f"The encoder bitrate is set to {bitrate} kbps."
    elif 'decoder' in query and 'output format' in query:
        output_format = decoder_params.get('output_format', 'N/A')
        return f"The decoder output format is {output_format}."
    else:
        return "Sorry, I can't process this query. Please ask about camera feeds, encoder, or decoder parameters."

# Video Demonstration Outline
if __name__ == '__main__':
    print("Video Demonstration Outline for Agentic Query System")
    print("==============================================")
    print("Introduction (0:00 - 0:30)")
    print("- Briefly introduce the purpose of the system: to assist analysts in querying camera feed data and video parameters.")
    print("- Mention that the system handles natural language queries and provides detailed responses.")
    print("\nQuery Example 1 (0:30 - 1:00)")
    print("- Query: 'What are the camera IDs that are capturing the Pacific area with the best clarity?'")
    print("- Show the system processing the query and displaying the response.")
    response1 = process_query('What are the camera IDs that are capturing the Pacific area with the best clarity?')
    print(f"- Response: {response1}")
    print("\nQuery Example 2 (1:00 - 1:30)")
    print("- Query: 'Which camera feeds in Europe have low latency?'")
    print("- Show the system identifying feeds with latency <= 200ms in the Europe theater.")
    response2 = process_query('Which camera feeds in Europe have low latency?')
    print(f"- Response: {response2}")
    print("\nQuery Example 3 (1:30 - 2:00)")
    print("- Query: 'What is the encoder bitrate?'")
    print("- Show the system retrieving encoder parameters.")
    response3 = process_query('What is the encoder bitrate?')
    print(f"- Response: {response3}")
    print("\nQuery Example 4 (2:00 - 2:30)")
    print("- Query: 'What is the decoder output format?'")
    print("- Show the system retrieving decoder parameters.")
    response4 = process_query('What is the decoder output format?')
    print(f"- Response: {response4}")
    print("\nConclusion (2:30 - 3:00)")
    print("- Summarize the system's capabilities: handling diverse queries about camera feeds and video parameters.")
    print("- Highlight the ease of use for non-expert analysts through natural language processing.")
    print("- End with a call to action for feedback or further development.")
    print("==============================================")
    print("End of Video Demonstration Outline")
