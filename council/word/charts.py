import re, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fp=[f for f in fm.findSystemFonts() if 'NanumGothic' in f and 'Bold' not in f and 'Coding' not in f]
[fm.fontManager.addfont(f) for f in fm.findSystemFonts() if 'NanumGothic' in f and 'Coding' not in f]; plt.rcParams['font.family']=fm.FontProperties(fname=fp[0]).get_name()
plt.rcParams['axes.unicode_minus']=False
S='/tmp/claude-0/s/527923165907/scratchpad/'
BLUE='#2563c9'; GREY='#9a9a92'; LGREY='#c8c8c0'; REF='#8a8a8a'
def rows(f):
    out={}
    for d,s,v in re.findall(r"\{d:'([^']+)',s:'([^']+)',v:([\d.]+)\}",open(S+f).read()):
        out.setdefault(s,[]).append((d,float(v)))
    return out
def day(d):
    m,dd=int(d[:2]),int(d[3:]); return {9:0,10:30,11:61,12:91}[m]+dd
def base(title,sub,ylab):
    fig,ax=plt.subplots(figsize=(7.6,3.9),dpi=200)
    fig.text(0.02,0.95,title,fontsize=12,fontweight='bold',va='top')
    fig.text(0.02,0.885,sub,fontsize=8.5,color='#555',va='top')
    for s in ['top','right']: ax.spines[s].set_visible(False)
    ax.spines['left'].set_color('#bbb'); ax.spines['bottom'].set_color('#bbb')
    ax.grid(axis='y',color='#e6e6e6',lw=0.7); ax.tick_params(labelsize=8,colors='#555')
    ax.set_ylabel(ylab,fontsize=8,color='#555')
    return fig,ax
def months(ax,start='09'):
    ms=[('09','9월'),('10','10월'),('11','11월'),('12','12월')]
    ms=[m for m in ms if m[0]>=start]
    ax.set_xticks([day(m+'/01') for m,_ in ms]); ax.set_xticklabels([l for _,l in ms])
def lines(ax,data,style,fmt='{:.1f}',unit=''):
    ends=[]
    for s,pts in data.items():
        c,lw,a,step=style[s]
        x=[day(d) for d,_ in pts]; y=[v for _,v in pts]
        if step: ax.step(x,y,where='post',color=c,lw=lw,alpha=a)
        else: ax.plot(x,y,color=c,lw=lw,alpha=a,marker='o',ms=2.5)
        ends.append([y[-1],x[-1],s,c])
    lo,hi=ax.get_ylim(); gap=(hi-lo)*0.06
    ends.sort()
    for i in range(1,len(ends)):
        if ends[i][0]-ends[i-1][0]<gap: ends[i].append(ends[i-1][-1] if len(ends[i-1])>4 else ends[i-1][0]+gap)
    py=None
    for e in ends:
        y=e[0] if py is None or e[0]-py>=gap else py+gap
        ax.annotate(f"{e[2]} {fmt.format(e[0])}{unit}",(e[1],e[0]),xytext=(day('12/10')+2,y),fontsize=8,color=e[3] if e[3]==BLUE else '#333',
                    fontweight='bold' if e[3]==BLUE else None,va='center',annotation_clip=False,arrowprops=dict(arrowstyle='-',color='#ddd',lw=0.6))
        py=y
def ref(ax,v,label,at,dn=False,fmt='{:,.0f}'):
    ax.axhline(v,color=REF,ls='--',lw=0.8)
    lo,hi=ax.get_ylim(); off=(hi-lo)*0.035
    ax.text(day(at),v-off if dn else v+off,f"{label} {fmt.format(v)}",fontsize=7.5,color='#555',va='top' if dn else 'bottom')
def event(ax,d,label,lvl=0):
    lo,hi=ax.get_ylim()
    ax.axvline(day(d),color=REF,ls=':',lw=0.8,ymax=0.9-lvl*0.07)
    ax.text(day(d)+0.8,hi-(hi-lo)*(0.02+lvl*0.07),f"{d} {label}",fontsize=7.5,color='#555',va='top')
def save(fig,name):
    fig.subplots_adjust(left=0.08,right=0.8,top=0.8,bottom=0.1); fig.savefig(S+'word/'+name); plt.close(fig)

# 0 overview (11/2=100, daily)
d=rows('chart1_rows.txt')
fig,ax=base('KOSPI는 11/25까지 20% 가까이 빠졌다가 되돌렸고, 미국 증시는 3~4% 밀렸다','2026-11-02 = 100, 일별 종가','지수(11/2=100)')
x0=lambda dd: day(dd)
for s,c,lw,a in [('S&P500',GREY,1.4,0.9),('나스닥',LGREY,1.4,1),('KOSPI',BLUE,2,1)]:
    pts=d[s]; ax.plot([x0(p[0]) for p in pts],[p[1] for p in pts],color=c,lw=lw,alpha=a)
