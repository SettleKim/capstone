"""컴포넌트 설계서 1.1 궤적 분석(SS_UCD_010) 서브시스템 구조도 — 1.3 에서 다시 그림.

사용법: python docs/diagrams/fig_comp_sub010.py <출력.png>
        → docx 의 word/media/image1.png 자리(1.1 의 그림)에 넣는다.

1.2 까지의 그림은 팀이 만든 것(원본 스크립트 없음)이라 같은 크기(1728×725) · 같은 모양(Noto Sans KR,
회색 둥근 상자 · 타원 액터 · 무라벨 화살표, fig_comp_uc010_06.py 와 같은 그리기)으로 다시 그렸다.

왜 다시 그렸나(2026-11-13 정합성 검토): 컴포넌트 1.1 이 유스케이스 명세서 1.2 를 받아 "첫 운영 모델 설정은
010-06 의 마지막 단계"로 고칠 때 1.4 의 06 그림만 다시 그렸고, 이 서브시스템 그림에는
분석 담당자 → SS_CO_060 Decision Engine(set_model) 화살표가 빠져 있었다. 본문 1.1 은 "분석 담당자가 고른
모델을 처음 운영 모델로 올리고(set_model)"라고 쓰고, 06 그림 · 클래스 설계서 SS_SD_010-06 은 분석 담당자가
set_model 을 직접 부른다.

원래 배치에 화살표만 더하면 040 → 060 · 040 → 090 선 사이로 들어가야 해 선이 엇갈린다. 그래서 가운데 열을
020 · 040 · 060, 오른쪽 열을 010 · 090 · 030 으로 다시 놓았다(엇갈리는 선 없음). 화살표 12개:
  분석 담당자 → 010 · 020 · 040 · 060(새로 더함)
  020 → 010,  040 → 020 · 010 · 090 · 030 · 060,  060 → 030,  010 → 공개 궤적 데이터셋
"""
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1728, 725
FONT = r'C:\Windows\Fonts\NotoSansKR-Regular.ttf'
f = ImageFont.truetype(FONT, 25)
img = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(img)
FILL, LINE, ARROW, INK = '#eeeeee', '#8a8a8a', '#555555', '#222222'


def box(x1, y1, x2, y2, lines):
    d.rounded_rectangle([x1, y1, x2, y2], radius=22, fill=FILL, outline=LINE, width=2)
    hs = 31
    y = (y1 + y2) / 2 - hs * len(lines) / 2
    for s in lines:
        w = d.textlength(s, font=f)
        assert w < x2 - x1 - 16, s
        d.text(((x1 + x2) / 2 - w / 2, y), s, font=f, fill=INK)
        y += hs


def arrow(*pts):
    """꺾은선 화살표 — 마지막 구간 끝에 화살촉."""
    for p, q in zip(pts, pts[1:]):
        d.line([p[0], p[1], q[0], q[1]], fill=ARROW, width=2)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    s = 15
    a = (x2 - ux * s - uy * s * .45, y2 - uy * s + ux * s * .45)
    b = (x2 - ux * s + uy * s * .45, y2 - uy * s - ux * s * .45)
    d.polygon([(x2, y2), a, b], fill=ARROW)


# 액터
d.ellipse([28, 282, 290, 378], fill='#f2f2f2', outline=LINE, width=2)
w = d.textlength('분석 담당자', font=f)
d.text((159 - w / 2, 312), '분석 담당자', font=f, fill=INK)

box(430, 58, 700, 156, ['SS_CO_020', 'Feature Extractor'])
box(430, 281, 700, 379, ['SS_CO_040', 'Model Analyzer'])
box(430, 560, 700, 658, ['SS_CO_060', 'Decision Engine'])
box(1060, 58, 1350, 156, ['SS_CO_010', 'Trajectory Manager'])
box(1060, 400, 1330, 498, ['SS_CO_090', 'History Manager'])
box(1060, 587, 1330, 685, ['SS_CO_030', 'Prediction Model'])

# 공개 궤적 데이터셋(원통)
x1, y1, x2, y2 = 1436, 58, 1700, 156
d.rectangle([x1, y1 + 10, x2, y2 - 6], fill='#f2f2f2')
d.line([x1, y1 + 10, x1, y2 - 6], fill=LINE, width=2)
d.line([x2, y1 + 10, x2, y2 - 6], fill=LINE, width=2)
d.arc([x1, y2 - 16, x2, y2 + 4], 0, 180, fill=LINE, width=2)
d.ellipse([x1, y1, x2, y1 + 20], fill='#f2f2f2', outline=LINE, width=2)
w = d.textlength('공개 궤적 데이터셋', font=f)
d.text(((x1 + x2) / 2 - w / 2, 92), '공개 궤적 데이터셋', font=f, fill=INK)

arrow((205, 287), (330, 22), (1205, 22), (1205, 56))     # 분석 담당자 → 010 (적재 · 검증)
arrow((252, 296), (428, 128))                            # 분석 담당자 → 020 (특징 추출)
arrow((290, 330), (428, 330))                            # 분석 담당자 → 040 (학습 · 평가 · 기준 도출 · 재학습)
arrow((252, 364), (428, 590))                            # 분석 담당자 → 060 (set_model — 010-06 기본 8~9)
arrow((700, 107), (1058, 107))                           # 020 → 010
arrow((565, 281), (565, 158))                            # 040 → 020
arrow((700, 300), (1075, 158))                           # 040 → 010
arrow((700, 340), (1058, 440))                           # 040 → 090
arrow((700, 368), (1058, 612))                           # 040 → 030
arrow((565, 379), (565, 558))                            # 040 → 060
arrow((700, 625), (1058, 648))                           # 060 → 030
arrow((1350, 107), (1434, 107))                          # 010 → 공개 궤적 데이터셋
img.save(sys.argv[1] if len(sys.argv) > 1 else 'sub010.png')
print('saved', img.size)
