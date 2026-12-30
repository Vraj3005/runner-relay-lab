"""Compare full overlap and a virtual midpoint cut. No raw quotes are saved."""
import json, os
from collections import Counter
a,b=[json.loads(os.environ[k]) for k in ('LEFT','RIGHT')]
lo=max(a[0][0],b[0][0])
hi=min(a[-1][0],b[-1][0])
mid=(lo+hi)//2
assert hi-lo>=10000, 'insufficient overlap'
def window(rows):
    return [(t,i) for t,i in rows if lo<=t<=hi]
a,b=window(a),window(b)
both=Counter(a)&Counter(b)
merged=[r for r in a if r[0]<=mid]+[r for r in b if r[0]>mid]
assert any(r[0]<=mid for r in merged) and any(r[0]>mid for r in merged)
print('Overlap ms',hi-lo,'A',len(a),'B',len(b),'common',both.total())
print('A only',len(a)-both.total(),'B only',len(b)-both.total(),'sequence equal',a==b)
print('Virtual cut ticks',len(merged),'unseen vs union',((Counter(a)|Counter(b))-Counter(merged)).total())
print('Largest merged spacing ms',max(y[0]-x[0] for x,y in zip(merged,merged[1:])))
print('Cut spacing ms',min(t for t,_ in merged if t>mid)-max(t for t,_ in merged if t<=mid))
print('Neither stream is authoritative. Shared omissions cannot be detected.')
