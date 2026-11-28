# -*- coding: utf-8 -*-
"""단위시험 케이스 제출판을 편집본에서 만든다.

사용법:  python docs/AWES-단위시험케이스_제출판.py <버전>     예: 1.0
입력:    docs/AWES-단위시험케이스.xlsx        (내용의 원본은 이 xlsx 다)
출력:    드라이브_업로드/제출본/AWES-단위시험케이스-<버전>.xlsx  (xlsx 그대로 낸다)

규칙은 통합시험 시나리오 · 총괄시험계획서 제출판(docs/AWES-통합시험시나리오_제출판.py)과 같다 — 교수님이 읽는 판이라
작업 경과(결정 대기 번호, 저장소 경로, PoC 날짜, 다른 문서의 판 번호, 외부 검토 번호)를 뺀다. 편집본에는 그대로 둔다.
다른 문서의 판 번호를 빼는 이유: 편집본이 인용하는 판(컴포넌트 설계서 1.5 등)은 교수님이 가진 제출본 판과 번호가 어긋난다.

xlsx 라서 문단이 아니라 셀 단위로 고친다. 개정이력은 '문서 개요' 시트 B열(버전) · D열(설명)이고, 날짜 칸(C열)과
표지의 작성일은 문서 날짜라 그대로 둔다 — LEFTOVER 가 "2026-11-06" 꼴을 걸지 않는 이유다.
'요약' 시트의 배열 수식(40개)은 openpyxl 이 그대로 다시 쓴다(2026-11-28 편집본 수정 때 전후 비교로 확인).

편집본의 문구가 바뀌면 아래 assert 가 멈춘다. 멈추면 그 줄을 새 문구에 맞춘다(건너뛰면 작업 경과가 제출판에 남는다).
"""
import os
import re
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "AWES-단위시험케이스.xlsx")
OUT = os.path.join(HERE, "..", "드라이브_업로드", "제출본", "AWES-단위시험케이스-%s.xlsx")

