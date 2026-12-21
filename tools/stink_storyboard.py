import json,re
from fish_audio import ROOT
from render import validate_timeline
ASSETS='05_GENERATED_IMAGES/GREAT_STINK_1858/'
POOLS={1:['river parliament','river home pump','river pump home','home pump','river home','sewer home','sewer river','parliament sewer','embankment sewer','sewer river','pump home sewer','embankment home river'],2:['river parliament pump','river home','river home pump','home river','pump home','pump home','pump home parliament','parliament river','sewer river','pump home sewer','home river','river pump embankment'],3:['home river','home pump','river home pump','home pump','pump home','parliament river','sewer home','home sewer','embankment sewer','home pump sewer','sewer river','home pump river']}
SHORT={
'STINK-C01-S01':'river parliament river parliament sewer parliament river sewer river parliament sewer',
'STINK-C01-S02':'sewer river sewer river sewer river sewer embankment sewer river sewer',
'STINK-C01-S03':'embankment sewer embankment sewer embankment sewer river embankment sewer embankment sewer',
'STINK-C02-S01':'river home river home pump river pump home river pump home',
'STINK-C02-S02':'pump home pump home pump home pump home pump home pump',
'STINK-C02-S03':'sewer embankment home pump home pump home sewer pump home sewer',
'STINK-C03-S01':'home river home river sewer river home river sewer river home',
'STINK-C03-S02':'sewer home sewer home sewer home sewer home sewer home sewer',
'STINK-C03-S03':'home sewer home pump home pump home sewer home pump home'}
def assign(j):
 ident=j['id'];path=ROOT/'17_PROJECT_DATA'/f'{ident}.timeline.json';p=json.loads(path.read_text());timing=json.loads((ROOT/'09_TIMESTAMPS'/f'{ident}.json').read_text());c=int(j['channel'][-1])
 p.update(id=ident,output=j['output'],production_type='batch',heading=j['title'],opening_label='LONDON · THE GREAT STINK, 1858',historical_reviewed=True,visual_disclosure='AI HISTORICAL ILLUSTRATIONS',encoder_preset='superfast')
 p['title_lines']={1:['THE SUMMER LONDON','COULD NOT IGNORE'],2:['THE SMELL AND THE','WRONG EXPLANATION'],3:['A HOUSEHOLD AT','THE END OF A DRAIN']}[c];p['montage_label']='BENEATH THE CITY'
 previous=None
 for n,s in enumerate(p['scenes']):
  mid=(s['start']+s['end'])/2;sec=min(timing['sections'],key=lambda x:0 if x['start']<=mid<=x['end'] else min(abs(mid-x['start']),abs(mid-x['end'])))
  pool=POOLS[c][sec['paragraph']-1].split() if j['format']=='long' else [SHORT[ident].split()[n%11]]
  if s['montage']:pool=['sewer','river','home','pump','parliament','embankment']
  name=pool[n%len(pool)]
  if name==previous:name=next((x for x in pool if x!=previous),'river' if name!='river' else 'home')
  filename='river1858' if name=='river' else name
  s.update(image=ASSETS+filename+'.png',narration_reference=s.get('narration_reference') or sec['text'],transition='dissolve',atmosphere='none',focus=[.5,.5]);previous=name
 music=sorted((ROOT/'07_BACKGROUND_MUSIC/imported').glob('*.mp3'));p['music']=str(music[c-1].relative_to(ROOT))
 if j['format']=='long':p['music_sequence']=[str(x.relative_to(ROOT)) for x in music[:3]]
 wind=next((ROOT/'08_SOUND_EFFECTS/imported').glob('soundreality-wind-blowing*.mp3'));p['sfx']=[dict(path=str(wind.relative_to(ROOT)),start=0,gain_db=-30)]
 norm=lambda x:re.sub('[^a-z0-9]','',x.lower());script=(ROOT/'03_SCRIPTS/GREAT_STINK_1858'/f'{ident}.txt').read_text();assert norm(script)==norm(' '.join(w['text'] for w in p['words']))
 validate_timeline(p);path.write_text(json.dumps(p,indent=2));return path
