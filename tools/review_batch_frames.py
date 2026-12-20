import json,subprocess,re
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];folder=ROOT/'work/batch-frames';folder.mkdir(exist_ok=True)
batch=json.loads((ROOT/'17_PROJECT_DATA/batch-great-fire.json').read_text());checks=[]
for j in batch['jobs']:
    if j['status'] not in ['complete','approved_sample_carried_forward']:continue
    source=ROOT/j['output'];timeline=ROOT/j.get('timeline',('17_PROJECT_DATA/sample-long.timeline.json' if j['format']=='long' else '17_PROJECT_DATA/sample-short.timeline.json'))
    p=json.loads(timeline.read_text());dur=p['duration']
    script=ROOT/j.get('script',('03_SCRIPTS/sample-long.txt' if j['format']=='long' else '03_SCRIPTS/sample-short.txt'))
    norm=lambda text:re.sub('[^a-z]','',text.lower())
    assert norm(script.read_text())==norm(' '.join(w['text'] for w in p['words'])),j['id']
    times=[2,dur*.5,max(0,dur-2)]
    if j['format']=='long':times.append(p['montages'][0]['start']+1)
    canvas=Image.new('RGB',(400*len(times),760 if j['format']=='short' else 300),'#06192e');draw=ImageDraw.Draw(canvas)
    for i,t in enumerate(times):
        frame=folder/(j['id']+f'-{i}.jpg')
        if not frame.exists():subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',str(source),'-frames:v','1',str(frame)],check=True)
        im=Image.open(frame);im.thumbnail((390,700 if j['format']=='short' else 240));canvas.paste(im,(i*400,30));draw.text((i*400,8),f'{j["id"]} {t:.1f}s',fill='white')
    canvas.save(folder/(j['id']+'-review.jpg'))
    checks.append({'id':j['id'],'caption_text_matches_script':True,'frame_times':times})
(ROOT/'17_PROJECT_DATA/batch-editorial-checks.json').write_text(json.dumps(checks,indent=2))
print('Extracted review frames and checked caption text for',len(checks),'films')
