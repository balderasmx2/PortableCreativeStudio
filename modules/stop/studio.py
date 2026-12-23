import shlex
import os,secrets,subprocess,threading,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from cadence import ROOT,load,sys,re,json,sample,register,case

def get_case(args):
    if not args or args==['--demo']:return sample()
    return register(args[0]) if os.path.isfile(args[0]) else case(args[0])

class Desk(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def route(self):
        if self.headers.get('Host')!=host or not self.path.startswith(prefix):return None
        return self.path[len(prefix):].split('?')[0]
    def reply(self,data,kind='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers();self.wfile.write(data)
    def do_POST(self):
        global current
        if self.route() !='single' or self.headers.get('Origin')!='http://'+host:return self.send_error(403)
        if not choosing.acquire(False):return self.send_error(409)
        try:
            paths=[]
            for title in ['Choose a single shot for animation']:
                p=subprocess.run(['zenity','--file-selection','--title='+title],stdout=subprocess.PIPE,text=True)
                if p.returncode:return self.reply(b'{}')
                paths.append(p.stdout.rstrip('\n'))
            current=register(paths[0])
            self.reply(b'{}')
        except Exception as e:self.reply(json.dumps(dict(error=str(e))).encode())
        finally:choosing.release()
    def do_GET(self):
        try:self.serve()
        except (BrokenPipeError,ConnectionResetError):pass
    def serve(self):
        key=self.route();d=current
        if key=='':return self.reply((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        s=load(d/'state.json')
        if key=='state':
            s['prompt']=f"Use Perplexity Portable Computer Local offline on the GB10 for this Portable StopMotion case. Run {shlex.quote(str(ROOT/'go'))} {d.name} and follow the brief. Check timing and cuts, choose whether to render the requested exposure timing, inspect the results and record one English review. No uploads or clearance."
            return self.reply(json.dumps(s).encode())
        if key=='0.jpg':
            f=d/key
            if not f.exists():
                data=subprocess.run(['ffmpeg','-v','error','-i',load(d/'input.json'),'-frames:v','1','-vf','scale=800:-2','-f','image2pipe','-vcodec','mjpeg','-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL).stdout
                if not data:return self.send_error(404)
                f.write_bytes(data)
            return self.reply(f.read_bytes(),'image/jpeg')
        kinds={'preview.webm':'video/webm','timed.mov':'video/quicktime','exposure.csv':'text/csv','compare.mp4':'video/mp4','cuts.csv':'text/csv','compare.webm':'video/webm'}
        version=''
        if key in ('compare.mp4','cuts.csv','compare.webm') and 'info' in s:
            file=d/key
        elif key and re.fullmatch('pass-[a-z0-9_-]{8}/(preview[.]webm|timed[.]mov|exposure[.]csv)',key):
            version,key=key.split('/')
            if version not in [x['version'] for x in s['versions']]:return self.send_error(404)
            file=d/version/key
        else:return self.send_error(404)
        if not file.is_file():return self.send_error(404)
        n=file.stat().st_size;start,end=0,n-1
        r=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
        if r:start,end=int(r[1]),min(int(r[2] or end),end)
        if start>end:return self.send_error(416)
        self.send_response(206 if r else 200)
        if r:self.send_header('Content-Range',f'bytes {start}-{end}/{n}')
        self.send_header('Content-Type',kinds[key])
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Length',str(end-start+1))
        self.send_header('Cache-Control','no-store')
        if not key.endswith('.webm') and key!='overlay.mp4':self.send_header('Content-Disposition','attachment; filename="'+d.name+'-'+version+'-'+key+'"')
        self.end_headers()
        with file.open('rb') as f:
            f.seek(start)
            while start<=end:
                b=f.read(min(1024*512,end-start+1))
                if not b:break
                start+=len(b);self.wfile.write(b)

if __name__=='__main__':
    current=get_case(sys.argv[1:]);choosing=threading.Lock()
    server=ThreadingHTTPServer(('127.0.0.1',0),Desk)
    host='127.0.0.1:'+str(server.server_port);prefix='/'+secrets.token_hex(16)+'/'
    url='http://'+host+prefix
    print(url,flush=True)
    if not os.getenv('HEADLESS'):webbrowser.open(url)
    server.serve_forever()
