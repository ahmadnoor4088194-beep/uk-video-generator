"""Recover word boundaries from audio with transcript-constrained Vosk recognition.
Never evenly distribute words. Require an exact lexical match before accepting.
"""
import json,re,subprocess,difflib
from pathlib import Path
from vosk import Model,KaldiRecognizer,SetLogLevel
from fish_audio import validate_words,ProductionBlocked

def realign(audio,data):
    SetLogLevel(-1)
    model=Model('/workspace/work/vosk-model-small-en-us-0.15')
    tokens=re.findall(r"[a-z]+(?:'[a-z]+)?",data['text'].lower())
    recognizer=KaldiRecognizer(model,16000,json.dumps([' '.join(tokens)]))
    recognizer.SetWords(True)
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(audio),'-ar','16000','-ac','1','-f','s16le','-'])
    results=[]
    for start in range(0,len(pcm),8000):
        if recognizer.AcceptWaveform(pcm[start:start+8000]):results.extend(json.loads(recognizer.Result()).get('result',[]))
    results.extend(json.loads(recognizer.FinalResult()).get('result',[]))
    if [r['word'] for r in results]!=tokens:
        words=[dict(w) for w in data['words']]
        normalise=lambda s: re.sub(r'[^a-z]', '', s.lower())
        matcher=difflib.SequenceMatcher(None,[normalise(w['text']) for w in words],[normalise(r['word']) for r in results],autojunk=False)
        aligned={a+i:results[b+i] for a,b,n in matcher.get_matching_blocks() for i in range(n)}
        repaired=[]
        for i,w in enumerate(words):
            if w['end']<=w['start']:
                r=aligned.get(i)
                if r is None or abs(r['start']-w['start'])>.6:
                    raise ProductionBlocked('No matching acoustic boundary for invalid word: '+w['text'])
                left=words[i-1]['end'] if i else 0
                right=words[i+1]['start'] if i+1<len(words) else data['duration']
                # Use measured boundaries, also updating adjacent Fish edges when they overlap.
                w['start']=r['start'];w['end']=r['end']
                if i and words[i-1]['end']>w['start']:words[i-1]['end']=w['start']
                if i+1<len(words) and words[i+1]['start']<w['end']:words[i+1]['start']=w['end']
                repaired.append(i)
        validate_words(words,data['duration'])
        return {**data,'original_fish_words':data['words'],'words':words,'alignment_method':'Fish timing with acoustically matched repairs','repaired_word_indices':repaired,'approved':False}
    original=data['text'].split()
    if len(original)!=len(results):raise ProductionBlocked('Punctuation/token mapping needs review.')
    words=[{'text':text,'start':r['start'],'end':r['end']} for text,r in zip(original,results)]
    validate_words(words,data['duration'])
    return {**data,'original_fish_words':data['words'],'words':words,'alignment_method':'Vosk transcript-constrained acoustic recognition; exact lexical match','approved':False}

if __name__=='__main__':
    import sys
    audio=Path(sys.argv[1]);meta=audio.with_name('metadata.json');data=json.loads(meta.read_text())
    revised=realign(audio,data)
    meta.with_name('metadata.fish-original.json').write_text(json.dumps(data,indent=2))
    meta.write_text(json.dumps(revised,indent=2))
    print(json.dumps({'status':'realigned','words':len(revised['words']),'duration':revised['duration']}))
