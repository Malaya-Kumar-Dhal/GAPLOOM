"""Real loopback smoke test, when local networking is permitted."""
from http.server import ThreadingHTTPServer
import threading,urllib.request,json
import app
def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        url=f'http://127.0.0.1:{server.server_port}'
        assert json.load(urllib.request.urlopen(url+'/api/health',timeout=5))['ok']
        assert 'GAPLOOM' in urllib.request.urlopen(url,timeout=5).read().decode()
        print('HTTP smoke PASS',url)
    finally:server.shutdown();server.server_close()
if __name__=='__main__':main()
