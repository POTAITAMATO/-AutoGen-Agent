import urllib.request, json

# Config
r = urllib.request.urlopen('http://127.0.0.1:8001/api/config')
cfg = json.loads(r.read())
print("Config:", json.dumps(cfg, indent=2, ensure_ascii=False))

# Model detection
data = json.dumps({
    "api_key": "sk-dd81b766943b413faca1a65d674f799f",
    "base_url": "https://api.deepseek.com/v1"
}).encode()
req = urllib.request.Request('http://127.0.0.1:8001/api/models', data=data, headers={'Content-Type': 'application/json'})
r2 = urllib.request.urlopen(req)
models = json.loads(r2.read())
print("\nAvailable models:", models['models'])

# Create ticket + full pipeline
ticket_data = json.dumps({
    "title": "API returns 503 error on payment",
    "description": "Payment gateway returns 503 Service Unavailable during checkout, affecting all users",
    "customer_name": "Alice Wang",
    "customer_priority": "high"
}).encode()
req3 = urllib.request.Request('http://127.0.0.1:8001/api/tickets', data=ticket_data, headers={'Content-Type': 'application/json'})
r3 = urllib.request.urlopen(req3)
t = json.loads(r3.read())
print(f"\nTicket created: {t['id']}")

# Run pipeline
req4 = urllib.request.Request(f"http://127.0.0.1:8001/api/tickets/{t['id']}/pipeline", method='POST')
try:
    r4 = urllib.request.urlopen(req4)
    result = json.loads(r4.read())
    print(f"Pipeline: {result['status']}")
    print(f"Category: {result['category']}")
    print(f"Team: {result['assigned_team']}, Agent: {result['assigned_agent']}")
    print(f"Root cause: {result['root_cause'][:60]}...")
    print(f"Solution: {result['solution'][:60]}...")
except urllib.error.HTTPError as e:
    print(f"Pipeline error: {e.code} {e.read().decode()}")
