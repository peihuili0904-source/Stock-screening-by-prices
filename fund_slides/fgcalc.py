import json,sys
D='/tmp/claude-0/s/661114979393/scratchpad/dl/fg/'
def ser(c,t,k):
    d=json.load(open(f'{D}{c}_chart_{t}.json'))['Data'][0]
    return {r['TRD_DT']:float(r[k]) for r in d if r[k] not in ('',None)}
def at(s,d):  # last value on or before d
    ks=[k for k in s if k<=d]; return (max(ks), s[max(ks)]) if ks else (None,None)
def ret(s,a,b):
    (da,va),(db,vb)=at(s,a),at(s,b)
    return None if (da is None or db is None or db<=da) else round(((1+vb/100)/(1+va/100)-1)*100,2)
for c in sys.argv[1:]:
    info=json.load(open(f'{D}{c}_GetFundInfo.json'))['Data']; rate=json.load(open(f'{D}{c}_GetFundRate.json'))['Data'][1]
    print(c, info[0][0]['FUND_NM'], info[0][0]['SET_DT'], 'TER',info[1][0]['TER'],'mng',info[1][0]['MANG_FEE'],'sell',info[1][0]['SELL_FEE1'],'cus',info[1][0]['CUSTODY_FEE'],'back',info[1][0]['BACK_FEE'],'oth',info[1][0]['OTHER_FEE'])
    print(' 1M/3M/6M/1Y fund',[rate[0][k] for k in ('RT_1M','RT_3M','RT_6M','RT_1Y')],'bm',[rate[1][k] for k in ('RT_1M','RT_3M','RT_6M','RT_1Y')])
    for k in ('FUND_RT','BM_RT'):
        s2=ser(c,'60_2',k); s3=ser(c,'60_3',k); first=min(s2)
        end=max(s3)
        out=[]
        for y in range(2021,2026):
            s=s3 if min(s3)<=f'{y-1}1231' else s2
            st=f'{y-1}1231'; part=first>st
            out.append((y, ret(s,max(st,first),f'{y}1231'), part, at(s,f'{y}1231')[0]))
        print(' ',k,'YTD',ret(s3,'20251231',end),'1Y-check',ret(s3,str(int(end)-10000),end),out, 'range60_2',first,max(s2))
