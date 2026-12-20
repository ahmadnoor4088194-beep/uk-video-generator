"""Resume the approved Great Smog batch from prepared narration and reviewed assets."""
import json,shutil,subprocess,sys,threading,hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fish_audio import ROOT,probe
from render import render,validate_timeline,mix_audio,run
from qc import inspect
BATCH=ROOT/'17_PROJECT_DATA/batch-great-smog.json'
ASSETS='05_GENERATED_IMAGES/GREAT_SMOG_1952/'
TOPICS={
1:['street bus pedestrian','coal home roofs','inversion roofs factory','factory street roofs','pedestrian street bus','bus pedestrian street','ward home roofs','street parliament roofs','roofs coal factory','parliament coal home','parliament factory roofs','roofs home parliament'],
2:['street pedestrian roofs','factory street roofs','coal factory roofs','home coal roofs','inversion roofs factory','pedestrian bus street','street ward factory','ward home roofs','roofs factory coal','parliament coal roofs','home street pedestrian','roofs street parliament'],
3:['home coal roofs','pedestrian home bus','coal home factory','inversion factory roofs','pedestrian street bus','bus street pedestrian','ward home roofs','home coal factory','street roofs ward','parliament coal home','parliament factory roofs','home roofs parliament']}
SHORT_TOPICS={
'SMOG-C01-S01':['street','coal','inversion','roofs','factory','inversion','street','coal','home','factory','roofs'],
'SMOG-C01-S02':['pedestrian','street','pedestrian','bus','street','roofs','factory','bus','ward','street','roofs'],
'SMOG-C01-S03':['street','roofs','factory','home','coal','parliament','roofs','coal','parliament','home','parliament'],
'SMOG-C02-S01':['street','roofs','factory','coal','street','factory','inversion','roofs','street','coal','roofs'],
'SMOG-C02-S02':['ward','home','ward','roofs','ward','street','roofs','home','ward','street','home'],
'SMOG-C02-S03':['street','roofs','coal','home','inversion','factory','street','ward','roofs','street','factory'],
'SMOG-C03-S01':['coal','home','roofs','factory','inversion','roofs','home','coal','factory','home','roofs'],
'SMOG-C03-S02':['pedestrian','street','bus','pedestrian','bus','street','home','pedestrian','street','bus','roofs'],
'SMOG-C03-S03':['street','roofs','ward','home','ward','parliament','roofs','home','pedestrian','coal','parliament']}
def visual_signature(path):
    p=json.loads(path.read_text());h=hashlib.sha256(path.read_bytes())
    files=[ROOT/'tools/render.py',ROOT/'17_PROJECT_DATA/settings.json',*sorted((ROOT/'11_TEMPLATES/fonts').glob('*.ttf'))]
    files.extend(ROOT/name for name in sorted({s['image'] for s in p['scenes']}))
    for f in files:h.update(f.read_bytes())
    return h.hexdigest()
def render_prepared(path):
    p=json.loads(path.read_text());video=ROOT/'work'/f"visual-{p['id']}.mp4";stamp=video.with_suffix('.reuse.json')
    if not stamp.exists():return render(path)
    record=json.loads(stamp.read_text())
    if record['signature']!=visual_signature(path) or not video.exists():return render(path)
    if record['video_sha256']!=hashlib.file_digest(video.open('rb'),'sha256').hexdigest():return render(path)
    v=next(s for s in probe(video)['streams'] if s['codec_type']=='video')
    assert int(v['nb_frames'])==round(p['duration']*30) and v['avg_frame_rate']=='30/1'
    validate_timeline(p);print('REUSING VERIFIED VISUAL',p['id'],flush=True)
    mix=ROOT/'work'/f"mix-final-{p['id']}.wav";mix_audio(p,mix)
    output=ROOT/p['output'];output.parent.mkdir(parents=True,exist_ok=True)
    run(['ffmpeg','-v','error','-y','-i',str(video),'-i',str(mix),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-t',str(p['duration']),'-movflags','+faststart',str(output)])
    return output
def assign(j):
    path=ROOT/'17_PROJECT_DATA'/f"{j['id']}.timeline.json";p=json.loads(path.read_text())
    timing=json.loads((ROOT/'09_TIMESTAMPS'/f"{j['id']}.json").read_text())
    c=int(j['channel'][-1]);long=j['format']=='long'
    p.update(id=j['id'],output=j['output'],production_type='batch',heading=j['title'],opening_label='LONDON · DECEMBER 1952',historical_reviewed=True,visual_disclosure='AI HISTORICAL ILLUSTRATIONS')
    p['title_lines']={1:['THE CITY THAT','COULD NOT BREATHE'],2:['THE FOG LONDON','THOUGHT IT KNEW'],3:['WARMTH, WINTER','AND THE AIR BETWEEN US']}[c]
    p['montage_label']='A SHARED ATMOSPHERE'
    previous=None
    for n,s in enumerate(p['scenes']):
        mid=(s['start']+s['end'])/2
        sec=min(timing['sections'],key=lambda x:0 if x['start']<=mid<=x['end'] else min(abs(mid-x['start']),abs(mid-x['end'])))
        pool=TOPICS[c][sec['paragraph']-1].split() if long else [SHORT_TOPICS[j['id']][n%11]]
        if s['montage']:pool=['roofs','coal','factory','street','home','parliament']
        name=pool[n%len(pool)]
        if name==previous:name=next((x for x in pool if x!=previous),'roofs' if name!='roofs' else 'street')
        previous=name;s['image']=ASSETS+name+'.png'
        s['narration_reference']=s['narration_reference'] or sec['text']
        s['atmosphere']='none';s['transition']='dissolve'
        s['focus']={'parliament':[.68,.5],'home':[.52,.5],'ward':[.52,.5],'coal':[.46,.5],'pedestrian':[.43,.5]}.get(name,[.5,.5])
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
            output=render_prepared(path);report=inspect(output,j['format'],batch=True)
            for attempt in range(3):
                if report['checks']['loudness'] and report['checks']['true_peak']:break
                delta=max(-4,min(4,-15.3-float(report['loudness']['input_i'])))
                tmp=ROOT/'work'/f"{j['id']}-master.mp4"
                subprocess.run(['ffmpeg','-v','error','-y','-i',str(output),'-map','0:v','-map','0:a','-c:v','copy','-af',f'volume={delta}dB,alimiter=limit=0.79:attack=5:release=50:level=false:latency=true','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(tmp)],check=True)
                shutil.move(tmp,output);report=inspect(output,j['format'],batch=True)
            Path(str(output)+'.qc.json').write_text(json.dumps(report,indent=2))
            if not report['automated_pass']:raise RuntimeError('QC failed '+str(report['checks']))
            j.update(status='complete',duration=report['duration'],timeline=str(path.relative_to(ROOT)),script=f"03_SCRIPTS/GREAT_SMOG_1952/{j['id']}.txt")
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
