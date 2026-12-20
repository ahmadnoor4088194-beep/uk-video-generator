import os,json,re,hashlib,subprocess,zipfile
from pathlib import Path
import numpy as np
import soundfile as sf
from fish_audio import ROOT,CONFIG,synthesise,validate_words,ProductionBlocked
SOURCE=Path(__file__).resolve().parents[1]/'03_SCRIPTS/Skara-Brae-Codex-Voice-Prompt.txt'
OUT=ROOT/'16_FINAL_EXPORTS/SKARA_BRAE_VOICEOVERS';OUT.mkdir(exist_ok=True)
items=re.findall(r'=== ([LS]\d\d)\.wav \| (.*?) ===\s*SCRIPT START\s*(.*?)\s*SCRIPT END',SOURCE.read_text(),re.S)
assert len(items)==12
manifest={'voice_id':CONFIG['reference_id'],'model':CONFIG['model'],'sample_rate':48000,'channels':1,'format':'PCM WAV 24-bit','files':[],'text_modifications':None,'delivery':'Dry narration only; native Fish prosody speed 0.85 for long and 0.82 for short; no post-production time stretching.'}
for ident,title,text in items:
    destination=OUT/(ident+'.wav');sidecar=OUT/(ident+'.manifest.json')
    if destination.exists() and sidecar.exists():
        manifest['files'].append(json.loads(sidecar.read_text()));print(ident+' cached',flush=True);continue
    CONFIG['prosody']={'speed':.85 if ident.startswith('L') else .82}
    paragraphs=[p.strip() for p in text.split('\n\n') if p.strip()]
    chunks=[];words=[];cursor=0;timings_valid=True;warnings=[]
    for index,paragraph in enumerate(paragraphs):
        audio,data=synthesise(paragraph,require_alignment=False)
        pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(audio),'-ar','48000','-ac','1','-f','f32le','-'])
        samples=np.frombuffer(pcm,dtype='<f4').copy()
        try:validate_words(data['words'],len(samples)/48000)
        except ProductionBlocked:timings_valid=False;warnings.append('Raw Fish word timings invalid in paragraph '+str(index+1))
        words.extend([{**w,'start':w['start']+cursor,'end':w['end']+cursor} for w in data['words']])
        chunks.append(samples);cursor+=len(samples)/48000
        if index<len(paragraphs)-1:chunks.append(np.zeros(9600,dtype=np.float32));cursor+=.2
        print(f'{ident} paragraph {index+1}/{len(paragraphs)} generated',flush=True)
    joined=np.concatenate(chunks);peak=float(np.max(np.abs(joined)));gain=min(1,.87/max(peak,1e-9));joined*=gain
    sf.write(destination,joined,48000,subtype='PCM_24')
    info=sf.info(destination);assert info.channels==1 and info.samplerate==48000
    entry={'id':ident,'filename':destination.name,'title':title,'duration':info.duration,'word_count':len(text.split()),'native_prosody_speed':CONFIG['prosody']['speed'],'script':text,'sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),'peak_dbfs':20*np.log10(max(float(np.max(np.abs(joined))),1e-12)),'peak_attenuation_db':20*np.log10(gain),'warnings':warnings,'timings_available':timings_valid}
    if timings_valid:(OUT/(ident+'.words.json')).write_text(json.dumps(words,indent=2))
    else:(ROOT/'09_TIMESTAMPS'/('skara-'+ident+'-raw.json')).write_text(json.dumps(words,indent=2))
    sidecar.write_text(json.dumps(entry,indent=2));manifest['files'].append(entry)
    (OUT/'VOICE_MANIFEST.json').write_text(json.dumps(manifest,indent=2))
    print(ident+' complete '+str(round(info.duration,2))+' seconds',flush=True)
assert len(manifest['files'])==12
(OUT/'VOICE_MANIFEST.json').write_text(json.dumps(manifest,indent=2))
archive=ROOT/'15_PREVIEWS/media/Skara-Brae-Voiceovers.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for p in sorted(OUT.glob('*.wav')):z.write(p,p.name)
    for p in sorted(OUT.glob('*.words.json')):z.write(p,p.name)
    z.write(OUT/'VOICE_MANIFEST.json','VOICE_MANIFEST.json')
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print('ZIP_READY '+str(archive),flush=True)
