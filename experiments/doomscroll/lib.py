import json, time, urllib.request
def ask(path, body=''):
    for k in range(12):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:9413' + path, body.encode(), method='POST'), timeout=8).read())
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if k == 11: raise
            time.sleep(.5)
