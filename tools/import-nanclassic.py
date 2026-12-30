"""난처한 클래식 수록 음악 HTML을 listening-data.js로 바꾼다.

쓰는 법:
    python3 tools/import-nanclassic.py 난처한클래식.html listening-data.js
    python3 tools/import-nanclassic.py --update listening-data.js

둘째는 원본 HTML 없이, 아래 LINKS(바꾼 영상 주소) · TRACK_COMPOSERS(곡마다 작곡가) · TITLES(바로잡은 곡 이름) · notation(표기 맞춤)만 지금 파일에 다시 적용한다.

입력 HTML은 난톡 게시판에서 모은 '난처한 클래식 · 수록 음악 듣기' 페이지다.
권(section) 안에 중요곡 모음(.comp)과 스피커 번호별 글(.row)이 들어 있다.
"""
import json
import re
import sys
from html.parser import HTMLParser

# 권 번호 -> 그 권에서 다루는 작곡가(study-data.js의 short 이름)
BOOK_COMPOSERS = {
    1: ['모차르트'],
    2: ['베토벤'],
    3: ['바흐'],
    4: ['헨델'],
    5: ['쇼팽', '리스트'],
    6: ['베르디', '바그너'],
    7: ['슈만', '브람스', '클라라 슈만'],
    8: ['차이콥스키'],
    9: ['드뷔시'],
    10: [],
}

# 여러 작곡가를 다루는 권에서, 원글 곡 이름에 작곡가가 없는 곡의 작곡가. 권 번호 -> {작곡가: 스피커 번호들}
TRACK_COMPOSERS = {
    5: {
        '쇼팽': '2-4 7-9 17-22 24-25 32 38-39 46-50 57 72',
        '리스트': '5 11-12 14 26 33-35 41-45 54-56 60-64',
        '베를리오즈': '29',
        '존 윌리엄스': '30',
    },
    6: {
        '로시니': '1',
        '도니체티': '2-3',
        '벨리니': '4',
        '베버': '5-7',
        '바그너': '9-10 12-14 16-19 25-29 44-45 57-77',
        '베르디': '11 20-24 31-43 46-56 78-86',
        '리스트': '15 30',
        '리하르트 슈트라우스': '88',
        '드뷔시': '89-90',
        '오펜바흐': '91',
    },
    7: {
        '슈베르트': '3-11',
        '슈만': '12-24 29-33 43',
        '멘델스존': '27-28',
        '브람스': '34-36 38-39 42 46 49 51-54 56-67 69-70 73-83 85-92',
        '슈만 · 브람스 · 디트리히': '40',
        '클라라 슈만': '50',
    },
}

