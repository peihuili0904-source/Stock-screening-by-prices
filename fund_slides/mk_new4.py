import json,sys
sys.path.insert(0,'/tmp/claude-0/s/661114979393/scratchpad/work')
import resample_lib as R
W='/tmp/claude-0/s/661114979393/scratchpad/work/'
D=R.D
def rate(c):
    r=json.load(open(f'{D}{c}_GetFundRate.json'))['Data'][1]
    return [float(r[0][k]) for k in ('RT_1M','RT_3M','RT_6M','RT_1Y')],[float(r[1][k]) for k in ('RT_1M','RT_3M','RT_6M','RT_1Y')]
def ser(c,t,k):
    d=json.load(open(f'{D}{c}_chart_{t}.json'))['Data'][0]
    return {r['TRD_DT']:float(r[k]) for r in d if r[k] not in ('',None)}
def at(s,d):
    ks=[k for k in s if k<=d]; return (max(ks),s[max(ks)]) if ks else (None,None)
def ret(s,a,b):
    (da,va),(db,vb)=at(s,a),at(s,b)
    return None if (da is None or db is None or db<=da) else round(((1+vb/100)/(1+va/100)-1)*100,2)
def yearly(c,k):
    s2=ser(c,'60_2',k); s3=ser(c,'60_3',k); first=min(s2); out=[]
    for y in range(2021,2026):
        st=f'{y-1}1231'; s=s3 if min(s3)<=st else s2
        v=ret(s,max(st,first),f'{y}1231')
        out.append(None if v is None else {"v":v,"partial":first>st})
    return out, ret(s3,'20251231',max(s3))
def perf(c):
    f,b=rate(c); yf,ytdf=yearly(c,'FUND_RT'); yb,ytdb=yearly(c,'BM_RT')
    return {"labels":["1개월","3개월","6개월","연초후","1년"],"fund":f[:3]+[ytdf,f[3]],"bm":b[:3]+[ytdb,b[3]]},\
           {"labels":[str(y) for y in range(2021,2026)],"fund":yf,"bm":[None if v is None else {"v":v["v"],"partial":v["partial"]} for v in yb]}
def chart(c,size):
    labs,(fv,bv,av)=R.fgchart(c,size); r=lambda v:[None if x is None else round(x,2) for x in v]
    return dict(dates=labs,fund=r(fv),bm=r(bv),aum=r(av))
F5=json.load(open(W+'funds5.json')); F4=json.load(open(W+'funds4.json'))
ace=F5[2]; bai=F4[1]
p,y=perf('K55101EE7904'); ace.update(asof="2026.12.18",period=p,yearly=y)
ace['chart'].update(chart('K55101EE7904',None))
ace['info'][2]=["펀드규모\n(운용펀드 기준)","1,720억원 (순자산)"]
ace['strategy']=ace['strategy'][:4]+["[투자목적] 국내 증시의 저평가 해소(밸류업)와 주주환원 확대에서 수익을 얻고 싶은 투자자, 가치주 액티브 운용을 낮은 보수의 ETF로 활용하려는 투자자에게 적합합니다"]
ace['kind']="[ETF]"
nh={"name":"NH-Amundi글로벌혁신기업증권자투자신탁(UH)[주식] A","code":"K55232C70379","type":"fund","kind":"[펀드]","asof":"2026.12.18","bmLabel":"평가사 BM",
 "strategy":[
  "'혁신적 파괴(Disruption)' 테마에 부합하는 해외 주식에 투자하는 글로벌 혁신기업 펀드로, 자산의 80% 이상을 모투자신탁에 투자합니다",
  "AI·로보틱스·보안·헬스케어·에너지 등을 주요 테마로 전 세계 다양한 섹터에 분산 투자하고, 변동성과 밸류에이션이 고르게 분산되도록 포트폴리오를 구성합니다",
  "약 600개 혁신기업 유니버스 → 정량 스크리닝으로 약 150개 → 펀더멘털(이익·성장성·마진·밸류에이션) 분석으로 약 80개 종목을 선정한 뒤, 종목 등급에 따라 비중을 결정합니다",
  "해외 운용은 아문디 계열 CPR Asset Management가 위탁 운용하며, 환헤지를 하지 않는 UH형이라 원/달러 환율 변동이 수익률에 그대로 반영됩니다",
  "[투자목적] 특정 기술 하나가 아니라 여러 혁신 산업의 장기 성장에 분산 투자하려는 투자자, 달러 등 해외통화 자산을 함께 보유해 원화 약세에도 대비하려는 투자자에게 적합합니다"],
 "info":[["운용사","NH-Amundi자산운용\n(해외위탁: CPR AM)"],["설정일","2018.04.20"],["펀드규모\n(운용펀드 기준)","120억원 (순자산)"],["총보수율 (연)","1.675% (선취 1.0% 별도)\n(운용 0.90 + 판매 0.70 + 기타 0.075)"]],
 "chartTitle":"최근 1년 수익률 및 펀드 규모 추이",
 "note":"※ 주: 기준가 기준 세전 수익률, 환노출(UH) | 수익률은 A클래스, 규모는 운용펀드(UH 자투자신탁) 기준 | 평가사 BM: FnGuide BM(투자설명서상 비교지수 없음) | 연초후·연도별은 FnGuide 일별 누적수익률로 산출 | 자료: FnGuide, 운용사 투자설명서",
 "chart":{"aumLabel":"순자산(억원, 우) - 운용펀드"}}
