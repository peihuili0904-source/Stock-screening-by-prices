import json,datetime,openpyxl,sys
def slots(series_list, start, end, backfill):
    sy,sm=int(start[:4]),int(start[4:6]); ey,em=int(end[:4]),int(end[4:6])
    slot=lambda d:(int(d[:4]),int(d[4:6]),min((int(d[6:])-1)//7,3))
    keys=[]; y,m=sy,sm
    while (y,m)<=(ey,em):
        keys += [(y,m,w) for w in range(4)]; m+=1
        if m==13: m=1;y+=1
    keys=keys[:keys.index(slot(end))+1]          # trim empty trailing slots
    first=keys.index(slot(start))
    outs=[]
    for s,bf in zip(series_list,backfill):
        last={}
        ds=sorted(d for d in s if start<=d<=end and s[d] is not None)
        for d in ds: last[slot(d)]=s[d]
        if ds: last[slot(ds[0])]=s[ds[0]]          # first slot = starting value
        v=[last.get(k) for k in keys]
        for i in range(first+1,len(v)):            # forward-fill holiday weeks
            if v[i] is None: v[i]=v[i-1]
        if bf and ds:
            fv=next(x for x in v if x is not None)
            v=[fv if (x is None and i<first+1) else x for i,x in enumerate(v)]
        outs.append(v)
    labels=[f"{y%100:02d}.{m:02d}" if (w==0 and i>0) else " "*(i+1) for i,(y,m,w) in enumerate(keys)]
    return labels,outs
D='/tmp/claude-0/s/661114979393/scratchpad/dl/fg/'
def fg(c,k):
    d=json.load(open(D+c+'_chart_12_3.json'))['Data'][0]
    return {r['TRD_DT']:float(r[k]) for r in d if r[k] not in ('',None)}
def fgchart(c,size=None):
    f=fg(c,'FUND_RT'); b=fg(c,'BM_RT'); a=fg(size or c,'NAV')
    return slots([f,b,a],min(f),max(f),[0,0,1])
def yh(t):
    d=json.load(open(f'/tmp/claude-0/s/661114979393/scratchpad/dl/us/{t}.json'))['chart']['result'][0]
    adj=d['indicators']['adjclose'][0]['adjclose']
    return {datetime.datetime.fromtimestamp(t_,datetime.UTC).strftime('%Y%m%d'):v for t_,v in zip(d['timestamp'],adj) if v}
def ychart(t,bmt,aum):
    s=yh(t); e=max(s); st=max(k for k in s if k<=f"{int(e[:4])-1}{e[4:]}")
    cum=lambda x:{k:(x[k]/x[max(j for j in x if j<=st)]-1)*100 for k in x if k>=st}
    return slots([cum(s),cum(yh(bmt)) if bmt else {},aum or {}],st,e,[0,0,1])
