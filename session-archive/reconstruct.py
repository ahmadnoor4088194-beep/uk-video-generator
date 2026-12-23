#!/usr/bin/env python3
"""Download, verify and join session archive parts. Python 3 standard library only."""
import argparse,hashlib,json,os,shutil,urllib.request,zipfile
from pathlib import Path
BASE='https://github.com/ahmadnoor4088194-beep/uk-video-generator/releases/download/session-media-archive-2026-12-22/'
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashstream(f)
def hashstream(f):
 h=hashlib.sha256()
 for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--directory',default='Session-Media-Download');a.add_argument('--extract',action='store_true');args=a.parse_args()
 dest=Path(args.directory).resolve();dest.mkdir(parents=True,exist_ok=True)
 with urllib.request.urlopen(BASE+'archive-manifest.json') as r:m=json.load(r)
 (dest/'archive-manifest.json').write_text(json.dumps(m,indent=2))
 needed=m['bytes']*(3 if args.extract else 2)+300*1024*1024
 if shutil.disk_usage(dest).free<needed:raise SystemExit('More free disk space is required. Allow three times the archive size if extracting, or twice for the ZIP and parts.')
 output=dest/m['archive'];tmp=output.with_suffix('.zip.downloading')
 with tmp.open('wb') as joined:
  for i,p in enumerate(m['parts'],1):
   local=dest/p['name']
   if not(local.exists() and local.stat().st_size==p['bytes'] and digest(local)==p['sha256']):
    download=local.with_suffix(local.suffix+'.downloading')
    print(f"Downloading part {i}/{len(m['parts'])}",flush=True)
    with urllib.request.urlopen(p['url'],timeout=180) as r,download.open('wb') as f:shutil.copyfileobj(r,f,4*1024*1024)
    if download.stat().st_size!=p['bytes'] or digest(download)!=p['sha256']:raise SystemExit('Checksum mismatch for '+p['name'])
    download.replace(local)
   with local.open('rb') as f:shutil.copyfileobj(f,joined,4*1024*1024)
   print('Verified and joined '+p['name'],flush=True)
 if tmp.stat().st_size!=m['bytes']:raise SystemExit('Archive size mismatch')
 with zipfile.ZipFile(tmp) as z:
  bad=z.testzip()
  if bad:raise SystemExit('ZIP CRC error in '+bad)
 tmp.replace(output);print('Reconstructed and verified '+str(output),flush=True)
 if args.extract:
  target=dest/'Extracted';target.mkdir(exist_ok=True)
  with zipfile.ZipFile(output) as z:
   for member in z.infolist():
    path=(target/member.filename).resolve()
    if target.resolve() not in path.parents:raise SystemExit('Unsafe ZIP path')
   z.extractall(target)
  print('Extracted to '+str(target))
 print('Parts are retained. You can remove the .part files after checking the ZIP.')
if __name__=='__main__':main()