# 유튜브에서 지워졌거나 비공개가 된 영상 -> 같은 곡의 다른 영상 (2026-12-22 확인).
YT = 'https://www.youtube.com/watch?v='
LINKS = {
    # 3권
    'lmrr3BMyqq0': 'eZCSOdi19jQ',  # 골드베르크 변주곡 (글렌 굴드)
    'PhRa3REdozw': 'vITIeoxcfdM',  # BWV 578
    'T9juM3anT1s': 'hNHWSSnw0L8',  # BWV 31
    'XHHzop0ha6Y': 'qr0f6t2UbOo',  # BWV 1048
    'ZK6-x9sdEYo': 'LHjbRMIIhuM',  # BWV 1050
    '41blIyHQ0hs': 'dHdb2TZ8Q9I',  # BWV 243a (E♭장조판)
    '38TS7EOGo9A': 'h97JE4--p84',  # BWV 147
    'XXQY2dS1Srk': 'N6sUlZa-IrU',  # BWV 1080
    'XXQY2dS1Srk&t=3211s': '3Ckkz2PD5S0',  # BWV 1080 미완성 푸가
    # 4권
    'VI6dsMeABpU': 'AKkE2TPdCt8',  # 할렐루야
    'wXxEVlvPpYc': 'KA8l5gpwoP8',  # HWV 233
    'OjMgi8tx6NY': 'LT8vYIpbBJI',  # HWV 47
    'hgoouzWghFg': 'I6vFNYJMlzs',  # 밤의 발레
    'bXM0zBeaFzg': '1K7hKxTA82s',  # HWV 15
    'EYrhRv59l78': '2qrcg2jlnqA',  # HWV 17
    'HSMeqlS5MaE': 'p3E85p2U__s',  # HWV 26
    # 5권
    'Ll3UoPRJ6HQ': '8AOXfY47L38',  # 쇼팽 Op. 21
    'azo0g3ESENY': 'm2nphE3L48k',  # S. 418
    'evs7KZK_wNs': 'avK85eeTjGo',  # 쇼팽 Op. 14
    'o-I6mDxIAu0': 'UbGI0tKriqo',  # HWV 76
    'iOD2tvNuzig': '5wMBk2J98yw',  # 봄의 소리 왈츠
    'vKzZaIU_Dso': 'dAE7sv10cvM',  # S. 385
    '4KISWOfDN7w': 'daccAK6j3T4',  # S. 419
    'ECCWGJ1QvZ8&t=59s': '5PolbFWnCoA',  # 나의 조국
    # 6권
    'MuHNngAj3-E': 'K5t1xBcljOo',  # 맥베스 몽유병 장면
    'DTHHyUDGcUE': 'afhAqMeeQJk',  # 축배의 노래
    'Fig4wnVzJOw': 'D1hEf0Yey7A',  # 가면무도회 Teco io sto
    'PurDmGweGJo': 'eiVyFu6ayVA',  # WWV 104
    'sPHlpPwoUnA': '-DJTR_Qx81w',  # 지크프리트 2막 미메의 죽음
    'sPHlpPwoUnA&t=11844s': '5zC73BtTkrk',  # 지크프리트 3막 브륀힐데의 깨어남
    'HhCMzZEHlEc&t=7799s': '1EFjFMQ0CJc',  # 파르지팔 2막 꽃처녀들
    'UPQl7AquOvw': 'a_PegMZLork',  # 버들의 노래
    'D4d88IgvhK4': '_yL2ekO1DNw',  # 차라투스트라
    # 7권
    'rT5M9wnq480': 'Nzo3atXtm54',  # 헝가리 무곡 5번
    'sdlTTS2av9g': 'uk1kwhb9TGQ',  # 브람스 Op. 1
    # 8권
    'L8Kn1nkYNCI&t=1652s': 'WQjIKkZEK7I',  # 백조의 호수 정경
    'wBca3z7bAtE': 'DPJL488cfRw',  # 라흐마니노프 Op. 30
    'JfByPqBS3GU': 'oZ5WMZUbKy4',  # 피터와 늑대
    '9AQMA0XLuAo': 'cg0M4LzEITQ',  # 쇼스타코비치 Op. 47
    # 9권
    'E9PiL5icwic': 'cmNEvSFWftc',  # 볼레로
    # 10권
    'BtLD72Uro8U': '9TJLnlVRTn0',  # 방탄소년단 스티븐 콜베어 쇼
    '77lgETdaUpE&t=183s': 'ip7zr7KQgmY',  # Please Please Me
    'BS0w3Wkric8&t=29s': '_7Pq6_cVPKk',  # 그리스인 조르바
}

# 원글에 곡 이름과 다른 영상이 걸린 곡: (권, 스피커 번호) -> 맞는 영상
WRONG_LINKS = {
    (5, 70): 'rEGOihjqO9w',  # 라흐마니노프 피아노 협주곡 2번 (원글 영상은 쇼팽 녹턴 연주)
    (5, 71): 'Ad22A-mm8xM',  # 호로비츠 모스크바 연주회 (원글 영상은 피아노 협주곡 2번)
    (5, 72): 'L-B2Sxvi4Yk',  # 호로비츠와 루빈스타인의 폴로네즈 (원글 영상은 피아노 협주곡 3번)
}


