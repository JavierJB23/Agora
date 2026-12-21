"""One short-lived LAN session. Each batch is bound to the visible import destination."""
import json, queue, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
from .transfer import PAGE
from .answer_import import MAX_BYTES

MOBILE_JS = r'''const f=document.querySelector('#file'),b=document.querySelector('#send'),s=document.querySelector('#status'),p=document.querySelector('#progress'),dest=document.querySelector('#destination'),clock=document.querySelector('#clock');
const pickers=[f];let chosen=[];
let target=null,selectedFor=null,sending=false,expires=0,limit=20,sequence=0,ended=false,offline=true,polling=false,lastOK=0;
const controls=document.querySelector('#controls'),terminal=document.querySelector('#terminal');
pickers.forEach(input=>{input.addEventListener('click',()=>{input.dataset.route=target||'';});input.addEventListener('change',()=>{if(!input.files.length)return;chosen=Array.from(input.files);selectedFor=input.dataset.route||null;pickers.forEach(other=>{if(other!==input)other.value=''});document.querySelector('#filename').textContent=chosen.map(v=>v.name).join(', ');s.textContent=chosen.length>limit?'Has seleccionado '+chosen.length+' archivos. El máximo por envío es '+limit+'. No se ha enviado ninguno.':'';});});
function clearSelection(){chosen=[];pickers.forEach(v=>v.value='');document.querySelector('#filename').textContent='Ningún archivo seleccionado';}
function finish(message){ended=true;target=null;expires=0;clock.textContent='0:00';controls.hidden=true;terminal.textContent=message;terminal.hidden=false;b.disabled=true;pickers.forEach(v=>v.disabled=true);}
function render(){if(ended)return;let left=Math.max(0,Math.ceil((expires-Date.now())/1000));if(!lastOK||Date.now()-lastOK>5000)offline=true;if(offline){clock.textContent='—:—';dest.textContent='Conexión interrumpida o finalizada. Comprobando…';}else if(expires&&!left){finish('Tiempo agotado. Genera un nuevo QR en Ágora.');return}else{clock.textContent=expires?Math.floor(left/60)+':'+String(left%60).padStart(2,'0'):'—:—';}b.disabled=sending||offline||!target||!left;pickers.forEach(v=>v.disabled=sending||offline||!target||!left);}
async function status(){if(ended||polling)return;polling=true;const seq=++sequence;const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),3500);try{const r=await fetch(location.pathname+'status?t='+Date.now()+'&n='+seq,{cache:'no-store',signal:controller.signal});if(!r.ok)throw Error();const v=await r.json();if(ended||seq!==sequence)return;if(v.state==='disconnected'){finish('Móvil desconectado desde Ágora. Genera un nuevo QR para volver a conectar.');return}if(v.state==='expired'){finish('Tiempo agotado. Genera un nuevo QR en Ágora.');return}offline=false;lastOK=Date.now();expires=Date.now()+v.remaining*1000;target=v.token;limit=v.max_files;dest.textContent=v.label;const imageOK=v.extensions.some(e=>['.jpg','.jpeg','.png','.webp'].includes(e));if(imageOK){f.removeAttribute('accept')}else{f.accept=v.extensions.join(',')}f.multiple=limit>1;render();}catch(e){if(ended||seq!==sequence)return;offline=true;target=null;dest.textContent='Conexión interrumpida';render();}finally{clearTimeout(timeout);polling=false;}}
b.onclick=()=>{const files=chosen,token=target;if(ended||!token||sending)return;if(files.length&&selectedFor!==token){clearSelection();s.textContent='El destino ha cambiado. Selecciona de nuevo los archivos.';return}if(files.length>limit){s.textContent='Has seleccionado '+files.length+' archivos. El máximo por envío es '+limit+'. No se ha enviado ninguno.';return}if(!files.length){s.textContent='Selecciona al menos un archivo.';return}if(files.reduce((n,v)=>n+v.size,0)>104857600||files.some(v=>!v.size)){s.textContent='Máximo 100 MB por envío.';return}sending=true;render();p.value=0;s.textContent='Enviando…';const x=new XMLHttpRequest();x.open('POST',location.pathname+'batch');x.setRequestHeader('X-Destination',token);x.setRequestHeader('X-Files',encodeURIComponent(JSON.stringify(files.map(v=>[v.name,v.size]))));x.upload.onprogress=e=>{if(e.lengthComputable)p.value=e.loaded/e.total*100};x.onload=()=>{sending=false;s.textContent=x.status===200?'Archivos recibidos':(x.responseText||'No se pudo enviar.');if(x.status===200){clearSelection();p.value=100}status();render()};x.onerror=()=>{sending=false;s.textContent='Conexión interrumpida. Comprueba el Wi-Fi.';status();render()};x.send(new Blob(files));};
render();status();setInterval(status,1000);setInterval(render,250);document.addEventListener('visibilitychange',()=>{if(!document.hidden){render();status();}});window.addEventListener('pageshow',()=>{render();status();});window.addEventListener('focus',()=>{render();status();});'''

