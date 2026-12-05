# -*- coding: utf-8 -*-
"""인터페이스 설계서 제출판을 편집본에서 만든다.

사용법:  python docs/AWES-인터페이스설계서_제출판.py <버전>     예: 1.0
입력:    docs/AWES-인터페이스설계서.docx        (내용의 원본은 이 docx 다)
출력:    드라이브_업로드/제출본/AWES-인터페이스설계서-<버전>.docx  (docx 그대로 내므로 변환대기를 거치지 않는다)

규칙은 아키텍처 설계서 제출판(docs/AWES-아키텍처설계서_제출판.py)과 같다 — 교수님이 읽는 판이라 작업 경과
(결정 대기 번호, 저장소 경로, 확인 · 확정 날짜, 다른 문서의 판 번호)를 뺀다. 편집본에는 그대로 둔다 — 다음 세션이 경위를 읽는 근거다.

부록도 아키텍처와 같게 한다(2026-11-14): 부록 1(앞 문서가 넘긴 미결의 답)은 내부 추적 자료라 뺀다. 부록 2(설계 결정 IFD-01 ~ 11)는 남긴다 —
본문이 "결정 IFD-03" 처럼 인용해, 빼면 인용이 갈 곳이 없어진다. 부록 1 에서 살릴 문단은 없다 — 그 표의 답은 모두 본문(0장 · 3장 · 4장)에 있다.

아키텍처 설계서의 절 번호 "1.5 · 1.3" 은 "1.5절 · 1.3절" 로 바꾼다 — "설계서 1.5" 가 판 번호로 읽히지 않게(같은 문서의 2.4 · 2.5 는 판 번호로 읽힐 수 없어 둔다).

편집본의 문구가 바뀌면 아래 assert 가 멈춘다. 멈추면 그 줄을 새 문구에 맞춘다(건너뛰면 작업 경과가 제출판에 남는다).
"""
import os
import re
import sys

import docx
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "AWES-인터페이스설계서.docx")
OUT = os.path.join(HERE, "..", "드라이브_업로드", "제출본", "AWES-인터페이스설계서-%s.docx")

