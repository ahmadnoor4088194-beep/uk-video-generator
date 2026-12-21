"""Resume the approved Great Smog batch from prepared narration and reviewed assets."""
import json,shutil,subprocess,sys,threading,hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fish_audio import ROOT,probe
from render import render,validate_timeline,mix_audio,run
from qc import inspect
BATCH=ROOT/'17_PROJECT_DATA/batch-the-blitz.json'
ASSETS='05_GENERATED_IMAGES/THE_BLITZ_1940/'
TOPICS={1:['blackout docklands firewatch','docklands blackout anderson','firewatch docklands blackout','blackout docklands firewatch','anderson tube blackout','firewatch blackout docklands','tube anderson blackout','docklands firewatch blackout','blackout tube anderson','firewatch docklands tube','anderson blackout firewatch','docklands blackout tube'],2:['blackout tube anderson','docklands blackout firewatch','tube anderson blackout','firewatch docklands blackout','blackout tube docklands','anderson tube blackout','docklands firewatch tube','blackout anderson tube','firewatch blackout docklands','tube docklands blackout','anderson firewatch tube','blackout docklands tube'],3:['anderson blackout tube','tube blackout anderson','firewatch docklands blackout','blackout anderson tube','docklands firewatch blackout','tube anderson blackout','blackout firewatch docklands','anderson tube blackout','docklands blackout firewatch','blackout anderson docklands','tube firewatch blackout','anderson docklands tube']}
SHORT_TOPICS={}
for c in range(1,4):
 for s in range(1,4):SHORT_TOPICS[f'BLITZ-C{c:02}-S{s:02}']=['blackout','tube','anderson','docklands','firewatch','blackout','tube','docklands','anderson','firewatch','blackout']
def assign(j):
    path=ROOT/'17_PROJECT_DATA'/f"{j['id']}.timeline.json";p=json.loads(path.read_text())
    timing=json.loads((ROOT/'09_TIMESTAMPS'/f"{j['id']}.json").read_text())
    c=int(j['channel'][-1]);long=j['format']=='long'
    p.update(id=j['id'],output=j['output'],production_type='batch',heading=j['title'],opening_label='LONDON · SEPTEMBER 1940',historical_reviewed=True,visual_disclosure='AI HISTORICAL ILLUSTRATIONS')
    p['title_lines']={1:['THE NIGHT WAR','CAME TO LONDON'],2:['WHAT A BLACKOUT','COULD HIDE'],3:['THE MORNING AFTER','THE SIREN']}[c]
    p['montage_label']='A CITY UNDER WARNING'
    previous=None
    for n,s in enumerate(p['scenes']):
        mid=(s['start']+s['end'])/2
        sec=min(timing['sections'],key=lambda x:0 if x['start']<=mid<=x['end'] else min(abs(mid-x['start']),abs(mid-x['end'])))
        pool=TOPICS[c][sec['paragraph']-1].split() if long else [SHORT_TOPICS[j['id']][n%11]]
        if s['montage']:pool=['docklands','tube','anderson','firewatch','blackout']
        name=pool[n%len(pool)]
        if name==previous:name=next((x for x in pool if x!=previous),'roofs' if name!='roofs' else 'street')
        if not (ROOT/(ASSETS+name+'.png')).is_file(): name='blackout'
        
        if name==previous:
            for alt in ['blackout','tube','anderson','docklands','firewatch']:
                if alt!=previous: name=alt; break
        previous=name;s['image']=ASSETS+name+'.png'
        s['narration_reference']=s['narration_reference'] or sec['text']
        s['atmosphere']='none';s['transition']='dissolve'
        s['focus']={'blackout':[.68,.5],'home':[.52,.5],'ward':[.52,.5],'coal':[.46,.5],'pedestrian':[.43,.5]}.get(name,[.5,.5])
        if name=='inversion':s.update(motion='pull',focus=[.5,.5])
    music=sorted((ROOT/'07_BACKGROUND_MUSIC/imported').glob('*.mp3'))
    p['music']=str(music[c-1].relative_to(ROOT))
    if long:p['music_sequence']=[str(m.relative_to(ROOT)) for m in music[:3]]
    wind=next((ROOT/'08_SOUND_EFFECTS/imported').glob('soundreality-wind-blowing*.mp3'))
    p['sfx']=[dict(path=str(wind.relative_to(ROOT)),start=0,gain_db=-27)]
    validate_timeline(p);path.write_text(json.dumps(p,indent=2));return path
def main():
    b=json.loads(BATCH.read_text())
    lock=threading.Lock()
    def save():
        with lock:
            b['completed']=sum(j['status']=='complete' for j in b['jobs'])
            temp=BATCH.with_suffix('.writing');temp.write_text(json.dumps(b,indent=2));temp.replace(BATCH)
    jobs=sorted(b['jobs'],key=lambda j:j['format']=='long')
    jobs=[j for j in jobs if j['status']!='complete' and (len(sys.argv)==1 or j['id'] in sys.argv[1:])]
    def produce(j):
        try:
            path=assign(j);j['status']='rendering';save();print('RENDERING',j['id'],flush=True)
            output=render(path);report=inspect(output,j['format'],batch=True)
            for attempt in range(5):
                if report['checks']['loudness'] and report['checks']['true_peak']:break
                delta=max(-4,min(4,-15.0-float(report['loudness']['input_i'])))
                tmp=ROOT/'work'/f"{j['id']}-master.mp4"
                subprocess.run(['ffmpeg','-v','error','-y','-i',str(output),'-map','0:v','-map','0:a','-c:v','copy','-af',f'volume={delta}dB,alimiter=limit=0.79:attack=5:release=50:level=false:latency=true','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(tmp)],check=True)
                shutil.move(tmp,output);report=inspect(output,j['format'],batch=True)
            Path(str(output)+'.qc.json').write_text(json.dumps(report,indent=2))
            if not report['automated_pass']:raise RuntimeError('QC failed '+str(report['checks']))
            j.pop('error',None)
            j.update(status='complete',duration=report['duration'],timeline=str(path.relative_to(ROOT)),script=f"03_SCRIPTS/THE_BLITZ_1940/{j['id']}.txt")
            save();print('COMPLETE',j['id'],report['duration'],flush=True)
            # Reproducible temporary media can be removed once the final passes QC.
            for tmp in [ROOT/'work'/f"visual-{j['id']}.mp4",ROOT/'work'/f"mix-final-{j['id']}.wav"]:tmp.unlink(missing_ok=True)
            (ROOT/'work'/f"visual-{j['id']}.reuse.json").unlink(missing_ok=True)
            shutil.rmtree(ROOT/'work'/j['id'],ignore_errors=True)
        except Exception as e:
            j.update(status='needs_attention',error=str(e));save();print('BLOCKED',j['id'],str(e),flush=True);raise
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(produce,jobs))
    print('BATCH',b['completed'],'/ 12',flush=True)
if __name__=='__main__':main()