# 원본 HTML에서 끝이 잘렸거나 따옴표 짝이 안 맞는 곡 이름 -> 난톡 원글의 온전한 제목 (2026-12-23 확인)
TITLES = {
    '〈푸가의 기법〉 BWV 1080 (바흐) ’대선율 1’': "〈푸가의 기법〉 BWV 1080 (바흐) '대선율 1'",
    # 원글은 d단조로 적었지만 101번 '시계'는 D장조
    '시계의 추가 왔다 갔다 하는 소리 - 〈교향곡 101번 d단조〉 “시계” Hob.…': "시계의 추가 왔다 갔다 하는 소리 - 〈교향곡 101번 D장조〉 '시계' Hob. I:101 (하이든) 2악장",
    '〈교향곡 25번 g단조〉 K.183 1악장 - 높은 미♭에서 낮은 파#으로 떨어…': '〈교향곡 25번 g단조〉 K.183 1악장 - 높은 미♭에서 낮은 파#으로 떨어지는 부분',
    '〈교향곡 25번 g단조〉 K.183 1악장 - 음이 급상승하면서 파도처럼 요동치…': '〈교향곡 25번 g단조〉 K.183 1악장 - 음이 급상승하면서 파도처럼 요동치는 부분',
    '무조성 현대음악 - 〈달에 홀린 피에로〉 Op. 21 (쇤베르크) 1부 ‘달에 취…': "무조성 현대음악 - 〈달에 홀린 피에로〉 Op. 21 (쇤베르크) 1부 '달에 취하여'",
    "〈후궁 탈출〉 K.384 1막 ‘여자의 꽁무니만 쫓아다니는 그런 놈들은'": "〈후궁 탈출〉 K.384 1막 '여자의 꽁무니만 쫓아다니는 그런 놈들은'",
    '〈피아노 협주곡 24번 c단조〉 K.491 3악장 - 1변주 중 반음계 나타나는 …': '〈피아노 협주곡 24번 c단조〉 K.491 3악장 - 1변주 중 반음계 나타나는 부분',
    "〈돈 조반니〉 K.527 1막 '자, 손을 잡읍시다’": "〈돈 조반니〉 K.527 1막 '자, 손을 잡읍시다'",
    '〈피아노 소나타 14번 c#단조〉 Op. 27-2 "월광" 1악장 - 감7화음 아르페…': '〈피아노 소나타 14번 c#단조〉 Op. 27-2 "월광" 1악장 - 감7화음 아르페지오',
    '〈피아노 소나타 23번 f단조〉 Op. 57 "열정" 1악장 - 2주제 이후의 새로운…': '〈피아노 소나타 23번 f단조〉 Op. 57 "열정" 1악장 - 2주제 이후의 새로운 선율',
    "'사랑은 장밋빛 날개를 타고’": "'사랑은 장밋빛 날개를 타고'",
    "〈You've Got To Hide Your Love Away〉中 탬버린과 알토 …": "〈You've Got To Hide Your Love Away〉中 탬버린과 알토 플루트 소리",
    # 아래는 맞춤법과 이름을 바로잡은 것. 표기(조성 · 작품 번호 · 낫표)는 notation()이 맞춘다.
    '차이콥스키, 〈교향곡 b단조〉 No. 6 Op.74': '차이콥스키, 〈교향곡 6번 B단조〉 Op. 74',
    '안토니오 비탈리, 〈샤콘느 g단조〉': '토마소 안토니오 비탈리, 〈샤콘 G단조〉',
    '게오르크 필리프 텔레만, 〈타펠무지크〉': '게오르크 필리프 텔레만, 〈식탁 음악(타펠무지크)〉',
    '〈신나는 사냥은 나의 즐거움이라〉 BWV208 중 ‘양들은 평안히 풀을 뜯고’': "〈신나는 사냥은 나의 즐거움이어라〉 BWV 208 중 '양들은 평안히 풀을 뜯고'",
    '〈마니피카트 E♭장조〉 BWV243': '〈마니피카트〉 BWV 243',  # E♭장조는 처음 판(243a), 243은 D장조
    '〈미사 b단조〉 BWV232': '〈B단조 미사〉 BWV 232',
    "모차르트 〈마술피리〉 KV 620 중 아리아 '밤의 여왕'": "모차르트 〈마술 피리〉 K. 620 중 '밤의 여왕의 아리아'",
    "헨델 〈리날도〉 HWV 7 중 '울게 하소서' -레치타티보에 이어지는 아리아": "헨델 〈리날도〉 HWV 7 중 '울게 하소서' - 레치타티보에 이어지는 아리아",
    '헨델 〈트리오 소나타〉 HWV 387 op.2, No.2': '헨델 〈트리오 소나타〉 HWV 387, Op. 2 No. 2',
    '라모의 트라제디 〈우아한 인도의 나라들〉 중 지진 장면': '라모의 오페라 발레 〈우아한 인도의 나라들〉 중 지진 장면',
    '차이콥스키 〈백조의 호수〉 에 사용된 디베르티스망': '차이콥스키 〈백조의 호수〉에 쓰인 디베르티스망',
    "퍼셀 〈디도와 아이네아스〉 중 '내가 땅에 묻힐 때'": "퍼셀 〈디도와 에네아스〉 중 '내가 땅에 묻힐 때'",
    '퍼셀 〈요정 여왕〉 Z. 629': '퍼셀 〈요정의 여왕〉 Z. 629',
    '헨델 〈줄리어스 시저〉 HWV 17': '헨델 〈줄리오 체사레(줄리어스 시저)〉 HWV 17',
    "헨델 〈줄리어스 시저〉 HWV 17 중 아리아 '사랑하는 그대 눈동자'": "헨델 〈줄리오 체사레(줄리어스 시저)〉 HWV 17 중 아리아 '사랑하는 그대 눈동자'",
    '헨델 〈사제 사독〉 HWV 258 버킹엄 궁 공연 실황': '헨델 〈사제 자독〉 HWV 258, 버킹엄 궁전 공연 실황',
    "헨델 〈왕실의 불꽃놀이〉 HWV 351 중 '서곡'": "헨델 〈왕궁의 불꽃놀이 음악〉 HWV 351 중 '서곡'",
    "헨델 〈왕실의 불꽃놀이〉 HWV 351 중 '환희'": "헨델 〈왕궁의 불꽃놀이 음악〉 HWV 351 중 '환희'",
    '파가니니 〈바이올린 협주곡 2번 b단조〉 Op.7의 3악장': '파가니니 〈바이올린 협주곡 2번 B단조〉 Op. 7 3악장',
    '엑토르 베를리오즈의 〈환상교향곡〉': '엑토르 베를리오즈의 〈환상 교향곡〉',
    "〈환상교향곡〉의 '고정 악상'": "〈환상 교향곡〉의 '고정 악상'",
    '펠릭스 멘델스존의 〈결혼행진곡〉': '펠릭스 멘델스존의 〈결혼 행진곡〉',
    "'결혼행진곡'": "'결혼 행진곡'",
    "〈피아노 소나타 2번 b♭단조〉 Op.35 3악장 '장송행진곡'": "〈피아노 소나타 2번 B♭단조〉 Op. 35 3악장 '장송 행진곡'",
    '〈단테를 읽고, 소나타 풍의 환상곡〉 S.161 No.7': '〈단테를 읽고, 소나타풍의 환상곡〉 S. 161 No. 7',
    '차이콥스키의 〈피아노 협주곡 1번 b♭ 단조 〉 Op.23': '차이콥스키의 〈피아노 협주곡 1번 B♭단조〉 Op. 23',
    '〈피아노 소나타 b♭〉 WWV21': '〈피아노 소나타 B♭장조〉 WWV 21',
    '슈트라우스의 〈자라투스트라는 이렇게 말했다〉': '리하르트 슈트라우스의 〈차라투스트라는 이렇게 말했다〉',
    "〈펠리아스와 멜리장드〉의 '탑의 이중창'": "〈펠레아스와 멜리장드〉의 '탑의 이중창'",
    "〈지옥의 오르페〉의 '지옥의 갤럽'": "〈지옥의 오르페우스〉의 '지옥의 갤럽'",
    "멘델스존의 〈교향곡 4번 '이탈리아'〉 Op.56": "멘델스존의 〈교향곡 4번 '이탈리아'〉 Op. 90",
    '〈바이올린 협주곡 1번 D장조〉 Op.77': '〈바이올린 협주곡 D장조〉 Op. 77',
    '〈바이올린 협주곡 1번 D장조〉의 2악장 도입부': '〈바이올린 협주곡 D장조〉의 2악장 도입부',
    '그리그의 〈피아노 협주곡 1번〉 Op.16': '그리그의 〈피아노 협주곡 A단조〉 Op. 16',
    "그리그의 〈농민 무곡 '슬래터' 〉 Op.72": "그리그의 〈농민 무곡 '슬래터'〉 Op. 72",
    '스메타나의 〈오페라 팔려간 신부〉 중 서곡': '스메타나의 오페라 〈팔려 간 신부〉 중 서곡',
    '스메타나의 〈교향시 나의 조국〉 No.2 중 2악장 몰다우': "스메타나의 연작 교향시 〈나의 조국〉 중 2번 '몰다우'",
    '악기의 〈오케스트리온의 작동방식〉': '악기 오케스트리온의 작동 방식',
    '〈러시아 민요 들판에 서 있는 자작나무〉': '러시아 민요 〈들판에 서 있는 자작나무〉',
    '스크랴빈의 〈교향시 프로메테우스〉 Op.60': '스크랴빈의 교향시 〈프로메테우스〉 Op. 60',
    '스트라빈스키의 〈봄의 제전 모음곡〉 K015': '스트라빈스키의 〈봄의 제전〉 K015',
    '프로코피예프의 영화 음악 〈알렉산드르 넵스키〉 Op.83': '프로코피예프의 칸타타 〈알렉산드르 넵스키〉 Op. 78',
    '하차투리안의 〈가면 무도회 모음곡〉 중 1악장 왈츠': '하차투리안의 〈가면무도회 모음곡〉 중 1악장 왈츠',
    '하차투리안의 〈‘종’ 교향곡 2번〉': "하차투리안의 〈교향곡 2번 '종'〉",
    '드뷔시의〈펠레아스와 멜리장드〉3막 1장 〈난 머리카락을 탑의 바닥까지 늘어뜨릴 수 있어요〉': "드뷔시의 〈펠레아스와 멜리장드〉 3막 1장 '난 머리카락을 탑의 바닥까지 늘어뜨릴 수 있어요'",
    '라벨의《거울》 M.43 中 〈바다 위 작은 배〉': "라벨의 《거울》 M. 43 중 '바다 위 작은 배'",
    "〈티토 황제의 자비〉 K.621 1막 '아, 첫사랑을 용서해주오'": "〈티토 황제의 자비〉 K. 621 1막 '아, 첫사랑을 용서해 주오'",
    '프리드리히 2세가 바흐에게 내려준 주제': '프리드리히 2세가 바흐에게 내려 준 주제',
    '〈피아노, 바이올린, 비올라, 첼로를 위한 4중주〉 1번 WoO 36-1 2악장': '〈피아노, 바이올린, 비올라, 첼로를 위한 4중주〉 1번 WoO 36 No. 1 2악장',
    '라인강의 세 요정이 황금을 돌려달라고 호소하는 소리': '라인강의 세 요정이 황금을 돌려 달라고 호소하는 소리',
    '존 케이지의 〈주역음악〉': '존 케이지의 〈변화의 음악(주역음악)〉',
    '밥 딜런의 〈라이크 어 롤링 스톤스〉': '밥 딜런의 〈라이크 어 롤링 스톤〉',
    '롤링스톤스의 〈새티스팩션〉': '롤링 스톤스의 〈새티스팩션〉',
    '존 레논의 〈이매진〉': '존 레넌의 〈이매진〉',
    '비틀스의 〈Back in the U.S.S.R〉': '비틀스의 〈Back in the U.S.S.R.〉',
}


