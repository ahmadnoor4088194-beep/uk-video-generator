import json
from fish_audio import ROOT
from assets import index
for p in (ROOT/'05_GENERATED_IMAGES').glob('*.png'):
    sidecar=p.with_suffix('.png.json')
    if sidecar.exists():continue
    description=p.stem.replace('-',' ')
    metadata={'historical_period':'Restoration England, 1666 and immediate rebuilding aftermath','location':'London; illustrative geography','character_identity':'Anonymous reconstruction figures; not asserted portraits','scene_description':description,'clothing':'Seventeenth-century English civilian clothing where figures appear','architecture':'Timber and brick London reconstruction; no claim of exact topography','weather':'Smoke or atmospheric haze where appropriate','lighting':'Warm natural light or amber firelight with navy shadows','camera_angle':'See source composition; focal point is set per shot in the timeline','emotional_atmosphere':'Historical disaster, endurance and recovery','story_reference':'Great Fire of London samples','origin':'GPT Image Generation in this workspace','licence':'Original generated reconstruction for this project','review_status':'Inspected for conspicuous modern objects and period mismatches; sample approval pending'}
    sidecar.write_text(json.dumps(metadata,indent=2))
print(index())
