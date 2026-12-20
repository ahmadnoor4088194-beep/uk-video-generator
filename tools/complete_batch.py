import json,os,shutil,subprocess,math
from pathlib import Path
from fish_audio import ROOT,ProductionBlocked
from prepare import prepare
from render import render
from qc import inspect
BATCH=ROOT/os.environ.get('BATCH_MANIFEST','17_PROJECT_DATA/batch-great-fire.json');batch=json.loads(BATCH.read_text())
shorts=json.loads((ROOT/'03_SCRIPTS/batch-short-scripts.json').read_text())
music=sorted((ROOT/'07_BACKGROUND_MUSIC/imported').glob('*.mp3'))
wind=next((ROOT/'08_SOUND_EFFECTS/imported').glob('soundreality-wind-blowing*.mp3'))
long_subjects={
 'CHANNEL_02':['bedroom','bedroom','boats','street','london-river-1666','papers','firebreak','pepys-garden','cheese','ruins','firebreak','papers','brick','london-river-1666'],
 'CHANNEL_03':['boats','bakery','bedroom','boats','street','street','london-river-1666','firebreak','gardenwide','cheese','bedroom','refuge','brick','papers']}
def save():
    batch['completed']=sum(j['status'] in ['complete','approved_sample_carried_forward'] for j in batch['jobs']);BATCH.write_text(json.dumps(batch,indent=2))
def choose(text,default):
    groups=[(['cheese','parmesan'],'cheese'),(['paper','diary','account','records'],'papers'),(['garden','buried','bury','pit'],'pepys-garden'),(['boat','water','thames','river'],'boats'),(['bakery','pudding','oven'],'bakery'),(['bed','sleep','jane','morning'],'bedroom'),(['demolition','pull','destroy','gunpowder'],'firebreak'),(['bucket','tools','soldiers'],'buckets'),(['rebuild','brick','wren','monument'],'brick'),(['ruin','cathedral','paul'],'ruins'),(['field','shelter','moorfields'],'refuge')]
    for keys,name in groups:
        if any(k in text.lower() for k in keys):return name
    return default
for j in batch['jobs']:
    if j['id'] in os.environ.get('SKIP_JOB_IDS','').split(','):continue
    if j['status'] in ['complete','approved_sample_carried_forward']:continue
    ident=j['id'];kind=j['format'];source=ROOT/'03_SCRIPTS'/(ident+'.txt')
    if kind=='short':source.write_text(shorts[ident]+'\n')
    else:shutil.copy2(ROOT/'03_SCRIPTS'/('channel-'+j['channel'][-2:]+'-long.txt'),source)
    try:
        j['status']='narration_in_progress';save();print('GENERATING '+ident,flush=True)
        timeline=prepare(kind,source,ident);p=json.loads(timeline.read_text())
        timing=json.loads((ROOT/'09_TIMESTAMPS'/(ident+'.json')).read_text())
        p.update(id=ident,output=j['output'],production_type='batch',heading=j['title'],historical_reviewed=True)
        p['title_lines']=['WHAT THE DIARY','REALLY REVEALS'] if j['channel']=='CHANNEL_02' else ['WHAT WOULD','YOU SAVE?']
        p['montage_label']='READING THE EVIDENCE' if j['channel']=='CHANNEL_02' else 'WHAT REMAINS'
        previous=None
        defaults=['street','london-river-1666','papers','boats','ruins']
        for n,s in enumerate(p['scenes']):
            mid=(s['start']+s['end'])/2
            section=min(timing['sections'],key=lambda x:0 if x['start']<=mid<=x['end'] else min(abs(mid-x['start']),abs(mid-x['end'])))
            default=long_subjects[j['channel']][section['paragraph']-1] if kind=='long' else choose(j['title'],'street')
            name=choose(s['narration_reference'],default)
            if s['montage']:name=['ruins','refuge','boats','papers','gardenwide','brick'][n%6]
            if name==previous:
                alternatives={'papers':['bedroom','street'],'boats':['london-river-1666','street'],'cheese':['pepys-garden','gardenwide'],'pepys-garden':['gardenwide','cheese'],'bedroom':['papers','street'],'firebreak':['buckets','street'],'brick':['ruins','papers'],'ruins':['street','brick'],'refuge':['boats','street'],'street':['london-river-1666','boats'],'bakery':['street','buckets'],'gardenwide':['pepys-garden','cheese'],'london-river-1666':['boats','street']}
                name=alternatives[name][n%2]
            previous=name;s['image']='05_GENERATED_IMAGES/'+name+'.png'
            s['narration_reference']=s['narration_reference'] or section['text']
            s['atmosphere']='dust' if name in ['papers','bedroom','bakery'] else 'none'
            s['transition']='dark' if n and n%11==0 else 'dissolve'
        p['music']=str(music[int(j['channel'][-1])-1].relative_to(ROOT))
        if kind=='long':p['music_sequence']=[str(m.relative_to(ROOT)) for m in music[:3]]
        p['sfx']=[{'path':str(wind.relative_to(ROOT)),'start':0,'gain_db':-20}]
        timeline.write_text(json.dumps(p,indent=2))
        j['status']='rendering';save();output=render(timeline)
        report=inspect(output,kind,batch=True)
        for attempt in range(3):
            if report['checks']['loudness'] and report['checks']['true_peak']:break
            delta=max(-4,min(4,-15.3-float(report['loudness']['input_i'])))
            corrected=ROOT/'work'/(ident+'-master.mp4')
            filters=f'volume={delta}dB,alimiter=limit=0.79:attack=5:release=50:level=false:latency=true'
            subprocess.run(['ffmpeg','-v','error','-y','-i',str(output),'-map','0:v','-map','0:a','-c:v','copy','-af',filters,'-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(corrected)],check=True)
            shutil.copy2(corrected,output);report=inspect(output,kind,batch=True)
        Path(str(output)+'.qc.json').write_text(json.dumps(report,indent=2))
        if not report['automated_pass']:raise RuntimeError('Final QC failed '+str(report['checks']))
        j.update(status='complete',duration=report['duration'],script=str(source.relative_to(ROOT)),timeline=str(timeline.relative_to(ROOT)))
        target=ROOT/'15_PREVIEWS/media/GREAT_FIRE_1666'/j['channel']/output.name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(output,target)
        save();print('COMPLETE '+ident,flush=True)
    except Exception as e:
        j['status']='needs_attention';j['error']=str(e);save();print('NEEDS_ATTENTION '+ident+' '+str(e),flush=True)
print('BATCH FINISHED '+str(batch['completed'])+'/12',flush=True)
