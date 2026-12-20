"""Read the supplied credential without logging or persisting its value."""
import os
from pathlib import Path
from prepare import prepare
from fish_audio import ProductionBlocked

for line in Path('/workspace/work/secret-quarantine/video-generator.env').read_text().splitlines():
    if line.startswith('FISH_API_KEY='):
        os.environ['FISH_API_KEY']=line.split('=',1)[1].strip().strip('"\'')
for kind in ['short','long']:
    try:prepare(kind)
    except ProductionBlocked as error:print(kind+': '+str(error),flush=True)
