"""시몬스 가격대 비교 대시보드 갱신.
사용: python3 update.py            → 페이지를 읽어 items.json·simmons.json·index.html 갱신, report.md 작성
읽지 못한 값은 추정하지 않고 마지막 확인값을 그대로 둔다. 로그인·차단 화면은 우회하지 않는다."""
import json,os,re,subprocess,sys,threading,time,collections
from datetime import datetime,timedelta,timezone
from urllib.parse import quote,urlparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import parse as P
H=os.path.dirname(os.path.abspath(__file__));W=os.path.join(H,'tmp');os.makedirs(W,exist_ok=True)
NOW=datetime.now(timezone(timedelta(hours=9)));DAY=NOW.strftime('%Y-%m-%d');B=['에이스','씰리','템퍼','베스트슬립','브랜드리스']
J=lambda n:json.load(open(os.path.join(H,n),encoding='utf-8'))
def save(n,o):
    with open(os.path.join(H,n),'w',encoding='utf-8') as f:
        f.write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False) for x in o)+'\n]\n')
won=lambda v:f'{v:,}원'
def select(items,k,p):
    """시몬스 가격 ±20만 원(800만 원 이상 ±10%) 안에서 브랜드별 가까운 순 최대 3개"""
    tl=2e5 if p<8e6 else p*.1;R=[]
    for b in range(5):
        L=[(abs((x['l'] if k=='l' else x['d'] or x['l'])-p),n,x) for n,x in enumerate(items) if x['b']==b and (x['l'] if k=='l' else x['d'] or x['l'])]
        R.append([{'n':x['n'],'z':x['z'],'p':x['l'] if k=='l' else x['d'] or x['l'],'st':k=='d' and not x['d'],'r':round(1-x['d']/x['l'],4) if k=='d' and x['d'] and x['l'] else None,'u':x['u']} for a,n,x in sorted((t for t in L if t[0]<=tl),key=lambda t:t[:2])[:3]])
    return R
def build(items,sim):
    D={'l':[],'d':[]}
    for k in 'ld':
        for m in sim:
            D[k].append({'m':m['m'],'s':[{'z':s['z'],'p':s['l'] if k=='l' else s['d'] or s['l'],'st':k=='d' and not s['d'],'r':round(1-s['d']/s['l'],4) if k=='d' and s['d'] else None,'b':select(items,k,s['l'] if k=='l' else s['d'] or s['l'])} for s in m['s']]})
        D[k].sort(key=lambda m:-next((s['p'] for s in m['s'] if s['z']=='QE'),0))
    return D
def fetch(us):
    """사이트마다 한 줄로 천천히(약 1.2초 간격) 읽는다. 한 사이트가 연속 5번 막히면 그날은 멈춘다."""
    G=collections.defaultdict(list);out={}
    for u in us:G[urlparse(u).netloc].append(u)
    def run(L):
        bad=0
        for u in L:
            if bad>=5:break
            r=subprocess.run(['curl','-sSL','--compressed','-m','25','-A','Mozilla/5.0','-H','Accept-Language: ko-KR',quote(u,safe=':/?=&%#')],capture_output=True);s=r.stdout.decode('utf-8','replace')
            if r.returncode or len(s)<8000 or 'Just a moment' in s[:3000]:bad+=1
            else:out[u]=s;bad=0
            time.sleep(1.2)
    T=[threading.Thread(target=run,args=(L,)) for L in G.values()];[t.start() for t in T];[t.join() for t in T];return out
def node(js,L,out,*a):
    f=os.path.join(W,out+'.in.json');o=os.path.join(W,out+'.json');json.dump(L,open(f,'w'))
    if os.path.exists(o):os.remove(o)
    env=dict(os.environ,NODE_PATH=subprocess.run(['npm','root','-g'],capture_output=True,text=True).stdout.strip())
    for n in range(3 if out=='sm' else 1):
        subprocess.run(['node',os.path.join(H,js),f,o,*a],env=env,timeout=1500)
        if os.path.exists(o):return json.load(open(o))
        time.sleep(60)
    return {}