ax.set_xlim(day('11/01'),day('12/09'))
ax.set_xticks([day(t) for t in ['11/02','11/09','11/16','11/23','11/30','12/07']]); ax.set_xticklabels(['11/2','11/9','11/16','11/23','11/30','12/7'])
for s,c in [('S&P500','#333'),('나스닥','#333'),('KOSPI',BLUE)]:
    v=d[s][-1][1]; y={'S&P500':v+1.2,'나스닥':v-1.2,'KOSPI':v}[s]
    ax.annotate(f"{s} {v:.1f}",(day('12/07'),v),xytext=(day('12/09')+0.5,y),fontsize=8,color=c,va='center',annotation_clip=False)
ax.axhline(100,color='#bbb',lw=0.7)
ax.set_ylim(77,104); ax.annotate('11/25 저점',(day('11/25'),80.2),xytext=(day('11/27'),79),fontsize=7.5,color='#555',arrowprops=dict(arrowstyle='-',color='#aaa',lw=0.6))
save(fig,'c0_overview.png')

# 1 semis
d=rows('d1.txt'); fig,ax=base('한국 반도체는 석 달 새 25% 빠져, 필라델피아반도체(-20%)보다 낙폭이 컸다','9/4 = 100, 주간 종가 · 점선은 엔비디아 관련 사건','지수(9/4=100)')
ax.set_ylim(60,130); ax.set_xlim(day('09/01'),day('12/10'))
lines(ax,d,{'반도체(KR)':(BLUE,2,1,0),'필라델피아반도체':(GREY,1.4,0.9,0),'KOSPI':(LGREY,1.4,1,0)})
event(ax,'11/12','젠슨 황 사임',0); event(ax,'11/24','복귀',1); event(ax,'12/05','회계 결함',2); months(ax); save(fig,'c1_semis.png')

# 2 rates
d=rows('d2.txt'); d['Fed 상단']=[p for p in d['Fed 상단'] if p[0]!='12/11']
fig,ax=base('시장(2년물 4.86%)은 국내 하우스의 종착점 4.50%보다 한 번 이상 더 올린다고 본다','%, 주간 · 점선은 하우스별 연준 종착점 전망','%')
ax.set_ylim(3.7,5.4); ax.set_xlim(day('09/01'),day('12/10'))
lines(ax,d,{'美 2Y':(BLUE,2,1,0),'美 10Y':(LGREY,1.4,1,0),'Fed 상단':(GREY,1.6,1,1)},fmt='{:.2f}',unit='%')
ref(ax,4.50,'신한·유진·한화 종착점','10/14',dn=True,fmt='{:.2f}%'); ref(ax,4.75,'JPM 종착점','10/14',fmt='{:.2f}%')
event(ax,'09/17','9월 FOMC 인상'); event(ax,'12/09','FOMC'); months(ax); save(fig,'c2_rates.png')

# 3 kospi
d=rows('d3.txt'); d={'KOSPI':[(p[0] if p[0]!='12/11' else '12/07',p[1]) for p in d['KOSPI']]}
fig,ax=base('KOSPI는 신한의 4분기 밴드(6,500~)를 2주 만에 깼고, 지금은 12월 밴드 아래쪽에 있다','포인트, 주간 종가(마지막 12/7) · 음영은 신한 12월 밴드(4,600–6,100)','포인트')
ax.set_ylim(4500,7500); ax.set_xlim(day('09/01'),day('12/10'))
ax.axhspan(4600,6100,color=BLUE,alpha=0.07,lw=0)
lines(ax,d,{'KOSPI':(BLUE,2,1,0)},fmt='{:,.0f}')
ref(ax,6500,'신한 4분기 밴드 하단','10/20'); ref(ax,6012,'상단 점검선','11/16',dn=True); ref(ax,5013,'하단 점검선','09/05'); ref(ax,4698,'11/25 저점','10/20')
event(ax,'09/30','신한 4분기 밴드 제시'); months(ax)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v,p:f'{v:,.0f}')); save(fig,'c3_kospi.png')

# 4 krw
d=rows('d4.txt'); fig,ax=base('달러인덱스가 5.8% 오르는 동안 원/달러는 2.9% 내렸다: 원화만 따로 강했다','9/4 = 100, 주간 종가 · 원/달러는 낮을수록 원화 강세','지수(9/4=100)')
ax.set_ylim(94,107); ax.set_xlim(day('09/01'),day('12/10'))
lines(ax,d,{'원/달러':(BLUE,2,1,0),'달러인덱스':(GREY,1.4,1,0)})
ref(ax,95.9,'신한 1Q27 목표 1,300원','09/05',dn=True,fmt='({:.1f})'); months(ax); save(fig,'c4_krw.png')
print('ok')
