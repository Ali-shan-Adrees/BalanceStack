import requests
import os

# Manual parsing of .env
api_key = None
if os.path.exists('.env'):
    with open('.env', 'r') as f:
        for line in f:
            if line.startswith('GROK_API_KEY='):
                api_key = line.split('=')[1].strip()

if not api_key:
    print("GROK_API_KEY not found in .env")
    exit()

headers = {
    "Authorization": f"Bearer {api_key}"
}

try:
    response = requests.get("https://api.x.ai/v1/models", headers=headers)
    if response.status_code == 200:
        models = response.json()
        print("Available Models:")
        for model in models.get('data', []):
            print(f"- {model.get('id')}")
    else:
        print(f"Error {response.status_code}: {response.text}")
except Exception as e:
    print(f"Failed to connect: {str(e)}")