# 개정이력 설명 — None 은 편집본 문구 그대로
REV = {
    "0.1": "단위시험 케이스 초안: 컴포넌트 10개의 Provided 오퍼레이션 59개 전부에 케이스 93건(컴포넌트 설계서의 사전 · 사후조건 기준), "
           "요구사항 TC 번호 연결. 시험 결과 칸은 비워 둔다(시험 때 채운다)",
    "0.2": "SS_UT_080-04 에 \"마지막으로 넘긴 스텝이 finish 면 이미 종료\" 경우를 더함(인터페이스 설계서, 리눅스 실행 환경 연동 시험). "
           "SS_UT_080-06 의 대체 종료 방식을 확정함",
    "0.3": "클래스 설계서 · 컴포넌트 설계서의 검증셋 · 시험셋 분리를 따라감: SS_UT_040-14(measure_on_test) · 040-15(evaluate 의 subset) 추가 — "
           "Provided 오퍼레이션 60개 · 케이스 95건. SS_UT_040-01 · 03 · 06 · 09 · 10 · 11 · 12 의 문구와 예상 결과를 검증셋 · 시험셋에 맞춤",
    "0.4": "인터페이스 설계서 · 클래스 설계서 · 컴포넌트 설계서 개정(대체 종료 성공 시점 · 판정 모델 판)을 따라감: SS_UT_070-03 — force_stop True 는 "
           "차단 설정이라 stop 은 stop_pending 만 두고 기록 · 마감하지 않음, SS_UT_050-07 — 대체 종료 대기 세션 둘(종료 상태 \"중단됨\" → 중단 · 절감, "
           "submit → 자연 종료 · 절감 0)을 더함, SS_UT_080-06 — 대화가 닫힌 뒤 종료 사건 \"중단됨\", SS_UT_090-01 — run_record 에 model_version. "
           "케이스 수 · ID 는 그대로(95건)",
    "0.5": "SS_UT_080-06 예상 결과를 고침 — 붙잡힌 행동은 실행 결과 이벤트가 없지만 거절 때 같은 tool_call_id 의 거절 이벤트가 종료 사건보다 먼저 오고, "
           "감시 쪽은 이를 결과로 짝지어 스텝 하나로 센다(인터페이스 설계서 3.2 · 3.5). SS_UT_050-07 관련 TC 에 TC-024 를 더함(대체 종료 대기 세션의 "
           "절감을 확인하는 케이스). 케이스 수 · ID 는 그대로(95건)",
    "1.0": "1.0 확정. 컴포넌트 설계서 · 총괄시험계획서 · 인터페이스 설계서와 대조 — Provided 오퍼레이션 60개 모두 케이스 있음, 총괄시험계획서 3.3 의 "
           "TC별 단위 컴포넌트 모두 포함. SS_UT_100-04 — 정책 적용 버튼은 직전 미리보기가 지금 입력값으로 한 것일 때만 켜지므로(사용자 인터페이스 설계서 "
           "btnApply) 입력 · 미리보기 · 입력 고침 · 다시 미리보기 · 적용 순서로 버튼 활성 규칙까지 확인하게 고침. 참조 문서에 사용자 인터페이스 설계서를 "
           "더함. 케이스 수 · ID 는 그대로(95건). 검토 의견 반영: SS_UT_040-15 — 저장소 중복은 split_by_repo 가 돌려준 묶음으로 확인, "
           "SS_UT_080-03 — on_step 예외 때 그 세션은 판정 불가로 마감 · 원인은 런타임 로그(인터페이스 설계서 3.6), SS_UT_040-11 · 040-12 — 품질 검증 통과 · "
           "since 경계 · 운영 모델 조건으로 특징 추출 · 미반영 때도 비교 근거와 정책 유지, SS_UT_100-03 — 잘못된 입력이면 미리보기 · 적용 버튼이 꺼짐. "
           "설계 기법 · 판정 드롭다운을 케이스 전 행으로 넓히고 설계 기법 목록을 한글 이름으로. 요약 시트 커버리지 평균과 결함 해결률이 빈 값 · 0건일 때 "
           "오류가 나지 않게",
}
# (시트, 셀, 편집본 문구, 제출판 문구) — 편집본 문구가 그 셀에 있어야 한다
REPLACE = [
    ("문서 개요", "B22", "컴포넌트 설계서 1.5 에 정의된", "컴포넌트 설계서에 정의된"),
    ("문서 개요", "B28", "이 문서와 함께 볼 문서(모두 docs/ 의 편집본)", "이 문서와 함께 볼 문서"),
    ("문서 개요", "B30", "AWES-컴포넌트설계서 1.5 —", "AWES-컴포넌트설계서 —"),
    ("문서 개요", "B31", "AWES-클래스설계서 1.7 —", "AWES-클래스설계서 —"),
    ("문서 개요", "B32", "AWES-인터페이스설계서 1.2 —", "AWES-인터페이스설계서 —"),
    ("문서 개요", "B33", "AWES-총괄시험계획서 1.0 —", "AWES-총괄시험계획서 —"),
    ("문서 개요", "B34", "AWES-요구사항정의서 1.6 —", "AWES-요구사항정의서 —"),
    ("문서 개요", "B35", "AWES-사용자인터페이스설계서 1.5 —", "AWES-사용자인터페이스설계서 —"),
    ("단위테스트케이스", "C3", "컴포넌트 설계서 1.5 의 Provided", "컴포넌트 설계서의 Provided"),
    ("단위테스트케이스", "L79", "TC-022, 인터페이스 3.5(PoC 2차로 확인)", "TC-022, 인터페이스 3.5"),
]
# 다 고친 뒤 남아 있으면 안 되는 표기 — 통합시험 시나리오 제출판의 LEFTOVER 에 "외부 검토 · 교수 피드백 · PoC" 와
# 붙여 쓴 파일 이름 꼴("인터페이스설계서 1.2")을 보탰다. 판 번호 꼴은 문서 이름 뒤 0.x · 1.x 만 건다(절 번호 3.5 등은 둔다)
LEFTOVER = re.compile(r"docs/|src/|data/|결정 대기|\b[DITR]-\d|\(0\.\d(?!\d)|부록|(?<!사상표 )편집본|팀 결정|팀원|AGENTS|PoC|외부 검토|교수 피드백"
                      r"|(설계서|명세서|정의서|계획서|WBS|아키텍처|인터페이스|클래스|컴포넌트|요구사항|유스케이스|시나리오) ?[01]\.\d(?![\d.절])"
                      r"|\(2026\.(09|10|11)\.|2026\.(09|10|11)\.\d\d ?(결정|확인|확정|예시|첫|PoC)")


def main(version, out=None):
    out = out or OUT % version
    wb = openpyxl.load_workbook(SRC)
    ov = wb["문서 개요"]
    # 문서 안 버전 — 개정이력 마지막 판과 표지가 이 버전이어야 한다(파일 이름과 어긋난 판이 나오지 않게)
    rows = [r for r in range(7, ov.max_row + 1) if ov.cell(r, 2).value in REV]
    assert ov.cell(rows[-1], 2).value == version, "편집본 마지막 판은 %s 인데 %s 로 만들려 함" % (ov.cell(rows[-1], 2).value, version)
    assert ("\n%s" % version) in wb["Cover"]["C8"].value, "표지 판이 %s 가 아님" % version
    seen = set()
    for r in rows:
        v = ov.cell(r, 2).value
        seen.add(v)
        if REV[v] is not None:
            ov.cell(r, 4).value = REV[v]
    assert seen == set(REV), "개정이력 판이 다름: %s" % sorted(seen ^ set(REV))

    for sheet, cell, old, new in REPLACE:
        c = wb[sheet][cell]
        assert isinstance(c.value, str) and old in c.value, "편집본 문구가 달라짐: %s!%s %s" % (sheet, cell, old)
        c.value = c.value.replace(old, new)

    bad = []
    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and LEFTOVER.search(c.value):
                    bad.append("%s!%s %s" % (ws.title, c.coordinate, c.value[:120]))
    assert not bad, "작업 경과 표기가 남음:\n" + "\n".join(bad)
    wb.save(out)
    print("->", os.path.normpath(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
