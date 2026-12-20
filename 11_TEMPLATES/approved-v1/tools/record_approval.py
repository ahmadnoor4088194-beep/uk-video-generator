"""Record explicit user approval and preserve the approved production assets."""
import hashlib,json,shutil
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
stamp=datetime.now(timezone.utc).isoformat()
approved=ROOT/'11_TEMPLATES/approved-v1'
approved.mkdir(exist_ok=True)
settings=ROOT/'17_PROJECT_DATA/settings.json'
config=json.loads(settings.read_text())
config['approval']={'samples_approved':True,'batch_allowed':True,'user_message':'approved','recorded_at':stamp,'standard_version':'approved-v1'}
settings.write_text(json.dumps(config,indent=2))
files=[settings,ROOT/'requirements.txt']
for folder in ['tools','11_TEMPLATES/fonts','03_SCRIPTS','09_TIMESTAMPS']:
    files.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
files.extend((ROOT/'17_PROJECT_DATA').glob('sample-*.timeline.json'))
manifest={'version':'approved-v1','approval':config['approval'],'files':[],'approved_films':[],'mastering':{'short':'Post-mix +1.2 dB with 0.79 limiter ceiling, attack 5 ms, release 50 ms, latency compensation','long':'Post-mix +1.4 dB with 0.76 limiter ceiling, then +0.65 dB; attack 5 ms, release 50 ms, latency compensation','delivery_check':'Measure encoded AAC loudness and true peak; -14 to -16 LUFS and below -1 dBTP'}}
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
for source in files:
    relative=source.relative_to(ROOT);target=approved/relative;target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source,target);manifest['files'].append({'path':str(relative),'sha256':digest(source)})
for p in (ROOT/'16_FINAL_EXPORTS/SAMPLES').glob('*.mp4'):
    manifest['approved_films'].append({'path':str(p.relative_to(ROOT)),'sha256':digest(p)})
(approved/'manifest.json').write_text(json.dumps(manifest,indent=2))
channels=[
 ('CHANNEL_01','Cinematic British History',['Four Days That Changed London','The Bakery Where It Began','Why Londoners Pulled Down Homes','Rebuilding a Burnt City']),
 ('CHANNEL_02','Historical Mysteries and Untold Stories',['What the Diary Really Reveals','He Saw the Fire and Went Back to Bed','The Fire Seen from the Thames','Which Saint Paul’s Burned?']),
 ('CHANNEL_03','Emotional Human Stories from History',['What Would You Save?','The Cheese Beneath the Fire','A Home Carried onto a Boat','Life Beyond the Burning City'])]
jobs=[]
for channel,perspective,titles in channels:
    out=ROOT/'16_FINAL_EXPORTS/GREAT_FIRE_1666'/channel;out.mkdir(parents=True,exist_ok=True)
    for i,title in enumerate(titles):
        name='Long_Video' if i==0 else f'Short_{i:02}'
        jobs.append({'id':channel+'_'+name,'channel':channel,'perspective':perspective,'title':title,'format':'long' if i==0 else 'short','status':'script_pending','output':str((out/(name+'.mp4')).relative_to(ROOT))})
for index,source in [(0,'Sample_Long.mp4'),(9,'Sample_Short.mp4')]:
    target=ROOT/jobs[index]['output'];shutil.copy2(ROOT/'16_FINAL_EXPORTS/SAMPLES'/source,target)
    jobs[index]['status']='approved_sample_carried_forward';jobs[index]['sha256']=digest(target)
batch={'story':'Great Fire of London, 1666','standard':'approved-v1','total':12,'long_videos':3,'shorts':9,'completed':2,'jobs':jobs,'channel_names':'Existing names were not present in supplied files; channel identifiers are retained.'}
(ROOT/'17_PROJECT_DATA/batch-great-fire.json').write_text(json.dumps(batch,indent=2))
status=json.loads((ROOT/'17_PROJECT_DATA/status.json').read_text());status.update(sample_approval='approved',batch_approved=True,batch_started=True,batch_completed=2,batch_total=12)
for p in [ROOT/'17_PROJECT_DATA/status.json',ROOT/'15_PREVIEWS/status.json']:p.write_text(json.dumps(status,indent=2))
page=ROOT/'15_PREVIEWS/index.html';html=page.read_text()
html=html.replace('Approval is pending. Please review the voice, pacing, imagery, captions and sound balance, then tell me whether to approve both samples or what to change. The 12-video batch has not started.','Both samples are approved. Their production standard is saved. The Great Fire batch contains three documentaries and nine distinct Shorts. Two approved sample films have been carried forward; ten films remain to be produced.')
page.write_text(html)
(ROOT/'17_PROJECT_DATA/RESUME.md').write_text('User explicitly approved both samples. Do not request sample approval again. Approved standard is frozen in 11_TEMPLATES/approved-v1. Continue batch-great-fire.json with ten remaining distinct films. Channel 1 documentary and Channel 3 Short 01 carry forward the approved samples. Do not count these twice or duplicate scripts between channels. Use the exact free Fish model and voice. Deliver 3 long films and 9 Shorts in total. No publication has been authorised.\n')
print(json.dumps({'approval_saved':True,'frozen_files':len(manifest['files']),'batch_jobs':len(jobs),'completed_from_approved_samples':2,'remaining':10}))