def notation(title):
    """곡 이름을 사이트 표기로 맞춘다: 조성은 C단조 · F♯단조, 작품 번호는 Op. 27 No. 2 · K. 183 · BWV 1068, 작품 이름은 낫표."""
    title = re.sub(r'[’‘]', "'", title)
    title = re.sub(r'[“”"]', "'", title)
    title = re.sub(r'(?<![A-Za-z])([a-hA-H])([#♯b♭]?)\s?(단조|장조)', lambda m: m[1].upper() + m[2].replace('#', '♯').replace('b', '♭') + m[3], title)
    title = title.replace('파#', '파♯')
    title = re.sub(r'\b[Oo]p\. ?(\d+[a-z]?)-(\d+)', r'Op. \1 No. \2', title)
    title = re.sub(r'\b[Oo]p\. ?(\d+[a-z]?),? ?[Nn]o\. ?(\d+)', r'Op. \1 No. \2', title)
    title = re.sub(r'\b[Oo]p\. ?(\d)', r'Op. \1', title)
    title = re.sub(r'\bNo\. ?(\d)', r'No. \1', title)
    title = re.sub(r'\bKV? ?\. ?(\d)|\bKV (\d)', lambda m: 'K. ' + (m[1] or m[2]), title)
    title = re.sub(r'\b(D|S|L|M|Z)\. ?(\d)', r'\1. \2', title)
    title = re.sub(r'\b(BWV|HWV|WWV|WoO|TH)\.? ?(\d)', r'\1 \2', title)
    title = re.sub(r'(\d)[~\-](\d+)(?=$| )', r'\1–\2', title) if re.search(r'BWV|HWV', title) else title
    title = re.sub(r'(중주|교향곡|소나타) ?(?=\d+번)', r'\1 ', title)
    title = re.sub(r'(현악|피아노|클라리넷|호른|관악) ?(\d)중주', r'\1 \2중주', title)
    for kind in ('오페라', '발레', '환상 서곡', '교향시', '가곡', '서곡'):
        title = title.replace('〈' + kind + ' ', kind + ' 〈')
    title = title.replace('「환상서곡 햄릿」', '환상 서곡 「햄릿」').replace('마이 스윗 로드', '마이 스위트 로드')
    title = title.replace('마술피리', '마술 피리').replace('나의 즐거움이라〉', '나의 즐거움이어라〉').replace('〈A♭장조 폴로네즈〉', '〈폴로네즈 A♭장조〉').replace('〈이스터 소나타', '〈부활절 소나타')
    title = title.replace('〈교향곡 만프레드〉', '〈만프레드 교향곡〉').replace("〈교향곡 5번 '운명'〉 Op. 64", '〈교향곡 5번〉 Op. 64')
    title = re.sub(r'\s*中\s*', ' 중 ', title)
    title = re.sub(r'[〈《『]', '「', title)
    title = re.sub(r'[〉》』]', '」', title)
    title = re.sub(r'(?<=[가-힣])「', ' 「', title)
    title = re.sub(r'」(?=[A-Z0-9])', '」 ', title)
    title = re.sub(r'」(?=오케스트라|첫)', '」 ', title)
    return re.sub(r'\s+', ' ', title).strip()


