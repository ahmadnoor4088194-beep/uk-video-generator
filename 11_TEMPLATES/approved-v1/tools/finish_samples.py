"""Assign reviewed illustration subjects to the actual speech timeline and export samples."""
import json,shutil
from pathlib import Path
from render import ROOT,render

subjects={
1:['street','boats','london-river-1666','cheese'],
2:['bakery','street','buckets'],
3:['bedroom','street','bakery'],
4:['london-river-1666','boats','street'],
5:['boats','street','london-river-1666'],
6:['papers','firebreak','street'],
7:['firebreak','street','boats'],
8:['buckets','firebreak','london-river-1666'],
9:['boats','papers','gardenwide','pepys-garden','cheese'],
10:['cheese','gardenwide','street','pepys-garden'],
11:['london-river-1666','ruins','firebreak'],
12:['ruins','refuge','boats'],
13:['brick','ruins','papers'],
14:['boats','gardenwide','papers','london-river-1666']}

def complete(kind):
    path=ROOT/'17_PROJECT_DATA'/f'sample-{kind}.timeline.json'
    p=json.loads(path.read_text());timing=json.loads((ROOT/'09_TIMESTAMPS'/f'sample-{kind}.json').read_text())
    counts={};previous=None
    short=['pepys-garden','street','london-river-1666','boats','gardenwide','pepys-garden','cheese','street','gardenwide','papers','bedroom','ruins','pepys-garden']
    for i,s in enumerate(p['scenes']):
        mid=(s['start']+s['end'])/2
        section=min(timing['sections'],key=lambda x:0 if x['start']<=mid<=x['end'] else min(abs(mid-x['start']),abs(mid-x['end'])))
        number=section['paragraph'];n=counts.get(number,0);counts[number]=n+1
        if kind=='short':name=short[i%len(short)]
        elif s['montage']:name=['ruins','refuge','boats','gardenwide','papers','london-river-1666'][i%6]
        else:
            pool=subjects[number];name=pool[n%len(pool)]
            if name==previous:name=pool[(n+1)%len(pool)]
        if name==previous:
            candidates=subjects[number] if not s['montage'] else ['ruins','refuge','boats','gardenwide','papers']
            name=next(x for x in candidates if x!=previous)
        s['image']='05_GENERATED_IMAGES/'+name+'.png';previous=name
        s['atmosphere']='dust' if name in ['papers','bedroom','bakery'] else 'embers' if name in ['street','firebreak'] else 'none'
        s['focus']=[.46+(i%3)*.04,.5]
        s['transition']='dark' if i and i%11==0 else 'dissolve'
        s['narration_reference']=s['narration_reference'] or section['text']
    music=sorted((ROOT/'07_BACKGROUND_MUSIC/imported').glob('*.mp3'))
    p['music']=str(music[0].relative_to(ROOT))
    if kind=='long':p['music_sequence']=[str(m.relative_to(ROOT)) for m in music[:3]]
    wind=next((ROOT/'08_SOUND_EFFECTS/imported').glob('soundreality-wind-blowing*.mp3'))
    whoosh=next((ROOT/'08_SOUND_EFFECTS/imported').glob('dragon-studio-whoosh-cinematic*.mp3'))
    p['sfx']=[{'path':str(wind.relative_to(ROOT)),'start':0,'gain_db':-18}]
    if kind=='long':
        p['sfx'].extend([{'path':str(wind.relative_to(ROOT)),'start':140,'gain_db':-20},{'path':str(whoosh.relative_to(ROOT)),'start':p['montages'][0]['start'],'gain_db':-22}])
    p['historical_reviewed']=True
    p['visual_disclosure']='Modern illustrative reconstructions, not archival evidence or exact topographical views.'
    path.write_text(json.dumps(p,indent=2))
    output=render(path)
    target=ROOT/'15_PREVIEWS/media'/output.name;shutil.copy2(output,target)
    return output

if __name__=='__main__':
    import sys
    print(complete(sys.argv[1]),flush=True)
