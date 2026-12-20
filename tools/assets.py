"""Bounded, non-executing archive import and searchable SQLite media inventory."""
import argparse, hashlib, json, shutil, sqlite3, stat, zipfile
from pathlib import Path, PurePosixPath
from fish_audio import ROOT,probe
FIELDS=['historical_period','location','character_identity','scene_description','clothing','architecture','weather','lighting','camera_angle','emotional_atmosphere','story_reference','licence','origin','review_status']

def safe_extract(archive,destination,max_bytes=8*1024**3):
    destination=Path(destination).resolve();destination.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        members=z.infolist()
        if len(members)>20000 or sum(m.file_size for m in members)>max_bytes:raise ValueError('Archive exceeds extraction budget')
        targets=set()
        for m in members:
            p=PurePosixPath(m.filename.replace('\\','/'))
            mode=m.external_attr>>16
            if p.is_absolute() or '..' in p.parts or ':' in str(p) or stat.S_ISLNK(mode):raise ValueError('Unsafe archive path or symlink')
            target=(destination/str(p)).resolve()
            if not target.is_relative_to(destination):raise ValueError('Path escape')
            if str(target) in targets or target.exists():raise ValueError('Duplicate path; refusing overwrite')
            targets.add(str(target))
            if m.file_size>1024**3 or m.file_size/max(m.compress_size,1)>1000:raise ValueError('Suspicious compression ratio or member size')
        for m in members:
            target=destination/m.filename.replace('\\','/')
            if m.is_dir():target.mkdir(parents=True,exist_ok=True);continue
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(m) as src,target.open('xb') as dst:shutil.copyfileobj(src,dst,1024*1024)
    return len(members)

def index():
    db=sqlite3.connect(ROOT/'17_PROJECT_DATA/assets.sqlite')
    db.execute('CREATE TABLE IF NOT EXISTS assets (path TEXT PRIMARY KEY, sha256 TEXT, kind TEXT, metadata TEXT)')
    counts={}
    for folder in ['05_GENERATED_IMAGES','06_EXISTING_ASSETS','07_BACKGROUND_MUSIC','08_SOUND_EFFECTS']:
        for p in (ROOT/folder).rglob('*'):
            if not p.is_file() or p.suffix.lower() not in ['.png','.jpg','.jpeg','.webp','.mp3','.wav','.opus','.flac','.m4a','.ogg','.mp4']:continue
            kind='image' if p.suffix.lower() in ['.png','.jpg','.jpeg','.webp'] else 'audio' if p.suffix.lower()!='.mp4' else 'video'
            h=hashlib.sha256()
            with p.open('rb') as f:
                for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
            sidecar=p.with_suffix(p.suffix+'.json')
            meta={k:None for k in FIELDS};meta.update(json.loads(sidecar.read_text()) if sidecar.exists() else {})
            if kind!='image':meta['probe']=probe(p)
            else:
                from PIL import Image
                with Image.open(p) as im:meta['size']=im.size
            db.execute('INSERT OR REPLACE INTO assets VALUES (?,?,?,?)',(str(p.relative_to(ROOT)),h.hexdigest(),kind,json.dumps(meta)))
            counts[kind]=counts.get(kind,0)+1
    db.commit();db.close();return counts

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--archive');p.add_argument('--destination');p.add_argument('--search');a=p.parse_args()
    if a.archive:
        if not a.destination:p.error('--destination required')
        print({'extracted':safe_extract(a.archive,a.destination)})
    print(index())
    if a.search:
        with sqlite3.connect(ROOT/'17_PROJECT_DATA/assets.sqlite') as db:
            print(db.execute('SELECT path,metadata FROM assets WHERE path LIKE ? OR metadata LIKE ?',('%'+a.search+'%','%'+a.search+'%')).fetchall())
