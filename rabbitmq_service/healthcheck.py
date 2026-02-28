import os
import sys
import requests

def main():
    url = os.environ.get('PUBLISHER_URL', 'http://localhost:8080/health')
    api_key = os.environ.get('API_KEY', 'changeme')
    try:
        r = requests.get(url, headers={'X-API-Key': api_key}, timeout=5)
        if r.status_code == 200:
            sys.exit(0)
        else:
            sys.exit(1)
    except Exception:
        sys.exit(1)

if __name__ == "__main__":
    main()