def main():
    items,sim=J('items.json'),J('simmons.json');Q={}
    T=[threading.Thread(target=lambda:Q.update(web=fetch(sorted({x['u'] for x in items if x['k'] in('se','lf','ac','be')})))),
       threading.Thread(target=lambda:Q.update(hy=node('hyundai.js',[{'k':'hy','id':i,'u':'https://hi.thehyundai.com/product/'+i} for i in sorted({x['u'].split('/')[-1] for x in items if x['k']=='hy'})],'hy','1200'))),
       threading.Thread(target=lambda:Q.update(sm=node('simmons.js',[{'k':'sm','id':f"sm{m['no']}",'u':f"https://www.simmons.co.kr/product-detail?productNo={m['no']}"} for m in sim],'sm')))]
    [t.start() for t in T];[t.join() for t in T]
    ch=[];hold=[];st=collections.defaultdict(lambda:[0,0]);miss=collections.defaultdict(list)
    def put(x,v,name,brand):
        st[brand][1]+=1
        if not v or not v[1] and not v[0]:miss[brand].append(name);return
        l,d=v
        if x.get('lo'):l=x['l']
        if d and l and d>=l and not x['d']:d=None          # 할인 없이 정상가만 있는 상품
        o=(x['l'],x['d'])
        if (l,d)==o or (d==o[1] and l and o[0] and abs(l-o[0])<=20):st[brand][0]+=1;x['c']=DAY;return
        a,b=d or l,o[1] or o[0]
        if not a or l and d and d>l or b and not .6<=a/b<=1.6:hold.append(f'{brand} {name}: {won(b)} → {won(a) if a else "없음"}');return
        st[brand][0]+=1;ch.append((brand,name,o,(l,d)));x['l'],x['d'],x['c']=l,d,DAY
    for x in items:
        k=x['k']
        if not k:continue
        if k=='hy':j=Q['hy'].get(x['u'].split('/')[-1]);v=P.hy(j) if j else None
        else:
            s=Q['web'].get(x['u']);v=None if not s else P.best(s,x['z']) if k=='be' else {'se':P.sealy,'lf':P.lf,'ac':P.ace}[k](s)
        put(x,v,f"{x['n']} {x['z']}",B[x['b']])
    for m in sim:
        j=Q['sm'].get(f"sm{m['no']}")
        for s in m['s']:put(s,P.simmons(j,s['z']) if j else None,f"{m['m'].replace('뷰티레스트 ','')} {s['z']}",'시몬스')
    done=sum(a for a,b in st.values())
    f=lambda o:' / '.join(t for t in(('정상가 '+won(o[0])) if o[0] else '',('할인가 '+won(o[1])) if o[1] else '') if t)
    R=[f"{NOW.month}/{NOW.day} 시몬스 가격대 비교 업데이트",f'가격 변동 {len(ch)}건' if ch else '가격 변동 없음']
    R+=[f'- {b} {n}: {f(o)} → {f(v)}' for b,n,o,v in sorted(ch,key=lambda c:c[0]!='시몬스')[:40]]
    if len(ch)>40:R.append(f'- 외 {len(ch)-40}건')
    if hold:R+=['', '변동 폭이 커서 반영하지 않음(직접 확인 필요)']+['- '+h for h in hold[:15]]
    R+=['','확인한 개수: '+', '.join(f'{b} {a}/{n}' for b,(a,n) in st.items())]
    for b,L in miss.items():R.append(f'못 읽음({b}): '+', '.join(L[:6])+(f' 외 {len(L)-6}개' if len(L)>6 else ''))
    fx=collections.Counter(B[x['b']] for x in items if not x['k']);R.append('자동으로 읽을 수 없어 마지막 조사값 그대로: '+', '.join(f'{b} {n}개' for b,n in fx.items()))
    open(os.path.join(H,'report.md'),'w',encoding='utf-8').write('\n'.join(R)+'\n');print('\n'.join(R))
    if not done:sys.exit('하나도 읽지 못해 대시보드를 바꾸지 않음')
    save('items.json',items);save('simmons.json',sim);write(items,sim)
def write(items,sim,when=None):
    p=os.path.join(H,'..','plain','index.html');t=open(p,encoding='utf-8').read();a=t.index('const D=')+8;_,e=json.JSONDecoder().raw_decode(t[a:])
    t=t[:a]+json.dumps(build(items,sim),ensure_ascii=False,separators=(',',':'))+t[a+e:]
    if when is None:when=NOW.strftime('%Y.%m.%d %H:%M')+' · 템퍼·브랜드리스·에이스 헤리츠 등 일부는 2026.12.21~23 조사값'
    t,n=re.subn(r'<footer>가격 (?:조사|확인) .*? · 시몬스와 차이',lambda m:f'<footer>가격 확인 {when} · 시몬스와 차이',t);assert n==1
    t,n=re.subn(r'(최신가 기준 · <time>)[\d.]+',lambda m:m.group(1)+NOW.strftime('%Y.%m.%d'),t);assert n==1
    open(p,'w',encoding='utf-8').write(t)
if __name__=='__main__':main()
