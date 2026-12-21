"""Resume the approved Great Smog batch from prepared narration and reviewed assets."""
import json,shutil,subprocess,sys,threading,hashlib,os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fish_audio import ROOT,probe
from render import render,validate_timeline,mix_audio,run
from qc import inspect
BATCH=ROOT/'17_PROJECT_DATA/batch-great-stink.json'
from stink_storyboard import assign
def main():
    b=json.loads(BATCH.read_text())
    lock=threading.Lock()
    def save():
        with lock:
            b['completed']=sum(j['status']=='complete' for j in b['jobs'])
            temp=BATCH.with_suffix(f'.{os.getpid()}.writing');temp.write_text(json.dumps(b,indent=2));temp.replace(BATCH)
    jobs=sorted(b['jobs'],key=lambda j:j['format']=='long')
    jobs=[j for j in jobs if j['status']!='complete' and (ROOT/'17_PROJECT_DATA'/f"{j['id']}.timeline.json").exists() and (len(sys.argv)==1 or j['id'] in sys.argv[1:])]
    def produce(j):
        try:
            path=assign(j);j['status']='rendering';save();print('RENDERING',j['id'],flush=True)
            output=render(path);report=inspect(output,j['format'],batch=True)
            for attempt in range(5):
                if report['checks']['loudness'] and report['checks']['true_peak']:break
                delta=max(-4,min(4,-15.0-float(report['loudness']['input_i'])))
                tmp=ROOT/'work'/f"{j['id']}-master.mp4"
                subprocess.run(['ffmpeg','-v','error','-y','-i',str(output),'-map','0:v','-map','0:a','-c:v','copy','-af',f'volume={delta}dB,alimiter=limit=0.79:attack=5:release=50:level=false:latency=true','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(tmp)],check=True)
                shutil.move(tmp,output);report=inspect(output,j['format'],batch=True)
            Path(str(output)+'.qc.json').write_text(json.dumps(report,indent=2))
            if not report['automated_pass']:raise RuntimeError('QC failed '+str(report['checks']))
            j.pop('error',None)
            j.update(status='complete',duration=report['duration'],timeline=str(path.relative_to(ROOT)),script=f"03_SCRIPTS/GREAT_STINK_1858/{j['id']}.txt")
            save();print('COMPLETE',j['id'],report['duration'],flush=True)
            # Reproducible temporary media can be removed once the final passes QC.
            for tmp in [ROOT/'work'/f"visual-{j['id']}.mp4",ROOT/'work'/f"mix-final-{j['id']}.wav"]:tmp.unlink(missing_ok=True)
            (ROOT/'work'/f"visual-{j['id']}.reuse.json").unlink(missing_ok=True)
            shutil.rmtree(ROOT/'work'/j['id'],ignore_errors=True)
        except Exception as e:
            j.update(status='needs_attention',error=str(e));save();print('BLOCKED',j['id'],str(e),flush=True);raise
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(produce,jobs))
    print('BATCH',b['completed'],'/ 12',flush=True)
if __name__=='__main__':main()
