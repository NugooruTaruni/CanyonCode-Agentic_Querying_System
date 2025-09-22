import os
import subprocess

# Create project directories
os.makedirs('data', exist_ok=True)
os.makedirs('src', exist_ok=True)
os.makedirs('tools', exist_ok=True)

# Install required packages
packages = [
    'pandas',
    'langchain',
    'langgraph',
    'openai',
    'numpy',
    'json'
]

for package in packages:
    subprocess.run(['pip', 'install', package])

print('Project setup completed. Dependencies installed.')