def number_set(text):
    numbers = set()
    for part in text.split():
        first, _, last = part.partition('-')
        numbers.update(range(int(first), int(last or first) + 1))
    return numbers


def apply_fixes(books):
    """바꾼 영상 주소, 곡마다 작곡가, 바로잡은 곡 이름을 넣는다. 여러 번 돌려도 결과가 같다."""
    changed = 0
    for book in books:
        composers = {}
        for name, numbers in TRACK_COMPOSERS.get(book['number'], {}).items():
            composers.update(dict.fromkeys(number_set(numbers), name))
        # 할렐루야 한 곡으로 가던 '재생 링크'는 1번 곡과 같은 영상이라 뺀다.
        book['playlists'] = [item for item in book['playlists'] if 'VI6dsMeABpU' not in item['url']]
        for track in book['tracks'] + book['key']:
            new = WRONG_LINKS.get((book['number'], track['no'])) or LINKS.get(track['url'].replace(YT, ''))
            if new and track['url'] != YT + new:
                track['url'] = YT + new
                changed += 1
            if track['no'] in composers:
                track['by'] = composers[track['no']]
            track['title'] = notation(TITLES.get(track['title'], track['title']))
        # 4권 37번이 원글에서 맨 끝에 있어 번호 차례로 놓는다.
        book['tracks'].sort(key=lambda track: track['no'])
    return changed


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sections = []
        self.section = None
        self.comp = None
        self.item = None
        self.capture = None
        self.buffer = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        cls = attrs.get('class', '')
        if tag == 'section':
            self.section = {'title': '', 'comps': [], 'rows': []}
            self.sections.append(self.section)
        elif self.section is None:
            return
        elif tag == 'h2':
            self.start('h2')
        elif tag == 'div' and cls == 'comp':
            self.comp = {'name': '', 'post': '', 'items': []}
            self.section['comps'].append(self.comp)
        elif tag == 'span' and cls == 'compname':
            self.start('compname')
        elif tag == 'div' and cls in ('sub', 'row'):
            self.item = {'label': '', 'title': '', 'url': '', 'post': '', 'kind': cls}
            if cls == 'sub':
                self.comp['items'].append(self.item)
            else:
                self.section['rows'].append(self.item)
                self.comp = None
        elif tag == 'span' and cls == 'lab':
            self.start('label')
        elif tag == 'a' and 'song' in cls:
            self.item['url'] = attrs.get('href', '')
            self.start('title')
        elif tag == 'span' and cls == 'nolink':
            self.start('title')
        elif tag == 'a' and cls == 'orig':
            if self.item is not None and self.item['kind'] == 'row':
                self.item['post'] = attrs.get('href', '')
            elif self.comp is not None:
                self.comp['post'] = attrs.get('href', '')

    def start(self, what):
        self.capture = what
        self.buffer = ''

    def handle_endtag(self, tag):
        if not self.capture or tag not in ('h2', 'span', 'a'):
            return
        text = re.sub(r'\s+', ' ', self.buffer).strip()
        if self.capture == 'h2':
            self.section['title'] = text
        elif self.capture == 'compname':
            self.comp['name'] = text
        elif self.capture == 'label':
            self.item['label'] = text
        elif self.capture == 'title':
            self.item['title'] = text
        self.capture = None

    def handle_data(self, data):
        if self.capture:
            self.buffer += data


