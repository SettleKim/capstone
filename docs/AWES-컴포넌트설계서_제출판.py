# -*- coding: utf-8 -*-
"""컴포넌트 설계서 제출판을 편집본에서 만든다.

사용법:  python docs/AWES-컴포넌트설계서_제출판.py <버전>     예: 1.0
입력:    docs/AWES-컴포넌트설계서.docx        (내용의 원본은 이 docx 다)
출력:    드라이브_업로드/제출본/AWES-컴포넌트설계서-<버전>.docx  (docx 그대로 내므로 변환대기를 거치지 않는다)

제출판은 교수님이 읽는 판이라 작업 경과(몇 판에서 바꿨는지, 누가 어느 파일에서 옮겼는지, 저장소
경로)를 뺀다(2026-11-02 사용자 결정). 편집본에는 그대로 둔다 — 다음 세션이 결정의 경위를 읽는 근거다.
설계 결정 · 근거 자체는 지우지 않는다. 편집본의 문구가 바뀌면 아래 assert 가 멈춘다. 멈추면 그 줄을
새 문구에 맞춘다(건너뛰면 작업 경과가 제출판에 남는다).
"""
import os
import re
import sys
import zipfile

from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "AWES-컴포넌트설계서.docx")
OUT = os.path.join(HERE, "..", "드라이브_업로드", "제출본", "AWES-컴포넌트설계서-%s.docx")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

