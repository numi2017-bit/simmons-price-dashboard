"""각 판매 페이지에서 (정상가, 할인가)를 읽는다. 못 읽으면 None."""
import re,json
num=lambda s:int(re.sub(r'\D','',s)) if s and re.sub(r'\D','',s) else None
def g1(p,s):
    m=re.search(p,s,re.S);return m.group(1) if m else None
def sealy(s):
    l=num(g1(r'span_product_price_custom">.*?([\d,]{6,})원',s))
    d=num(g1(r'span_product_coupon_dc_price">\s*([\d,]{6,})원',s)) or num(g1(r'product:price:amount" content="(\d+)',s))
    return (l or d,d) if d else None
def lf(s):
    d=num(g1(r'id="cPrice" value="(\d+)"',s));l=num(g1(r'id="tPrice" value="(\d+)"',s));return (l or d,d) if d else None
def ace(s):
    b=g1(r'class="order-info">(.*?)</dl>\s*<dl>\s*</dl>',s)
    if not b:return None
    l=num(g1(r'class="prev-price">\s*([\d,]+)',b));d=num(g1(r'class="blue-txt txt-18">\s*<span>\s*\d+%</span>\s*([\d,]+)',b))
    l=l or num(g1(r'<dt>판매가</dt>\s*<dd[^>]*>\s*(?:<[^>]+>\s*)*([\d,]+)',b));return (l,d or l) if l else None
def size(t):
    """'퀸_150x200cm (+1원)', '퀸(Q)', 'Q(퀸)', '라지킹(LK)1800' 같은 표기에서 사이즈 이름만"""
    t=re.sub(r'\([+-][\d,]+원\)','',t).split('_')[0].strip();m=re.match(r'[A-Z]+\(([가-힣]+\d*)\)$',t)
    return m.group(1) if m else re.split(r'[(\s]',t)[0]
def best(s,z):
    """기본가 + 사이즈 추가금 = 할인가. 정상가는 페이지의 싱글 정상가 대비 할인율로 계산(기존 표와 같은 방식)."""
    p=num(g1(r"var product_price = '(\d+)'",s));b=num(g1(r'정상가\s*\(싱글 기준\)[^\d원]{0,200}([\d,]+)\s*원',re.sub('<[^>]+>',' ',s)))
    if not p:return None
    m=re.search(r"option_stock_data = '(.*?)';",s,re.S)          # 사이즈별 가격이 따로 들어 있는 페이지
    if m:
        try:T=json.loads(m.group(1).replace('\\"','"').replace('\\\\','\\'))
        except ValueError:T={}
        for x in T.values():
            if x.get('is_mandatory')=='T' and size(x.get('option_value') or '')==z:
                d=x['option_price'];return (b if b and d==p else round(d/round(p/b,4)) if b and b>p else None,d)
    for sel in re.findall(r'<select[^>]*>(.*?)</select>',s,re.S):
        if '필수' not in sel:continue
        for t in re.findall(r'<option[^>]*>([^<]+)',sel):
            if size(t)==z:
                a=re.search(r'\(([+-])([\d,]+)원\)',t);d=p+(num(a.group(2))*(1 if a.group(1)=='+' else -1) if a else 0)
                return (b if b and d==p else round(d/round(p/b,4)) if b and b>p else (d if b==p else None),d)
        if re.search(r'_\d+x\d+|싱글|퀸',sel):break
    return None
def hy(j):return (j['sellPrc'],j['aplyDcPrc']) if j.get('sellPrc') else None
def simmons(j,z):
    P=j['price'];sp=P['salePrice'];a=P.get('immediateDiscountAmt') or 0
    if a and P.get('immediateDiscountUnitType')!='RATE':return None
    r=round(a/sp,4)
    for v in j['opt'].get('flatOptions') or []:
        if re.split(r'[\s/(]',v['value'].strip())[0]==z:
            d=v['buyPrice'];return (round(d/(1-r)) if r else sp+v['addPrice'],d if r else None)
    return None
