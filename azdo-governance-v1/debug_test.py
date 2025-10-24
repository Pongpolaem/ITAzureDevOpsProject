import requests
import base64
import os
import json

# Your settings
organization = "MuangthaiinsurancePCL"
project = "IT-Develop2025"  # Update if different
pat = os.getenv("AZDO_PAT")

# Create auth header
credentials = f":{pat}"
encoded = base64.b64encode(credentials.encode('utf-8')).decode('utf-8')
headers = {
    'Authorization': f'Basic {encoded}',
    'Content-Type': 'application/json'
}

# Test 1: List projects
print("=" * 60)
print("TEST 1: List all projects")
print("=" * 60)
url = f"https://dev.azure.com/{organization}/_apis/projects?api-version=7.0"
response = requests.get(url, headers=headers)
print(f"Status: {response.status_code}")
if response.status_code == 200:
    projects = response.json()['value']
    print(f"Found {len(projects)} projects:")
    for p in projects:
        print(f"  - {p['name']}")
else:
    print(f"Error: {response.text}")

# Test 2: Query work items
print("\n" + "=" * 60)
print("TEST 2: Query work items")
print("=" * 60)
wiql_query = {
    "query": f"SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = '{project}'"
}
url = f"https://dev.azure.com/{organization}/{project}/_apis/wit/wiql?api-version=7.0"
response = requests.post(url, headers=headers, json=wiql_query)
print(f"Status: {response.status_code}")
print(f"Response: {response.text[:500]}")  # First 500 chars

if response.status_code == 200:
    try:
        data = response.json()
        count = len(data.get('workItems', []))
        print(f"\n✓ Success! Found {count} work items")
    except:
        print(f"\n✗ Failed to parse JSON")
else:
    print(f"\n✗ Error: {response.status_code}")
    print(f"Headers: {dict(response.headers)}")