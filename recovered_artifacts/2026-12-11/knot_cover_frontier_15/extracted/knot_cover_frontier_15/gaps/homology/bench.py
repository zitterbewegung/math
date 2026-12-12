"""Discover, replay and independently convert Floer inputs in separate worker processes."""
import argparse
import json
import multiprocessing as mp
import time
from pathlib import Path

from spherogram import Link
from floer import certificate, endpoints, profile, verify


def spherogram_endpoints(pair):
    out = []
    for _, w in pair:
        if not w:
            out.append(profile([]))
            continue
        link = Link(braid_closure=w)
        if len(link.link_components) != 1:
            raise ValueError('closed braid is not a knot')
        link.simplify(mode='basic')
        out.append(profile(link.PD_code()))
    return out


def child(send, fun, args):
    start = time.perf_counter()
    try:
        result = {'value': fun(*args), 'status': 'ok'}
    except Exception as exc:
        result = {'error': repr(exc), 'status': 'error'}
    send.send({**result, 'compute_seconds': time.perf_counter() - start})
    send.close()


def run(fun, args, seconds):
    ctx = mp.get_context('fork')
    recv, send = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=child, args=(send, fun, args))
    start = time.perf_counter()
    proc.start()
    send.close()
    try:
        if recv.poll(seconds):
            try:
                result = recv.recv()
            except EOFError:
                result = {'status': 'worker-exited'}
        else:
            result = {'status': 'timeout'}
            proc.kill()
        proc.join()
        return {**result, 'wall_seconds': time.perf_counter() - start}
    finally:
        recv.close()
        proc.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cases', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--seconds', default=10., type=float)
    args = p.parse_args()
    with args.out.open('w') as f:
        for row in json.loads(args.cases.read_text()):
            pair = row['pair']
            found = run(endpoints, (pair,), args.seconds)
            audit = run(spherogram_endpoints, (pair,), args.seconds)
            independent = audit.pop('value', None)
            audit['agrees'] = independent is not None and independent == found.get('value')
            out = {'id': row['id'], 'expected': row['expected'], 'discovery': found, 'spherogram': audit}
            if found['status'] == 'ok':
                proof = certificate(pair, found['value'])
                out['certificate'] = proof
                if proof is not None:
                    out['replay'] = run(verify, (pair, proof), args.seconds)
            f.write(json.dumps(out, separators=(',', ':')) + '\n')
            f.flush()


if __name__ == '__main__':
    main()
