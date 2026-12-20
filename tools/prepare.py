"""Build actual sample timelines from the exact Fish narration, never estimated speech."""
import argparse,json,math
from pathlib import Path
import numpy as np
import soundfile as sf
from fish_audio import ROOT,synthesise,validate_words,ProductionBlocked
from render import run

def prepare(kind,script_path=None,project_name=None):
    prefix=project_name or f'sample-{kind}'
    script=Path(script_path) if script_path else ROOT/'03_SCRIPTS'/f'sample-{kind}.txt'
    paragraphs=[p.strip() for p in script.read_text().split('\n\n') if p.strip()]
    chunks=[];all_words=[];sections=[];cursor=0;montages=[]
    for i,p in enumerate(paragraphs):
        audio,data=synthesise(p);validate_words(data['words'],data['duration'])
        wav=audio.with_suffix('.wav')
        if not wav.exists():run(['ffmpeg','-v','error','-y','-i',str(audio),'-ar','48000','-ac','1',str(wav)])
        samples,sr=sf.read(wav,dtype='float32');duration=len(samples)/sr
        # Tiny edge fades, without overlapping or shortening spoken words.
        fade=min(240,len(samples)//2)
        samples[:fade]*=np.linspace(0,1,fade);samples[-fade:]*=np.linspace(1,0,fade)
        sections.append({'start':cursor,'end':cursor+duration,'paragraph':i+1,'text':p})
        all_words.extend([{**w,'start':w['start']+cursor,'end':w['end']+cursor} for w in data['words']])
        chunks.append(samples);cursor+=duration
        if kind=='long' and not montages and 240<=cursor<=300 and i<len(paragraphs)-1:
            montages.append({'start':cursor,'end':cursor+12});chunks.append(np.zeros(12*sr,dtype='float32'));cursor+=12
        elif i<len(paragraphs)-1:
            chunks.append(np.zeros(9600,dtype='float32'));cursor+=.2
    # Let the final question settle over two closing shots and the musical fade.
    if kind=='long':
        chunks.append(np.zeros(7*48000,dtype='float32'));cursor+=7
    elif cursor<40:
        chunks.append(np.zeros(round((40-cursor)*48000),dtype='float32'));cursor=40
    # Quantise trailing silence to a video frame; no words or audio are truncated.
    duration=math.ceil(cursor*30)/30
    chunks.append(np.zeros(round((duration-cursor)*48000),dtype='float32'))
    output=ROOT/'04_NARRATION'/f'{prefix}.wav';sf.write(output,np.concatenate(chunks),48000,subtype='PCM_24')
    timing={'duration':duration,'words':all_words,'sections':sections,'montages':montages}
    (ROOT/'09_TIMESTAMPS'/f'{prefix}.json').write_text(json.dumps(timing,indent=2))
    project={'format':kind,'heading':'THE CHEESE BENEATH THE FIRE' if kind=='short' else 'Four Days That Changed London','opening_label':'LONDON · SEPTEMBER 1666','duration':duration,'narration':str(output.relative_to(ROOT)),'words':all_words,'montages':montages,'music':None,'sfx':[],'historical_reviewed':False,'scenes':[]}
    boundaries=[{'start':0,'end':duration}]
    # Scene ranges are derived from actual speech; montage shots are exactly two seconds.
    ranges=[];start=0
    for m in montages:
        ranges.append((start,m['start'],False));ranges.append((m['start'],m['end'],True));start=m['end']
    if start<duration:ranges.append((start,duration,False))
    for start,end,montage in ranges:
        count=round((end-start)/(2 if montage else 3.5));count=max(1,count)
        for k in range(count):
            a=start+(end-start)*k/count;b=start+(end-start)*(k+1)/count
            text=' '.join(w['text'] for w in all_words if a<=w['start']<b)
            project['scenes'].append({'start':a,'end':b,'image':'MISSING_ASSET','narration_reference':text,'montage':montage,'motion':['push','track','pull','vertical','drift'][len(project['scenes'])%5],'transition':'dissolve','atmosphere':'none','focus':[.5,.5]})
    dest=ROOT/'17_PROJECT_DATA'/f'{prefix}.timeline.json';dest.write_text(json.dumps(project,indent=2))
    print(json.dumps({'timeline':str(dest),'duration':duration,'scenes':len(project['scenes']),'status':'Needs storyboard media assignment, music/SFX and review before render'}))
    return dest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('kind',choices=['long','short']);a=p.parse_args()
    try:prepare(a.kind)
    except ProductionBlocked as e:print(str(e));raise SystemExit(2)
