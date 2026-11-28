# -*- coding: utf-8 -*-
"""통합시험 시나리오 제출판을 편집본에서 만든다.

사용법:  python docs/AWES-통합시험시나리오_제출판.py <버전>     예: 1.0
입력:    docs/AWES-통합시험시나리오.docx        (내용의 원본은 이 docx 다)
출력:    드라이브_업로드/제출본/AWES-통합시험시나리오-<버전>.docx  (docx 그대로 내므로 변환대기를 거치지 않는다)

규칙은 총괄시험계획서 제출판(docs/AWES-총괄시험계획서_제출판.py)과 같다 — 교수님이 읽는 판이라 작업 경과
(결정 대기 번호, 저장소 경로, 확인 · 결정 날짜, 다른 문서의 판 번호, 팀 안의 누가 고쳤는지)를 뺀다.
편집본에는 그대로 둔다 — 다음 세션이 경위를 읽는 근거다. 이 문서에는 부록이 없다.

다른 문서의 판 번호를 빼는 이유도 총괄시험계획서와 같다: 편집본이 인용하는 판(요구사항정의서 1.6 등)은 편집본 사이의
판이라 교수님이 가진 제출본 판과 번호가 어긋난다. 아키텍처 설계서 절 번호 "1.7" 은 "1.7절" 로 적어 판 번호로 읽히지 않게 한다.
총괄시험계획서의 "4.2" 도 같은 이유로 "4.2절" 로 적는다. "인터페이스 3.2 · 2.11" 처럼 앞자리가 2 이상인 절 번호는
판 번호로 읽힐 수 없어 둔다(인터페이스 · 총괄 제출판과 같은 기준).

"사상표 편집본" 은 이 시스템의 저장소 이름(ST-06)이라 작업 경과가 아니다 — LEFTOVER 의 "편집본" 은 그 꼴을 건너뛴다.

편집본의 문구가 바뀌면 아래 assert 가 멈춘다. 멈추면 그 줄을 새 문구에 맞춘다(건너뛰면 작업 경과가 제출판에 남는다).
"""
import os
import re
import sys

import docx
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "AWES-통합시험시나리오.docx")
OUT = os.path.join(HERE, "..", "드라이브_업로드", "제출본", "AWES-통합시험시나리오-%s.docx")

