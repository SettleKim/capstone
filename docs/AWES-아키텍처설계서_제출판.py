# -*- coding: utf-8 -*-
"""아키텍처 설계서 제출판을 편집본에서 만든다.

사용법:  python docs/AWES-아키텍처설계서_제출판.py <버전>     예: 1.0
입력:    docs/AWES-아키텍처설계서.docx        (내용의 원본은 이 docx 다)
출력:    드라이브_업로드/제출본/AWES-아키텍처설계서-<버전>.docx  (docx 그대로 내므로 변환대기를 거치지 않는다)

규칙은 컴포넌트 설계서 제출판(docs/AWES-컴포넌트설계서_제출판.py, 2026-11-02 사용자 결정)과 같다 —
교수님이 읽는 판이라 작업 경과(몇 판에서 바꿨는지, 결정 대기 표시, 저장소 경로, 확정 날짜, 다른 문서의 판 번호)를 뺀다.
편집본에는 그대로 둔다 — 다음 세션이 결정의 경위를 읽는 근거다.

부록은 다르게 한다(2026-11-08): 부록 1(앞 문서가 넘긴 미결과 답)은 내부 추적 자료라 뺀다. 부록 2(설계 결정 AD-01 ~ 09)는 남긴다 —
본문이 "결정 AD-03" 처럼 27곳에서 인용해, 빼면 인용이 갈 곳이 없어진다. 컴포넌트는 본문의 부록 인용이 몇 곳뿐이라 지우고 뺐다.
다른 문서의 부록을 가리키는 말(컴포넌트 설계서 부록 4 · 5)도 뺀다 — 컴포넌트 제출판에는 부록이 없다.

편집본의 문구가 바뀌면 아래 assert 가 멈춘다. 멈추면 그 줄을 새 문구에 맞춘다(건너뛰면 작업 경과가 제출판에 남는다).
"""
import os
import re
import sys

import docx
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "AWES-아키텍처설계서.docx")
OUT = os.path.join(HERE, "..", "드라이브_업로드", "제출본", "AWES-아키텍처설계서-%s.docx")

