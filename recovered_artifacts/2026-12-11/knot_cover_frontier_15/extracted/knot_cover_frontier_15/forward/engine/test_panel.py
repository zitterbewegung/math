import json,time,signal
from solver import solve,replay
def stop(*args):raise TimeoutError

if __name__ == "__main__":
    signal.signal(signal.SIGALRM,stop)
    with open('results.jsonl','w') as f:
        for case in json.load(open('cases.json')):
            start=time.perf_counter()
            signal.setitimer(signal.ITIMER_REAL,3)
            try:
                proof=solve(case['pair'],1000)
                verdict=replay(case['pair'],proof) if proof else 'inconclusive'
            except TimeoutError:
                proof=None
                verdict='timeout'
            finally:signal.setitimer(signal.ITIMER_REAL,0)
            print(json.dumps(dict(label=case['label'],ok=verdict==case['expected'],
                                  proof=proof,seconds=time.perf_counter()-start)),file=f,flush=True)
