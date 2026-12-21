"""Package checked Great Smog exports without changing the existing Great Fire page."""
import hashlib,html,json,os,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'15_PREVIEWS';MEDIA=WEB/'media';ASSETS=WEB/'assets'
CHANNELS={'CHANNEL_01':'Cinematic British History','CHANNEL_02':'Historical Mysteries and Untold Stories','CHANNEL_03':'Emotional Human Stories from History'}
def linkcopy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists() and os.path.samefile(src,dst):return
    dst.unlink(missing_ok=True)
    try:os.link(src,dst)
    except OSError:shutil.copy2(src,dst)
def stamp(t):
    m,s=divmod(round(t*1000),60000);h,m=divmod(m,60);s,ms=divmod(s,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
def main():
    batchpath=ROOT/'17_PROJECT_DATA/batch-great-stink.json';b=json.loads(batchpath.read_text())
    ASSETS.mkdir(parents=True,exist_ok=True);sections=[];completed=0
    for channel,label in CHANNELS.items():
        jobs=[j for j in b['jobs'] if j['channel']==channel];cards=[];notes=[]
        dest=ROOT/'16_FINAL_EXPORTS/GREAT_STINK_1858'/channel;dest.mkdir(parents=True,exist_ok=True)
        public=MEDIA/'GREAT_STINK_1858'/channel
        for j in jobs:
            title=html.escape(j['title'])
            if j['status']!='complete':
                cards.append(f'<article><span class="tag">{j["format"].upper()} · IN PRODUCTION</span><h3>{title}</h3><p>The checked MP4 will appear here when ready.</p></article>');continue
            source=ROOT/j['output'];qc=json.loads(Path(str(source)+'.qc.json').read_text());assert qc['automated_pass'],j['id']
            completed+=1;j.pop('error',None);j['sha256']=hashlib.file_digest(source.open('rb'),'sha256').hexdigest()
            linkcopy(source,public/source.name)
            poster=ASSETS/(j['id']+'.jpg')
            if not poster.exists():subprocess.run(['ffmpeg','-v','error','-y','-ss','2','-i',str(source),'-frames:v','1','-q:v','2',str(poster)],check=True)
            if j['format']=='long':shutil.copy2(poster,dest/'Thumbnail.jpg')
            script=ROOT/j['script'];scriptname=source.stem+'-Narration.txt';shutil.copy2(script,dest/scriptname);linkcopy(dest/scriptname,public/scriptname)
            timeline=json.loads((ROOT/j['timeline']).read_text());words=timeline['words'];subs=[];groups=[];group=[]
            for word in words:
                if group and (len(group)==5 or word['start']-group[-1]['end']>.8):
                    groups.append(group);group=[]
                group.append(word)
            if group:groups.append(group)
            for group in groups:
                subs.append(f"{len(subs)+1}\n{stamp(group[0]['start'])} --> {stamp(group[-1]['end'])}\n"+' '.join(w['text'] for w in group)+'\n')
            srt=dest/(source.stem+'.srt');srt.write_text('\n'.join(subs));linkcopy(srt,public/srt.name)
            mins,secs=divmod(round(qc['duration']),60);url=f'media/GREAT_STINK_1858/{channel}/{source.name}'
            cards.append(f'<article><span class="tag">{j["format"].upper()} · {mins}:{secs:02}</span><h3>{title}</h3><video controls playsinline preload="none" poster="assets/{poster.name}" src="{url}"></video><a href="{url}" download>Download original MP4</a><a href="media/GREAT_STINK_1858/{channel}/{srt.name}" download>Captions</a></article>')
            first=script.read_text().split('\n\n')[0]
            notes.append(f'# {j["title"]}\n\n{first}\n\nFile: {source.name}\nDuration: {mins}:{secs:02}\n\nAI-generated historical illustrations accompany the narration; they are not archive photographs or records of identified people. Research: BBC History, Joseph Bazalgette; Science Museum, Cholera in Victorian London. Full links and editorial notes: Research-Sources.md.\n\n#GreatStink #London1858 #BritishHistory #HistoryDocumentary\n\nSHA-256: {j["sha256"]}\n')
        package=''
        if all(j['status']=='complete' for j in jobs):
            (dest/'Titles-Descriptions-Hashtags.md').write_text('\n---\n\n'.join(notes))
            shutil.copy2(ROOT/'01_RESEARCH/GREAT_STINK_1858/Research-Sources.md',dest/'Research-Sources.md')
            (dest/'Delivery-Manifest.json').write_text(json.dumps(jobs,indent=2))
            archive=MEDIA/(channel+'-Great-Stink.zip');archive.parent.mkdir(exist_ok=True)
            with zipfile.ZipFile(archive,'w',zipfile.ZIP_STORED) as z:
                for f in sorted(dest.iterdir()):
                    if f.is_file():z.write(f,channel+'/'+f.name)
            with zipfile.ZipFile(archive) as z:assert z.testzip() is None
            package=f'<a href="media/{archive.name}" download>Download channel ZIP</a>'
        sections.append(f'<section><div class="channel"><div><span class="tag">{channel.replace("_"," ")}</span><h2>{label}</h2></div>{package}</div><div class="grid">'+''.join(cards)+'</div></section>')
    style='*{box-sizing:border-box}body{margin:0;background:#06192e;color:#fff0d2;font-family:Georgia,serif}header{padding:24px 5vw;border-bottom:1px solid #d9b56d55;font:12px Arial;letter-spacing:2px}main{max-width:1600px;margin:auto;padding:40px 5vw}h1{font-size:clamp(38px,5vw,64px);font-weight:400;margin:18px 0}h2{font-size:28px;font-weight:400}h3{font-size:23px;font-weight:400;min-height:56px}p{font:16px/1.7 Arial;color:#bdcbd6;max-width:900px}.tag{font:11px Arial;letter-spacing:2px;color:#83d4ff}.channel{display:flex;justify-content:space-between;align-items:center;gap:20px;margin-top:45px}.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px}article{padding:18px;border:1px solid #d9b56d55;background:#0b2239;min-width:0}video{width:100%;height:400px;object-fit:contain;background:#06192e;margin:10px 0}a{color:#f5d69a;font:14px/2 Arial;text-underline-offset:4px;display:inline-block;margin-right:12px}footer{margin-top:40px;border-top:1px solid #d9b56d55;padding-top:20px}@media(max-width:1100px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){.grid{grid-template-columns:1fr}.channel{display:block}main{padding:28px 5vw}video{height:auto;max-height:620px}h3{min-height:0}}'
    (WEB/'great-stink.html').write_text('<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Great Stink — Film Review</title><style>'+style+'</style><header>BRITISH DOCUMENTARY STUDIO · PRIVATE REVIEW</header><main><span class="tag">LONDON · SUMMER 1858</span><h1>The Great Stink</h1><p>Three documentaries and nine Shorts, organised by channel. '+str(completed)+' of 12 MP4s have passed technical checks. Watch the finished films or download the original files below.</p><p>New AI historical illustrations, British narration, synchronised captions and music follow the approved production standard. Reconstructions are labelled and are not archival evidence.</p>'+''.join(sections)+'<footer><a href="stink-sources.md">Research and editorial notes</a><a href="the-blitz.html">Previous story: The Blitz</a><p>For approval. Nothing has been published to a video platform. Download copies to keep outside this Cloud workspace.</p></footer></main></html>')
    shutil.copy2(ROOT/'01_RESEARCH/GREAT_STINK_1858/Research-Sources.md',WEB/'stink-sources.md')
    # Preserve the existing Great Fire review server and route.
    served=Path('/workspace/british-documentary-studio/15_PREVIEWS')
    if served.exists() and served!=WEB:
        for f in [WEB/'great-stink.html',WEB/'stink-sources.md',*ASSETS.glob('STINK-*.jpg'),*MEDIA.glob('*-Great-Stink.zip'),*MEDIA.glob('GREAT_STINK_1858/**/*')]:
            if f.is_file():linkcopy(f,served/f.relative_to(WEB))
    if completed==12:batchpath.write_text(json.dumps(b,indent=2))
    print('Review page ready:',completed,'/12 checked exports')
if __name__=='__main__':main()
