"""Replay signed strand pickup proofs from an independent traversal and pairing encoding."""
import json
from pathlib import Path
from time import perf_counter
from spherogram import Crossing, Link

BASE = Path(__file__).resolve().parent


def rotate_and_label(visits):
    orientations = []
    for i in range(len(visits)):
        labels = {}
        shifted = visits[i:] + visits[:i]
        sequence = []
        for crossing, bits in shifted:
            if crossing not in labels:
                labels[crossing] = len(labels)
            sequence.append(4*labels[crossing] + bits)
        orientations.append(tuple(sequence))
    return min(orientations, default=())


def traversal(link):
    if len(link.link_components) != 1:
        raise ValueError("expected one component")
    return rotate_and_label([(v.crossing, 2*int(v.is_over_crossing()) + int(v.crossing.sign==1))
                             for v in link.link_components[0]])


def rebuild(word):
    """Reconstruct the embedded, oriented link graph; Spherogram checks planarity."""
    crossings = {}
    tails = []
    for raw in word:
        label, bits = divmod(raw,4)
        over = bool(bits & 2)
        positive = bool(bits & 1)
        vertex = crossings.setdefault(label, Crossing(label))
        tail = (3 if positive else 1) if over else 0
        vertex.make_tail(tail)
        tails.append((vertex,tail))
    for i,(vertex,tail) in enumerate(tails):
        vertex[(tail+2)%4] = tails[(i+1)%len(tails)]
    for vertex in crossings.values():
        vertex.orient()
    link = Link(list(crossings.values()), check_planarity=True)
    if traversal(link) != tuple(word):
        raise ValueError("oriented intermediate reconstruction failed")


def open_core(word, arc, over):
    position, length = arc
    if type(position) is not int or type(length) is not int or type(over) is not bool:
        raise ValueError("invalid cut")
    if not 0 <= position < len(word) or not 0 <= length <= len(word)//2:
        raise ValueError("invalid cut endpoints")
    word = word[position:]+word[:position]
    if any(bool(v&2)!=over for v in word[:length]):
        raise ValueError("bridge changes over/under")
    deleted = {v//4 for v in word[:length]}
    live = [v for v in word[length:] if v//4 not in deleted]
    pos = {}
    for i, v in enumerate(live):
        pos.setdefault(v//4, []).append(i)
    if any(len(p)!=2 for p in pos.values()):
        raise ValueError("unpaired crossing after bridge deletion")
    # Rooted interval signature independent of the arbitrary crossing labels.
    return tuple((sum(pos[v//4])-i,v%4) for i,v in enumerate(live))


def check(pair, certificate):
    if certificate["pair"]!=pair or certificate["method"]!="diagram-bridge" or certificate["verdict"]!="equivalent":
        raise ValueError("certificate pair or type mismatch")
    endpoints = [traversal(Link(braid_closure=w)) for _,w in pair]
    witness = certificate["witness"]
    inside = [tuple(w) for w in witness["intermediate"]]
    for w in inside:
        rebuild(w)
    path = [endpoints[0], *inside, endpoints[1]]
    if len(path)!=len(witness["cuts"])+1:
        raise ValueError("wrong move count")
    for a,b,move in zip(path,path[1:],witness["cuts"]):
        if move is None:
            if a!=b: raise ValueError("diagrams differ")
        else:
            first,second,over = move
            if open_core(a,first,over)!=open_core(b,second,over):
                raise ValueError("rooted open diagrams differ")
    return len(witness["cuts"])


def main():
    from importlib.metadata import version
    panel = json.loads((BASE.parents[1]/"no_poly_table/vogel_results.json").read_bytes())
    queries = {(r["name"],v["handedness"]):v["query"] for r in panel["rows"] for v in r["variants"]}
    table = json.loads((BASE.parents[1]/"no_poly_table/index.json").read_bytes())
    atlas = {r["name"]:r["braid"] for r in table["rows"]}
    outcomes = []
    for f in sorted(BASE.glob("*.json")):
        if f.name=="audit.json":continue
        row = json.loads(f.read_bytes())
        if row.get("status")!="verified":continue
        pair = [queries[row["name"],row["sign"]], atlas[row["name"]]]
        if pair!=row["pair"]:
            raise ValueError("certificate not bound to frozen query")
        start = perf_counter()
        count = check(pair,row["certificate"])
        outcomes.append(dict(file=f.name,moves=count,seconds=perf_counter()-start,verified=True))
    (BASE/"audit.json").write_text(json.dumps(dict(spherogram=version("spherogram"),proofs=outcomes),indent=2)+"\n")
    print(outcomes)


if __name__=="__main__":
    main()
