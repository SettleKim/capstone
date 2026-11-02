"""컴포넌트 설계서 1.2 실행 감시(SS_UCD_020) 구조도.

사용법: python docs/diagrams/fig_monitor.py <출력.png> — 나온 PNG 를 docx 의 word/media/image2.png 와 바꾼다.
용어는 1.4 유스케이스별 그림과 맞춘다(1.0, 2026-11-02): 점선 라벨은 '이벤트', 'STOP · 미개입 아님'.
처음 쓴 '사건'·'알림'은 1.4 그림·그림 설명의 '이벤트'와 달랐다.

팀 draw.io 판에서 고칠 점(중단 신호 화살표 없음 · 'Text' 잔재 · 여백 · 인쇄 시 4.5pt · 계층 표시 없음)을
반영해 다시 그린다. 문서 안 폭 17cm 를 300dpi 로 그려 글자를 인쇄 pt 그대로 맞춘다(최소 7pt).
호출 관계는 컴포넌트 설계서 3장 Required 와 같다:
  AM→FE·DE·HM, DE→FE·PM·HM·EC, EC→HA·HM, HM→TM (호출) / 에이전트→HA→AM (이벤트), HA→에이전트 (중단 신호),
  DE·EC→OD (이벤트) / EC→DE(Decision.reason), EC→AM(MonitorSession.close) (자료형 의존).
"""
import sys
from PIL import Image, ImageDraw, ImageFont

DPI = 300
W_IN, H_IN = 17 / 2.54, 4.45
W, H = round(W_IN * DPI), round(H_IN * DPI)
X = lambda v: round(v * DPI)
pt = lambda v: round(v * DPI / 72)
F = lambda s, b=False: ImageFont.truetype(r'C:\Windows\Fonts\malgunbd.ttf' if b else r'C:\Windows\Fonts\malgun.ttf', pt(s))
img = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(img)
INK, SUB = '#111827', '#4b5563'
BIZ, INTG, PRES = '#dbeafe', '#fef3c7', '#fce7f3'
LW = 3

BW, BH = 1.05, 0.5
def box(x, y, cid, name, fill):
    d.rounded_rectangle([X(x), X(y), X(x + BW), X(y + BH)], radius=X(0.06), fill=fill, outline='#374151', width=LW)
    lines = [(cid, F(7)), *[(n, F(8, True)) for n in name.split('\n')]]
    hs = [pt(7) * 1.25] + [pt(8) * 1.2] * (len(lines) - 1)
    yy = X(y + BH / 2) - sum(hs) / 2
    for (s, f), h in zip(lines, hs):
        w = d.textlength(s, font=f)
        assert w < X(BW) - 8, f'box overflow {s}'
        d.text((X(x + BW / 2) - w / 2, yy), s, font=f, fill=INK); yy += h
    return dict(l=x, r=x + BW, t=y, b=y + BH, cx=x + BW / 2, cy=y + BH / 2)

def seg_line(p, q, style):
    (x1, y1), (x2, y2) = p, q
    if style == 'solid':
        d.line([X(x1), X(y1), X(x2), X(y2)], fill=INK, width=LW); return
    on, off = (0.07, 0.05) if style == 'dash' else (0.015, 0.035)
    L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
    t = 0
    while t < L:
        a, b = t / L, min(t + on, L) / L
        d.line([X(x1 + (x2 - x1) * a), X(y1 + (y2 - y1) * a), X(x1 + (x2 - x1) * b), X(y1 + (y2 - y1) * b)], fill=INK, width=LW)
        t += on + off

def arrow(pts, style='solid'):
    for p, q in zip(pts, pts[1:]): seg_line(p, q, style)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5; ux, uy = (x2 - x1) / L, (y2 - y1) / L
    s = 0.08
    a = (x2 - ux * s - uy * s * .5, y2 - uy * s + ux * s * .5); b = (x2 - ux * s + uy * s * .5, y2 - uy * s - ux * s * .5)
    d.polygon([(X(x2), X(y2)), (X(a[0]), X(a[1])), (X(b[0]), X(b[1]))], fill=INK)

def label(x, y, s, size=7, anchor='mm'):
    d.text((X(x), X(y)), s, font=F(size), fill=SUB, anchor=anchor)

def group(x1, y1, x2, y2, name, fill, bottom=False):
    d.rounded_rectangle([X(x1), X(y1), X(x2), X(y2)], radius=X(0.08), fill=fill, outline='#9ca3af', width=2)
    # 이름이 바깥 화살표 라벨과 겹치는 묶음은 아래쪽에 단다
    d.text((X(x1 + 0.06), X(y2 - 0.16) if bottom else X(y1 + 0.03)), name, font=F(7, True), fill=SUB)

