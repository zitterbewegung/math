"""Input-bound certificates using four finite quandles; two distinct counters."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from .quandles.alternate import scalar_count
from .quandles.colorings import count_colors,validate

DATA=Path(__file__).resolve().parent/'quandles'


@lru_cache(maxsize=1)
def entries():
    protocol=json.loads((DATA/'protocol.json').read_text())
    raw=(DATA/'tables.json').read_bytes()
    checksum=hashlib.sha256(raw).hexdigest()
    if checksum!=protocol['table_file_sha256']:
        raise ValueError('quandle catalog digest mismatch')
    tables=json.loads(raw)
    return {name:validate(tables[name]) for name in protocol['order']},checksum


def record(pair,name,values,checksum):
    return dict(method='catalog-quandle',verdict='inequivalent',pair=pair,table=name,
                catalog_sha256=checksum,values=values)


def discover(pair):
    tables,checksum=entries()
    for name,table in tables.items():
        counts=[count_colors(b,table) for b in pair]
        if counts[0]!=counts[1]:
            return record(pair,name,counts,checksum)
    return None


def replay(pair,cert):
    tables,checksum=entries()
    name=cert.get('table')
    if name not in tables:raise ValueError('unknown quandle table')
    counts=[scalar_count(b,tables[name]) for b in pair]
    if counts[0]==counts[1] or json.dumps(record(pair,name,counts,checksum),sort_keys=True)!=json.dumps(cert,sort_keys=True):
        raise ValueError('quandle certificate mismatch')
    return 'inequivalent'