REPLACE = [
    # 개정이력 — 행은 양식이라 두고, 합친 경위와 사유만 뺀다
    ("팀본 0.2 를 원본으로 김세준 md 0.2 의 수정을 합침: 편집본 기준 재대조(UI 인용 · 연동 지점), ",
     "UI 인용 · 연동 지점 재대조, "),
    ("부록 4 필수 검토 3건 해결 표시, 부록 5 설계 결정과 근거, ", "설계 검토사항 3건 해결, 설계 결정과 근거 부록 추가, "),
    ("피드백 반영: IntentMapper.load 에 사상표 변경 적용 기준(개요의 \"학습과 판정은 같은 사상표\"와 충돌, 특징 일치 검사는 평가 때만 돌아 운영 중 변경을 잡지 못함), "
     "OperationDashboard.notify 사후조건에서 전달 방식 · 표시 시점을 아키텍처 설계서로(표시 위치는 유지)",
     "IntentMapper.load 에 사상표 변경 적용 기준 추가, OperationDashboard.notify 의 전달 방식 · 표시 시점을 아키텍처 설계서로"),
    # 본문 — 요구사항 개정 경위. 클래스 설계서 0절은 docx 에 없는 md 전용 절이라 제출판에서 찾을 수 없다
    ("QUR.SEC.001 1.2 에서 더해진 SWFR.DAT.004", "QUR.SEC.001. SWFR.DAT.004"),
    ("(클래스 설계서 0절 \"스텝 한도를 궤적에 남김\").", "."),
    ("(요구사항 1.3 SFR.MGT.002)", "(SFR.MGT.002)"),
    ("QUR.SEC.001 1.2 의 SWFR.LOG.003", "QUR.SEC.001. SWFR.LOG.003"),
    ("(계획서 IS-01, 2026.10.31 확정)", "(계획서 IS-01)"),
    ("오지 않을 수 있다(docs/17 PoC)", "오지 않을 수 있다"),
    ("요구사항정의서 1.2 · 1.3 은 시스템 요구사항을 늘리지 않았다 — SW 요구사항 3건(SWFR.DAT.004 · QUA.003 · LOG.003)이 기존 SFR 아래에 더해졌고(위 개요에 적음), "
     "1.3 은 SFR.MGT.002 의 비교 기준만 명시했다. 1.2 의 \"사용자 요구사항\" 시트",
     "\"사용자 요구사항\" 시트"),
    # 부록 4 — 몇 판에서 해결했는지와 md 전용 0절 인용
    ("부록 4. 설계 검토사항 (0.3: 필수 검토 3건 해결)", "부록 4. 설계 검토사항"),
    ("해결(0.3): 비교 기준은 현재 정책 비용에서의 기대 손익, AUC 는 함께 기록 — 클래스 설계서 0절 \"운영에 올릴 모델은 곡선으로 고른다\"(10/10)에 이미 있던 결정. "
     "요구사항 1.3 에서 SFR.MGT.002 · SWFR.MGT.002 문구를 맞춤",
     "해결: 비교 기준은 현재 정책 비용에서의 기대 손익, AUC 는 함께 기록(SFR.MGT.002 · SWFR.MGT.002, 클래스 설계서 DatasetUpdater.update)"),
    ("해결(0.3): 재학습 곡선은", "해결: 재학습 곡선은"),
    (" 비용 변경이 진행 중 세션에 적용되는 것은 클래스 설계서 0절 \"모델과 곡선은 한 쌍으로\"의 결정.", ""),
    ("해결(0.3): 라벨은 학습 한도 100 기준, 시연 에이전트는 한도 100 — 클래스 설계서 0절 \"스텝 한도를 궤적에 남김\"(Trajectory.step_limit · label).",
     "해결: 라벨은 학습 한도 100 기준, 시연 에이전트는 한도 100(클래스 설계서 Trajectory.step_limit · label)."),
    ("검토 상태: '필수 검토' 세 항목은 0.3 에서 해결로 바꿨다 — 셋 다 클래스 설계서 1.2 에 이미 결정이 있었고 컴포넌트 설계서 본문에 드러나 있지 않았을 뿐이다(근거는 각 행). "
     "'추가 확인' 항목은 아키텍처 설계서(11/14)에서 정한다.",
     "검토 상태: '해결' 세 항목의 근거는 각 행에 적었다. '추가 확인' 항목은 아키텍처 설계서에서 정한다."),
    # 부록 5 — 옮겨 온 경위 · 내부 규칙 · 옛 근거 · 저장소 경로
    ("부록 5. 설계 결정과 근거 (0.1 · 0.2 에서 정한 10건 — 김세준 md 0절에서 옮김)", "부록 5. 설계 결정과 근거"),
    (" 바꾸려면 이유 칸의 근거가 왜 더는 맞지 않는지를 같이 적는다(AGENTS.md 원칙 6).", ""),
    ("(계획서 IS-01, WBS 5.1.3 — 2026.10.31 임희수 선정 · 팀 확정)", "(계획서 IS-01, WBS 5.1.3)"),
    (" (기술 선정 전의 근거는 \"화면 기술은 아직 정하지 않았으므로\"였다 — 기술이 정해져도 결정은 그대로 성립한다.)", ""),
    ("0.1 은 서브시스템별 3장만 그렸고(같은 화살표가 되풀이되므로), 팀본 0.2 가 유스케이스별 14장을 더해 양식에 맞췄다. 서브시스템별 3장은",
     "그래서 유스케이스별 14장을 두고, 서브시스템별 3장은"),
    ("팀 합의(docs/03_팀합의사항.md — \"11.07 컴포넌트 설계서: 이 컴포넌트가 SFR.xxx 를 구현한다\"). 양식에 칸은 없지만 15주차 추적서가",
     "양식에 칸은 없지만 요구사항추적서가"),
]
# 다 고친 뒤 남아 있으면 안 되는 표기
LEFTOVER = re.compile(r"\(0\.\d|팀본|김세준 md|AGENTS\.md|docs/|0절|편집본|옮김|\d\d/\d\d\)|2026\.10\.31 ")


def main(version):
    out = OUT % version
    z = zipfile.ZipFile(SRC)
    infos = z.infolist()
    files = {i.filename: z.read(i.filename) for i in infos}
    z.close()
    root = etree.fromstring(files["word/document.xml"])
    ts = list(root.iter("{%s}t" % W))
    for old, new in REPLACE:
        hits = [t for t in ts if old in (t.text or "")]
        assert len(hits) == 1, "편집본 문구가 달라짐(%d곳): %s" % (len(hits), old)
        hits[0].text = hits[0].text.replace(old, new)
    bad = [t.text for t in ts if t.text and LEFTOVER.search(t.text)]
    assert not bad, "작업 경과 표기가 남음: %s" % bad
    files["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as o:
        for i in infos:
            o.writestr(i, files[i.filename], compress_type=i.compress_type)
    print("->", os.path.normpath(out))


if __name__ == "__main__":
    main(sys.argv[1])