# 개정이력 — 행은 양식이라 두고, 결정 대기 번호 · 표시 정리 · 경위를 뺀 사유로 바꾼다
REV = {
    "0.1": "인터페이스 설계 초안: 인터페이스 13건(SS_IF_010 ~ 130)의 목록 · 명세, 에이전트 프레임워크 연동 규칙(실행 시작 정보, 이벤트 → 스텝 대응, "
           "종료 상태 값, 정상 중단과 사유 전달, 대체 종료와 작업 공간), 이력 데이터 설계(운영 저장소 표 4개, 운영 궤적 · 공통 스키마 궤적 · 특징 표 · 모델 판 · 사상표 형식)",
    "0.2": "대체 종료(확인 모드로 다음 행동 붙잡기)의 PoC 결과 반영: 콜백 안에서 정책 변경, 다음 터미널 행동 미실행. "
           "think · finish 한 개짜리 행동은 확인 대상이 아님을 3.5 에 더함",
    "0.3": "리눅스 백엔드 PoC 결과 반영: 판정 스텝이 finish 면 send_stop 은 \"이미 종료\"(3.4), 대체 종료가 리눅스에서도 같게 동작, "
           "이벤트 속성 이름 · 결과 글 오류 표지 · 종료 상태 값 · SDK 도구 이름 확인",
    "0.4": "검증셋 · 시험셋 분리 반영: 모델 판에 운영 곡선(curve_test.json)과 시험셋 보고서(report_test.json)를 더하고 curve.json 에 measured_on 칸, "
           "operating_pair.curve_file 이 운영 곡선을 가리킴을 밝힘, 특징 표의 저장소 칸이 3분할 키임을 적음",
    "1.0": "1.0 확정: 알림 표시 기준(최신 5건, 읽음 처리 없음), 감시 실행 상세 화면 · 정책 미리보기의 항목 대응, 종료 상태의 화면 표시 이름, "
           "정책 적용 실패 · 동시 변경과 화면 조회 실패 때의 저장소 쪽 규칙",
    "1.1": "검토 반영: 대체 종료의 성공 판정 시점(차단 설정과 실제 종료를 나누고 중단 기록은 종료 사건 뒤에, 붙잡기 전 자연 종료는 절감 0 — 3.5), "
           "실행 기록에 판정에 쓴 모델 판 이름(4.1), 실행 결과 저장 범위를 요구사항과 맞춤(IFD-08), "
           "공개 궤적 원본의 보관 기준(4.3 — 공개 데이터셋 그대로라 접근 권한 · 보관 기간을 따로 두지 않고 재현을 위해 보관)",
    # 1.2 는 2026-12-05 제출본 일괄 교체 때 더함 — 편집본 행의 PoC 날짜 · docs/17 경로 · 통합시험 시나리오 판 번호를 뺐다
    "1.2": "3.5 에 붙잡혀 거절된 행동도 스텝 하나로 센다고 적음(3.2 의 짝짓기 규칙과 맞춤) — 거절 이벤트가 같은 tool_call_id 로 "
           "종료 사건보다 먼저 콜백에 온다는 것을 PoC 로 확인. 판정 뒤 think 없이 거절되면 41스텝 · 절감 59 로, 정상 중단(40 · 60)과 1 다르다",
}
REPLACE = [
    ("근거 문서는 편집본이다 — 요구사항정의서 1.6, 유스케이스 명세서 1.6, 클래스 설계서 1.7, 사용자 인터페이스 설계서 1.5, 컴포넌트 설계서 1.5, "
     "아키텍처 설계서 1.2, OpenHands 연동 PoC 기록(1차 2026.10.09 · 2차 2026.11.08, docs/17), 공개 데이터 집계(data/_양성률.txt).",
     "근거 문서는 요구사항정의서, 유스케이스 명세서, 클래스 설계서, 사용자 인터페이스 설계서, 컴포넌트 설계서, 아키텍처 설계서, "
     "OpenHands 연동 PoC 결과, 공개 데이터 집계다."),
    ("아키텍처 설계서 1.5(CN-03 · 04 · 06 · 08 · 10 · 12)", "아키텍처 설계서 1.5절(CN-03 · 04 · 06 · 08 · 10 · 12)"),
    ("아키텍처 설계서 1.3 · CN-11(명령 이름 · 인자 형식은 구현)", "아키텍처 설계서 1.3절 · CN-11(명령 이름 · 인자 형식은 구현)"),
    ("PoC 1차(2026.10.09, Windows) · 2차(2026.11.08, 리눅스)", "PoC 1차(Windows) · 2차(리눅스)"),
    ("PoC(2026.11.08, Windows · 리눅스) — 다음 행동 미실행 확인", "PoC(Windows · 리눅스) — 다음 행동 미실행 확인"),
    ("2026.09.19 전수 집계, 2026.11.06 표본 12,288건 구조 확인", "전수 집계, 표본 12,288건 구조 확인"),
    ("있으면 True(src/baseline_nebius.py).", "있으면 True(사전 검증 스크립트의 규칙)."),
    ("100 — 데이터셋 전체 공통(data/_양성률.txt)", "100 — 데이터셋 전체 공통(전수 집계)"),
    ("PoC 2차(2026.11.08)로 확인했다(docs/17 9절).", "PoC 2차로 확인했다."),
    ("응답 100개 · 도구 호출 100개였다(2026.11.06) —", "응답 100개 · 도구 호출 100개였다 —"),
    ("호출 수에 든다(src/baseline_nebius.py)", "호출 수에 든다(사전 검증 스크립트)"),
    ("67,074건이다(2026.09.19 전수 집계와 같다).", "67,074건이다(전수 집계와 같다)."),
    ("못 가른다(PoC 2차 2026.11.08, docs/17 9절).", "못 가른다(PoC 2차)."),
    ("PoC(2026.11.08, src/poc_openhands.py 시나리오 C — Windows PowerShell 백엔드 · 대본 LLM, 3회 같은 결과):",
     "PoC(Windows PowerShell 백엔드 · 대본 LLM, 3회 같은 결과):"),
    ("(4,096건 × 16 + 1,538건)다(2026.11.06 확인).", "(4,096건 × 16 + 1,538건)다."),
    ("원본 Parquet 은 data/ 에 그대로 둔다.", "원본 Parquet 파일은 그대로 둔다."),
    ("길이 · 오류 여부로 정의했다(요구사항정의서 1.6).", "길이 · 오류 여부로 정의했다."),
    ("있으나(2026.11.14 전수 검색: AWS 액세스 키 형식 308건 · 개인키 머리말 95건 · JWT 44건 · Slack 토큰 6건 · GitHub 토큰 4건, data/_민감정보검사.txt)",
     "있으나(전수 검색: AWS 액세스 키 형식 308건 · 개인키 머리말 95건 · JWT 44건 · Slack 토큰 6건 · GitHub 토큰 4건)"),
    ("도구 호출 단위이고(src/baseline_nebius.py),", "도구 호출 단위이고(사전 검증 스크립트),"),
    ("PoC(2026.11.08)로 Windows · 리눅스 백엔드에서 확인했다.", "PoC 로 Windows · 리눅스 백엔드에서 확인했다."),
]
# 다 고친 뒤 남아 있으면 안 되는 표기.
# "편집본" 은 걸지 않는다 — 이 문서에서는 사상표 편집본(ST-06, 사람이 고치는 설정 파일)을 가리키는 말이다(문서 편집본은 "근거 문서는 편집본" 한 곳뿐).
# "(0.12%)" 같은 비율은 판 번호가 아니라 뒤에 숫자가 이어지면 건너뛴다. "설계서 1.5절" 은 절 번호라 건너뛴다.
LEFTOVER = re.compile(r"docs/|src/|data/|결정 대기|\b[DI]-\d|\(0\.\d(?!\d)|부록 [1-5]|팀원|근거 문서는 편집본"
                      r"|1\.\d 에서|(설계서|명세서|정의서|계획서|WBS) [01]\.\d(?![\d.절])|\(2026\.|PoC\(2026"
                      r"|2026\.\d\d\.\d\d (확인|확정|전수|표본)|\d절\)|AGENTS")