# 개정이력 — 행은 양식이라 두고, 결정 대기 번호 · 표시 정리 · 경위를 뺀 사유로 바꾼다
REV = {
    "0.1": "아키텍처 설계 초안: 실행 단위 3개와 공유 저장소 구조, 컴포넌트 배치 · 커넥션 · 의존 방향, 주요 동작 흐름, 시스템 구성, 시스템 요구사항 13건의 구현방안",
    "0.2": "팀 결정 반영: 재학습 비교 통과 시 바로 반영, 감시 내부 오류는 판정 불가로 마감, 대시보드는 이 PC 에서만, 학습은 기본 로컬 CPU, 첫 운영 모델 설정 절차. "
           "처리 시간 예시 측정과 학습 데이터의 셸 환경 확인 결과 추가",
    "0.3": "팀 결정 반영: 실행 환경 WSL2, 알림 영역 주기 갱신(AD-09), 휴면 점검 주기와 기준, 스텝 처리 시간 기록 위치",
    "0.4": "팀 결정 반영: 시연 · 시험 LLM(Qwen3 Coder 480B). 리눅스 연동 확인 결과와 실제 LLM 스텝 간격 실측 추가",
    "0.5": "팀 결정 반영: 감시 처리 허용 범위(판정 · 종료 스텝 p95 ≤ 스텝 간격 중앙값의 1%)",
    "0.6": "실행 단위 사이에 별도 REST API 를 두지 않음을 명시, 1.1 아키텍처 패턴 문단 정리",
    "1.0": "1.0 확정",
    "1.1": "그림 3 의 LLM API 표기를 본문과 일치시킴, CN-17 의 관련 유스케이스 보완, 중단 PoC 결과에 실행 환경을 밝힘",
    "1.2": "운영 모델 등록 절차에 고른 곡선의 시험셋 재측정을 더함(후보 비교는 검증셋, 운영 곡선의 수치는 시험셋)",
}
# 통째로 뺄 문단(시작 글자)
DROP = [
    # "표시 규칙: (결정 대기 D-n)" 문단은 편집본 1.1(2026-11-13)에서 지웠다 — 본문에 남은 표시가 없었다. 여기서 뺄 것이 없어 목록에서도 뺐다
    "※ 컴포넌트 설계서 부록 4 의 \"추가 확인\"",
]
REPLACE = [
    ("근거 문서는 편집본이다 — 요구사항정의서 1.3, 유스케이스 명세서 1.2, 클래스 설계서 1.4, 사용자 인터페이스 설계서 1.2, 컴포넌트 설계서 1.2, "
     "프로젝트 관리 계획서 1.1, WBS 1.2, OpenHands 연동 PoC 기록(2026.10.09, docs/17).",
     "근거 문서는 요구사항정의서, 유스케이스 명세서, 클래스 설계서, 사용자 인터페이스 설계서, 컴포넌트 설계서, 프로젝트 관리 계획서, WBS, OpenHands 연동 PoC 결과다."),
    ("— 부록 2 결정 AD-01 · AD-02", "— 부록 결정 AD-01 · AD-02"),
    ("정책을 화면이 아니라 Decision Engine 에 둔 컴포넌트 설계서 부록 5 결정 5 와 같은 이유다.",
     "컴포넌트 설계서가 정책을 화면이 아니라 Decision Engine 에 둔 것과 같은 이유다."),
    ("컴포넌트는 컴포넌트 설계서 1.0 의 10개 그대로다.", "컴포넌트는 컴포넌트 설계서의 10개 그대로다."),
    ("처음 세 쌍 밖에 있던 고리다(컴포넌트 1.2 에서 목록에 더함)", "처음 세 쌍 밖에 있던 고리다"),
    ("처음 없던 고리다(컴포넌트 1.2 에서 목록에 더함) — ", "처음 없던 고리다 — "),
    ("유스케이스 명세서 1.2 가 010-06 의 마지막 단계로 넣었다", "유스케이스 명세서가 010-06 의 마지막 단계로 넣었다"),
    ("(사용자 인터페이스 설계서 1.2, 결정 AD-09)", "(사용자 인터페이스 설계서, 결정 AD-09)"),
    ("PowerShell 문법은 0개였다(2026.11.06 확인).", "PowerShell 문법은 0개였다."),
    ("PoC 2차(2026.11.08, WSL2 bash)에서 리눅스 백엔드의 수신 · 정상 중단 · 대체 종료가 같게 동작함을 확인했다(docs/17 9절).",
     "PoC 2차(WSL2 bash)에서 리눅스 백엔드의 수신 · 정상 중단 · 대체 종료가 같게 동작함을 확인했다."),
    ("사전 검증 스크립트(src/baseline_nebius.py)가", "사전 검증 스크립트가"),
    ("계획서 IS-01(2026.10.31 확정)", "계획서 IS-01"),
    ("계획서 IS-03(2026.10.31 확정), 2.5", "계획서 IS-03, 2.5"),
    ("공개 학습 데이터를 만든 모델(데이터셋 설명, 2026.11.08 확인).", "공개 학습 데이터를 만든 모델(데이터셋 설명)."),
    ("시험 · 시연 75회 추정 약 $9(docs/11 7절)", "시험 · 시연 75회 추정 약 $9"),
    ("요구사항 ID 는 요구사항정의서 1.3 의 시스템 요구사항이고", "요구사항 ID 는 요구사항정의서의 시스템 요구사항이고"),
    ("예시 측정(2026.11.06, 이 PC, 클래스 설계서의 동작을 흉내 낸 처리 — docs/11):", "예시 측정(이 PC, 클래스 설계서의 동작을 흉내 낸 처리):"),
    ("실제 LLM 스텝 간격(2026.11.08, Qwen3 Coder 480B, 작은 과제 3번 — docs/11 7절)은", "실제 LLM 스텝 간격(Qwen3 Coder 480B, 작은 과제 3번)은"),
    ("같은 프로세스에서 동기로 부른다(PoC 4절)", "같은 프로세스에서 동기로 부른다(PoC)"),
    ("오퍼레이션을 바꾸지 않고(컴포넌트 부록 5 결정 10) 끊는 방법이다", "오퍼레이션을 바꾸지 않고 끊는 방법이다"),
    ("WSL2 를 설치해 PoC 2차(2026.11.08)를 마쳤다", "WSL2 에서 PoC 2차를 마쳤다"),
]
# 다 고친 뒤 남아 있으면 안 되는 표기. "사상표 편집본"(저장소 ST-06 의 이름)은 문서 편집본이 아니라 걸리면 안 된다
LEFTOVER = re.compile(r"docs/|src/|결정 대기|\bD-\d|\(0\.\d|부록 [1-5]|팀원|근거 문서는 편집본|(?<!사상표 )편집본(?!\(ST)"
                      r"|1\.\d 에서|(설계서|명세서|정의서|계획서|WBS) [01]\.\d(?!\.)|\(2026\.|2026\.\d\d\.\d\d (확인|확정)|\d절\)|AGENTS")
# 날짜 자체(개정이력 날짜 칸 · D5 표 작성일자)는 양식이라 걸지 않는다 — 괄호 안 날짜와 "확인 · 확정" 경위만 건다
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

    # 부록 1 빼기 — "부록 1." 제목부터 "부록 2." 제목 앞까지. 부록 2 제목은 하나뿐이니 번호를 뗀다
    kids = list(body)
    i1 = [i for i, k in enumerate(kids) if T(k).startswith("부록 1. ")]
    i2 = [i for i, k in enumerate(kids) if T(k).startswith("부록 2. ")]
    assert len(i1) == 1 and len(i2) == 1 and i1[0] < i2[0]
    # 부록 1 끝의 ※ "별도의 REST API 는 두지 않는다" 문단은 본문 결정이라 살린다 — 부록 앞(3장 끝)으로 옮긴다.
    # 0.6 에서 팀원이 이 문장을 고쳐 넣었는데, 부록 1 째로 빼면 제출판에서 REST API 언급이 AD-02 의 버린 안 하나만 남는다(2026-11-08)
    rest = [k for k in kids[i1[0]:i2[0]] if T(k).strip().startswith("※ 실행 단위 사이의 정보 교환은 공유 저장소로")]
    assert len(rest) == 1, "REST API 문단을 못 찾음"
    head = [k for k in kids[:i1[0]] if T(k).strip() == "부록"]
    assert len(head) == 1, "부록 제목(Heading1)을 못 찾음"
    for k in kids[i1[0]:i2[0]]:
        body.remove(k)
    head[0].addprevious(rest[0])
    h2 = kids[i2[0]]
    for t in h2.iter(qn("w:t")):
        t.text = t.text.replace("부록 2. ", "")

    paras = list(body.iter(qn("w:p")))
    for pre in DROP:
        hits = [p for p in paras if T(p).strip().startswith(pre)]
        assert len(hits) == 1, "뺄 문단을 못 찾음(%d곳): %s" % (len(hits), pre)
        hits[0].getparent().remove(hits[0])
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
