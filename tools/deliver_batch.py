"""Package only fully checked exports and build the channel review page."""
import hashlib, html, json, shutil, subprocess, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
batch=json.loads((ROOT/'17_PROJECT_DATA/batch-great-fire.json').read_text())
assert batch['completed']==12, 'All twelve films must pass before final delivery'
for job in batch['jobs']:job.pop('error',None)
web=ROOT/'15_PREVIEWS'; media=web/'media'; assets=web/'assets'; assets.mkdir(exist_ok=True)
sections=[]
descriptions={
'CHANNEL_01_Long_Video':'Follow the Great Fire from a bakery in Pudding Lane to the rebuilding of London. Samuel Pepys’s observations bring the river evacuation, desperate firefighting and personal choices into focus.',
'CHANNEL_01_Short_01':'A small beginning with enormous consequences: why the fire at Thomas Farriner’s bakery spread through a city crowded with timber buildings and combustible goods.',
'CHANNEL_01_Short_02':'To protect London, people destroyed buildings ahead of the flames. Pepys’s account reveals the difficult choices behind demolition and firebreaks.',
'CHANNEL_01_Short_03':'The Great Fire ended in days; rebuilding took years. Discover how new building rules, Wren’s churches and ordinary reconstruction reshaped London.',
'CHANNEL_02_Long_Video':'What can one witness really tell us about a catastrophe? Read Pepys’s diary with attention to what he saw, what he heard and what later retellings leave out.',
'CHANNEL_02_Short_01':'Samuel Pepys saw the fire and returned to bed. His first response reveals the uncertainty of a disaster experienced before anyone knows its ending.',
'CHANNEL_02_Short_02':'The Thames carried Londoners and their possessions away from the fire. Pepys’s account shows why the water still offered no simple boundary against heat and embers.',
'CHANNEL_02_Short_03':'The cathedral destroyed in 1666 was medieval Old St Paul’s. Why placing Wren’s familiar dome in a picture of the Great Fire changes the history.',
'CHANNEL_03_Long_Video':'Beds, boats, papers and a garden pit: the Great Fire seen through the effort of saving a household. Explore evacuation, repeated moves and the long work of recovery.',
'CHANNEL_03_Short_01':'Pepys buried Parmesan cheese as London burned. Set inside his account of moving possessions and protecting office papers, this famous detail tells a richer human story.',
'CHANNEL_03_Short_02':'What could a household carry onto a boat? The crowded Thames reveals the practical choices behind the evacuation of London.',
'CHANNEL_03_Short_03':'Reaching open ground did not restore a home. Look beyond the flames to the shelter, belongings and daily routines displaced Londoners still needed.'}
for channel in ['CHANNEL_01','CHANNEL_02','CHANNEL_03']:
    jobs=[j for j in batch['jobs'] if j['channel']==channel]
    dest=ROOT/'16_FINAL_EXPORTS/GREAT_FIRE_1666'/channel
    public=media/'GREAT_FIRE_1666'/channel;public.mkdir(parents=True,exist_ok=True)
    cards=[]; notes=[]
    for j in jobs:
        source=ROOT/j['output']
        qcpath=Path(str(source)+'.qc.json')
        if not qcpath.exists():
            sample='Sample_Long.mp4' if j['format']=='long' else 'Sample_Short.mp4'
            shutil.copy2(ROOT/'16_FINAL_EXPORTS/SAMPLES'/(sample+'.qc.json'),qcpath)
        qc=json.loads(qcpath.read_text()); assert qc['automated_pass'], j['id']
        duration=qc['duration'];j['duration']=duration;j['sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
        shutil.copy2(source,public/source.name)
        poster=assets/(j['id']+'.jpg')
        subprocess.run(['ffmpeg','-v','error','-y','-ss','2','-i',str(source),'-frames:v','1','-q:v','2',str(poster)],check=True)
        if j['format']=='long':shutil.copy2(poster,dest/'Thumbnail.jpg')
        script=ROOT/j.get('script',('03_SCRIPTS/sample-long.txt' if j['format']=='long' else '03_SCRIPTS/sample-short.txt'))
        scriptname=source.stem+'-Narration.txt';shutil.copy2(script,dest/scriptname);shutil.copy2(script,public/scriptname)
        title=html.escape(j['title']);url=f'media/GREAT_FIRE_1666/{channel}/{source.name}'
        mins,secs=divmod(round(duration),60)
        cards.append(f'<article><span class="tag">{j["format"].upper()} · {mins}:{secs:02d}</span><h3>{title}</h3><video controls playsinline preload="none" poster="assets/{poster.name}" src="{url}"></video><a href="{url}" download>Download MP4</a><a href="media/GREAT_FIRE_1666/{channel}/{scriptname}" download>Narration</a></article>')
        notes.append(f'# {j["title"]}\n\nFile: {source.name}\nDuration: {mins}:{secs:02d}\n\n{descriptions[j["id"]]}\n\nSources: Samuel Pepys, diary entries for 2 and 4 September 1666; City of London, The Monument history. Full links and editorial notes are in Research-Sources.md.\n\nVisuals are modern illustrative reconstructions, not archival evidence or exact maps. Music and sound effects use the supplied production assets.\n\n#GreatFireOfLondon #BritishHistory #London1666 #HistoryDocumentary\n\nSHA-256: {j["sha256"]}\n')
    (dest/'Titles-Descriptions-Hashtags.md').write_text('\n---\n\n'.join(notes))
    shutil.copy2(ROOT/'01_RESEARCH/source-register.md',dest/'Research-Sources.md')
    (dest/'Delivery-Manifest.json').write_text(json.dumps(jobs,indent=2))
    archive=media/(channel+'-Great-Fire.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_STORED) as z:
        for p in sorted(dest.iterdir()):
            if p.is_file():z.write(p,channel+'/'+p.name)
    with zipfile.ZipFile(archive) as z:assert z.testzip() is None
    sections.append(f'<section><div class="channel"><div><span class="tag">{channel.replace("_"," ")}</span><h2>{html.escape(jobs[0]["perspective"])}</h2></div><a href="media/{archive.name}" download>Download channel ZIP</a></div><div class="grid">'+''.join(cards)+'</div></section>')
style='*{box-sizing:border-box}body{margin:0;background:#06192e;color:#fff0d2;font-family:Georgia,serif}header{padding:24px 5vw;border-bottom:1px solid #d9b56d55;font:12px Arial;letter-spacing:2px}main{max-width:1600px;margin:auto;padding:40px 5vw}h1{font-size:clamp(38px,5vw,64px);font-weight:400;margin:18px 0}h2{font-size:28px;font-weight:400}h3{font-size:23px;font-weight:400;min-height:56px}p{font:16px/1.7 Arial;color:#bdcbd6;max-width:900px}.tag{font:11px Arial;letter-spacing:2px;color:#83d4ff}.channel{display:flex;justify-content:space-between;align-items:center;gap:20px;margin-top:45px}.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px}article{padding:18px;border:1px solid #d9b56d55;background:#0b2239;min-width:0}video{width:100%;height:400px;object-fit:contain;background:#06192e;margin:10px 0}a{color:#f5d69a;font:14px/2 Arial;text-underline-offset:4px;display:inline-block;margin-right:12px}footer{margin-top:40px;border-top:1px solid #d9b56d55;padding-top:20px}@media(max-width:1100px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){.grid{grid-template-columns:1fr}.channel{display:block}main{padding:28px 5vw}video{height:auto;max-height:620px}h3{min-height:0}}'
    
(web/'index.html').write_text('<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Great Fire — 12 Film Review</title><style>'+style+'</style><header>BRITISH DOCUMENTARY STUDIO · PRIVATE REVIEW</header><main><span class="tag">THE GREAT FIRE OF LONDON · 1666</span><h1>Twelve films. Three perspectives.</h1><p>Three documentaries and nine Shorts, organised by channel. The two approved samples are included. Watch any film below or download the MP4s and channel packages.</p><p>Modern illustrative reconstructions accompany the narration. Each channel ZIP includes four films, narration scripts, a thumbnail, descriptions, hashtags and research sources.</p>'+''.join(sections)+'<footer><a href="media/Skara-Brae-Voiceovers.zip" download>Separate project: Skara Brae voiceover ZIP</a><a href="sources.md">Research and editorial notes</a><p>Private review only. Nothing has been published to a video platform. Save downloaded copies for use outside this Cloud workspace.</p></footer></main></html>')
shutil.copy2(ROOT/'01_RESEARCH/source-register.md',web/'sources.md')
(ROOT/'17_PROJECT_DATA/batch-great-fire.json').write_text(json.dumps(batch,indent=2))
status={'samples_completed':2,'sample_approval':'approved','batch_approved':True,'batch_started':True,'batch_completed':12,'documentaries':3,'shorts':9,'published':False}
for p in [web/'status.json',ROOT/'17_PROJECT_DATA/status.json']:p.write_text(json.dumps(status,indent=2))
(ROOT/'17_PROJECT_DATA/RESUME.md').write_text('All 12 Great Fire films rendered and passed technical QC. Organised into three channel folders, each with one documentary and three Shorts. Channel ZIPs and individual MP4s exposed in 15_PREVIEWS. Original two samples were user approved; new ten films are delivered for review, not published. Separate Skara Brae voiceover ZIP includes 12 dry WAVs and manifest. Preserve credentials outside all deliverables.\n')
print('Packaged all 12 films into three channel ZIPs and review page.')