def mobile_page():
    page=PAGE.split('<script>')[0].replace('</style>','#clock{font-size:48px;font-weight:700;font-variant-numeric:tabular-nums;display:block;text-align:center;margin:8px 0 16px}#terminal{font-size:25px;font-weight:650;text-align:center;padding:28px 0}#destination{display:block;text-align:center;font-size:15px}button:disabled,.pick:has(input:disabled){opacity:.45}[hidden]{display:none!important}</style>')
    page=page.replace('<p>Enviar documento al ordenador</p>','<section id="controls"><span id="clock">—:—</span><strong id="destination"></strong>').replace('id="file" type="file" accept=".pdf,.docx"','id="file" type="file" multiple').replace('Enviar documento','Enviar archivos').replace('</main>','</section><p id="terminal" role="status" hidden></p></main>')
    page=page.replace(" onchange=\"document.getElementById('filename').textContent=Array.from(this.files).map(f=>f.name).join(', ')||'Ningún archivo seleccionado'\"",'')
    return page+'<script>'+MOBILE_JS+'</script></html>'

class MobileSession:
    def __init__(self,host='0.0.0.0',duration=900):
        self.token=secrets.token_urlsafe(24); self.duration=duration; self.deadline=None; self.wait_deadline=time.monotonic()+900
        self.lock=threading.Lock(); self.closed=threading.Event(); self.items=queue.Queue(maxsize=1)
        self.route=None; self.receiving=False; self.end_state=None; self.stop_lock=threading.Lock(); self.stopped=False; owner=self
        class Handler(BaseHTTPRequestHandler):
            def setup(self): super().setup(); self.connection.settimeout(30)
            def log_message(self,*args): pass
            def reply(self,code,body,kind='text/plain; charset=utf-8'):
                data=body.encode(); self.send_response(code); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store, no-cache, must-revalidate, max-age=0'); self.send_header('Pragma','no-cache'); self.send_header('Expires','0'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.end_headers(); self.wfile.write(data)
            def do_GET(self):
                path=urlsplit(self.path).path
                if path==f'/{owner.token}/': self.reply(200,mobile_page(),'text/html; charset=utf-8'); return
                if path!=f'/{owner.token}/status': self.reply(404,'No disponible'); return
                owner.connect(); self.reply(200,json.dumps(owner.status()),'application/json; charset=utf-8')
            def do_POST(self):
                if self.path!=f'/{owner.token}/batch': self.reply(404,'No disponible'); return
                if owner.remaining()<=0: self.reply(410,'Móvil desconectado' if owner.end_state=='disconnected' else 'Tiempo agotado'); return
                with owner.lock:
                    route=owner.route if owner.deadline is not None else None
                    if not route or route[0]!=self.headers.get('X-Destination') or owner.receiving or owner.items.full(): self.reply(409,'El destino ha cambiado o Ágora está ocupado. Comprueba la pantalla y vuelve a enviar.'); return
                    owner.receiving=True
                try:
                    response=self.receive_batch(route)
                finally:
                    # Release the receiver BEFORE publishing the HTTP response.
                    # The next status/upload can arrive immediately after the client
                    # reads it; releasing in a finally after reply caused a race.
                    with owner.lock: owner.receiving=False
                if response is not None: self.reply(*response)
            def receive_batch(self,route):
                try:
                    size=int(self.headers.get('Content-Length','0')); files=json.loads(unquote(self.headers.get('X-Files','')))
                    if isinstance(files,list) and len(files)>route[3]: return 413,f'Máximo {route[3]} archivos por envío. No se ha importado ninguno.'
                    if not isinstance(files,list) or not 1<=len(files)<=route[3] or not 0<size<=MAX_BYTES: raise ValueError()
                    clean=[]
                    for name,n in files:
                        name=name.replace(chr(92),'/').split('/')[-1]
                        if not name or len(name)>255 or Path(name).suffix.lower() not in route[2] or type(n)!=int or n<=0: raise ValueError()
                        clean.append((name,n))
                    if sum(n for _,n in clean)!=size: raise ValueError()
                except (ValueError,TypeError,AttributeError): return 400,'Archivos no válidos para el destino seleccionado.'
                items=[]
                try:
                    for name,n in clean:
                        data=self.rfile.read(n)
                        if len(data)!=n: return 400,'Transferencia incompleta.'
                        items.append((name,data))
                except OSError: return None
                with owner.lock:
                    if owner.remaining()<=0: return 410,'Móvil desconectado' if owner.end_state=='disconnected' else 'Tiempo agotado'
                    if owner.route!=route: return 409,'El destino cambió durante el envío. Vuelve a enviar desde la pantalla correcta.'
                    owner.items.put_nowait((route[0],items))
                return 200,'Recibido'
        self.server=ThreadingHTTPServer((host,0),Handler); self.server.daemon_threads=True
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.1},daemon=True); self.thread.start()
    def connect(self):
        with self.lock:
            if self.deadline is None and not self.closed.is_set() and time.monotonic()<self.wait_deadline:
                self.deadline=time.monotonic()+self.duration
    @property
    def connected(self): return self.deadline is not None and not self.closed.is_set()
    def remaining(self):
        if self.closed.is_set(): return 0
        if self.deadline is None: return self.duration if time.monotonic()<self.wait_deadline else 0
        return max(0,self.deadline-time.monotonic())
    def status(self):
        with self.lock:
            r=self.route; left=self.remaining(); ready=bool(self.connected and r and left>0 and not self.receiving and self.items.empty())
            state=self.end_state or ('expired' if not left else 'active' if self.connected else 'waiting')
            return dict(token=r[0] if ready else None,label=r[1] if ready else ('Procesando archivos…' if self.receiving or not self.items.empty() else 'Sin destino activo' if left else ''),extensions=list(r[2]) if r else [],max_files=r[3] if r else 1,remaining=left,state=state)
    def set_route(self,route):
        with self.lock: self.route=route
    def url(self,address): return f'http://{address}:{self.server.server_port}/{self.token}/'
    def retire(self,reason='disconnected'):
        # Status-only grace period: no uploads accepted after disconnect.
        with self.lock:
            if self.closed.is_set(): return
            self.end_state=reason; self.closed.set(); self.route=None
            while not self.items.empty():
                try: self.items.get_nowait()
                except queue.Empty: break
        timer=threading.Timer(60,self.close); timer.daemon=True; timer.start()
    def close(self):
        with self.stop_lock:
            if self.stopped: return
            self.stopped=True; self.closed.set()
            self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=1)
