"""Finish the two independent render queues, then package and verify delivery."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
manifest=ROOT/'17_PROJECT_DATA/batch-great-fire.json'
allowed={'complete','approved_sample_carried_forward'}
while True:
    main=json.loads(manifest.read_text())
    independent=json.loads((ROOT/'work/batch-c2.json').read_text())['jobs'][0]
    if independent['status']=='complete' and all(j['status'] in allowed for j in main['jobs'] if j['id']!=independent['id']):break
    time.sleep(10)
main['jobs']=[independent if j['id']==independent['id'] else j for j in main['jobs']]
main['completed']=sum(j['status'] in allowed for j in main['jobs'])
manifest.write_text(json.dumps(main,indent=2))
for script in ['deliver_batch.py','review_batch_frames.py','check_batch_playback.py']:
    print('RUNNING '+script,flush=True)
    subprocess.run([sys.executable,str(ROOT/'tools'/script)],cwd=ROOT,check=True)
print('DELIVERY AND PLAYBACK CHECKS COMPLETE',flush=True)
