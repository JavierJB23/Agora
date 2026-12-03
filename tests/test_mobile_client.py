"""Exercise the exact JS served to the mobile browser, not a Python replica."""
import shutil, subprocess, unittest
from agora.mobile_session import MOBILE_JS

HARNESS = r'''
const assert=require('node:assert/strict'),vm=require('node:vm');
const source=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
async function scenario(end){
  const elements={},calls=[]; let now=100000,state='active',remaining=900;
  const el=id=>elements[id]||(elements[id]={textContent:'',hidden:id==='#terminal',disabled:false,files:[],dataset:{},addEventListener(){},removeAttribute(){}});
  const context={document:{querySelector:el,addEventListener(){},hidden:false},window:{addEventListener(){}},location:{pathname:'/test/'},Date:{now:()=>now},AbortController, setTimeout:()=>1,clearTimeout(){},setInterval(){},fetch:async(url,opts)=>{calls.push(url);assert.equal(opts.cache,'no-store');if(state==='network')throw Error('offline');return {ok:true,json:async()=>({state,remaining,token:state==='active'?'route':null,extensions:['.pdf'],label:'Soluciones guardadas',max_files:20})}}};
  vm.createContext(context);vm.runInContext(source,context);await new Promise(r=>setImmediate(r));
  assert.equal(el('#clock').textContent,'15:00');assert.equal(el('#send').disabled,false);
  now+=2000;vm.runInContext('render()',context);assert.equal(el('#clock').textContent,'14:58');
  state=end;remaining=0;await vm.runInContext('status()',context);
  assert.notEqual(calls[0],calls[1]);assert.equal(el('#send').disabled,true);
  if(end==='network'){
    assert.equal(el('#clock').textContent,'—:—');assert.match(el('#destination').textContent,/interrumpida/);
    now+=10000;vm.runInContext('render()',context);assert.equal(el('#clock').textContent,'—:—');
    state='disconnected';await vm.runInContext('status()',context);assert.match(el('#terminal').textContent,/desconectado/);
  }else assert.match(el('#terminal').textContent,end==='expired'?/Tiempo agotado/:/desconectado/);
  assert.equal(el('#controls').hidden,true);assert.equal(el('#terminal').hidden,false);assert.equal(el('#clock').textContent,'0:00');
}
(async()=>{for(const state of ['disconnected','expired','network'])await scenario(state)})().catch(e=>{console.error(e);process.exit(1)});
'''

@unittest.skipUnless(shutil.which('node'),'Node no disponible para la prueba JS')
class MobileClientTests(unittest.TestCase):
    def test_disconnect_expiry_and_network_loss(self):
        import json
        p=subprocess.run(['node','-e',HARNESS],input=json.dumps(MOBILE_JS),text=True,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr)
