"""Serve only the private review directory, with MP4 byte-range seeking."""
import http.server,os,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'15_PREVIEWS'
class ReviewHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT),**kwargs)
    def send_head(self):
        self.limit=None
        path=Path(self.translate_path(self.path))
        if not path.resolve().is_relative_to(ROOT.resolve()):self.send_error(403);return None
        value=self.headers.get('Range')
        if not value or not path.is_file():return super().send_head()
        match=re.fullmatch(r'bytes=(\d*)-(\d*)',value)
        size=path.stat().st_size
        if not match:self.send_error(416);return None
        a,b=match.groups()
        if not a and not b:self.send_error(416);return None
        start=int(a) if a else max(0,size-int(b));end=min(int(b),size-1) if a and b else size-1
        if start>end or start>=size:self.send_error(416);return None
        file=path.open('rb');file.seek(start);self.limit=end-start+1
        self.send_response(206);self.send_header('Content-Type',self.guess_type(str(path)))
        self.send_header('Content-Range',f'bytes {start}-{end}/{size}');self.send_header('Content-Length',str(self.limit))
        self.send_header('Accept-Ranges','bytes');self.end_headers();return file
    def copyfile(self,source,output):
        if self.limit is None:return super().copyfile(source,output)
        remaining=self.limit
        while remaining:
            chunk=source.read(min(262144,remaining))
            if not chunk:break
            try:output.write(chunk)
            except (BrokenPipeError,ConnectionResetError):break
            remaining-=len(chunk)
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff')
        super().end_headers()
http.server.ThreadingHTTPServer(('0.0.0.0',3000),ReviewHandler).serve_forever()
