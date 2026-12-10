"""Compare click-to-feedback and final-frame interval at 6x CPU slowdown."""
import json, sys
from playwright.sync_api import sync_playwright, expect
from test_adult_r10_browser import AdultHarness
from test_adult_visual_browser import launch

PROBE='''()=>{
 window.probe=null;
 document.addEventListener('click',e=>{
  if(!e.target.closest('.board .pit'))return;
  const start=performance.now(),board=document.querySelector('.board');let feedback=null,feedbackFrame=null,finish=null,last=null,frames=[];
  const obs=new MutationObserver(()=>{
    const b=document.querySelector('.board');if(feedback===null&&b?.classList.contains('sowing'))feedback=performance.now();
    if(feedback!==null&&!b?.classList.contains('sowing')&&finish===null)finish=performance.now();
  });obs.observe(document.querySelector('#page'),{subtree:true,childList:true,attributes:true,attributeFilter:['class']});
  const tick=()=>{const now=performance.now();if(last!==null)frames.push(now-last);
   if(feedback!==null&&feedbackFrame===null)feedbackFrame=now;
   if(finish!==null){obs.disconnect();window.probe={feedback:feedback-start,feedbackFrame:feedbackFrame-start,finish:finish-start,endGap:last===null?null:now-last,maxGap:Math.max(...frames),frames,identity:board===document.querySelector('.board')};return}
   last=now;requestAnimationFrame(tick);
  };requestAnimationFrame(tick);
 },true);
}'''

def main():
 h=AdultHarness('--bridge' in sys.argv)
 try:
  with sync_playwright() as pw:
   b=launch(pw);p=b.new_page(viewport={'width':412,'height':839},has_touch=True,is_mobile=True,device_scale_factor=1)
   if '--bridge' in sys.argv:
    p.evaluate("""()=>{const store=new Map();Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)}})}""")
   h.boot(p,'play');expect(p.locator('.board .pit:enabled')).to_have_count(6);expect(p.locator('#coverage')).not_to_have_text('表を確認中…');p.evaluate(PROBE);cdp=p.context.new_cdp_session(p);cdp.send('Emulation.setCPUThrottlingRate',{'rate':6});
   for trial in range(5):
    p.get_by_role('button',name='新規対局開始',exact=True).click();p.evaluate('scrollTo(0,0)');p.wait_for_timeout(450)
    p.locator('.board [data-slot="2"]').tap();p.wait_for_function('window.probe!==null',timeout=15000)
    print(json.dumps({'trial':trial+1,**p.evaluate('window.probe')}),flush=True);p.evaluate('window.probe=null')
   b.close()
 finally:h.close()
if __name__=='__main__':main()
