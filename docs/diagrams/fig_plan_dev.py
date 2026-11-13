"""프로젝트관리계획서 그림 3 "점진적 개발 모델"(2.5.2).

사용법: python docs/diagrams/fig_plan_dev.py <출력 png>

계획서 1.1(2026-10-31)의 그림은 생성 스크립트 없이 이미지만 docx 에 들어 있었다. 1.2(2026-11-08)에서
WBS 1.3 이 구현을 겨울방학으로 옮겨 차수 기간이 어긋나, 같은 배치 · 크기(2362×1575)로 다시 그리려고
이 스크립트를 만들었다. 기간을 고칠 때는 WBS 를 먼저 고치고 아래 STAGES 를 따라 고친다(AGENTS.md
사실별 원본 — 일정 원본은 WBS).

차수 기간의 근거(WBS 1.3):
  1차  7.1.1 Git 9/21~ · 4.1.1~4.1.2 데이터 조사 · 라벨 정의(9월 실적) · 5.1.1 PoC(1차 10월, 2차 11/08)
  2차  4.2.1 특징 · 판정 시점 정의 11/23~12/04 · 4.1.3~4.1.4 적재 12/21~24 · 4.2.2~4.2.4 ~1/02
       — 궤적 적재는 1.1 그림에서 1차였으나 WBS 1.3 에서 12/21 로 옮겨 2차로 옮겼다
  3차  4.3.1 1/04 ~ 4.4.3 1/21 (1st Release 1/22)
  4차  5.2.1 12/21 ~ 6.2.2 2/04 (2nd Release 2/05)
  5차  5.6.1 1/04 ~ 6.3.3 2/25 (Final Release 2/26)
  이후 4.5.2 3/02 ~ 6.5.3 5/20 (최종 인도 5/26)
"""
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 2362, 1575
S = W / 2000                      # 1.1 그림을 2000 폭으로 잰 좌표를 원래 크기로
FONT = r'C:\Windows\Fonts\malgun.ttf'
FONT_B = r'C:\Windows\Fonts\malgunbd.ttf'
F = lambda size, b=False: ImageFont.truetype(FONT_B if b else FONT, round(size * S))
INK, SUB, RULE = '#1f2937', '#374151', '#9ca3af'

STAGES = [
    # 차수, 이름, 진한색, 옅은색, 기간, 핵심 목표, 산출물·릴리즈(▶ 줄은 굵게)
    ('1차', '기초 환경·데이터 조사', '#2563eb', '#dbeafe', '2026.09 ~ 2026.11',
     ['· 개발 환경·Git 저장소 구성', '· 공개 OpenHands 궤적 조사·라벨 정의', '· OpenHands 연동 PoC'],
     ['데이터 조사·라벨 정의', '연동 PoC 결과']),
    ('2차', '데이터 적재·특징 추출', '#16a34a', '#dcfce7', '2026.11 ~ 2027.01 초',
     ['· 판정 시점 후보·특징 정의', '· 궤적 적재·품질 검증', '· 특징 추출과 미래 정보 누수 검사',
      '· 저장소 단위 학습·평가 데이터 분리'],
     ['궤적 데이터 관리·특징 추출 기능', '전처리·특징·분할 데이터']),
    ('3차', '예측 모델·판정 기준', '#a16207', '#fef9c3', '2027.01',
     ['· 기준 모델(로지스틱 회귀)·후보 모델 학습', '· 판정 시점별 AUC 측정', '  (AUC 목표치는 실험 후 확정)',
      '· 비용별 중단 임계값 도출'],
     ['예측 모델, 판정 기준', '(판정 시점·임계값 곡선)', '▶ 1st Release 2027.01 하순']),   # 1.3(2026-11-13): '중순' → WBS 2.2.1 · 7.2.3 의 1/22
    ('4차', '실행 감시·조기 중단', '#dc2626', '#fee2e2', '2026.12 ~ 2027.02 초',
     ['· 스텝 수신과 특징 갱신', '· CONTINUE/STOP 판정과 중단 신호 전달', '· 감시 이력 기록 · 모델 연동 통합시험'],
     ['실행 감시·조기 중단·', '이력 관리 기능', '▶ 2nd Release 2027.02 초']),
    ('5차', '운영 관리·대시보드', '#7c3aed', '#ede9fe', '2027.01 ~ 2027.02 말',
     ['· 중단 정책 설정', '· 감시 결과·운영 통계 조회', '· 전체 기능 시스템시험'],
     ['운영 대시보드', '시스템시험 결과서', '▶ Final Release 2027.02 말']),
    (None, '릴리즈 이후', '#9ca3af', '#f3f4f6', '2027.03 ~ 2027.05',
     ['· 운영 표본(미개입 표본) 검증', '· 모델 갱신 검증 · 안정화와 성능 개선'],
     ['최종 모델', '최종 시스템시험 결과서', '▶ 최종 인도 2027.05 말']),
]

def main(out):
    im = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(im)
    p = lambda v: round(v * S)
    d.text((p(1000), p(60)), '점진적 개발 절차 (Incremental Development)', font=F(46, True), fill=INK, anchor='mm')
    for x, t in ((62, '차수'), (475, '기간'), (820, '핵심 목표'), (1478, '주요 산출물 · 릴리즈')):
        d.text((p(x), p(153)), t, font=F(32, True), fill=SUB, anchor='lm')
    d.line((p(40), p(185), p(1960), p(185)), fill=RULE, width=p(2))

    top, gap = 210, 10
    for i, (no, name, dark, light, period, goals, outs) in enumerate(STAGES):
        h = 175 if no else 133
        y0, y1 = top, top + h
        box = (p(40), p(y0), p(1958), p(y1))
        d.rounded_rectangle(box, radius=p(14), fill=light, outline=dark, width=p(2))
        cy = (y0 + y1) / 2
        if no:
            d.rounded_rectangle((p(40), p(y0), p(447), p(y1)), radius=p(14), fill=dark)
            d.rectangle((p(420), p(y0), p(447), p(y1)), fill=dark)       # 오른쪽 모서리는 각지게
            d.text((p(68), p(cy - 22)), no, font=F(40, True), fill='white', anchor='lm')
            d.text((p(68), p(cy + 38)), name, font=F(31, True), fill='white', anchor='lm')
        else:
            d.text((p(68), p(cy)), name, font=F(32, True), fill=INK, anchor='lm')
        d.text((p(475), p(cy)), period, font=F(30), fill=INK, anchor='lm')
        for col_x, lines, max_x in ((820, goals, 1450), (1478, outs, 1945)):
            lh = 41
            ys = cy - lh * (len(lines) - 1) / 2
            for k, s in enumerate(lines):
                f = F(30, s.startswith('▶'))
                w = d.textlength(s, font=f)
                assert p(col_x) + w <= p(max_x), (s, w)                    # 칸을 넘으면 멈춘다
                d.text((p(col_x), p(ys + k * lh)), s, font=f, fill=INK, anchor='lm')
            assert lh * len(lines) <= h, (name, len(lines))
        top = y1 + gap
    d.text((p(1958), p(1305)), '기간은 WBS 기준 · 2차와 4차, 3차와 5차는 일부 기간을 병행한다',
           font=F(28), fill=SUB, anchor='rm')
    im.save(out, dpi=(300, 300))

if __name__ == '__main__':
    main(sys.argv[1])
