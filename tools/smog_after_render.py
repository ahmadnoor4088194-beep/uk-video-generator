"""Finish packaging and repeatable review once the render batch exits successfully."""
import json,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
while True:
 b=json.loads((root/'17_PROJECT_DATA/batch-great-smog.json').read_text())
 if b['completed']==12:break
 failures=[j for j in b['jobs'] if j['status']=='needs_attention']
 if failures:raise SystemExit('Render needs attention: '+','.join(j['id'] for j in failures))
 time.sleep(20)
for script in ['deliver_smog.py','review_smog_frames.py','check_smog_playback.py']:
 subprocess.run([sys.executable,str(root/'tools'/script)],cwd=root,check=True)
print('PACKAGING AND PLAYBACK CHECKS COMPLETE',flush=True)