p,y=perf('K55232C70379'); nh.update(period=p,yearly=y); nh['chart'].update(chart('K55232C70379','K55232C70361'))
mc={"name":"미래에셋코어테크증권자투자신탁(주식) A","code":"K55301CW6383","type":"fund","kind":"[펀드]","asof":"2026.12.18","bmLabel":"평가사 BM",
 "strategy":[
  "구경제에서 신경제로 바뀌는 산업 패러다임에 대응할 기술력과 경쟁력을 갖춘 국내 IT 관련 기업에 집중 투자하는 액티브 주식형 펀드입니다",
  "진입장벽이 높은 기술 보유 기업, 핵심 기술의 국산화 잠재력이 있는 기업, 고성장 산업의 수혜 기업을 '기술과 경쟁력을 지닌 기업'으로 보고 선별합니다",
  "반도체·디스플레이 등 글로벌 경쟁력을 가진 IT 대형주와 2차전지·친환경차 관련 소재·부품·장비 기업, 인터넷·핀테크 등 소프트웨어·서비스 기업까지 투자합니다",
  "IT 외에도 글로벌 점유율 상위 기업에 일부 투자하며, 기업별 내재가치 분석과 거시경제 분석을 함께 해 최종 포트폴리오를 구성합니다 (참조지수 KOSPI)",
  "[투자목적] 반도체 등 한국 기술 산업의 성장에 집중 투자해 시장 대비 높은 수익을 노리는 투자자에게 적합하며, IT 업종 집중으로 변동성이 큰 만큼 장기 투자 관점이 필요합니다"],
 "info":[["운용사","미래에셋자산운용"],["설정일","2019.10.21"],["펀드규모\n(운용펀드 기준)","21,306억원 (순자산)"],["총보수율 (연)","1.435% (선취 1.0% 별도)\n(운용 0.72 + 판매 0.68 + 기타 0.035)"]],
 "chartTitle":"최근 1년 수익률 및 펀드 규모 추이",
 "note":"※ 주: 기준가 기준 세전 수익률 | 수익률은 A클래스, 규모는 운용펀드(자투자신탁) 기준 | 평가사 BM: FnGuide BM(투자설명서상 참조지수 KOSPI) | 연초후·연도별은 FnGuide 일별 누적수익률로 산출 | 자료: FnGuide, 운용사 투자설명서",
 "chart":{"aumLabel":"순자산(억원, 우) - 운용펀드"}}
p,y=perf('K55301CW6383'); mc.update(period=p,yearly=y); mc['chart'].update(chart('K55301CW6383','K55301CW6375'))
out=[ace,bai,nh,mc]
for f in out: print(f['name'],f['period']['fund'],f['period']['bm'],[x and x['v'] for x in f['yearly']['fund']],[x and x['v'] for x in f['yearly']['bm']])
json.dump(out,open(W+'funds_new4.json','w'),ensure_ascii=False,indent=1)
