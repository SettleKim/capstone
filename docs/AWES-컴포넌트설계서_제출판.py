# -*- coding: utf-8 -*-
"""컴포넌트 설계서 제출판을 편집본에서 만든다.

사용법:  python docs/AWES-컴포넌트설계서_제출판.py <버전>     예: 1.0
입력:    docs/AWES-컴포넌트설계서.docx        (내용의 원본은 이 docx 다)
출력:    드라이브_업로드/제출본/AWES-컴포넌트설계서-<버전>.docx  (docx 그대로 내므로 변환대기를 거치지 않는다)

제출판은 교수님이 읽는 판이라 작업 경과(몇 판에서 바꿨는지, 누가 어느 파일에서 옮겼는지, 저장소
경로)를 뺀다(2026-11-02 사용자 결정). 편집본에는 그대로 둔다 — 다음 세션이 결정의 경위를 읽는 근거다.
부록(설계 검토 · 추적성 자료)도 통째로 뺀다 — 양식 1~4장 밖의 내부 검토 자료이고, 교수님이 물으시면 편집본을
낸다(2026-11-02 사용자 결정). 그 앞 본문은 경위 표현과 부록 참조만 고친다. 편집본의 문구가 바뀌면 아래 assert 가 멈춘다. 멈추면 그 줄을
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
    ("부록 4 필수 검토 3건 해결 표시, 부록 5 설계 결정과 근거, ", ""),
    ("피드백 반영: IntentMapper.load 에 사상표 변경 적용 기준(개요의 \"학습과 판정은 같은 사상표\"와 충돌, 특징 일치 검사는 평가 때만 돌아 운영 중 변경을 잡지 못함), "
     "OperationDashboard.notify 사후조건에서 전달 방식 · 표시 시점을 아키텍처 설계서로(표시 위치는 유지)",
     "IntentMapper.load 에 사상표 변경 적용 기준 추가, OperationDashboard.notify 의 전달 방식 · 표시 시점을 아키텍처 설계서로"),
    ("Model Analyzer · Harness Adapter 개요의 \"계획서 2.3.5 에 없는 컴포넌트\" 정정(계획서 1.1 2.3.5 에 두 컴포넌트가 들어 있음)",
     "Model Analyzer · Harness Adapter 개요 정정(계획서 2.3.5 와 일치)"),
    # 본문 — 요구사항 개정 경위. 클래스 설계서 0절은 docx 에 없는 md 전용 절이라 제출판에서 찾을 수 없다
    ("QUR.SEC.001 1.2 에서 더해진 SWFR.DAT.004", "QUR.SEC.001. SWFR.DAT.004"),
    ("(클래스 설계서 0절 \"스텝 한도를 궤적에 남김\").", "."),
    ("(요구사항 1.3 SFR.MGT.002)", "(SFR.MGT.002)"),
    ("SCR.EXT.001 1.2 에서 SWIR.INT.001 이 종료 사건(종료 상태 포함) 수신을 명시했다.",
     "SCR.EXT.001. SWIR.INT.001 의 종료 사건(종료 상태 포함) 수신도 여기서 구현한다."),
    ("QUR.SEC.001 1.2 의 SWFR.LOG.003", "QUR.SEC.001. SWFR.LOG.003"),
    ("(계획서 IS-01, 2026.10.31 확정)", "(계획서 IS-01)"),
    ("오지 않을 수 있다(docs/17 PoC)", "오지 않을 수 있다"),
    ("요구사항정의서 1.2 · 1.3 은 시스템 요구사항을 늘리지 않았다 — SW 요구사항 3건(SWFR.DAT.004 · QUA.003 · LOG.003)이 기존 SFR 아래에 더해졌고(위 개요에 적음), "
     "1.3 은 SFR.MGT.002 의 비교 기준만 명시했다. 1.2 의 \"사용자 요구사항\" 시트",
     "\"사용자 요구사항\" 시트"),
    # 부록을 빼므로 본문의 부록 참조도 뺀다. 개요의 "따로 둔 이유" 문장은 부록을 가리키는 것뿐이라 통째로 뺀다
    ("(부록 5 결정 4)", ""),
    (" 이 컴포넌트를 따로 둔 이유는 부록 5 결정 1 · 3 이다.", ""),
    ("(부록 5 결정 8)", ""),
    ("(부록 5 결정 5)", ""),
    (" 이 컴포넌트를 따로 둔 이유는 부록 5 결정 1 이다.", ""),
]
# 1.1 ~ 1.5 행은 2026-12-05 제출본 일괄 교체 때 더함. 위 REPLACE 처럼 run 하나 안의 문구를 바꾸면 행이 여러 run 으로
# 쪼개져 있을 때 못 찾으므로, 이 행들은 칸 글 전체를 갈아 끼운다. 다른 문서의 판 번호 · 부록 참조 · 경위를 뺐다
# (인터페이스 · 총괄 제출판과 같은 기준 — 1.0 행의 "클래스 설계서 인용을 1.2 로" 는 1.0 제출판 그대로 둔다).
REV_NEW = {
    "1.1": "유스케이스 명세서 · 클래스 설계서 반영: 첫 운영 모델 설정이 판정 기준 도출(010-06)의 마지막 단계가 됨 — SS_CO_060 관련 유스케이스에 010-06, "
           "1.4절 010-06 구조도 다시 그림(분석 담당자 → SS_CO_060, 060 → 030), SS_CO_060 ※ · 1.1절 비고",
    "1.2": "1장 ※ 상호 의존 목록에 고리 둘을 더함 — Harness Adapter 를 도는 고리와 History Manager 의 자료형 의존(record_* 가 세션 · 판정 객체를 받음). "
           "아키텍처 설계서가 포트로 끊은 것을 이 문서의 목록에도 남김",
    "1.3": "정합성 검토 반영: 1.1절 궤적 분석 구조도를 다시 그림 — 분석 담당자 → SS_CO_060(set_model) 화살표 추가(선이 엇갈리지 않게 상자 자리를 다시 놓음), "
           "2장 ※ 의 계획서 2.3.5 대비 설명을 지금 상태(10개)로 고침",
    "1.4": "교수 피드백 반영(검증셋 · 시험셋 분리): Model Analyzer 가 평가셋을 검증셋(임계값 · 판정 시점 · 모델 선택 · 재학습 비교)과 시험셋(최종 수치)으로 나눠 쓴다 — "
           "SS_CO_040 개요 · 내부 클래스 설명, IModelAnalyzer 에 measure_on_test 추가(인터페이스 클래스 표 · 명세), evaluate 에 subset, "
           "train · compare · curve_for · update · predict_proba 의 설명",
    "1.5": "검토 반영: 대체 종료(HarnessAdapter.force_stop)의 True 는 다음 행동 차단 설정이고 실행 종료가 아님 — ExecutionController.stop 은 대기 표시만 두고 "
           "중단 기록 · 마감은 AgentMonitor.on_end 가 종료 상태로 정함(붙잡기 전에 스스로 끝나면 절감 0). HistoryManager.record_decision 이 판정에 쓴 모델의 판 이름도 기록",
}
# 다 고친 뒤 남아 있으면 안 되는 표기. "1.2 에서" 처럼 요구사항 판을 말하는 표현도 경위다
LEFTOVER = re.compile(r"부록|\(0\.\d|팀본|김세준 md|AGENTS\.md|docs/|0절|편집본|옮김|\d\d/\d\d\)|2026\.10\.31 "
                      r"|\d 1\.[0-9] (에서|의) |요구사항정의서 1\.")  # "설계서 1.2 의" 는 인용이라 걸리면 안 된다


def drop_appendix(root):
    body = root.find("{%s}body" % W)
    kids = list(body)
    text = lambda k: "".join(t.text or "" for t in k.iter("{%s}t" % W))
    start = [i for i, k in enumerate(kids) if text(k).startswith("부록. 설계 검토")]
    assert len(start) == 1, "부록 제목을 찾지 못함"
    # 부록 앞 빈 문단은 둔다 — Word 는 본문이 표로 끝나면 문서가 손상됐다고 본다. sectPr 은 쪽 설정이라 남긴다
    assert kids[-1].tag == "{%s}sectPr" % W
    for k in kids[start[0]:-1]:
        body.remove(k)


def main(version, out=None):
    out = out or OUT % version
    z = zipfile.ZipFile(SRC)
    infos = z.infolist()
    files = {i.filename: z.read(i.filename) for i in infos}
    z.close()
    root = etree.fromstring(files["word/document.xml"])
    # 문서 안 버전은 편집본 값이 그대로 찍힌다 — 파일 이름과 어긋난 판이 나오지 않게 여기서 멈춘다
    d3 = list(root.iter("{%s}tbl" % W))[1].findall("{%s}tr" % W)[2]
    inner = [t.text for t in d3.iter("{%s}t" % W)][-1]
    assert inner == version, "편집본 버전은 %s 인데 %s 로 만들려 함" % (inner, version)
    drop_appendix(root)
    for tr in list(root.iter("{%s}tbl" % W))[0].findall("{%s}tr" % W)[1:]:
        tcs = tr.findall("{%s}tc" % W)
        v = "".join(t.text or "" for t in tcs[1].iter("{%s}t" % W)).strip()
        if v in REV_NEW:
            cts = list(tcs[4].iter("{%s}t" % W))
            cts[0].text = REV_NEW[v]
            for t in cts[1:]:
                t.text = ""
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
