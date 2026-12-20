import base64,io,json,sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from fish_audio import collect,sse_events,validate_words,ProductionBlocked
from assets import safe_extract
from render import panel,caption_overlay,validate_timeline
class Timing(unittest.TestCase):
 def test_latest_snapshot_and_offsets(self):
  events=[{'audio_base64':base64.b64encode(b'a').decode(),'chunk_seq':0,'chunk_audio_offset_sec':0,'alignment':{'segments':[{'text':'Old','start':0,'end':.2}]}},{'audio_base64':base64.b64encode(b'b').decode(),'chunk_seq':0,'chunk_audio_offset_sec':0,'alignment':{'segments':[{'text':'New','start':0,'end':.4}]}},{'audio_base64':'Yw==','chunk_seq':1,'chunk_audio_offset_sec':2,'alignment':{'segments':[{'text':'word','start':.1,'end':.5}]}}]
  audio,words=collect(events);self.assertEqual(audio,b'abc');self.assertEqual([w['text'] for w in words],['New','word']);self.assertAlmostEqual(words[1]['start'],2.1)
 def test_sse_framing(self):
  self.assertEqual(list(sse_events([': heartbeat','event: message','data: {"x": 1}','','data: {"y":2}'])),[{'x':1},{'y':2}])
 def test_missing_or_phrase_timestamps_block(self):
  for w in [[],[{'text':'two words','start':0,'end':1}],[{'text':'word','start':2,'end':1}]]:
   with self.assertRaises(ProductionBlocked):validate_words(w,3)
 def test_archive_escape(self):
  with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'work') as folder:
   archive=Path(folder)/'unsafe.zip'
   with zipfile.ZipFile(archive,'w') as z:z.writestr('../escape.txt','bad')
   with self.assertRaises(ValueError):safe_extract(archive,Path(folder)/'out')
   self.assertFalse((Path(folder)/'escape.txt').exists())
 def test_archive_valid(self):
  with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'work') as folder:
   archive=Path(folder)/'safe.zip'
   with zipfile.ZipFile(archive,'w') as z:z.writestr('music/a.txt','sample')
   safe_extract(archive,Path(folder)/'out');self.assertEqual((Path(folder)/'out/music/a.txt').read_text(),'sample')
 def test_short_panel(self):
  a=panel('THE CHEESE BENEATH THE FIRE');self.assertEqual(a.shape,(1920,1080,3));self.assertEqual(a[321:1639].max(),0)
 def test_captions_stay_in_bottom_panel(self):
  import numpy as np
  words=[{'text':w,'start':i,'end':i+1} for i,w in enumerate('London was burning that night'.split())]
  image=np.array(caption_overlay(words,2,(1080,1920),True));self.assertEqual(image[:1640,:,3].max(),0);self.assertGreater(image[1640:,:,3].max(),0)
if __name__=='__main__':unittest.main()
