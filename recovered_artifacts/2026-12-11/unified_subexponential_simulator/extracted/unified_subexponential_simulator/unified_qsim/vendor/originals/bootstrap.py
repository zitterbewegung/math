"""Find the retained prior simulator, without modifying its source."""
from pathlib import Path
import sys, zipfile
HERE=Path(__file__).resolve().parent
OLD=HERE/'prior'/'iqp_overlap'
if not OLD.is_dir():
    retained=HERE/'prior_iqp_overlap.zip'
    if retained.is_file():
        with zipfile.ZipFile(retained) as z:z.extractall(HERE/'prior')
    else:OLD=HERE.parent/'legacy'/'iqp_overlap'
REC=OLD/'prior'/'iqp_recursive'
if not REC.is_dir():
    with zipfile.ZipFile(OLD/'prior_iqp_recursive.zip') as z:z.extractall(OLD/'prior')
for p in [REC/'legacy'/'iqp_hidden_coherent'/'previous',REC/'legacy'/'iqp_hidden_coherent',REC,OLD]:
    if str(p) not in sys.path:sys.path.insert(0,str(p))
