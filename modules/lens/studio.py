import re,json,secrets,subprocess,sys,threading,webbrowser,os
from pathlib import Path
from types import SimpleNamespace
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from agent import read,case_dir,events,ROOT
from lens import main,sha
from policy import validate,LOCKS
mutex=threading.Lock()
allowed=set()
exports={}
token=secrets.token_hex(24)
def render(src,mask,settings):
    a=validate(settings)
    p=main(SimpleNamespace(video=src,matte=mask,focus=[a.pop('x'),a.pop('y')],**a))
    allowed.add(p.name)
    return p
def choose():
    value=subprocess.check_output(['zenity','--file-selection','--title=Choose an SDR clip'],text=True).rstrip('\n')
    return Path(value).resolve(strict=True)
class Studio(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def route(self):
        parts=self.path.split('?')[0].split('/')
        if len(parts)!=4 or parts[1]!=token or parts[2] not in allowed or self.headers.get('Host')!=address:raise ValueError('Invalid session')
        return case_dir(parts[2]),parts[3]
    def send(self,body,kind='application/json',status=200):
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.send_header('Content-Length',str(len(body)))
        self.end_headers();self.wfile.write(body)
    def do_GET(self):
        try:
            p,leaf=self.route()
            if leaf=='events':
                log=events(p)
                if log!=[]:
                    for e in log:
                        if e['tool']=='pair':
                            child=case_dir(e['result']['preview'])
                            t=read(child/'trace.json')
                            if t.get('parent')!=p.name or t['studio']!=LOCKS or t['source']!=read(p/'trace.json')['source']:raise ValueError('Wrong pair')
                            allowed.add(child.name)
                return self.send(json.dumps(log).encode())
            if leaf=='index.html':
                html=(ROOT/'desk.html').read_text().replace('__DATA__',(p/'trace.json').read_text().replace('<',r'\u003c'))
                return self.send(html.encode(),'text/html; charset=utf-8')
            if leaf=='trace.json':return self.send((p/leaf).read_bytes())
            if leaf in exports and exports[leaf].parent.parent==p:
                f=exports[leaf]
                self.send_response(200)
                self.send_header('Content-Type','video/mp4')
                self.send_header('Content-Disposition','attachment; filename="'+leaf+'"')
                self.send_header('Content-Length',str(f.stat().st_size))
                self.end_headers()
                with f.open('rb') as stream:
                    while data:=stream.read(262144):self.wfile.write(data)
                return
            if leaf=='review.webm':
                size=(p/leaf).stat().st_size
                r=self.headers.get('Range')
                a,b=0,size-1
                if r:
                    match=re.fullmatch(r'bytes=(\d+)-(\d*)',r)
                    if not match:return self.send(b'',status=416)
                    a=int(match[1]);b=min(b,int(match[2] or b))
                    if a>b:return self.send(b'',status=416)
                self.send_response(206 if r else 200)
                self.send_header('Content-Type','video/webm')
                self.send_header('Accept-Ranges','bytes')
                if r:self.send_header('Content-Range',f'bytes {a}-{b}/{size}')
                self.send_header('Content-Length',str(b-a+1));self.end_headers()
                with (p/leaf).open('rb') as f:
                    f.seek(a)
                    while a<=b:
                        buf=f.read(min(b-a+1,65536))
                        if not buf:break
                        self.wfile.write(buf);a+=len(buf)
                return
        except (BrokenPipeError,ConnectionResetError):return
        except (OSError,ValueError):pass
        self.send(b'{}',status=404)
    def do_POST(self):
        if not mutex.acquire(False):return self.send(b'{"error":"Render in progress"}',status=409)
        try:
            p,leaf=self.route()
            if self.headers.get('Origin')!='http://'+address or self.headers.get('Content-Type')!='application/json':raise ValueError('Bad origin')
            size=int(self.headers['Content-Length'])
            if not 0<size<=2048:raise ValueError('Invalid request')
            values=json.loads(self.rfile.read(size))
            if leaf=='export':
                from render import export
                if values not in (dict(choice='A'),dict(choice='B')):raise ValueError('Choose A or B')
                dest=export(p,values['choice'])
                key='LensLab-'+values['choice']+'-'+dest.parent.name+'.mp4'
                exports[key]=dest
                return self.send(json.dumps(dict(file=key)).encode())
            if leaf=='open':new=render(choose(),None,{})
            elif leaf=='render':
                controls=validate(values);inputs=read(p/'input.json');d=read(p/'trace.json')
                src=Path(inputs['video']);m=Path(inputs['matte']) if inputs['matte'] else None
                if sha(src)!=d['source'] or (m and sha(m)!=d['matte']):raise ValueError('Source changed')
                new=render(src,m,controls)
            else:raise ValueError('Unknown action')
            self.send(json.dumps(dict(case=new.name)).encode())
        except Exception as e:self.send(json.dumps(dict(error=str(e))).encode(),status=400)
        finally:mutex.release()
if __name__=='__main__':
    if sys.argv[1:]==["--demo"]:
        from demo import build
        start=build();allowed.add(start.name)
    elif len(sys.argv)==2 and Path(sys.argv[1]).is_file():
        start=render(Path(sys.argv[1]).resolve(),None,{})
    elif len(sys.argv)==2:
        start=case_dir(sys.argv[1])
        if read(start/'trace.json')['studio']!=LOCKS:sys.exit('Restart with current studio settings')
        allowed.add(start.name)
    else:start=render(choose(),None,{})
    server=ThreadingHTTPServer(('127.0.0.1',0),Studio)
    address='127.0.0.1:'+str(server.server_port)
    url=f'http://{address}/{token}/{start.name}/index.html'
    print(url,flush=True)
    if not os.getenv('HEADLESS'):webbrowser.open(url)
    server.serve_forever()