# 개정이력 — 행은 양식이라 두고, 결정 대기 번호 · 경위 · 다른 문서 판 번호 · 팀 안 검토 표기를 뺀 사유로 바꾼다. None 은 편집본 문구 그대로
REV = {
    "0.1": None,
    "0.2": "SS_IT_TC_030-03 예상결과를 인터페이스 설계서의 규칙(판정 스텝이 finish 면 이미 종료)으로 — 연동 시험에서 finish 결과 콜백 안 상태가 "
           "running 임을 확인. SS_IT_TC_030-04 의 대체 종료 방식을 리눅스 실행 환경에서 확인함",
    "0.3": None,
    "0.4": "인터페이스 설계서 개정(대체 종료 성공 시점 · 판정 모델 판)을 따라감: SS_IT_TC_030-04 — 중단 기록은 종료 사건 뒤에 채워짐을 예상결과에 적고, "
           "순번 2(대체 종료를 건 뒤 붙잡기 전에 finish 로 끝나면 자연 종료 · 절감 0)를 더함. SS_IT_TC_020-01 순번 2 에 model_version",
    "0.5": "총괄시험계획서 · 최신 설계 반영. 실제 LLM 연기 시험 3회 추가. 공통 준비 · 합격 기준, 적재/특징 · 학습/평가 · 대체 종료 · 정책/운영 쌍 · "
           "재학습 · 민감정보 시험 보완. 기존 케이스 수 18 → 19 정정, 총 8개 시나리오 · 20개 케이스",
    "0.6": "공통 준비에 대본 LLM 설명과 판정 시점의 출처(시험용 모델 판의 학습 조건)를 적음. SS_IT_TC_010-02 순번 2 — 운영 모델을 고르는 것은 "
           "분석 담당자이고 등록은 순번 3(유스케이스 010-06). SS_IT_TC_030-02 순번 3 — 종료 상태와 라벨 확인 가능 여부를 2nd Release 통합시험에서 "
           "확인함을 비고에 적음. SS_IT_TC_030-04 순번 1 · 3 — 스텝 수를 확정(41 · 절감 59, 42 · 절감 58): 거절된 행동도 거절 이벤트와 짝지어 "
           "스텝 하나(인터페이스 설계서 3.2 · 3.5). SS_IT_TC_040-01 — 판정 전 대기를 sleep 명령으로. SS_IT_TC_060-01 — 보충 자료는 대본 실행으로 "
           "만든 운영 기록 묶음(재학습은 운영 저장소만 읽는다)",
    "0.7": "SS_IT_TC_040-01 순번 1 — 정책 적용 버튼은 지금 입력값으로 미리보기를 한 뒤에만 켜져(사용자 인터페이스 설계서 btnApply) 입력을 "
           "'비용 2 입력 → [미리보기] → [적용]' 으로. SS_IT_TC_060-01 — since 를 'TS_020 첫 실행 전에 적어 둔 시각'으로 정함: 앞 시나리오의 "
           "실행 기록이 재학습 대상에 들어가야 제외 규칙(중단 · 판정 불가 · 중단 실패)을 확인할 수 있다. 사전조건의 040 은 040-02(040-01 은 "
           "별도 운영 저장소), 순번 3 도 같은 since. SS_IT_TC_030-02 순번 3 비고를 줄임",
    "1.0": "1.0 확정. SS_IT_TC_030-04 순번 1 비고를 줄여 쪽 배치를 바로잡음(집계 근거는 인터페이스 설계서 3.2 · 3.5 인용으로 남김)",
}
REPLACE = [
    ("근거 문서는 편집본이다 — 총괄시험계획서 1.0(3.2.2 · 3.3 · 4.4), 요구사항정의서 1.6, 유스케이스 명세서 1.6, 클래스 설계서 1.7, "
     "컴포넌트 설계서 1.5, 사용자 인터페이스 설계서 1.5, 아키텍처 설계서 1.2(1.7), 인터페이스 설계서 1.2(2~4장), WBS 1.5.",
     "근거 문서는 총괄시험계획서(3.2.2절 · 3.3절 · 4.4절), 요구사항정의서, 유스케이스 명세서, 클래스 설계서, 컴포넌트 설계서, "
     "사용자 인터페이스 설계서, 아키텍처 설계서(1.7절), 인터페이스 설계서(2 ~ 4장), WBS 다."),
    ("결함은 총괄시험계획서 1.0의 4.2에 따라", "결함은 총괄시험계획서 4.2절에 따라"),
    ("TC-032, 아키텍처 1.7 ⑤", "TC-032, 아키텍처 설계서 1.7절 ⑤"),
]
# 다 고친 뒤 남아 있으면 안 되는 표기 — 총괄시험계획서 제출판의 LEFTOVER 에 "팀원 · PoC 날짜 · 사상표가 아닌 편집본" 을 보탰다
LEFTOVER = re.compile(r"docs/|src/|data/|결정 대기|\b[DITR]-\d|\(0\.\d(?!\d)|부록|(?<!사상표 )편집본|팀 결정|팀원|AGENTS|PoC 20"
                      r"|(설계서|명세서|정의서|계획서|WBS|아키텍처|인터페이스|클래스|컴포넌트|요구사항|유스케이스|시나리오) ?[01]\.\d(?![\d.절])"
                      r"|\(2026\.(09|10|11)\.|2026\.(09|10|11)\.\d\d ?(결정|확인|확정|예시|첫|PoC)")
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

    for tr in d.tables[0]._tbl.findall(qn("w:tr"))[1:]:
        tcs = tr.findall(qn("w:tc"))
        v = T(tcs[1]).strip()
        assert v in REV, "개정이력에 모르는 판: %s" % v
        if REV[v] is None:
            continue
        ts = list(tcs[4].iter(qn("w:t")))
        ts[0].text = REV[v]
        for t in ts[1:]:
            t.text = ""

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
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
