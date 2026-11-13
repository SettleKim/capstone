"""사용자 인터페이스 설계서 — 화면 구성안 그림 두 장의 글자 고치기(SS_SC_030-02 · 030-03).

사용법: python docs/diagrams/fig_ui_patch.py <1.2 의 image6.png> <1.2 의 image3.png> <출력 폴더>
        → 출력 폴더의 image6.png(030-02 감시 결과 조회) · image3.png(030-03 감시 실행 상세 조회)를
          docx 의 word/media/ 같은 이름 자리에 넣는다.
        입력은 늘 1.2 의 그림이다(드라이브_업로드/편집원본/AWES-사용자인터페이스설계서-1.2.docx 의 word/media/,
        git HEAD 의 docx 도 같은 그림) — 이미 고친 그림 위에 다시 돌리면 덮은 자리가 어긋난다.

화면 구성안은 팀이 만든 그림이고 원본(HTML · 디자인 파일)이 저장소에 없다. 그래서 다시 그리지 않고
1.2 의 PNG 위에 해당 글자 자리만 바탕색으로 덮고 같은 글꼴(Noto Sans KR) · 크기 · 색으로 다시 썼다.
원본이 생기면 이 스크립트 대신 원본을 고친다 — 아래 좌표는 1.2 의 PNG(807×456 · 1150×709)에만 맞는다.

왜 고쳤나
  1.3 (2026-11-13 정합성 검토, 사용자 결정)
    030-03  "종료 사유 | 중단 요청 처리" 칸이 그림에만 있었다. 입출력 항목 표와 RunRecord 에 그런 항목이 없고,
            요구사항의 "종료 사유"는 마감 사유(RunRecord.close_reason)로 보기로 했다 — 같은 그림 왼쪽에 이미
            "마감 사유"가 있어 한 화면에 같은 것이 두 이름으로 나왔다. 표에는 있는데 그림에 없던 "종료 시각"
            (txtEndedAt)으로 바꿨다.
    030-02  아래 안내 문구의 "종료 사유 상세" → "마감 사유 상세".
  1.4 (2026-11-13 교수 피드백 "예시 화면과 명세의 필터 명칭 정리", 사용자 결정)
    030-02  ① 종료 상태 예시 "정상 종료" · "종료" → "제출". 1.3 은 이를 저장 값 "submit" 으로 바꿨는데, 화면에는
              저장 값이 아니라 표시 이름이 맞다(사용자 지적). 원본 데이터의 submit 은 "에이전트가 스스로 끝내고
              결과를 제출함"이라 "정상 종료"보다 "제출"이 뜻에 맞다 — 과제를 풀었는지(resolved)와는 다른 축이라
              "정상"이라고 쓰면 잘 끝난 것처럼 읽힌다. 표시 이름 대응은 설계서 3.1 공통 처리 기준에 있다.
            ② 목록의 열 이름 "판정 · 확률 · 중단" → 입출력 항목 표의 이름 "판정 결과 · 예측 확률 · 중단 여부".
            ③ 검색 조건 상자의 제목 "검색 조건"과 첫 입력란 이름 "실행 ID" 가 2픽셀 겹쳐 있어 제목을 위로 올렸다.
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

REG = r'C:\Windows\Fonts\NotoSansKR-Regular.ttf'
BOLD = r'C:\Windows\Fonts\NotoSansKR-Bold.ttf'
K = 8          # 크게 그려 줄인다 — 원본 화면 캡처의 부드러운 글자 가장자리와 맞추려고


def patch(img, box, bg, texts, size, color, font=REG):
    """box 를 bg 로 덮고 texts[(글자, 왼쪽 x, 기준선 y)] 를 쓴다. 좌표는 원본 픽셀."""
    x0, y0, x1, y1 = box
    big = Image.new('RGB', ((x1 - x0) * K, (y1 - y0) * K), bg)
    d = ImageDraw.Draw(big)
    f = ImageFont.truetype(font, size * K)
    for s, x, base in texts:
        d.text(((x - x0) * K, (base - y0) * K), s, font=f, fill=color, anchor='ls')
    img.paste(big.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))


def main(src_list, src_detail, out):
    os.makedirs(out, exist_ok=True)
    WHITE = (255, 255, 255)
    # ── 030-02 감시 결과 조회
    a = Image.open(src_list).convert('RGB')
    assert a.size == (807, 456), a.size
    # 검색 조건 제목과 첫 입력란 이름(겹침)
    patch(a, (186, 98, 300, 128), WHITE, [('검색 조건', 190, 111.2)], 10.6, (10, 30, 60), BOLD)
    patch(a, (186, 114, 300, 128), WHITE, [('실행 ID', 190, 125.2)], 9.4, (71, 85, 105))
    # 열 이름
    HDR = (232, 240, 246)
    for s, x, x0, x1 in [('판정 결과', 331, 328, 408), ('예측 확률', 412, 409, 478), ('중단 여부', 481, 478, 556)]:
        patch(a, (x0, 226, x1, 246), HDR, [(s, x, 240.3)], 9.2, (8, 34, 64), BOLD)
    # 종료 상태 칸 세 행
    cell = (30, 41, 59)
    for y0, base, bg in [(300, 312, (247, 250, 252)), (338, 350, WHITE), (376, 388, (247, 250, 252))]:
        patch(a, (556, y0, 650, y0 + 17), bg, [('제출', 560, base + 0.7)], 9.2, cell)
    # 아래 안내 문구
    patch(a, (188, 409, 600, 425), WHITE,
          [('행을 선택하면 실행별 판정 근거·마감 사유 상세 화면으로 이동', 192, 420.3)], 8.7, (100, 116, 139))
    a.save(os.path.join(out, 'image6.png'))
    # ── 030-03 감시 실행 상세 조회 — "종료 / 중단 실패 상세" 의 첫 줄
    b = Image.open(src_detail).convert('RGB')
    assert b.size == (1150, 709), b.size
    patch(b, (696, 547, 1085, 570), WHITE,
          [('종료 시각', 700, 564), ('2027-02-01 14:32', 771, 564)], 14, (15, 23, 42))
    b.save(os.path.join(out, 'image3.png'))
    print('saved', a.size, b.size)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
