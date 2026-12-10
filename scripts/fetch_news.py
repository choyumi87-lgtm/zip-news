#!/usr/bin/env python3
"""Retrieve Korean real estate headlines from Google News RSS; stdlib only."""
import datetime as dt
import email.utils
import html
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from difflib import SequenceMatcher
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / 'data' / 'news.json'
QUERIES = [
    '(부동산 OR 아파트 OR 주택시장) when:3d',
    '(아파트값 OR 집값 OR 실거래가 OR 전세가) when:3d',
    '(부동산 정책 OR 토지거래허가 OR 규제지역 OR 국토교통부) when:3d',
    '(재건축 OR 재개발 OR 정비사업 OR 재초환) when:3d',
    '(아파트 분양 OR 청약 경쟁률 OR 분양가) when:3d',
    '(종부세 OR 양도세 OR 주택담보대출 OR DSR) when:3d',
    '(주택 공급 OR GTX OR 철도 호재 OR 입주 물량) when:3d',
    '(전세 OR 월세 OR 임대차) when:3d',
]
CATS = {
    '정책·규제':['토허제','토지거래허가','규제','정부','국토부','국토교통부','대책','정책','허가구역'],
    '재건축·재개발':['재건축','재개발','정비사업','조합','재초환','리모델링','재정비','용적률'],
    '청약·분양':['청약','분양','당첨','경쟁률','분양가','공급가'],
    '세금·대출':['종부세','보유세','양도세','취득세','대출','금리','dsr','담보','세금'],
    '공급·교통':['공급','착공','준공','입주','택지','gtx','철도','지하철','노선','역세권'],
    '임대차':['전세','월세','임대차','전셋값','임대료','보증금'],
    '집값·거래':['집값','아파트값','실거래','매매','하락','상승','거래량','신고가','공시가격'],
}
STOP={'아파트','부동산','서울','정부','주택','시장','단지','가격','기자','오늘','올해','내년','전망','지난','뉴스','관련','공급'}

def clean(s):
    return re.sub(r'\s+',' ',re.sub(r'<[^>]*>',' ',html.unescape(s or ''))).strip()

def date_iso(s):
    try:
        v=email.utils.parsedate_to_datetime(s)
        if v.tzinfo is None: v=v.replace(tzinfo=dt.timezone.utc)
        return v.astimezone(dt.timezone.utc).isoformat()
    except (TypeError,ValueError): return ''

def classify(title,excerpt):
    txt=(title+' '+excerpt[:90]).lower()
    scores={cat:sum(2 if w.lower() in title.lower() else 1 for w in words if w.lower() in txt) for cat,words in CATS.items()}
    best=max(scores,key=scores.get)
    return best if scores[best] else '기타'

def score(title):
    n=45
    if re.search(r'\d[\d,.]*(?:억|조|만|%|배|가구|채|원)',title):n+=15
    if re.search(r'\d+(?:\.\d+)?%',title):n+=7
    for words,weight in [(['폭등','급등','폭락','급락','역전','뒤집','충격','비상','반전','사상 최대'],11),(['최고','최저','처음','역대','최대','최소','급증','급감','논란','갈등'],7),(['강남','서울','수도권','반포','잠실','압구정','GTX','재건축','청약'],4)]:
        n+=min(14,sum(weight for w in words if w.lower() in title.lower()))
    if any(w in title for w in ['?','…','!','왜','어쩌나','무슨','대체']):n+=7
    if any(w in title for w in ['집값','분양가','세금','대출','부담금']):n+=5
    return min(99,n)

def tokens(s):
    return {w for w in re.sub(r'[^0-9가-힣a-zA-Z ]',' ',s.lower()).split() if len(w)>1 and w not in STOP}

def similar(a,b):
    x,y=tokens(a),tokens(b)
    if len(x&y)>=3 and len(x&y)/max(1,min(len(x),len(y)))>=.70:return True
    return SequenceMatcher(None,re.sub(r'\s+','',a),re.sub(r'\s+','',b)).ratio()>=.85

def get_feed(query):
    args=urllib.parse.urlencode({'q':query,'hl':'ko','gl':'KR','ceid':'KR:ko'})
    request=urllib.request.Request('https://news.google.com/rss/search?'+args,headers={'User-Agent':'Mozilla/5.0 ZIP-NEWS/1.0','Accept':'application/rss+xml,application/xml'})
    with urllib.request.urlopen(request,timeout=25) as response:root=ET.fromstring(response.read(1800000))
    result=[]
    for item in root.findall('./channel/item'):
        raw=clean(item.findtext('title'))
        parts=raw.rsplit(' - ',1)
        title,source=(parts[0],parts[1]) if len(parts)==2 else (raw,'언론사 미상')
        link=(item.findtext('link') or '').strip()
        published=date_iso(item.findtext('pubDate'))
        if not title or not link.startswith('https://') or not published:continue
        age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(published)).total_seconds()
        if age>7*86400 or age< -1800:continue
        excerpt=clean(item.findtext('description'))[:220]
        result.append({'id':(item.findtext('guid') or link).strip()[:500], 'title':title,'source':source,'link':link,'published':published,'category':classify(title,excerpt),'excerpt':excerpt if excerpt!=title else '','score':score(title),'relatedCount':0})
    return result

def main():
    rows=[];errors=[]
    for query in QUERIES:
        try:rows.extend(get_feed(query))
        except (OSError,ET.ParseError,ValueError) as err:errors.append(str(err)[:120])
        time.sleep(.5)
    exact={}
    for r in rows:
        key=re.sub(r'\s+','',r['title']).lower()
        if key not in exact or r['published']>exact[key]['published']:exact[key]=r
    grouped=[]
    for r in sorted(exact.values(),key=lambda x:x['published'],reverse=True):
        match=next((x for x in grouped if similar(x['title'],r['title'])),None)
        if match:match['relatedCount']+=1
        else:grouped.append(r)
    grouped=grouped[:300]
    if not grouped:raise RuntimeError('No usable RSS articles; previous data preserved. '+str(errors[:3]))
    payload={'updatedAt':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),'count':len(grouped),'articles':grouped,'source':'Google News RSS 검색 결과','notes':'숏츠 점수는 제목의 수치와 키워드를 평가하며 실제 조회수를 예측하지 않습니다.'}
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Saved',len(grouped),'stories; feed errors:',errors[:3])

if __name__=='__main__':main()
