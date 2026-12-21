"""Exercise each delivered MP4 in Chromium, including seeking and playback."""
import json,argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
results=[]
parser=argparse.ArgumentParser();parser.add_argument('--expected-videos',type=int,default=12);args=parser.parse_args()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.goto('http://127.0.0.1:3000/great-stink.html',wait_until='domcontentloaded')
    assert page.locator('video').count()==args.expected_videos
    for index in range(args.expected_videos):
        result=page.evaluate('''async i => {
          const v=document.querySelectorAll('video')[i];v.muted=true;v.preload='auto';v.load();
          const wait=(name)=>new Promise((resolve,reject)=>{let timer=setTimeout(()=>reject(new Error(name+' timeout')),60000);v.addEventListener(name,()=>{clearTimeout(timer);resolve()}, {once:true});v.addEventListener('error',()=>reject(new Error('media error')),{once:true})});
          if(v.readyState<1)await wait('loadedmetadata');
          const duration=v.duration;v.currentTime=duration*.6;await wait('seeked');
          await v.play();const start=v.currentTime;await new Promise(r=>setTimeout(r,1200));
          const advanced=v.currentTime-start;v.pause();
          const result={src:v.getAttribute('src'),duration,width:v.videoWidth,height:v.videoHeight,advanced,error:v.error?.message||null};
          // Release each tested decoder before loading the next full-HD film.
          v.preload='none';v.removeAttribute('src');v.load();v.setAttribute('src',result.src);
          return result;
        }''',index)
        assert result['advanced']>.2 and not result['error'],result
        results.append(result);print(json.dumps(result),flush=True)
    for width in [390,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal overflow'
        page.screenshot(path=str(ROOT/'work'/f'stink-review-{width}.png'),full_page=True)
    browser.close()
(ROOT/'17_PROJECT_DATA/stink-playback-check.json').write_text(json.dumps(results,indent=2))
