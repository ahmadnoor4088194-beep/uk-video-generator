"""Capture sampled frames and inspect both actual encoded exports."""
import json,subprocess
from pathlib import Path
from fish_audio import ROOT
from qc import inspect
for kind,name in [('short','Sample_Short.mp4'),('long','Sample_Long.mp4')]:
    p=ROOT/'16_FINAL_EXPORTS/SAMPLES'/name
    report=inspect(p,kind)
    Path(str(p)+'.qc.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'sample':kind,'checks':report['checks'],'loudness':report['loudness'].get('input_i'),'peak':report['loudness'].get('input_tp')}),flush=True)
    if not report['automated_pass']:raise SystemExit(2)
    times=[2,10,19,33,45] if kind=='short' else [2,45,90,145,190,235,245,251,280,299]
    for t in times:
        target=ROOT/'work'/f'{kind}-frame-{t:03}.jpg'
        subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',str(p),'-frames:v','1',str(target)],check=True)
print('Both files passed technical checks; sampled frames captured.',flush=True)
