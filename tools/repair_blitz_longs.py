"""Reassemble cached speech and insert a montage at the final paragraph boundary."""
import json,math
import numpy as np
import soundfile as sf
from fish_audio import ROOT
from prepare import prepare
from blitz_batch import assign
batch=json.loads((ROOT/'17_PROJECT_DATA/batch-the-blitz.json').read_text())
for c in [2,3]:
 ident=f'BLITZ-C{c:02}-L01'
 path=prepare('long',ROOT/'03_SCRIPTS/THE_BLITZ_1940'/f'{ident}.txt',ident)
 p=json.loads(path.read_text());timing_path=ROOT/'09_TIMESTAMPS'/f'{ident}.json';timing=json.loads(timing_path.read_text())
 assert not p['montages']
 at=timing['sections'][-1]['end'];assert 240<=at<=300
 wav=ROOT/p['narration'];audio,sr=sf.read(wav,dtype='float32');idx=round(at*sr)
 sf.write(wav,np.concatenate([audio[:idx],np.zeros(12*sr,dtype='float32'),audio[idx:]]),sr,subtype='PCM_24')
 p['duration']+=12;p['montages']=[{'start':at,'end':at+12}];p['scenes']=[]
 for a,b,m in [(0,at,False),(at,at+12,True),(at+12,p['duration'],False)]:
  count=max(1,round((b-a)/(2 if m else 3.5)))
  for n in range(count):
   start=a+(b-a)*n/count;end=a+(b-a)*(n+1)/count
   words=[w['text'] for w in p['words'] if start<=w['start']<end]
   p['scenes'].append(dict(start=start,end=end,image='MISSING',narration_reference=' '.join(words) or timing['sections'][-1]['text'],montage=m,motion=['push','track','pull','vertical','drift'][n%5],transition='dissolve',atmosphere='none',focus=[.5,.5]))
 timing.update(duration=p['duration'],montages=p['montages']);timing_path.write_text(json.dumps(timing,indent=2));path.write_text(json.dumps(p,indent=2))
 assign(next(j for j in batch['jobs'] if j['id']==ident))
 print('REPAIRED',ident,at,p['duration'],flush=True)
