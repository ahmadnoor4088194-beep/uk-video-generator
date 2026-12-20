"""Automated technical QC. Listening, historical and visual approval remain human reviews."""
import argparse,json,re,subprocess
from pathlib import Path
from fish_audio import probe

def inspect(path,kind,batch=False):
    info=probe(path);v=next(s for s in info['streams'] if s['codec_type']=='video');audio=[s for s in info['streams'] if s['codec_type']=='audio']
    duration=float(info['format']['duration']);expected=(1080,1920) if kind=='short' else (1920,1080)
    checks={'resolution':(v['width'],v['height'])==expected,'fps':v['avg_frame_rate']=='30/1','h264':v['codec_name']=='h264','aac_48k':bool(audio) and audio[0]['codec_name']=='aac' and audio[0]['sample_rate']=='48000','duration':35<=duration<=60 if kind=='short' else 300<=duration<=360}
    if batch and kind=='long':checks['duration']=240<=duration<=900
    decoded=subprocess.run(['ffmpeg','-hide_banner','-threads','2','-filter_threads','1','-filter_complex_threads','1','-i',str(path),'-vf','blackdetect=d=0.12:pix_th=0.03','-af','loudnorm=I=-15:TP=-1.5:LRA=9:print_format=json','-f','null','-'],capture_output=True,text=True)
    checks['full_decode']=decoded.returncode==0
    black=re.findall(r'black_start:[^\n]+',decoded.stderr);checks['no_black_intervals']=not black
    try:
        metrics=json.loads(decoded.stderr[decoded.stderr.rfind('{'):decoded.stderr.rfind('}')+1]);checks['loudness']=-16<=float(metrics['input_i'])<=-14;checks['true_peak']=float(metrics['input_tp'])< -1
    except (ValueError,KeyError):metrics={};checks['loudness']=False;checks['true_peak']=False
    return {'file':str(path),'duration':duration,'checks':checks,'black_intervals':black,'loudness':metrics,'automated_pass':all(checks.values()),'manual_review_required':['Word sync and exact spoken text','British pronunciation and historical names','Historical accuracy and reconstruction disclosure','Character consistency and architecture','Motion, transitions, artifacts and watermarks','Music/SFX balance by ear','Opening hook and clean ending'],'sample_approved':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('file');p.add_argument('--kind',choices=['long','short'],required=True);a=p.parse_args();result=inspect(a.file,a.kind);Path(a.file+'.qc.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));raise SystemExit(0 if result['automated_pass'] else 2)
