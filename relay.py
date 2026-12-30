"""Finite simulated feed. No third-party market, trading or messaging calls."""
import base64, copy, json, os, time, urllib.request, urllib.error

N = 1200
CUT = 480
RATE = 50

class Conflict(Exception): pass
class Gap(Exception): pass

def check(ok, why):
    if not ok:
        raise AssertionError(why)

def tick(i):
    # Integer bid/ask and deterministic gap jumps across both exit levels.
    bid = 10000 + i % 20
    if i == 500: bid = 9930
    if i == 900: bid = 10120
    return (i, bid, bid + 2)

def initial():
    return dict(owner='a', epoch=1, cursor=0, events=[], positions={}, seen=[])

def apply(s, owner, epoch, quotes):
    if (s['owner'], s['epoch']) != (owner, epoch):
        raise Conflict('stale owner')
    out = copy.deepcopy(s)
    for i, bid, ask in quotes:
        if i <= out['cursor']:
            if list(out['seen'][i-1]) != [i,bid,ask]:
                raise Conflict('revised quote')
            continue
        if i != out['cursor']+1:
            raise Gap(i)
        out['seen'].append([i,bid,ask])
        out['cursor'] = i
        pos = out['positions']
        if i in (10, 20):
            side = 'long' if i == 10 else 'short'
            pos[side] = dict(entry=ask if side=='long' else bid,
                             stop=9900 if side=='long' else 10200,
                             target=10300 if side=='long' else 9800, qty=2)
            out['events'].append([i,side,'open',pos[side]['entry']])
        if i == 460:
            pos['long']['stop'] = 9970
            pos['short']['stop'] = 10100
        for side,p in list(pos.items()):
            price = bid if side=='long' else ask
            if (price<=p['stop'] if side=='long' else price>=p['stop']):
                out['events'].append([i,side,'stop',price])
                del pos[side]
    return out

def transfer(s, version, ready):
    if not ready or version != (s['owner'],s['epoch'],s['cursor']):
        raise Conflict('not ready or stale checkpoint')
    return dict(s,owner='b',epoch=s['epoch']+1)

def verify(s):
    expected = apply(initial(),'a',1,map(tick,range(1,N+1)))
    check(s == dict(expected,owner='b',epoch=2),'reference mismatch')
    check(s['events']==[[10,'long','open',10012],[20,'short','open',10000],
                       [500,'long','stop',9930],[900,'short','stop',10122]],'wrong fills')
    check(not s['positions'], 'position left open')

def api(path, body=None):
    base = 'https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY']+'/'
    req = urllib.request.Request(base+path,
        data=None if body is None else json.dumps(body).encode(),
        method='GET' if body is None else 'PUT',
        headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],
                 'Content-Type':'application/json','Cache-Control':'no-cache'})
    try:
        with urllib.request.urlopen(req,timeout=12) as res:
            return json.load(res)
    except urllib.error.HTTPError as exc:
        if exc.code==404 and body is None: return None
        if exc.code==409: raise Conflict('GitHub revision rejected') from None
        raise

def read():
    row = api('contents/state.json?ref='+os.environ['BRANCH'])
    if not row: return None, None
    return json.loads(base64.b64decode(row['content'])),row['sha']

def save(obj, sha=None):
    body=dict(branch=os.environ['BRANCH'],message='Synthetic checkpoint '+obj['phase'],
              content=base64.b64encode(json.dumps(obj).encode()).decode())
    if sha: body.update(sha=sha)
    return api('contents/state.json',body)['content']['sha']

def wait_for(phase):
    for _ in range(70):
        row,sha=read()
        if row and row['phase']==phase: return row,sha
        time.sleep(2)
    raise TimeoutError(phase)

def record(start, first, last, stream=None):
    # A shared synthetic clock, not a network feed. Detect local scheduling lag.
    rows=[]
    lag=0
    for i in range(first,last+1):
        due=start+i/RATE
        time.sleep(max(0,due-time.time()))
        lag=max(lag,time.time()-due)
        rows.append(tick(i))
        if stream is not None: stream.put(rows[-1])
    print('sampled',first,last,'max scheduling lag ms',round(lag*1000,2),flush=True)
    return rows

def run(role):
    if role=='a':
        row,sha=wait_for('ready')
        start=time.time()+7
        sha=save(dict(phase='start',start=start),sha)
        s=apply(initial(),'a',1,record(start,1,CUT))
        check(len(s['positions'])==2,'missing trades')
        sha=save(dict(phase='offer',state=s),sha)
        print('offered both positions',s['positions'],flush=True)
        wait_for('claimed')
        try: save(dict(phase='stale-write',state=s),sha)
        except Conflict: print('PASS stale write blocked by GitHub')
        else: raise AssertionError('stale write accepted')
        row,_=wait_for('done')
        verify(row['state'])
        print('PASS outgoing worker verified final persisted state')
    else:
        save(dict(phase='ready'))
        row,_=wait_for('start')
        start=row['start']
        check(time.time()<start+400/RATE,'standby late')
        from concurrent.futures import ThreadPoolExecutor
        pool=ThreadPoolExecutor(max_workers=1)
        from queue import Queue
        stream=Queue()
        samples=pool.submit(record,start,401,N,stream)
        row,sha=wait_for('offer')
        s=row['state']
        check(s['positions']['long']['stop']==9970 and s['positions']['short']['stop']==10100,'stop lost')
        s=transfer(s,('a',1,CUT),True)
        sha=save(dict(phase='claimed',state=s),sha)
        print('claim completed at simulated tick',int((time.time()-start)*RATE))
        for i in range(401,N+1):
            quote=stream.get(timeout=5)
            count=len(s['events'])
            s=apply(s,'b',2,[quote])
            if len(s['events'])>count:
                print('stop',i,'processing delay ms',round((time.time()-start-i/RATE)*1000,1))
        samples.result()
        pool.shutdown()
        verify(s)
        save(dict(phase='done',state=s),sha)
        print('PASS 1200 unique sequence IDs, 80 overlaps ignored, 0 missing, events',s['events'])
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
        print('Worker',role,'passed. Synthetic feed only. No outside orders.',file=f)

if __name__=='__main__':
    run(os.environ['ROLE'])
