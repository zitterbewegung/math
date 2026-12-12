"""Independently replay a two-path oriented closed-braid certificate.

Use `python replay_words.py INPUT_CASES.json SEARCH_RESULTS.json`.
Discovery code is not imported. Small rewrite equalities are checked using
the Artin action on a free group. Reflection is conjugation by a half-twist,
rotation is conjugation, and outer exchange and destabilization preserve the
oriented closed braid. Left-end moves are the reflected right-end moves.
"""
import argparse
import json
from pathlib import Path


def need(value, message):
    if not value:
        raise ValueError(message)


def inverse(word):
    return [-x for x in reversed(word)]


def reduce_words(*words):
    result = []
    for word in words:
        for x in word:
            if result and result[-1] == -x:
                result.pop()
            else:
                result.append(x)
    return result


def artin(n, word):
    images = [[i+1] for i in range(n)]
    for g in word:
        i = abs(g)-1
        a,b = images[i:i+2]
        if g > 0:
            images[i:i+2] = [reduce_words(a,b,inverse(a)),a]
        else:
            images[i:i+2] = [b,reduce_words(inverse(b),a,b)]
    return images


def check_word(n, w):
    need(type(n) is int and n >= 1 and type(w) is list, 'invalid braid')
    need(all(type(x) is int and 0 < abs(x) < n for x in w),'invalid generator')


def rotation(w, k):
    need(type(k) is int and 0 <= k < max(len(w),1),'invalid cyclic offset')
    return w[k:] + w[:k]


def replay_path(braid, steps):
    n, w = braid
    check_word(n,w)
    need(type(steps) is list and steps,'empty proof path')
    for step_index, step in enumerate(steps):
        op = step['move']
        need(type(op) is list and op and (op[0]=='start') == (step_index==0), 'misplaced start')
        if op[0]=='start':
            need(len(op)==1,'invalid start')
        elif op[0]=='rewrite':
            _,cut,size,after = op
            v = rotation(w,cut)
            need(type(size) is int and 2<=size<=min(6,len(v)) and len(after)<=6,'invalid factor length')
            check_word(n,after)
            need(artin(n,v[:size]) == artin(n,after),'factors have different Artin actions')
            w = after + v[size:]
        elif op[0] in ('destabilize','exchange'):
            _,edge=op
            need(type(edge) is int and n>=2 and edge in (1,n-1),'not an outer generator')
            positions = [i for i,x in enumerate(w) if abs(x)==edge]
            if op[0]=='exchange':
                need(len(positions)==2 and w[positions[0]]==-w[positions[1]],'invalid exchange template')
                w = [-x if abs(x)==edge else x for x in w]
            else:
                need(len(positions)==1,'invalid destabilization')
                i = positions[0]
                w = w[i+1:]+w[:i]
                if edge==1:
                    w = [x-1 if x>0 else x+1 for x in w]
                n-=1
        else:
            raise ValueError('unrecognized move')
        check_word(n,w)
        need(type(step['reflect']) is bool,'invalid half twist flag')
        if step['reflect']:
            w = [(n-abs(x)) * (1 if x>0 else -1) for x in w]
        w=rotation(w,step['rotate'])
    return [n,w]


def verify(pair, cert):
    need(cert.get('method')=='closed-braid-word-paths' and cert.get('verdict')=='equivalent','wrong method or verdict')
    need(json.dumps(pair) == json.dumps(cert['pair']),'certificate bound to different pair')
    need(len(pair)==len(cert['paths'])==2,'expected two paths')
    ends=[replay_path(b,p) for b,p in zip(pair,cert['paths'])]
    need(ends[0]==ends[1]==cert['meeting_point'],'different meeting points')
    return 'equivalent'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('certificates',type=Path)
    args=p.parse_args()
    cases={row['id']:row['pair'] for row in json.loads(args.input.read_text())}
    for row in json.loads(args.certificates.read_text()):
        if 'paths' in row:
            print(row['id'], verify(cases[row['id']],row))


if __name__=='__main__':
    main()
