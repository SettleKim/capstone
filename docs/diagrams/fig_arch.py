"""아키텍처 설계서 그림 1~3.

사용법: python docs/diagrams/fig_arch.py <출력 폴더>
        → arch_sw.png(그림 1) · arch_deps.png(그림 2) · arch_sys.png(그림 3)

문서 안 폭 17cm 를 300dpi 로 그려 글자 크기를 인쇄 pt 그대로 맞춘다(최소 7pt — 컴포넌트 설계서
fig_monitor.py 와 같은 규칙). 글자가 상자를 넘으면 assert 로 멈춘다.

그림의 이름 · ID 는 아키텍처 설계서 본문 표와 같아야 한다:
  실행 단위 ARC-01 감시 런타임 · ARC-02 운영 대시보드 · ARC-03 분석 작업 (1.3 표)
  저장소 ST-01 ~ ST-06 (2.5 표), 포트 ①~④ (1.6 표)
  컴포넌트 ID · 영문 이름은 컴포넌트 설계서 1.0 2장 목록.
그림 2 의 화살표는 1.6 의 의존 규칙을 그린 것이다 — 실선(코드 의존)은 모두 고리가 없어야 한다.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

DPI = 300
X = lambda v: round(v * DPI)
pt = lambda v: round(v * DPI / 72)
FONT = r'C:\Windows\Fonts\malgun.ttf'
FONT_B = r'C:\Windows\Fonts\malgunbd.ttf'
F = lambda s, b=False: ImageFont.truetype(FONT_B if b else FONT, pt(s))
INK, SUB, LINE = '#111827', '#4b5563', '#374151'
BIZ, INTG, PRES, EXT, DATA = '#dbeafe', '#fef3c7', '#fce7f3', '#f3f4f6', '#dcfce7'
LW = 3


class Canvas:
    def __init__(self, w_in, h_in):
        self.img = Image.new('RGB', (X(w_in), X(h_in)), 'white')
        self.d = ImageDraw.Draw(self.img)

    # ── 글자 ─────────────────────────────────────────────
    def text_lines(self, cx, cy, lines, max_w=None):
        """lines = [(문자열, 크기, 굵게)] 를 (cx, cy) 가운데에 쌓는다."""
        hs = [pt(s) * 1.25 for _, s, _ in lines]
        y = X(cy) - sum(hs) / 2
        for (s, size, bold), h in zip(lines, hs):
            f = F(size, bold)
            w = self.d.textlength(s, font=f)
            if max_w is not None:
                assert w < X(max_w) - 10, f'글자 넘침: {s} ({w:.0f}px > {X(max_w) - 10}px)'
            self.d.text((X(cx) - w / 2, y), s, font=f, fill=INK)
            y += h

    def label(self, x, y, s, size=7, anchor='mm', fill=SUB, bold=False):
        self.d.text((X(x), X(y)), s, font=F(size, bold), fill=fill, anchor=anchor)

    # ── 도형 ─────────────────────────────────────────────
    def box(self, x1, y1, x2, y2, lines, fill, dashed=False, radius=0.06):
        if dashed:
            self.d.rounded_rectangle([X(x1), X(y1), X(x2), X(y2)], radius=X(radius), fill=fill)
            self.rect_dash(x1, y1, x2, y2)
        else:
            self.d.rounded_rectangle([X(x1), X(y1), X(x2), X(y2)], radius=X(radius), fill=fill,
                                     outline=LINE, width=LW)
        self.text_lines((x1 + x2) / 2, (y1 + y2) / 2, lines, max_w=x2 - x1)
        return dict(l=x1, r=x2, t=y1, b=y2, cx=(x1 + x2) / 2, cy=(y1 + y2) / 2)

    def ellipse(self, x1, y1, x2, y2, lines):
        self.d.ellipse([X(x1), X(y1), X(x2), X(y2)], fill=EXT, outline=LINE, width=LW)
        self.text_lines((x1 + x2) / 2, (y1 + y2) / 2, lines, max_w=(x2 - x1) * 0.92)

    def cylinder(self, x1, y1, x2, y2, lines, fill=DATA):
        e = 0.07
        d = self.d
        d.rectangle([X(x1), X(y1 + e / 2), X(x2), X(y2 - e / 2)], fill=fill)
        d.line([X(x1), X(y1 + e / 2), X(x1), X(y2 - e / 2)], fill=LINE, width=LW)
        d.line([X(x2), X(y1 + e / 2), X(x2), X(y2 - e / 2)], fill=LINE, width=LW)
        d.chord([X(x1), X(y2 - e), X(x2), X(y2)], 0, 180, fill=fill, outline=LINE, width=LW)
        d.ellipse([X(x1), X(y1), X(x2), X(y1 + e)], fill=fill, outline=LINE, width=LW)
        self.text_lines((x1 + x2) / 2, (y1 + y2) / 2 + e / 3, lines, max_w=x2 - x1)

    def group(self, x1, y1, x2, y2, name, fill, outline='#9ca3af', dashed=False, size=7.5):
        self.d.rounded_rectangle([X(x1), X(y1), X(x2), X(y2)], radius=X(0.08), fill=fill,
                                 outline=None if dashed else outline, width=2)
        if dashed:
            self.rect_dash(x1, y1, x2, y2, color=outline, width=4)
        self.d.text((X(x1 + 0.07), X(y1 + 0.04)), name, font=F(size, True), fill=SUB)

    def rect_dash(self, x1, y1, x2, y2, color=LINE, width=LW):
        for p, q in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
            self.seg(p, q, 'dash', color, width)

    # ── 선 ───────────────────────────────────────────────
    def seg(self, p, q, style, color=INK, width=LW):
        (x1, y1), (x2, y2) = p, q
        if style == 'solid' or style == 'thick':
            self.d.line([X(x1), X(y1), X(x2), X(y2)], fill=color, width=width)
            return
        on, off = (0.07, 0.05) if style == 'dash' else (0.015, 0.035)
        L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
        t = 0
        while t < L:
            a, b = t / L, min(t + on, L) / L
            self.d.line([X(x1 + (x2 - x1) * a), X(y1 + (y2 - y1) * a),
                         X(x1 + (x2 - x1) * b), X(y1 + (y2 - y1) * b)], fill=color, width=width)
            t += on + off

    def arrow(self, pts, style='solid', color=INK, both=False, head=0.08):
        width = 9 if style == 'thick' else LW
        for p, q in zip(pts, pts[1:]):
            self.seg(p, q, style, color, width)
        self._head(pts[-2], pts[-1], color, head)
        if both:
            self._head(pts[1], pts[0], color, head)

    def _head(self, p, q, color, s):
        (x1, y1), (x2, y2) = p, q
        L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        a = (x2 - ux * s - uy * s * .5, y2 - uy * s + ux * s * .5)
        b = (x2 - ux * s + uy * s * .5, y2 - uy * s - ux * s * .5)
        self.d.polygon([(X(x2), X(y2)), (X(a[0]), X(a[1])), (X(b[0]), X(b[1]))], fill=color)

    def port(self, x, y, n):
        r = 0.075
        self.d.ellipse([X(x - r), X(y - r), X(x + r), X(y + r)], fill='white', outline=INK, width=LW)
        self.d.text((X(x), X(y)), n, font=F(7, True), fill=INK, anchor='mm')

    def legend(self, x, y, items, gap=0.17):
        for i, (style, s) in enumerate(items):
            yy = y + i * gap
            if style == 'port':
                self.port(x + 0.18, yy, '①')
            elif style == 'thick':
                self.d.line([X(x), X(yy), X(x + 0.36), X(yy)], fill='#9ca3af', width=9)
            else:
                self.seg((x, yy), (x + 0.36, yy), style)
            self.label(x + 0.46, yy, s, size=7, anchor='lm')

    def save(self, path):
        self.img.save(path, dpi=(DPI, DPI))
        print('saved', path, self.img.size)


# ════════════════════════════════════════════════════════════════
# 그림 1. 소프트웨어 아키텍처 구성도
# ════════════════════════════════════════════════════════════════
def fig_sw(path):
    W = 17 / 2.54
    c = Canvas(W, 5.50)
    GREY = '#9ca3af'

    # 범례 — 선 모양(윗줄)과 계층 색(아랫줄)
    c.seg((0.12, 0.18), (0.48, 0.18), 'solid'); c.label(0.56, 0.18, '호출', anchor='lm')
    c.seg((1.00, 0.18), (1.36, 0.18), 'dash'); c.label(1.44, 0.18, '이벤트 · 포트를 거친 호출', anchor='lm')
    c.d.line([X(2.78), X(0.18), X(3.14), X(0.18)], fill=GREY, width=9); c.label(3.22, 0.18, '저장소 읽기 · 쓰기', anchor='lm')
    c.rect_dash(4.30, 0.12, 4.66, 0.24, color=GREY, width=4); c.label(4.74, 0.18, '프로세스 경계', anchor='lm')
    for i, (fill, s) in enumerate([(PRES, 'Presentation'), (INTG, 'Integration'), (BIZ, 'Biz Logic'), (DATA, 'Data'), (EXT, '외부 · 진입점')]):
        x = 0.12 + i * 1.08
        c.d.rectangle([X(x), X(0.34), X(x + 0.22), X(0.46)], fill=fill, outline=LINE, width=2)
        c.label(x + 0.30, 0.40, s, anchor='lm')

    # 실행 단위 묶음 (점선 = 프로세스 경계)
    U1 = (0.10, 1.12, 3.30, 4.06)
    U2 = (3.42, 1.12, 4.82, 4.06)
    U3 = (4.94, 1.12, 6.60, 4.06)
    c.group(*U1, 'ARC-01 감시 런타임 — 에이전트와 한 프로세스', '#f8fafc', dashed=True)
    c.group(*U2, 'ARC-02 운영 대시보드', '#fdf2f8', dashed=True)
    c.group(*U3, 'ARC-03 분석 작업', '#f8fafc', dashed=True)

    # 액터
    c.ellipse(3.80, 0.58, 4.80, 1.02, [('운영자', 8, True), ('브라우저', 7, False)])
    c.ellipse(5.45, 0.58, 6.55, 1.02, [('분석 담당자', 8, True), ('명령 행', 7, False)])

    # ARC-01 — 에이전트(같은 프로세스) · 하네스 연동
    AG = c.box(0.22, 1.40, 1.52, 1.90, [('AI 코딩 에이전트', 8, True), ('OpenHands SDK 대화', 7, False)], EXT)
    HA = c.box(1.82, 1.40, 3.18, 1.90, [('SS_CO_080', 7, False), ('Harness Adapter', 7, True), ('OpenHands 구현체', 7, False)], INTG)
    c.arrow([(AG['r'], 1.55), (HA['l'], 1.55)], 'dash', head=0.06)
    c.arrow([(HA['l'], 1.76), (AG['r'], 1.76)], head=0.06)
    c.label(1.67, 1.50, '콜백', anchor='mb')
    c.label(1.67, 1.81, '중단', anchor='mt')
    bw = 0.93
    xs = [0.22, 1.25, 2.28]
    names1 = [('SS_CO_050', 'Agent', 'Monitor'), ('SS_CO_060', 'Decision', 'Engine'), ('SS_CO_070', 'Execution', 'Controller')]
    names2 = [('SS_CO_020', 'Feature', 'Extractor'), ('SS_CO_030', 'Prediction', 'Model'), ('SS_CO_090', 'History', 'Manager')]
    r1 = [c.box(x, 2.28, x + bw, 2.83, [(i, 7, False), (a, 7, True), (b, 7, True)], BIZ) for x, (i, a, b) in zip(xs, names1)]
    for x, (i, a, b) in zip(xs, names2):
        c.box(x, 2.95, x + bw, 3.50, [(i, 7, False), (a, 7, True), (b, 7, True)], BIZ)
    c.box(0.22, 3.58, 1.66, 4.00, [('SS_CO_100 Operation', 7, False), ('Dashboard — notify 만', 7, False)], PRES)
    c.box(1.77, 3.58, 3.21, 4.00, [('SS_CO_010 Trajectory', 7, False), ('Manager — mask_secrets 만', 7, False)], BIZ)
    c.arrow([(HA['cx'], HA['b']), (HA['cx'], 2.04), (r1[0]['cx'], 2.04), (r1[0]['cx'], r1[0]['t'])], 'dash', head=0.06)
    c.label(1.60, 2.09, 'on_start · on_step · on_end', anchor='mt')

    # ARC-02
    c.box(3.54, 1.40, 4.70, 1.90, [('SS_CO_100', 7, False), ('Operation Dashboard', 7, True), ('Streamlit', 7, False)], PRES)
    c.box(3.54, 2.28, 4.70, 2.83, [('SS_CO_060', 7, False), ('Decision Engine', 7, True), ('정책 관리만', 7, False)], BIZ)
    c.box(3.54, 2.95, 4.70, 3.50, [('SS_CO_090', 7, False), ('History Manager', 7, True), ('조회만', 7, False)], BIZ)
    c.box(3.54, 3.58, 4.70, 4.00, [('SS_CO_030 Prediction', 7, False), ('Model — 곡선 읽기만', 7, False)], BIZ)
    c.arrow([(4.62, 0.97), (4.62, 1.40)], head=0.06)

    # ARC-03
    c.box(5.06, 1.40, 6.48, 1.90, [('분석 명령', 8, True), ('진입점 · 유스케이스마다 하나', 7, False)], EXT, dashed=True)
    c.arrow([(6.25, 0.96), (6.25, 1.40)], head=0.06)
    sw = 0.66
    for (x, y, i, a, b) in [(5.06, 2.28, 'SS_CO_010', 'Trajectory', 'Manager'), (5.82, 2.28, 'SS_CO_040', 'Model', 'Analyzer'),
                            (5.06, 2.95, 'SS_CO_020', 'Feature', 'Extractor'), (5.82, 2.95, 'SS_CO_030', 'Prediction', 'Model')]:
        c.box(x, y, x + sw, y + 0.55, [(i, 7, False), (a, 7, True), (b, 7, True)], BIZ)
    c.box(5.06, 3.57, 6.48, 3.99, [('SS_CO_060 운영 쌍 등록', 7, False), ('SS_CO_090 운영 궤적 읽기', 7, False)], BIZ)

    # Data 계층 — 공유 저장소
    c.group(0.10, 4.36, 5.55, 5.44, 'Data — 공유 저장소 (실행 단위 사이의 유일한 연결)', '#f0fdf4')
    stores = [('ST-05', '운영 궤적', 'JSONL'), ('ST-04', '운영 저장소', 'SQLite'), ('ST-03', '모델 저장소', '파일'),
              ('ST-06', '사상표 편집본', '설정 파일'), ('ST-02', '특징 표', 'Parquet'), ('ST-01', '공개 궤적', 'Parquet')]
    sw2 = 0.82
    for i, (sid, n, f) in enumerate(stores):
        x = 0.20 + i * (sw2 + 0.065)
        c.cylinder(x, 4.62, x + sw2, 5.36, [(sid, 7, False), (n, 7, True), (f, 7, False)])
    # 공개 데이터셋(외부 액터)
    c.cylinder(5.70, 4.54, 6.60, 5.36, [('공개 궤적', 7, True), ('데이터셋', 7, True), ('SS_AC_040', 7, False)], fill=EXT)
    c.arrow([(6.15, 4.54), (6.15, 4.06)], head=0.06)
    c.label(6.22, 4.30, 'HTTPS', anchor='lm')

    # 실행 단위 ↔ 저장소 (굵은 회색 양방향)
    for x in (1.00, 4.12, 5.30):
        c.arrow([(x, 4.06), (x, 4.36)], 'thick', GREY, both=True, head=0.08)
    c.label(1.08, 4.14, '쓰기 — 실행 기록 · 알림 · 운영 궤적', anchor='lm')
    c.label(1.08, 4.27, '읽기 — 운영 쌍 · 정책 · 모델 판', anchor='lm')
    c.label(4.19, 4.21, '정책 쓰기 · 조회', anchor='lm')
    c.label(5.37, 4.21, '읽기 · 쓰기', anchor='lm')
    c.save(path)


# ════════════════════════════════════════════════════════════════
# 그림 2. 감시 런타임(ARC-01) 의존 방향과 포트
# ════════════════════════════════════════════════════════════════
def fig_deps(path):
    W = 17 / 2.54
    c = Canvas(W, 3.40)
    y1, y2 = 1.55, 2.12
    AG = (0.08, 0.88)
    c.ellipse(AG[0], y1, AG[1], y2, [('AI 코딩', 8, True), ('에이전트', 8, True)])
    HA = c.box(1.18, y1, 2.13, y2, [('SS_CO_080', 7, False), ('Harness', 8, True), ('Adapter', 8, True)], INTG)
    AM = c.box(2.70, y1, 3.65, y2, [('SS_CO_050', 7, False), ('Agent', 8, True), ('Monitor', 8, True)], BIZ)
    DE = c.box(4.22, y1, 5.17, y2, [('SS_CO_060', 7, False), ('Decision', 8, True), ('Engine', 8, True)], BIZ)
    EC = c.box(5.70, y1, 6.65, y2, [('SS_CO_070', 7, False), ('Execution', 8, True), ('Controller', 8, True)], BIZ)
    OD = c.box(4.22, 0.50, 6.65, 0.98, [('SS_CO_100 Operation Dashboard · notify', 7, True),
                                         ('운영 저장소(ST-04)의 알림에 쓴다', 7, False)], PRES)

    # 실선 — 코드 의존(호출). 왼쪽 → 오른쪽, 마지막만 아래로 돌아 Harness Adapter 로
    c.arrow([(AM['r'], 1.80), (DE['l'], 1.80)])
    c.arrow([(DE['r'], 1.80), (EC['l'], 1.80)])
    c.label(3.935, 1.76, 'decide', anchor='mb')
    c.label(3.935, 1.64, 'bind ·', anchor='mb')
    c.label(5.435, 1.76, 'stop', anchor='mb')
    c.arrow([(6.40, y2), (6.40, 2.98), (1.45, 2.98), (1.45, y2)])
    c.label(3.90, 3.02, 'send_stop · force_stop', anchor='mt')
    c.arrow([(HA['l'], 1.98), (AG[1] - 0.02, 1.98)])
    c.label(1.03, 2.03, '중단', anchor='mt')

    # 점선 — 포트를 거친 호출(코드 의존 없음)
    c.arrow([(AG[1] - 0.02, 1.68), (HA['l'], 1.68)], 'dash')
    c.label(1.03, 1.63, '콜백', anchor='mb')
    c.port(HA['r'], 1.84, '①')
    c.arrow([(HA['r'] + 0.075, 1.84), (AM['l'], 1.84)], 'dash')
    c.label(2.45, 1.79, 'on_*', anchor='mb')
    c.port(4.55, y1, '②')
    c.arrow([(4.55, y1 - 0.075), (4.55, OD['b'])], 'dash')
    c.port(6.02, y1, '②')
    c.arrow([(6.02, y1 - 0.075), (6.02, OD['b'])], 'dash')
    c.label(4.62, 1.27, 'notify', anchor='lm')
    c.label(6.09, 1.27, 'notify', anchor='lm')

    # 점선(잔) — 포트로 보는 자료형(코드 의존 없음)
    c.port(EC['l'], 1.98, '③')
    c.arrow([(EC['l'] - 0.075, 1.98), (DE['r'], 1.98)], 'dot')
    c.label(5.40, 2.03, 'reason', anchor='mt')
    c.port(DE['l'], 1.98, '④')
    c.arrow([(DE['l'] - 0.075, 1.98), (AM['r'], 1.98)], 'dot')
    c.label(3.90, 2.03, '세션 속성', anchor='mt')
    c.port(6.02, y2, '④')
    c.arrow([(6.02, y2 + 0.075), (6.02, 2.64), (3.18, 2.64), (3.18, y2)], 'dot')
    c.label(4.60, 2.60, 'MonitorSession.close', anchor='mb')

    # 범례
    c.legend(0.12, 0.22, [('solid', '코드 의존(호출) — 고리 없음'),
                          ('dash', '포트를 거친 호출 — 코드 의존 없음'),
                          ('dot', '포트로 보는 자료형 — 코드 의존 없음'),
                          ('port', '포트 — 필요로 하는 쪽이 정의, 상대가 모양을 맞춘다')], gap=0.18)
    c.save(path)


# ════════════════════════════════════════════════════════════════
# 그림 3. 시스템 구성도
# ════════════════════════════════════════════════════════════════
# ════════════════════════════════════════════════════════════════
# 그림 3. 시스템 구성도
# ════════════════════════════════════════════════════════════════
def fig_sys(path):
    W = 17 / 2.54
    c = Canvas(W, 4.62)
    GREY = '#9ca3af'
    # PC
    c.group(0.08, 0.10, 4.62, 4.52, '시연 · 운영 PC — Ryzen 5 5600 · RAM 16GB · Windows 11 Home', '#ffffff',
            outline=LINE, size=8)
    c.group(0.22, 0.42, 2.60, 1.24, 'Windows 호스트', '#f9fafb')
    c.box(0.32, 0.66, 1.52, 1.08, [('브라우저', 8, True), ('운영자', 7, False)], EXT)
    c.group(0.22, 1.36, 4.48, 4.40, '', '#f8fafc')
    c.label(0.29, 1.40, 'WSL2 Ubuntu', size=7.5, anchor='lt', bold=True)
    c.label(1.55, 1.40, '리눅스 실행 환경 · Python 3.12', size=7.5, anchor='lt', bold=True)
    # 프로세스와 저장소
    c.box(0.36, 1.70, 1.62, 2.36, [('ARC-02 운영 대시보드', 7, True), ('Streamlit', 7, False), ('포트 8501', 7, False)], PRES)
    c.cylinder(0.36, 2.62, 1.62, 4.26, [('저장소', 8, True), ('ST-01 ~ ST-06', 7, False), ('SQLite · JSONL', 7, False),
                                          ('Parquet · 모델 파일', 7, False)])
    c.group(1.78, 1.66, 4.36, 3.00, 'ARC-01 감시 런타임 (프로세스 하나)', '#eff6ff')
    c.box(1.90, 1.96, 2.98, 2.88, [('감시 컴포넌트', 7, True), ('그림 1 의 ARC-01', 7, False)], BIZ)
    c.box(3.12, 1.96, 4.26, 2.88, [('OpenHands SDK', 7, True), ('에이전트 대화', 7, False), ('터미널 도구(bash)', 7, False)], EXT)
    c.arrow([(3.12, 2.20), (2.98, 2.20)], 'dash', head=0.05)
    c.arrow([(2.98, 2.62), (3.12, 2.62)], head=0.05)
    c.box(3.12, 3.14, 4.26, 3.56, [('작업 공간', 7, True), ('과제 저장소 사본', 7, False)], EXT)
    c.arrow([(3.69, 2.88), (3.69, 3.14)], head=0.06)
    c.box(1.90, 3.14, 2.98, 4.26, [('ARC-03', 7, True), ('분석 작업', 7, True), ('명령 행 · 일괄', 7, False)], PRES)
    # 내부 연결
    c.arrow([(1.40, 1.08), (1.40, 1.70)], head=0.07)
    c.label(1.47, 1.16, 'HTTP · localhost', anchor='lm')
    c.arrow([(0.99, 2.36), (0.99, 2.62)], 'thick', GREY, both=True, head=0.07)
    c.arrow([(1.78, 2.80), (1.62, 2.80)], 'thick', GREY, both=True, head=0.06)
    c.arrow([(1.90, 3.70), (1.62, 3.70)], 'thick', GREY, both=True, head=0.06)

    # 인터넷 경계
    c.seg((4.72, 0.10), (4.72, 4.52), 'dash', SUB, 3)
    c.label(4.80, 0.18, '인터넷 — HTTPS 443, 나가는 연결만', anchor='lm')
    # 외부 서비스
    GH = c.box(4.92, 0.50, 6.60, 0.94, [('GitHub', 8, True), ('소스 · 문서 (데이터 제외)', 7, False)], EXT)
    # 1.1(2026-11-13): '시연용 · 제공자 미정' 이 남아 있었다 — 0.4 에서 본문 2.3 · 2.4 는 Qwen3 Coder(OpenRouter)로
    # 고쳤는데 그림은 다시 그리지 않았다. LLM 을 바꾸면 본문 2.3 표와 이 줄을 함께 고친다
    LLM = c.box(4.92, 2.05, 6.60, 2.55, [('LLM API', 8, True), ('Qwen3 Coder · OpenRouter', 7, False)], EXT)
    HF = c.box(4.92, 3.52, 6.60, 3.94, [('Hugging Face Hub', 8, True), ('공개 궤적 데이터셋', 7, False)], EXT)
    COL = c.box(4.92, 4.04, 6.60, 4.46, [('Google Colab (선택)', 8, True), ('GPU 학습 · 결과 디렉터리 이동', 7, False)], EXT)
    c.arrow([(4.62, 0.72), (GH['l'], 0.72)])
    c.arrow([(4.26, 2.30), (LLM['l'], 2.30)])
    c.arrow([(2.98, 3.73), (HF['l'], 3.73)])
    c.arrow([(2.98, 4.20), (COL['l'], 4.20)], both=True)
    c.save(path)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    fig_sw(os.path.join(out, 'arch_sw.png'))
    fig_deps(os.path.join(out, 'arch_deps.png'))
    fig_sys(os.path.join(out, 'arch_sys.png'))
