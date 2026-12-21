"""Assemble the final delivery once all twelve original MP4s pass QC."""
import json,time,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];path=ROOT/'17_PROJECT_DATA/batch-great-stink.json'
while True:
 b=json.loads(path.read_text());good=[]
 for j in b['jobs']:
  q=ROOT/(j['output']+'.qc.json')
  try:report=json.loads(q.read_text());passed=report['automated_pass']
  except (FileNotFoundError,ValueError,KeyError):passed=False
  if passed:good.append((j,report))
 if len(good)==12:break
 time.sleep(15)
for j,r in good:
 j.update(status='complete',duration=r['duration'],timeline=f"17_PROJECT_DATA/{j['id']}.timeline.json",script=f"03_SCRIPTS/GREAT_STINK_1858/{j['id']}.txt");j.pop('error',None)
b['completed']=12;path.write_text(json.dumps(b,indent=2))
for name in ['deliver_stink.py','review_stink_frames.py','check_stink_playback.py']:
 subprocess.run([sys.executable,str(ROOT/'tools'/name)],cwd=ROOT,check=True)
print('BLITZ DELIVERY CHECKED',flush=True)
