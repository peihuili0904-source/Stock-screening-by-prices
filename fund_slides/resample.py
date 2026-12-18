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
D='dl/fg/'
def fg(c,k):
    d=json.load(open(D+c+'_chart_12_3.json'))['Data'][0]
    return {r['TRD_DT']:float(r[k]) for r in d if r[k] not in ('',None)}
def fgchart(c,size=None):
    f=fg(c,'FUND_RT'); b=fg(c,'BM_RT'); a=fg(size or c,'NAV')
    return slots([f,b,a],min(f),max(f),[0,0,1])
def yh(t):
    d=json.load(open(f'dl/us/{t}.json'))['chart']['result'][0]
    adj=d['indicators']['adjclose'][0]['adjclose']
    return {datetime.datetime.fromtimestamp(t_,datetime.UTC).strftime('%Y%m%d'):v for t_,v in zip(d['timestamp'],adj) if v}
def ychart(t,bmt,aum):
    s=yh(t); e=max(s); st=max(k for k in s if k<=f"{int(e[:4])-1}{e[4:]}")
    cum=lambda x:{k:(x[k]/x[max(j for j in x if j<=st)]-1)*100 for k in x if k>=st}
    return slots([cum(s),cum(yh(bmt)) if bmt else {},aum or {}],st,e,[0,0,1])
wb=openpyxl.load_workbook('dl/us/spy_navhist.xlsx',read_only=True)
spyaum={}
for r in wb.active.iter_rows(min_row=5,values_only=True):
    if r[0] and r[3]:
        try: spyaum[datetime.datetime.strptime(r[0],'%d-%b-%Y').strftime('%Y%m%d')]=r[3]/1e8
        except Exception: pass
src5=[('K55301D79199',None),('K55105EC8025',None),('K55101EE7904',None),('K55210EH5390','K55210EH5283'),('K55301EI4806',None)]
src4=[('Y','SPY','%5ESP500TR',spyaum),('Y','BAI',None,None),('K55105E00263',None),('K553J1CW0340','K553J1CW0332')]
for fn,src in [('work/funds5.json',src5),('work/funds4.json',src4)]:
    F=json.load(open(fn))
    for f,sc in zip(F,src):
        labs,(fv,bv,av)=ychart(*sc[1:]) if sc[0]=='Y' else fgchart(*sc)
        r=lambda v:[None if x is None else round(x,2) for x in v]
        f['chart'].update(dates=labs,fund=r(fv),bm=r(bv),aum=r(av))
        print(f['name'][:16],len(labs),[l for l in labs if l.strip()][0],fv[:3],fv[-1],av[:2],av[-1])
    json.dump(F,open(fn,'w'),ensure_ascii=False,indent=1)