def tidy(title):
    title = title.replace('<', '〈').replace('>', '〉')
    title = re.sub(r'\s*\(목록 링크\)$', '', title)
    return re.sub(r'\s+', ' ', title).strip()


def plain(title):
    """곡 이름 비교용: 띄어쓰기 · 괄호 · 따옴표를 뺀다."""
    return re.sub(r'[\s〈〉<>《》「」『』\'"‘’“”·,.()]', '', title).lower()


def parse_track(item):
    """스피커 번호 · 쪽수 · 곡명을 나눈다. 번호를 못 찾으면 no는 None."""
    label, title = item['label'], item['title']
    page = ''
    match = re.fullmatch(r'스피커 0*(\d+)번', label)
    if match:
        return int(match.group(1)), label, page, tidy(title)
    # QR 갱신본: "스피커 4번 (p.81) : 〈미제레레〉"
    match = re.match(r'스피커 0*(\d+)번\s*\(p\.(\d+)\)\s*:\s*(.*)', title)
    if match:
        return int(match.group(1)), '스피커 %s번' % match.group(1), 'p.' + match.group(2), tidy(match.group(3))
    # "10권 스피커 048번 ○○, 049번 : △△" 처럼 두 곡을 한 글에 묶은 경우
    match = re.match(r'\d+권 스피커 0*(\d+)번 (.*?), 0*(\d+)번\s*:\s*(.*)', title)
    if match:
        return int(match.group(1)), '스피커 %s·%s번' % (match.group(1), match.group(3)), page, tidy(match.group(2) + ' · ' + match.group(4))
    # "2권 스피커 01번 ~ 04번 : ○○", "4권 스피커 37권 : ○○"(원글의 오타)
    match = re.match(r'\d+권 스피커 0*(\d+)(?:번|권)?\s*(?:~\s*0*(\d+)번)?\s*:\s*(.*)', title)
    if match:
        first, last = match.group(1), match.group(2)
        shown = '스피커 %s–%s번' % (first, last) if last else '스피커 %s번' % first
        return int(first), shown, page, tidy(match.group(3))
    match = re.match(r'(.*?삽입곡)\s*:\s*(.*)', title)
    if match:
        return None, '콘서트 프리뷰', page, tidy(match.group(2))
    return None, label, page, tidy(title)


