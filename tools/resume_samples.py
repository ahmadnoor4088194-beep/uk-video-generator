"""Read the supplied credential without logging or persisting its value."""
import os
from pathlib import Path
from prepare import prepare
from fish_audio import ProductionBlocked

for kind in ['short','long']:
    try:prepare(kind)
    except ProductionBlocked as error:print(kind+': '+str(error),flush=True)