# 날짜 자체(개정이력 날짜 칸 · D4 표 작성일자)는 양식이라 걸지 않는다 — 괄호 안 날짜와 "확인 · 확정" 경위만 건다
T = lambda el: "".join(t.text or "" for t in el.iter(qn("w:t")))


def set_para_text(p, old, new):
    """문단 안 old 를 new 로. 한 run 안에 있으면 그 run 만, 여러 run 에 걸치면 첫 run 에 문단 전체를 넣는다."""
    for t in p.iter(qn("w:t")):
        if t.text and old in t.text:
            t.text = t.text.replace(old, new)
            return
    full = T(p).replace(old, new)
    runs = p.findall(qn("w:r"))
    first = [t for t in runs[0].iter(qn("w:t"))]
    first[0].text = full
    first[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in first[1:]:
        t.text = ""
    for r in runs[1:]:
        p.remove(r)


def main(version, out=None):
    out = out or OUT % version
    d = docx.Document(SRC)
    body = d.element.body
    # 문서 안 버전은 편집본 값이 그대로 찍힌다 — 파일 이름과 어긋난 판이 나오지 않게 여기서 멈춘다
    inner = [c.text for c in d.tables[1].rows[2].cells][-1].strip()
    assert inner == version, "편집본 버전은 %s 인데 %s 로 만들려 함" % (inner, version)

    # 개정이력
    for tr in d.tables[0]._tbl.findall(qn("w:tr"))[1:]:
        tcs = tr.findall(qn("w:tc"))
        v = T(tcs[1]).strip()
        assert v in REV, "개정이력에 모르는 판: %s" % v
        ts = list(tcs[4].iter(qn("w:t")))
        ts[0].text = REV[v]
        for t in ts[1:]:
            t.text = ""

    # 부록 1 빼기 — "부록 1." 제목부터 "부록 2." 제목 앞까지. 남는 부록은 하나뿐이니 번호를 뗀다
    kids = list(body)
    i1 = [i for i, k in enumerate(kids) if T(k).startswith("부록 1. ")]
    i2 = [i for i, k in enumerate(kids) if T(k).startswith("부록 2. ")]
    assert len(i1) == 1 and len(i2) == 1 and i1[0] < i2[0]
    for k in kids[i1[0]:i2[0]]:
        # 구역 설정(가로 · 세로 쪽)이 든 문단을 지우면 쪽 방향이 깨진다
        assert k.find(".//" + qn("w:sectPr")) is None, "부록 1 안에 구역 나눔이 있음"
        body.remove(k)
    h2 = kids[i2[0]]
    for t in h2.iter(qn("w:t")):
        t.text = t.text.replace("부록 2. ", "부록. ")

    paras = list(body.iter(qn("w:p")))
    for old, new in REPLACE:
        hits = [p for p in paras if old in T(p)]
        assert len(hits) == 1, "편집본 문구가 달라짐(%d곳): %s" % (len(hits), old)
        set_para_text(hits[0], old, new)

    bad = [T(p) for p in body.iter(qn("w:p")) if LEFTOVER.search(T(p))]
    assert not bad, "작업 경과 표기가 남음:\n" + "\n".join(b[:160] for b in bad)
    d.save(out)
    print("->", os.path.normpath(out))


if __name__ == "__main__":
    main(sys.argv[1])
