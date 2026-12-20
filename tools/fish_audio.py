"""Exact, free-only Fish SSE client. No model or voice fallback."""
import base64, hashlib, json, os, re, subprocess
from pathlib import Path
import requests
ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT/'17_PROJECT_DATA/settings.json').read_text())['fish']
class ProductionBlocked(RuntimeError): pass

def sse_events(lines):
    data=[]; name='message'
    for line in list_iterator_with_end(lines):
        if not line:
            if data:
                if name=='error': raise ProductionBlocked('Fish emitted an SSE error; generation not cached.')
                if name=='message' and '\n'.join(data)!='[DONE]': yield json.loads('\n'.join(data))
            data=[]; name='message'
        elif line.startswith('event:'): name=line[6:].strip()
        elif line.startswith('data:'): data.append(line[5:].lstrip())

def list_iterator_with_end(lines):
    yield from lines
    yield ''

def collect(events):
    audio=bytearray(); latest={}
    for e in events:
        audio.extend(base64.b64decode(e.get('audio_base64',''),validate=True))
        if e.get('alignment') is not None: latest[int(e['chunk_seq'])]=e
    words=[]
    for _,e in sorted(latest.items()):
        offset=float(e['chunk_audio_offset_sec'])
        for s in e['alignment']['segments']:
            words.append({'text':s['text'],'start':float(s['start'])+offset,'end':float(s['end'])+offset})
    if not audio: raise ProductionBlocked('Fish returned no audio.')
    return bytes(audio),words

def validate_words(words,duration):
    if not words: raise ProductionBlocked('Word timestamps missing; forced alignment required before render.')
    previous=-1
    for w in words:
        if len(w['text'].split())>1: raise ProductionBlocked('Phrase-only timestamps returned; word alignment required.')
        if not 0<=w['start']<w['end']<=duration+.15 or w['start']<previous-.04:
            raise ProductionBlocked('Invalid word alignment; inspect or realign narration.')
        previous=w['end']

def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)]))

def synthesise(text, require_alignment=True):
    assert CONFIG['model']=='s3-pro-free'
    assert CONFIG['reference_id']=='542fc7aab61e4561bae5ebd536d717c0'
    payload={k:CONFIG[k] for k in ['reference_id','format','sample_rate','prosody','latency']}
    payload.update(text=text,language='en-GB')
    cache_key=hashlib.sha256(json.dumps({'model':CONFIG['model'],'body':payload},sort_keys=True).encode()).hexdigest()
    cache=ROOT/'04_NARRATION/cache'/cache_key; cache.mkdir(parents=True,exist_ok=True)
    metadata=cache/'metadata.json'; audio=cache/'speech.opus'
    if metadata.exists() and audio.exists():
        data=json.loads(metadata.read_text())
        return audio,ensure_alignment(audio,metadata,data) if require_alignment else data
    key=os.environ.get('FISH_API_KEY')
    if not key: raise ProductionBlocked('FISH_API_KEY is not set. No authenticated request was made.')
    # No automatic retries: an interrupted stream may already have consumed fair-use allowance.
    try:
        with requests.post(CONFIG['endpoint'],headers={'Authorization':'Bearer '+key,'model':CONFIG['model'],'Content-Type':'application/json'},json=payload,stream=True,timeout=(20,180)) as response:
            if response.status_code!=200:
                # Do not log server text, request headers, or credentials.
                reasons={401:'credential rejected',402:'credit or model entitlement required',403:'permission denied',404:'endpoint or model unavailable',422:'request validation failed',429:'fair-use/rate limit reached'}
                raise ProductionBlocked(f'Fish HTTP {response.status_code}: {reasons.get(response.status_code,"service error")}; no fallback or retry.')
            if 'text/event-stream' not in response.headers.get('Content-Type',''):
                raise ProductionBlocked('Fish returned an unexpected content type; expected text/event-stream.')
            response.encoding='utf-8'
            raw,words=collect(sse_events(response.iter_lines(decode_unicode=True)))
    except requests.RequestException as e:
        raise ProductionBlocked('Fish transport failure: '+type(e).__name__+'; no automatic retry.') from None
    part=cache/'speech.partial.opus';part.write_bytes(raw)
    info=probe(part);duration=float(info['format']['duration'])
    if not any(s.get('codec_name')=='opus' and int(s.get('sample_rate',0))==48000 for s in info['streams']):
        raise ProductionBlocked('Fish returned unexpected audio codec or sample rate.')
    part.replace(audio)
    data={'duration':duration,'words':words,'text':text,'model':CONFIG['model'],'voice':CONFIG['reference_id'],'approved':False,'sha256':hashlib.sha256(raw).hexdigest()}
    metadata.write_text(json.dumps(data,indent=2))
    return audio,ensure_alignment(audio,metadata,data) if require_alignment else data

def ensure_alignment(audio,metadata,data):
    try:
        validate_words(data['words'],data['duration'])
    except ProductionBlocked:
        from realign import realign
        revised=realign(audio,data)
        backup=metadata.with_name('metadata.fish-original.json')
        if not backup.exists():backup.write_text(json.dumps(data,indent=2))
        metadata.write_text(json.dumps(revised,indent=2))
        return revised
    return data

if __name__=='__main__':
    try:
        audio,data=synthesise('In September sixteen sixty-six, fire transformed the heart of London.')
        print(json.dumps({'status':'generated','path':str(audio),'duration':data['duration'],'words':len(data['words']),'listening_review':'required'}))
    except ProductionBlocked as e:
        print(json.dumps({'status':'blocked','reason':str(e)}));raise SystemExit(2)
