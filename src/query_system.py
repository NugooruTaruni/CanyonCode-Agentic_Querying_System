import pandas as pd
import json
from langchain.llms import OpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain

# Load data (assuming it's already loaded or can be loaded here)
def load_json_file(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)

def load_csv_file(file_path):
    return pd.read_csv(file_path)

encoder_params = load_json_file('encoder_params.json')
decoder_params = load_json_file('decoder_params.json')
encoder_schema = load_json_file('encoder_schema.json')
decoder_schema = load_json_file('decoder_schema.json')
camera_feeds = load_csv_file('Table_feeds_v2.csv')
camera_defs = load_csv_file('Table_defs_v2.csv')

# Initialize LLM
llm = OpenAI(api_key='YOUR_API_KEY_HERE', model_name='gpt-3.5-turbo')

# Define prompt template
prompt = PromptTemplate(
    input_variables=['query'],
    template="""You are an assistant for an analyst querying camera feed data, encoder, and decoder parameters. 
    Use the following data to answer the query:
    - Camera Feeds: {camera_feeds_info}
    - Encoder Parameters: {encoder_info}
    - Decoder Parameters: {decoder_info}
    Answer the following query in natural language: {query}"""
)

# Create LLM chain
chain = LLMChain(llm=llm, prompt=prompt)

# Function to process query
def process_query(query):
    camera_feeds_info = camera_feeds.to_dict(orient='records')
    encoder_info = encoder_params
    decoder_info = decoder_params
    response = chain.run(
        query=query,
        camera_feeds_info=camera_feeds_info,
        encoder_info=encoder_info,
        decoder_info=decoder_info
    )
    return response

# Example usage
if __name__ == '__main__':
    example_query = 'What are the camera IDs that are capturing the Pacific area with the best clarity?'
    response = process_query(example_query)
    print('Query:', example_query)
    print('Response:', response)
