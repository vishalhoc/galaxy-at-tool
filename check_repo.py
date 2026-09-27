import urllib.request
import json

headers = {'User-Agent': 'Mozilla/5.0'}

for endpoint in ['issues?state=all', 'commits']:
    url = f'https://api.github.com/repos/ravindu644/VirtualAP/{endpoint}'
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode())
            print(f"=== {endpoint} (count: {len(data)}) ===")
            if endpoint.startswith('issues'):
                for iss in data:
                    print(f"#{iss.get('number')}: {iss.get('title')}")
                    body = (iss.get('body') or '')[:150].replace('\n', ' ')
                    print(f"   Body: {body}")
            else:
                for c in data[:10]:
                    print(f"- {c['commit']['message'].splitlines()[0]}")
    except Exception as e:
        print(f"Error for {endpoint}: {e}")
