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

def old_score(title):
    n=45
    if re.search(r'\d[\d,.]*(?:억|조|만|%|배|가구|채|원)',title):n+=15
    if re.search(r'\d+(?:\.\d+)?%',title):n+=7
    for words,weight in [(['폭등','급등','폭락','급락','역전','뒤집','충격','비상','반전','사상 최대'],11),(['최고','최저','처음','역대','최대','최소','급증','급감','논란','갈등'],7),(['강남','서울','수도권','반포','잠실','압구정','GTX','재건축','청약'],4)]:
        n+=min(14,sum(weight for w in words if w.lower() in title.lower()))
    if any(w in title for w in ['?','…','!','왜','어쩌나','무슨','대체']):n+=7
    if any(w in title for w in ['집값','분양가','세금','대출','부담금']):n+=5
    return min(99,n)

def potential_score(title):
    """Heuristic out of 40, not a prediction of YouTube performance."""
    points = 8
    if re.search(r'\d[\d,.]*(?:억|조|만|%|배|가구|채|원)', title): points += 9
    if re.search(r'\d+(?:\.\d+)?%', title): points += 3
    if any(w in title for w in ['역전','반전','급등','급락','폭등','폭락','논란','갈등','충격','반발','무산','폭탄','뒤집']): points += 9
    if any(w.lower() in title.lower() for w in ['서울','강남','수도권','GTX','재건축','청약','집값','종부세','대출']): points += 6
    if any(w in title for w in ['?','…','왜','어쩌나','대체','결국']): points += 5
    return min(40, points)

def novelty_score(row, previous_rows):
    """Compare earlier coverage during the 72 hours preceding this story.

    This measures *news coverage* only, not whether a YouTube short was made.
    """
    current=dt.datetime.fromisoformat(row['published'])
    older=[]
    for other in previous_rows:
        if other['id']==row['id'] or other['title']==row['title']: continue
        try: other_time=dt.datetime.fromisoformat(other['published'])
        except (TypeError,ValueError,KeyError): continue
        hours=(current-other_time).total_seconds()/3600
        if 0 < hours <= 72 and similar(row['title'],other['title']): older.append(other)
    if len(older)>=3: return 0,'반복 보도',len(older)
    if len(older)>=1: return 10,'유사 보도 있음',len(older)
    return 25,'새 이슈 후보',0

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
        result.append({'id':(item.findtext('guid') or link).strip()[:500], 'title':title,'source':source,'link':link,'published':published,'category':classify(title,excerpt),'excerpt':excerpt if excerpt!=title else '','score':0,'relatedCount':0})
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
    unique=sorted(exact.values(),key=lambda x:x['published'],reverse=True)
    # Preserve seven days of earlier headlines across scheduled runs. These are
    # comparison candidates only: no full-text copies, engagement numbers or images.
    history_path=OUTPUT.parent/'headline_history.json'
    history=[]
    if history_path.exists():
        try: history=json.loads(history_path.read_text(encoding='utf-8')).get('headlines',[])
        except (OSError,ValueError,TypeError): history=[]
    now=dt.datetime.now(dt.timezone.utc)
    fresh=[]
    for h in history:
        if not all(h.get(k) for k in ('title','id','published')): continue
        try:
            if 0 <= (now-dt.datetime.fromisoformat(h['published'])).total_seconds() < 7*86400: fresh.append(h)
        except (ValueError,TypeError): pass
    history=fresh
    candidate_by_id={h['id']:h for h in history}
    for row in unique: candidate_by_id[row['id']]={k:row[k] for k in ('id','title','published')}
    candidates=list(candidate_by_id.values())
    grouped=[]
    for r in unique:
        match=next((x for x in grouped if similar(x['title'],r['title'])),None)
        if match:match['relatedCount']+=1
        else:grouped.append(r)
    grouped=grouped[:300]
    if not grouped:raise RuntimeError('No usable RSS articles; previous data preserved. '+str(errors[:3]))
    for row in grouped:
        potential=potential_score(row['title'])
        novelty,label,related=novelty_score(row,candidates)
        row['score']=potential+novelty  # Available evidence: at most 65/100
        row['potentialScore']=potential
        row['noveltyScore']=novelty
        row['noveltyLabel']=label
        row['priorCoverageCount']=related
        row['engagementScore']=None
        row['engagementStatus']='데이터 없음'
        row['scoreAvailableMax']=65
        row['scoreMax']=100
        row['scoreCoveragePercent']=65
        row['scoreReasons']=[
            '제목 기반 숏츠 적합성: '+str(potential)+'/40점 (규칙 기반 추정)',
            '72시간 뉴스 중복도: '+str(novelty)+'/25점 ('+label+')',
            '기사 조회수·좋아요·댓글 수: 데이터 없음 (35점 미평가)'
        ]
    payload={'updatedAt':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
             'count':len(grouped),'articles':grouped,'source':'Google News RSS 검색 결과',
             'scoreModelVersion':2,
             'notes':'표시 점수는 평가 가능한 최대 65점 중 획득점수입니다. 참여도 35점은 실제 데이터를 확보하지 못해 미평가하며, 신규성은 뉴스 보도 기준(숏츠 제작 여부 아님)입니다.'}
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    history_path.write_text(json.dumps({'updatedAt':payload['updatedAt'],'headlines':candidates[:1400]},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    OUTPUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Saved',len(grouped),'stories; feed errors:',errors[:3])

if __name__=='__main__':main()
