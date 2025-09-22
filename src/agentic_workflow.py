import pandas as pd
import json
from langchain.llms import OpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langgraph.graph import StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint import BaseCheckpointSaver
from langgraph.pregel import Pregel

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

# Initialize LLM
llm = OpenAI(api_key='YOUR_API_KEY_HERE', model_name='gpt-3.5-turbo')

# Define tools for data retrieval and analysis
def get_camera_feeds_by_theater(theater):
    """Retrieve camera feeds for a specific theater."""
    return camera_feeds[camera_feeds['THEATER'] == theater].to_dict(orient='records')

def get_high_clarity_feeds(theater):
    """Retrieve camera feeds with high clarity (high resolution) for a specific theater."""
    feeds = camera_feeds[camera_feeds['THEATER'] == theater]
    feeds = feeds[feeds['RES_W'] * feeds['RES_H'] >= 1920 * 1080]
    return feeds.to_dict(orient='records')

def get_encoder_info():
    """Retrieve encoder parameters."""
    return encoder_params

def get_decoder_info():
    """Retrieve decoder parameters."""
    return decoder_params

tools = [
    ToolNode(get_camera_feeds_by_theater, name='get_camera_feeds_by_theater'),
    ToolNode(get_high_clarity_feeds, name='get_high_clarity_feeds'),
    ToolNode(get_encoder_info, name='get_encoder_info'),
    ToolNode(get_decoder_info, name='get_decoder_info')
]

# Define prompt template for query processing
prompt = PromptTemplate(
    input_variables=['query'],
    template="""You are an assistant for an analyst querying camera feed data, encoder, and decoder parameters. 
    Use the available tools to answer the query. If you need to use a tool, specify which tool and with what parameters.
    Answer the following query in natural language: {query}"""
)

# Create LLM chain for initial query processing
chain = LLMChain(llm=llm, prompt=prompt)

# Define workflow state and graph
class WorkflowState:
    def __init__(self):
        self.query = ''
        self.response = ''
        self.tool_calls = []

    def update_query(self, query):
        self.query = query

    def update_response(self, response):
        self.response = response

    def add_tool_call(self, tool_name, params):
        self.tool_calls.append({'tool_name': tool_name, 'params': params})

workflow = StateGraph(WorkflowState)

# Define nodes for the workflow
def process_query_node(state):
    response = chain.run(query=state.query)
    state.update_response(response)
    # Parse response for tool calls if any (simplified for now)
    if 'tool' in response.lower():
        state.add_tool_call('get_camera_feeds_by_theater', {'theater': 'PAC'})
    return state

workflow.add_node('process_query', process_query_node)

# Add tool nodes
for tool in tools:
    workflow.add_node(tool.name, tool)

# Define edges (simplified for now)
workflow.add_edge('process_query', 'get_camera_feeds_by_theater', lambda state: len(state.tool_calls) > 0 and state.tool_calls[0]['tool_name'] == 'get_camera_feeds_by_theater')

# Set the entry point
workflow.set_entry_point('process_query')

# Compile the workflow
app = workflow.compile()

# Function to run the workflow
def run_agentic_query(query):
    state = WorkflowState()
    state.update_query(query)
    result = app.run(state)
    return result.response

# Example usage
if __name__ == '__main__':
    example_query = 'What are the camera IDs that are capturing the Pacific area with the best clarity?'
    response = run_agentic_query(example_query)
    print('Query:', example_query)
    print('Response:', response)