def build(sections):
    books = []
    for index, section in enumerate(sections):
        match = re.match(r'(\d+)권 · (.*?)\s+(\d+)개 글$', section['title'])
        # 권 번호가 없는 묶음(콘서트 프리뷰 같은 '기타')은 넣지 않는다.
        if not match:
            continue
        number, name, posts = int(match.group(1)), match.group(2), int(match.group(3))
        book = {
            'id': str(number),
            'number': number,
            'name': name,
            'posts': posts,
            'composers': BOOK_COMPOSERS.get(number, []),
            'key': [],
            'keyPosts': [],
            'playlists': [],
            'tracks': [],
        }
        # 중요곡: 1권은 쪽수가 있는 2023 갱신본만, 10권은 ①②를 번호순으로 합친다.
        comps = section['comps']
        if any('갱신본' in comp['name'] for comp in comps):
            comps = [comp for comp in comps if '갱신본' in comp['name']]
        for comp in comps:
            if comp['post']:
                book['keyPosts'].append(comp['post'])
            for item in comp['items']:
                no, label, page, title = parse_track(item)
                if no is None and ('재생' in title or 'playlist' in item['url']):
                    book['playlists'].append({'title': title, 'url': item['url']})
                    continue
                book['key'].append({'no': no, 'label': label, 'page': page, 'title': title, 'url': item['url']})
        book['key'].sort(key=lambda track: (track['no'] is None, track['no'] or 0))
        for item in section['rows']:
            no, label, page, title = parse_track(item)
            book['tracks'].append({'no': no, 'label': label, 'page': page, 'title': title, 'url': item['url'], 'post': item['post']})
        # 중요곡 번호가 원글에서 잘못 적힌 경우(예: 1권 레퀴엠이 59번)를 곡 이름이 같은 수록곡 번호로 바로잡는다.
        by_title = {plain(track['title']): track for track in book['tracks'] if track['no'] is not None}
        for track in book['key']:
            same = by_title.get(plain(track['title']))
            if same and same['no'] != track['no']:
                track['no'], track['label'] = same['no'], same['label']
        book['key'].sort(key=lambda track: (track['no'] is None, track['no'] or 0))
        # 중요곡에 있는 쪽수를 같은 번호의 수록곡에도 붙인다.
        pages = {track['no']: track['page'] for track in book['key'] if track['page']}
        for track in book['tracks']:
            if not track['page'] and track['no'] in pages:
                track['page'] = pages[track['no']]
        books.append(book)
    return books


HEADER = '// 난처한 클래식 수록 음악 목록. tools/import-nanclassic.py로 만든다.\nwindow.CLASSIC_LISTENING_DATA = '


def main():
    source, target = sys.argv[1], sys.argv[2]
    if source == '--update':
        with open(target, encoding='utf-8') as handle:
            data = json.loads(handle.read()[len(HEADER):].rstrip().rstrip(';'))
    else:
        page = Page()
        with open(source, encoding='utf-8') as handle:
            page.feed(handle.read())
        data = {
            'source': '난처한 클래식 · 난톡 게시판 「수록 음악 듣기」 모음',
            'books': build(page.sections),
        }
    print('바꾼 영상 주소 %d개' % apply_fixes(data['books']))
    with open(target, 'w', encoding='utf-8') as handle:
        handle.write(HEADER + json.dumps(data, ensure_ascii=False, indent=2) + ';\n')
    for book in data['books']:
        print('%-10s 수록곡 %3d · 중요곡 %2d · 재생목록 %d' % (book['id'] + ' ' + book['name'], len(book['tracks']), len(book['key']), len(book['playlists'])))


if __name__ == '__main__':
    main()