# 계층 묶음(양식: 의존관계를 계층으로 구분)
group(4.25, 0.72, 6.15, 1.52, 'Presentation', '#fdf2f8')
group(1.18, 1.58, 2.42, 2.62, 'Integration', '#fffbeb', bottom=True)
group(2.48, 1.58, 6.52, 4.12, 'Biz Logic', '#f8fafc')

# 상자
AG = (0.05, 1.75, 0.8, 2.25)
d.ellipse([X(AG[0]), X(AG[1]), X(AG[2]), X(AG[3])], fill='#f3f4f6', outline='#374151', width=LW)
for i, s in enumerate(['AI 코딩', '에이전트']):
    d.text((X(0.425), X(1.93 + i * 0.15)), s, font=F(8, True), fill=INK, anchor='mm')
HA = box(1.25, 1.75, 'SS_CO_080', 'Harness\nAdapter', INTG)
AM = box(2.6, 1.75, 'SS_CO_050', 'Agent\nMonitor', BIZ)
DE = box(3.95, 1.75, 'SS_CO_060', 'Decision\nEngine', BIZ)
EC = box(5.3, 1.75, 'SS_CO_070', 'Execution\nController', BIZ)
OD = box(4.6, 0.95, 'SS_CO_100', 'Operation\nDashboard', PRES)
FE = box(2.6, 2.75, 'SS_CO_020', 'Feature\nExtractor', BIZ)
PM = box(3.95, 2.75, 'SS_CO_030', 'Prediction\nModel', BIZ)
HM = box(5.3, 2.75, 'SS_CO_090', 'History\nManager', BIZ)
TM = box(5.3, 3.55, 'SS_CO_010', 'Trajectory\nManager', BIZ)

# 에이전트 ↔ 하네스
arrow([(0.8, 1.93), (HA['l'], 1.93)], 'dash'); label(0.91, 1.66, '실행 이벤트')  # 1.18 부터 Integration 묶음 — 글자가 경계선에 닿지 않게 왼쪽으로
arrow([(HA['l'], 2.08), (0.78, 2.08)]); label(0.91, 2.36, '중단 신호')
# 하네스 → 감시 (이벤트 전달)
arrow([(HA['r'], 2.0), (AM['l'], 2.0)], 'dash')
# 감시 → 판정 · 특징 · 이력
arrow([(AM['r'], 1.93), (DE['l'], 1.93)])
arrow([(AM['cx'], AM['b']), (AM['cx'], FE['t'])])
arrow([(AM['l'], 2.18), (2.55, 2.18), (2.55, 3.42), (5.42, 3.42), (5.42, HM['b'])])
# 판정 → 특징 · 모델 · 이력 · 실행 제어 · 화면
arrow([(4.05, DE['b']), (4.05, 2.5), (3.55, 2.5), (3.55, FE['t'])])
arrow([(DE['cx'], DE['b']), (DE['cx'], PM['t'])])
arrow([(4.9, DE['b']), (4.9, 2.55), (5.55, 2.55), (5.55, HM['t'])])
arrow([(DE['r'], 1.93), (EC['l'], 1.93)]); label(4.98, 2.37, 'STOP · 미개입 아님', anchor='lm')  # 판정→이력 선(x=4.9) 오른쪽에서 시작
arrow([(4.75, DE['t']), (4.75, OD['b'])], 'dash'); label(4.62, 1.6, '이벤트', anchor='rm')
# 실행 제어 → 하네스 · 이력 · 화면 · (자료형) 판정 · 감시
arrow([(EC['r'], 2.1), (6.6, 2.1), (6.6, 4.25), (1.95, 4.25), (1.95, HA['b'])])
arrow([(EC['cx'] + 0.12, EC['b']), (EC['cx'] + 0.12, HM['t'])])
arrow([(5.75, EC['t']), (5.75, OD['b'])], 'dash'); label(5.88, 1.6, '이벤트', anchor='lm')
arrow([(EC['l'], 2.1), (DE['r'], 2.1)], 'dot')
arrow([(5.45, EC['t']), (5.45, 1.66), (3.1, 1.66), (3.1, AM['t'])], 'dot')
# 이력 → 궤적 관리(민감정보 제거)
arrow([(HM['cx'] + 0.12, HM['b']), (HM['cx'] + 0.12, TM['t'])])

# 범례
lx, ly = 0.1, 0.2
for i, (st, s) in enumerate([('solid', '호출'), ('dash', '이벤트 전달'), ('dot', '자료형 의존 (Decision · MonitorSession)')]):
    y = ly + i * 0.17
    seg_line((lx, y), (lx + 0.35, y), st)
    d.text((X(lx + 0.43), X(y)), s, font=F(7), fill=SUB, anchor='lm')

img.save(sys.argv[1], dpi=(DPI, DPI)); print('saved', img.size)
