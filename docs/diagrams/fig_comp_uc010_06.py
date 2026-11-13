"""컴포넌트 설계서 1.4 유스케이스별 구조도 06(SS_UCD_010-06 판정 기준 도출) — 1.1 에서 다시 그림.

사용법: python docs/diagrams/fig_comp_uc010_06.py <출력.png>
        → docx 의 word/media/image9.png 자리(1.4 의 06 그림)에 넣는다.

1.0 그림은 팀이 만든 것(원본 스크립트 없음)이라 같은 모양(1024px 폭, Noto Sans KR, 회색 둥근 상자 · 타원 액터 ·
무라벨 화살표)으로 다시 그렸다. 1.1 에서 바뀐 것: 유스케이스 명세서 1.2 가 010-06 끝에 "운영할 모델 설정"
(기본 8~9)을 넣어 분석 담당자 → SS_CO_060 Decision Engine(set_model)과 060 → 030(모델 · 곡선 자료형, 부록 2 의
010-07 행과 같은 표기)이 더해졌다. 오른쪽 열의 순서를 FE · TM · PM 으로 바꿔 060 → 030 화살표가 다른 선과
겹치지 않게 했다.
"""
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 610
FONT = r'C:\Windows\Fonts\NotoSansKR-Regular.ttf'
f = ImageFont.truetype(FONT, 25)
img = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(img)
FILL, LINE, ARROW, INK = '#eeeeee', '#8a8a8a', '#555555', '#222222'


def box(x1, y1, x2, y2, lines):
    d.rounded_rectangle([x1, y1, x2, y2], radius=22, fill=FILL, outline=LINE, width=2)
    cy = (y1 + y2) / 2
    hs = 31
    y = cy - hs * len(lines) / 2
    for s in lines:
        w = d.textlength(s, font=f)
        assert w < x2 - x1 - 16, s
        d.text(((x1 + x2) / 2 - w / 2, y), s, font=f, fill=INK)
        y += hs
    return (x1, y1, x2, y2)


def arrow(p, q):
    (x1, y1), (x2, y2) = p, q
    d.line([x1, y1, x2, y2], fill=ARROW, width=2)
    L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    s = 15
    a = (x2 - ux * s - uy * s * .45, y2 - uy * s + ux * s * .45)
    b = (x2 - ux * s + uy * s * .45, y2 - uy * s - ux * s * .45)
    d.polygon([(x2, y2), a, b], fill=ARROW)


# 액터
d.ellipse([28, 185, 290, 280], fill='#f2f2f2', outline=LINE, width=2)
w = d.textlength('분석 담당자', font=f)
d.text((159 - w / 2, 214), '분석 담당자', font=f, fill=INK)

MA = box(375, 183, 620, 281, ['SS_CO_040', 'Model Analyzer'])
FE = box(717, 28, 985, 126, ['SS_CO_020', 'Feature Extractor'])
TM = box(706, 183, 996, 281, ['SS_CO_010', 'Trajectory Manager'])
PM = box(718, 338, 985, 436, ['SS_CO_030', 'Prediction Model'])
DE = box(375, 484, 620, 582, ['SS_CO_060', 'Decision Engine'])

arrow((290, 232), (373, 232))            # 분석 담당자 → Model Analyzer
arrow((612, 181), (737, 126))            # 040 → 020
arrow((620, 232), (704, 232))            # 040 → 010
arrow((612, 283), (737, 338))            # 040 → 030
arrow((236, 272), (373, 520))            # 분석 담당자 → Decision Engine(set_model)
arrow((620, 518), (737, 436))            # 060 → 030
img.save(sys.argv[1] if len(sys.argv) > 1 else 'uc010_06.png')
print('saved', img.size)
