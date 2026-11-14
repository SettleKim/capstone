# -*- coding: utf-8 -*-
"""클래스 설계서 초안(md)을 양식 예시(CBD 가이드 2.1절)와 같은 표 배치의 docx 로 만든다.

사용법:  python docs/AWES-클래스설계서_변환.py
입력:    docs/AWES-클래스설계서.md   (내용의 원본은 이 md 다)
출력:    docs/AWES-클래스설계서.docx
         docs/diagrams/class/*.png       (시퀀스도·클래스도 그림)

내용을 고칠 때는 md 를 고치고 이 스크립트를 다시 돌린다. docx 를 손으로 고치면
다음 생성 때 덮인다. 클래스도의 속성·오퍼레이션은 md 4절 정의에서 채워 그린다 —
md 3절 mermaid 에는 관계만 적는다(정의와 그림이 따로 놀지 않게).

만들기 전에 md 안의 정합성을 대조한다 — 목록↔정의, 시퀀스도 메시지↔오퍼레이션,
시퀀스도 등장↔관련 유스케이스, 클래스도 소속. 어긋나면 ⚠ 로 알리고 그래도 만든다.
0.1 에서 시퀀스도에는 있는데 정의에 없는 오퍼레이션이 9곳 나왔던 것을 막으려는 장치다.

그림은 Mermaid 를 Edge 헤드리스로 렌더링한다 — mermaid.js 를 CDN 에서 받으므로
인터넷이 필요하다. 0절(회의 안건)은 제출 내용이 아니라 docx 에 넣지 않는다.
"""
import html
import io
import os
import re
import shutil
import subprocess
import tempfile
import time

from PIL import Image, ImageChops
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "AWES-클래스설계서.md")
DST = os.path.join(HERE, "AWES-클래스설계서.docx")
IMG = os.path.join(HERE, "diagrams", "class")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

META = {
    "시스템명": "AI 코딩 에이전트 실행 궤적 기반 반복 한도 도달 예측 및 조기 중단 시스템",
    "서브시스템명": "궤적 분석, 실행 감시, 운영 관리",
    "단계명": "설계",
    # 작성일자는 사용자가 10/11 제출 파일(Downloads/AWES-클래스설계서-1.0.docx)에서 10.10 으로 두었다.
    # 1.1(2026.10.31) — 1.0 제출 뒤 확정된 IS-01 · IS-03 과 요구사항 1.2 · 1.3 반영. 작성일자는 개정일로 둔다.
    # 1.3(2026.11.06) — 명세서 인용 출처 정정 2곳(md 0절 "1.2 → 1.3").
    # 1.4(2026.11.06) — 첫 운영 모델 설정을 010-06 에(md 0절 "1.3 → 1.4").
    # 1.5(2026.11.13) — 정합성 검토: 인용 2곳 · 용어(종료 사유 = 마감 사유, 의도 범주별 카운트) 정정(md 0절 "1.4 → 1.5").
    # 1.6(2026.11.13) — 교수 피드백: 검증셋 · 시험셋 분리(md 0절 "1.5 → 1.6").
    # 1.7(2026.11.15) — 인터페이스 설계서 외부 검토 ② 대체 종료 기록 시점 · ③ 판정 모델 판(md 0절 "1.6 → 1.7").
    "작성일자": "2026.11.15",
    "버전": "1.7",
    # 과제 약어(2026-10-09 확정, AGENTS.md 결정 기록). 표지·문서 번호·제출 파일명에 쓴다 —
    # 제출 파일명이 "AWES-클래스설계서-1.0"(계획서 7.1 "프로젝트코드-산출물명-버전")이라 표지도 맞춘다.
    "과제코드": "AWES",
}
HISTORY = [
    # 승인자 · 0.5 작성자 · 1.0 행은 사용자가 10/11 제출 파일(Downloads/AWES-클래스설계서-1.0.docx)을
    # Word 에서 직접 고친 것을 옮겨 왔다 — docx 는 매번 새로 만들어 덮으므로 여기에 없으면 다음 생성 때
    # 사라진다. 승인자는 모든 행에 세 명(제출한 유스케이스 명세서와 같은 방식).
    ("2026.10.09", "0.1", "김세준", "김세준, 임희수, 김찬우", "클래스 설계서 초안 작성"),
    ("2026.10.09", "0.2", "김세준", "김세준, 임희수, 김찬우",
     "검토 반영 — 표 배치를 양식 예시에 맞춤, 유스케이스 명세서·요구사항정의서·프로젝트 계획서와 내용 정합"),
    ("2026.10.09", "0.3", "김세준", "김세준, 임희수, 김찬우",
     "결정 사항 반영 — 조회 유스케이스 2건 분리(시퀀스도·클래스도 각 14장)"),
    ("2026.10.09", "0.4", "김세준", "김세준, 임희수, 김찬우",
     "판정 기준 분석 클래스에 SFR.DEC.002(도전) 처리 비고 추가"),
    ("2026.10.10", "0.5", "김세준, 임희수, 김찬우", "김세준, 임희수, 김찬우",
     "시퀀스도 흐름 검토 반영 — 11장 수정, 학습·평가 분할 순서 정리, 모델 교체(세션별 모델·곡선 고정)·곡선 생성·적용·저장 궤적 조회 오퍼레이션 추가, 기록 항목 보강(스텝 한도·저장소·종료 시각·미개입 비율·중단 실패 원인·평가 측정 조건), 궤적 묶음 단위 처리"),
    ("2026.10.11", "1.0", "김세준, 임희수, 김찬우", "김세준, 임희수, 김찬우", "최종 검토 및 승인"),
    ("2026.10.31", "1.1", "김세준, 임희수, 김찬우", "김세준, 임희수, 김찬우",
     "확정 사항 반영 — 대시보드 Streamlit · 이력 저장 SQLite + JSONL(IS-01 · IS-03), 요구사항 1.2 · 1.3 의 요구사항 ID 를 해당 오퍼레이션에 연결(구조 변경 없음)"),
    ("2026.11.01", "1.2", "김세준, 임희수, 김찬우", "김세준, 임희수, 김찬우",
     "IntentMapper.load 에 사상표 변경 적용 기준 추가 — 특징값이 달라지는 변경은 재학습 모델과 함께 적용, 진행 중 세션은 시작 때 사상표 유지(구조 변경 없음)"),
    ("2026.11.06", "1.3", "김세준, 임희수, 김찬우", "김세준, 임희수, 김찬우",
     "인용 출처 정정 — DecisionEngine.set_model · EvaluationReport 비고가 유스케이스 명세서에 없는 문장을 근거로 들던 것을 실제 근거로 바꿈(구조 · 내용 변경 없음)"),
    ("2026.11.06", "1.4", "김세준, 임희수, 김찬우", "김세준, 임희수, 김찬우",
     "유스케이스 명세서 1.2 반영 — 첫 운영 모델 설정을 판정 기준 도출(SS_UCD_010-06) 시퀀스도 · 클래스도에 추가(curve_for · set_model · load_curve, 새 오퍼레이션 없음)"),
    ("2026.11.13", "1.5", "김세준, 임희수, 김찬우", "김세준, 임희수, 김찬우",
     "정합성 검토 반영 — 유스케이스 인용 2곳 정정(select_samples · Decision.holdout_ratio), 요구사항의 \"종료 사유\"가 마감 사유(close_reason)임을 명시, "
     "FeatureState 비고의 \"도구별 카운트\"를 \"의도 범주별 카운트\"로(구조 · 그림 변경 없음)"),
    ("2026.11.13", "1.6", "김세준, 임희수, 김찬우", "김세준, 임희수, 김찬우",
     "교수 피드백 반영 — 평가셋을 검증셋(임계값 · 판정 시점 · 모델 선택 · 재학습 교체 판단)과 시험셋(최종 수치)으로 나눔: split_by_repo 3분할, "
     "evaluate 에 subset, DecisionCriteriaAnalyzer.measure_on_test 와 ThresholdCurve.measured_on 추가, 시퀀스도 010-04 · 05 · 06 · 07"),
    ("2026.11.15", "1.7", "김세준, 임희수, 김찬우", "김세준, 임희수, 김찬우",
     "인터페이스 설계서 검토 반영 — 대체 종료(force_stop)의 True 를 '다음 행동 차단 설정'으로 정하고 중단 기록 · 마감을 종료 사건(AgentMonitor.on_end) 때로 옮김(MonitorSession.stop_pending, 시퀀스도 020-01 · 03 · 04), "
     "판정에 쓴 모델의 판 이름을 실행 기록에 남김(PredictionModel.version · Decision.model_version · RunRecord.model_version), parse_steps 의 '실행 결과'를 '실행 결과 길이'로(요구사항 SWFR.DAT.001)"),
]
TEAM = [("202315309", "김찬우"), ("202315317", "임희수"), ("202211271", "김세준")]
UC = "SS_UCD_"          # 유스케이스 명세서의 유스케이스 ID 접두어(명세서 표기 그대로)


# ── md 읽기 ──────────────────────────────────────────────
def split_row(line):
    # 칸 안의 `|` 는 md 관례대로 `\|` 로 적는다. 그냥 split("|") 하면 `str \| None` 이
    # 두 칸으로 갈려 타입·기본값·설명이 한 칸씩 밀린다(0.1 docx 에서 실제로 났다).
    cells = re.split(r"(?<!\\)\|", line.strip())
    return [c.strip().replace("\\|", "|") for c in cells[1:-1]]


def md_tables(text):
    """md 표들을 [(머리행, [행...])] 로."""
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("|"):
            cells = split_row(line)
            if cur is None:
                cur = (cells, [])
            elif set("".join(cells)) <= set("-: "):
                continue
            else:
                cur[1].append(cells)
        elif cur is not None:
            out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


def section(md, title_prefix):
    m = re.search(r"^## %s.*?$(.*?)(?=^## |\Z)" % re.escape(title_prefix), md, re.S | re.M)
    return m.group(1) if m else ""


def plain(s):
    return re.sub(r"[`*]", "", s).strip()


def notes_in(text):
    """`※` 로 시작하는 줄만 docx 비고로 내보낸다. `>` 줄은 md 전용 메모다."""
    return [plain(l.strip()[1:]) for l in text.splitlines() if l.strip().startswith("※")]


def head_notes(sec):
    """절 머리(첫 ### 앞)의 ※ 줄 — 그 절 전체에 대한 일탈 사유 같은 것."""
    return notes_in(sec.split("\n### ", 1)[0])


def vis(v):
    v = v.strip()
    return {"+": "public", "-": "private", "#": "protected"}.get(v, v or "public")


def top_split(s):
    """괄호 안의 쉼표는 건드리지 않고 최상위 쉼표로만 나눈다."""
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def expand_uc(s):
    """'010-01·02, 020-01~03' → ['010-01', '010-02', '020-01', '020-02', '020-03']"""
    out = []
    for tok in re.split(r",\s*", s.strip()):
        m = re.match(r"(\d{3})-(.+)$", tok.strip())
        if not m:
            continue
        base, rest = m.groups()
        for part in rest.split("·"):
            part = part.strip()
            if "~" in part:
                a, b = part.split("~")
                out += ["%s-%02d" % (base, i) for i in range(int(a), int(b) + 1)]
            else:
                out.append("%s-%s" % (base, part))
    return out


def uc_text(short_ids):
    # 양식 예시와 유스케이스 명세서가 모두 전체 ID 를 쓴다. md 의 '010-01·02' 약식을
    # 그대로 내보내면 15주차 추적서에 옮길 때 다시 풀어야 한다.
    return ", ".join(UC + x for x in short_ids)


def parse(md):
    s1, s2, s3, s4 = (section(md, k) for k in ("1.", "2.", "3.", "4."))
    cls_list = md_tables(s1)[0][1]

    seqs = []
    for m in re.finditer(r"^### (SS_SD_.+?)$\n(.*?)```mermaid\n(.*?)```", s2, re.S | re.M):
        head, info, code = m.groups()
        ids = re.findall(r"SS_SD_\d{3}-\d{2}", head)
        mm = re.search(r"주요 액터:\s*(.*?)\s*·\s*주요 클래스:\s*(.*)", info)
        seqs.append({"ids": ids, "name": plain(re.sub(r"SS_SD_\d{3}-\d{2}\s*", "", head)),
                     "actors": mm.group(1).strip(),
                     "classes": [c.strip() for c in mm.group(2).split(",") if c.strip()],
                     "code": code})

    rows = {r[0]: r for r in md_tables(s3)[0][1]}
    dcds = []
    for m in re.finditer(r"^### (SS_DCD_\d{3}-\d{2}) .+?$\n```mermaid\n(.*?)```", s3, re.S | re.M):
        did, code = m.groups()
        dcds.append({"id": did, "name": rows[did][1], "uc": rows[did][2], "code": code})

    classes = []
    for m in re.finditer(r"^### (SS_DC_[\d-]+) (\S+)\s*$(.*?)(?=^### |\Z)", s4, re.S | re.M):
        cid, cname, rest = m.groups()
        attrs, ops = [], []
        for head, trs in md_tables(rest):
            idx = {k: i for i, k in enumerate(head)}

            def get(r, k, d=""):
                return r[idx[k]] if k in idx and idx[k] < len(r) else d
            for r in trs:
                if head[0] == "속성":
                    attrs.append({"name": plain(r[0]), "vis": vis(get(r, "가시성", "+")),
                                  "type": plain(get(r, "타입")),
                                  "default": plain(get(r, "기본값")) or "없음",
                                  "desc": plain(get(r, "설명"))})
                else:
                    ops.append({"name": plain(r[0]), "vis": vis(get(r, "가시성", "+")),
                                "params": plain(get(r, "파라미터")),
                                "ret": plain(get(r, "반환")) or "없음",
                                "desc": plain(get(r, "설명"))})
        classes.append({"id": cid, "name": cname, "attrs": attrs, "ops": ops,
                        "notes": notes_in(rest)})
    return cls_list, head_notes(s2), seqs, head_notes(s3), dcds, classes


# ── 정합성 대조 ──────────────────────────────────────────
def participants(code):
    return {m.group(2): m.group(3).strip() for m in
            re.finditer(r"^\s*(participant|actor)\s+(\w+)\s+as\s+(.+?)\s*$", code, re.M)}


def dcd_members(code):
    own = re.findall(r"^\s*class (\w+)\s*$", code, re.M)
    ext = re.findall(r"^\s*class (\w+):::ext\s*$", code, re.M)
    return own, ext


def check(cls_list, seqs, dcds, classes):
    warn = []
    byname = {c["name"]: c for c in classes}
    listed = {r[1]: set(expand_uc(r[3])) for r in cls_list}

    if [(r[0], r[1]) for r in cls_list] != [(c["id"], c["name"]) for c in classes]:
        warn.append("1절 목록과 4절 정의의 ID·이름·순서가 다르다")

    required, optional = {n: set() for n in byname}, {n: set() for n in byname}
    for s in seqs:
        sid = " · ".join(s["ids"])
        ucs = {i.replace("SS_SD_", "") for i in s["ids"]}
        alias = participants(s["code"])
        for n in alias.values():
            if n in byname and n not in s["classes"]:
                warn.append("%s: %s 이(가) 그림에 있는데 주요 클래스에 없다" % (sid, n))
        for n in s["classes"]:
            if n not in byname:
                warn.append("%s: 주요 클래스 %s 이(가) 4절에 없다" % (sid, n))
                continue
            (required if len(ucs) == 1 else optional)[n] |= ucs
        for line in s["code"].splitlines():
            m = re.match(r"\s*(\w+)\s*->>\s*(\w+)\s*:\s*([A-Za-z_]\w*)\((.*)\)", line)
            if not m or alias.get(m.group(2)) not in byname:
                continue
            target, op, args = byname[alias[m.group(2)]], m.group(3), m.group(4)
            hit = [o for o in target["ops"] if o["name"] == op]
            if not hit:
                warn.append("%s: %s.%s 이(가) 4절 정의에 없다" % (sid, target["name"], op))
                continue
            got = len(top_split(args.replace("<br/>", " ")))
            need = len(top_split(hit[0]["params"]))
            opt = sum("=" in p for p in top_split(hit[0]["params"]))
            if not need - opt <= got <= need:
                warn.append("%s: %s.%s 인자 %d개 — 정의는 %d개" % (sid, target["name"], op, got, need))

    for n in byname:
        if not required[n] | optional[n]:
            warn.append("%s 이(가) 어느 시퀀스도에도 없다" % n)
            continue
        got = listed.get(n, set())
        if not required[n] <= got or not got <= required[n] | optional[n] \
                or (optional[n] and not got & optional[n]):
            warn.append("%s: 목록의 관련 유스케이스 %s ↔ 시퀀스도에서 나온 것 %s"
                        % (n, sorted(got), sorted(required[n] | optional[n])))

    # 클래스도는 유스케이스별이다. 양식의 작성 방법대로 "시퀀스도에서 도출된 클래스를 연관관계로
    # 묶는다" — 그래서 같은 유스케이스 시퀀스도의 주요 클래스가 그 장에 모두 있어야 한다.
    # 속성·오퍼레이션을 펼치는 장(own)은 클래스마다 정확히 한 장이다.
    owner = {}
    for d in dcds:
        own, ext = dcd_members(d["code"])
        ucs = set(expand_uc(d["uc"]))
        for n in own + ext:
            if n not in byname:
                warn.append("%s: %s 이(가) 4절에 없다" % (d["id"], n))
            elif not listed.get(n, set()) & ucs:
                warn.append("%s: %s 의 관련 유스케이스(1절)에 이 유스케이스가 없다" % (d["id"], n))
        for n in own:
            if n in owner:
                warn.append("%s 이(가) %s 와 %s 두 장에서 펼쳐져 있다" % (n, owner[n], d["id"]))
            owner[n] = d["id"]
        same = [s for s in seqs if {i.replace("SS_SD_", "") for i in s["ids"]} == ucs]
        if not same:
            warn.append("%s: 같은 유스케이스의 시퀀스도가 없다" % d["id"])
        for s in same:
            miss = [n for n in s["classes"] if n not in own + ext]
            if miss:
                warn.append("%s: 시퀀스도 주요 클래스 %s 이(가) 클래스도에 없다" % (d["id"], ", ".join(miss)))
    for n in byname:
        if n not in owner:
            warn.append("%s 의 속성·오퍼레이션을 펼친 클래스도가 없다" % n)

    # 4절 표 안 — 0.1 에서 정의 없이 쓴 타입 7개, 빈 설명 9칸, 타입 없는 파라미터가 나왔다
    # Iterable 은 typing 의 것 — 궤적 2GB 를 전량 메모리에 올리지 않으려고 trajs 를 반복 가능 객체로
    # 받는다(SS_UCD_010-01 구현 시 고려 사항). 우리 클래스가 아니라 4절에 정의가 없다.
    known = set(byname) | {"DataFrame", "Series", "Iterable", "None", "True", "False"}
    for c in classes:
        cells = [a["type"] for a in c["attrs"]] + [o["params"] for o in c["ops"]] + [o["ret"] for o in c["ops"]]
        for name in sorted({t for cell in cells for t in re.findall(r"\b[A-Z][A-Za-z]+\b", cell)} - known):
            warn.append("%s: 타입 %s 이(가) 4절에 정의돼 있지 않다" % (c["name"], name))
        for a in c["attrs"]:
            if not a["desc"]:
                warn.append("%s.%s: 설명이 비었다" % (c["name"], a["name"]))
        for o in c["ops"]:
            if not o["desc"]:
                warn.append("%s.%s(): 설명이 비었다" % (c["name"], o["name"]))
            for p in top_split(o["params"]):
                if ":" not in p:
                    warn.append("%s.%s(): 파라미터 %s 에 타입이 없다" % (c["name"], o["name"], p))
    return warn


# ── 그림 ────────────────────────────────────────────────
HTML = """<!doctype html><meta charset="utf-8">
<style>body{margin:0;padding:24px;background:#fff;font-family:'Malgun Gothic',sans-serif}</style>
<pre class="mermaid">%s</pre>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
<script>mermaid.initialize({startOnLoad:true,theme:'neutral',
 themeVariables:{fontFamily:'Malgun Gothic',fontSize:'15px'},
 sequence:{useMaxWidth:false,mirrorActors:false,actorMargin:20,width:90,boxMargin:6,
           messageMargin:26,noteMargin:6,diagramMarginX:8,diagramMarginY:8},
 class:{useMaxWidth:false,hideEmptyMembersBox:true}});</script>"""
SYM = {"public": "+", "private": "-", "protected": "#"}


def seq_code(code):
    """그림에서만 긴 클래스 이름을 두 줄로 나눈다(DecisionEngine → Decision / Engine).

    생명선 상자 폭이 이름 길이로 정해져서, 8개가 늘어서면 그림이 36cm 가 되고 쪽 너비에
    맞추면 글자가 5pt 로 줄었다(10/09). md 의 이름은 그대로 둔다 — 대조는 md 이름으로 한다.
    """
    def split(m):
        name = m.group(3)
        if len(name) < 12 or "<br/>" in name:
            return m.group(0)
        caps = [i for i, ch in enumerate(name) if ch.isupper() and i]
        if not caps:
            return m.group(0)
        cut = min(caps, key=lambda i: abs(i - len(name) / 2))
        return "%s %s as %s<br/>%s" % (m.group(1), m.group(2), name[:cut], name[cut:])
    return re.sub(r"^(\s*participant)\s+(\w+)\s+as\s+([A-Za-z]+)\s*$", split, code, flags=re.M)


def class_code(code, byname, kinds):
    """md 3절의 관계도에 4절 정의의 속성·오퍼레이션을 채운다.

    기본값은 그리지 않는다 — Mermaid 는 `)` 로 끝나는 줄을 오퍼레이션으로 보고 아래 칸으로
    옮겨서(0.1 에서 `window: int(기본 40)` 이 그렇게 됐다) 표기가 깨지고, 그림도 넓어진다.
    기본값은 4절 표에 있다. 파라미터도 이름만 그린다(타입까지 그리면 상자가 두 배로 넓어진다).
    """
    out = []
    for line in code.strip("\n").splitlines():
        m = re.match(r"\s*class (\w+)\s*$", line)
        if not m:
            out.append(line)
            continue
        c = byname[m.group(1)]
        body = ["<<interface>>"] if kinds.get(c["name"]) == "인터페이스" else []
        body += ["%s%s: %s" % (SYM[a["vis"]], a["name"], a["type"]) for a in c["attrs"]]
        for o in c["ops"]:
            names = ", ".join(re.split(r"[:=]", p)[0].strip() for p in top_split(o["params"]))
            ret = "" if o["ret"] == "없음" else " " + o["ret"]
            body.append("%s%s(%s)%s" % (SYM[o["vis"]], o["name"], names, ret))
        out.append("  class %s {" % c["name"])
        out += ["    " + b for b in body]
        out.append("  }")
    out.append("  classDef ext fill:#f6f6f6,stroke:#999,stroke-dasharray:4 3,color:#555")
    return "\n".join(out)


def remove_tree(path, seconds=30):
    """Edge 임시 프로필을 지운다. 지워질 때까지 다시 시도한다.

    스크린샷을 쓴 뒤에도 Edge 자식 프로세스가 프로필을 몇 초 더 쥐고 있어서, 한 번에
    지우려 하면 실패한다. 처음에는 TemporaryDirectory(ignore_cleanup_errors=True) 로
    실패를 무시했는데, 그러면 렌더링 한 번에 23MB 씩 남아 10/09 하루에 1.3GB 가 쌓였다.
    """
    t0 = time.time()
    while True:
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            if time.time() - t0 > seconds:
                print("  ⚠ 임시 폴더를 못 지웠다(직접 지워도 된다):", path)
                return
            time.sleep(1)


def render(code, name):
    os.makedirs(IMG, exist_ok=True)
    out = os.path.join(IMG, name + ".png")
    if os.path.exists(out):
        os.remove(out)
    # 임시 폴더는 LOCALAPPDATA\Temp 아래에 둔다. 이 PC 의 Python 은 기본 임시 폴더가
    # 백신(ESTsoft) 폴더로 잡히는 때가 있다.
    base = os.path.join(os.environ.get("LOCALAPPDATA", HERE), "Temp")
    td = tempfile.mkdtemp(dir=base, prefix="class_render_")
    try:
        page = os.path.join(td, "d.html")
        # <<interface>> 같은 꺾쇠가 HTML 태그로 먹히지 않게 이스케이프한다
        io.open(page, "w", encoding="utf-8").write(HTML % html.escape(code, quote=False))
        # 프로필을 따로 준다 — 다른 Edge 가 기본 프로필을 잡고 있으면 스크린샷 없이 끝난다.
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--no-first-run", "--no-default-browser-check",
                        "--user-data-dir=" + os.path.join(td, "prof"),
                        "--window-size=2400,3200", "--force-device-scale-factor=2",
                        "--virtual-time-budget=15000", "--screenshot=" + out,
                        "file:///" + page.replace("\\", "/")], capture_output=True)
        # msedge.exe 는 실행을 자식 프로세스에 넘기고 바로(0.1초) 끝난다. 스크린샷은 몇 초 뒤에
        # 생기므로 파일이 생기고 크기가 멈출 때까지 기다린다. 기다리지 않으면 매번 '못 만들었다'가
        # 난다(10/09 Edge 154.0.4258.62 에서 확인 — 그 전에는 실행이 끝날 때까지 붙잡고 있었다).
        t0, size = time.time(), -1
        while time.time() - t0 < 90:
            if os.path.exists(out) and os.path.getsize(out) == size and size > 0:
                break
            size = os.path.getsize(out) if os.path.exists(out) else -1
            time.sleep(0.5)
    finally:
        remove_tree(td)
    if not os.path.exists(out):
        raise SystemExit("그림을 못 만들었다(Edge): " + name)
    im = Image.open(out).convert("RGB")
    bbox = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
    if not bbox or (bbox[2] - bbox[0]) < 300:
        raise SystemExit("그림이 비었거나 문법 오류다(렌더링 실패): " + name)
    pad = 24
    im.crop((max(0, bbox[0] - pad), max(0, bbox[1] - pad),
             min(im.width, bbox[2] + pad), min(im.height, bbox[3] + pad))).save(out)
    return out


# ── docx ────────────────────────────────────────────────
FONT = "맑은 고딕"
GRAY = "D9D9D9"          # 팀 유스케이스 명세서 완성본의 머리 칸 색
CENTER = WD_ALIGN_PARAGRAPH.CENTER
# 표 안 그림의 최대 크기(cm). 높이는 A4 세로에서 정보 행 3개와, 절 첫 표일 때 붙는 제목·비고
# 자리를 뺀 값이다 — 21 로 두었더니 "2. 시퀀스도" 제목만 한 쪽에 남고 표가 다음 쪽으로 갔다.
FIG_W, FIG_H = 16.0, 20.0


def set_font(run, size=None, bold=None, color=None, italic=None):
    run.font.name = FONT
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def shade(cell, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    cell._element.get_or_add_tcPr().append(shd)


def put(cell, text, head=False, fill=None, align=None, size=9, bold=None):
    """head=True 는 양식의 항목명 칸 — 가운데 정렬·굵게·회색."""
    cell.text = ""
    for i, line in enumerate(str(text).split("\n")):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.alignment = CENTER if head else align
        set_font(p.add_run(line), size=size, bold=head if bold is None else bold)
    if head or fill:
        shade(cell, fill or GRAY)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def new_table(doc, nrows, widths):
    t = doc.add_table(rows=nrows, cols=len(widths))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for col, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        col.set(qn("w:w"), str(int(w * 567)))
    for row in t.rows:
        for j, w in enumerate(widths):
            row.cells[j].width = Cm(w)
    return t


def keep_together(t, last_keeps=False):
    # 표가 쪽 경계에서 갈라지지 않게 한다. 0.1 은 시퀀스도 정보 표와 그림이 다른 쪽으로
    # 떨어지고, 클래스 정의 표의 마지막 행만 다음 쪽으로 넘어가는 곳이 있었다.
    rows = t.rows
    for i, row in enumerate(rows):
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        if i < len(rows) - 1 or last_keeps:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True


def picture_in(cell, path):
    w, h = Image.open(path).size
    nat_w, nat_h = w / 2 / 37.8, h / 2 / 37.8          # 2배 렌더 → CSS px → cm
    scale = min(1.0, FIG_W / nat_w, FIG_H / nat_h)
    p = cell.paragraphs[0]
    p.alignment = CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.add_run().add_picture(path, width=Cm(nat_w * scale))
    return scale


def heading(doc, text, size=13, before=14):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    set_font(p.add_run(text), size=size, bold=True)
    return p


def para(doc, text, size=9, italic=False, color=None, keep=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = keep
    set_font(p.add_run(text), size=size, color=color, italic=italic)
    return p


def gap(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    set_font(p.add_run(""), size=6)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def fit_scale(path):
    w, h = Image.open(path).size
    return min(1.0, FIG_W / (w / 2 / 37.8), FIG_H / (h / 2 / 37.8))


def class_png(code, name):
    """LR·TB 를 둘 다 그려 보고 쪽에 넣었을 때 글자가 더 큰 쪽을 쓴다.

    어느 쪽이 나은지는 클래스 수·관계 모양에 따라 갈려서(가로로 줄 서면 넓어지고, 세로로
    쌓으면 길어진다) 손으로 고르면 고칠 때마다 다시 봐야 한다.
    """
    if not re.search(r"^\s*direction \w+", code, re.M):
        code = code.replace("classDiagram", "classDiagram\n  direction LR", 1)
    tried = []
    for d in ("LR", "TB"):
        variant = re.sub(r"^\s*direction \w+", "  direction " + d, code, count=1, flags=re.M)
        path = render(variant, "%s__%s" % (name, d))
        tried.append((fit_scale(path), path))
    best = max(tried)[1]
    final = os.path.join(IMG, name + ".png")
    os.replace(best, final)
    for _, p in tried:
        if os.path.exists(p):
            os.remove(p)
    return final


def info_table(doc, pairs_top, uc, pairs_mid, png):
    """시퀀스도·클래스도 공용 — 양식 예시의 4열 표. 그림은 표 마지막 행 안에 넣는다.

    예시(hwp)가 그렇게 생겼고, 그림이 표 안에 있어야 정보 표와 그림이 한 덩어리로 움직인다.
    """
    nrows = 2 + (1 if pairs_mid else 0) + 1
    # 항목명 칸은 "관련 유스케이스 ID"·"주요 객체(또는 클래스)" 가 한 줄에 들어가는 폭
    t = new_table(doc, nrows, [3.4, 4.1, 3.8, 5.2])
    (k1, v1), (k2, v2) = pairs_top
    put(t.cell(0, 0), k1, head=True)
    put(t.cell(0, 1), v1)
    put(t.cell(0, 2), k2, head=True)
    put(t.cell(0, 3), v2)
    put(t.cell(1, 0), "관련 유스케이스 ID", head=True)
    put(t.cell(1, 1).merge(t.cell(1, 3)), uc)
    r = 2
    if pairs_mid:
        (k3, v3), (k4, v4) = pairs_mid
        put(t.cell(2, 0), k3, head=True)
        put(t.cell(2, 1), v3)
        put(t.cell(2, 2), k4, head=True)
        put(t.cell(2, 3), v4)
        r = 3
    fig = t.cell(r, 0).merge(t.cell(r, 3))
    scale = picture_in(fig, png)
    keep_together(t)
    return scale


def build():
    md = io.open(SRC, encoding="utf-8").read()
    cls_list, seq_notes, seqs, dcd_notes, dcds, classes = parse(md)
    byname = {c["name"]: c for c in classes}
    kinds = {r[1]: r[2] for r in cls_list}

    warn = check(cls_list, seqs, dcds, classes)
    for w in warn:
        print("  ⚠", w)
    print("정합성: %s" % ("이상 없음" if not warn else "%d건 — 위 ⚠ 확인" % len(warn)))

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    style = doc.styles["Normal"]
    style.font.name = FONT
    style.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    style.font.size = Pt(10)

    # 표지 — 팀 완성본(유스케이스 명세서)과 같은 구성
    for _ in range(7):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = CENTER
    set_font(p.add_run("클래스 설계서"), size=30, bold=True)
    p = doc.add_paragraph()
    p.alignment = CENTER
    set_font(p.add_run(META["시스템명"]), size=12, color=(0x55, 0x5E, 0x6B))
    p = doc.add_paragraph()
    p.alignment = CENTER
    set_font(p.add_run("%s-클래스설계서-%s" % (META["과제코드"], META["버전"])),
             size=10, color=(0x55, 0x5E, 0x6B))
    for _ in range(7):
        doc.add_paragraph()
    for sid, name in TEAM:
        p = doc.add_paragraph()
        p.alignment = CENTER
        set_font(p.add_run("%s  %s" % (sid, name)), size=12)
    page_break(doc)

    # 제·개정 이력 — 예시처럼 빈 행을 두어 다음 개정을 적을 자리를 남긴다
    heading(doc, "▣ 제·개정 이력", before=0)
    hist = [list(h) for h in HISTORY] + [[""] * 5] * max(0, 3 - len(HISTORY))
    t = new_table(doc, 1 + len(hist), [2.6, 1.6, 2.4, 2.4, 7.5])
    for j, k in enumerate(["날짜", "버전", "작성자", "승인자", "내용"]):
        put(t.cell(0, j), k, head=True)
    for i, h in enumerate(hist, 1):
        for j, v in enumerate(h):
            put(t.cell(i, j), v, align=CENTER if j < 4 else None)
    page_break(doc)

    # D1 머리 표 — 예시는 3행 7열(단계명·작성일자·버전이 각각 칸). 0.1 은 셋을 한 칸에
    # 몰아 써서 예시와 달랐다. 팀 유스케이스 완성본도 이 배치이고 머리 칸이 흰색이다.
    t = new_table(doc, 3, [1.2, 1.8, 5.0, 2.4, 2.6, 1.4, 2.1])
    put(t.cell(0, 0), "D1", align=CENTER, bold=True, size=12)
    put(t.cell(0, 1).merge(t.cell(0, 6)), "클래스 설계서", align=CENTER, bold=True, size=14)
    t.rows[0].height = Cm(1.3)
    put(t.cell(1, 0).merge(t.cell(1, 1)), "시스템명", align=CENTER)
    put(t.cell(1, 2), META["시스템명"], align=CENTER)
    put(t.cell(1, 3), "서브시스템명", align=CENTER)
    put(t.cell(1, 4).merge(t.cell(1, 6)), META["서브시스템명"], align=CENTER)
    put(t.cell(2, 0).merge(t.cell(2, 1)), "단계명", align=CENTER)
    put(t.cell(2, 2), META["단계명"], align=CENTER)
    put(t.cell(2, 3), "작성일자", align=CENTER)
    put(t.cell(2, 4), META["작성일자"], align=CENTER)
    put(t.cell(2, 5), "버전", align=CENTER)
    put(t.cell(2, 6), META["버전"], align=CENTER)

    # 1. 설계 클래스 목록
    heading(doc, "1. 설계 클래스 목록")
    t = new_table(doc, 1 + len(cls_list), [3.2, 4.3, 9.0])
    for j, k in enumerate(["설계 클래스 ID", "설계 클래스명", "관련 유스케이스 ID"]):
        put(t.cell(0, j), k, head=True)
    for i, r in enumerate(cls_list, 1):
        put(t.cell(i, 0), r[0])
        put(t.cell(i, 1), r[1])
        put(t.cell(i, 2), uc_text(expand_uc(r[3])))
    # 두 쪽에 걸치는 표라 행이 쪽 경계에서 갈리지 않게 하고 머리 행을 다음 쪽에도 반복한다
    for k, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if k == 0:
            trPr.append(OxmlElement("w:tblHeader"))

    scales, produced = [], set()
    # 2. 시퀀스도
    page_break(doc)
    heading(doc, "2. 시퀀스도", before=0)
    for n in seq_notes:
        para(doc, "※ " + n, italic=True, color=(0x55, 0x5E, 0x6B), keep=True)
    for i, s in enumerate(seqs):
        if i:
            gap(doc)
        ucs = [x.replace("SS_SD_", "") for x in s["ids"]]
        name = s["ids"][0]
        print("  그림:", name)
        png = render(seq_code(s["code"]), name)
        produced.add(os.path.basename(png))
        sc = info_table(doc, [("시퀀스도 ID", "\n".join(s["ids"])), ("시퀀스도명", s["name"])],
                        uc_text(ucs),
                        [("주요 액터", s["actors"]), ("주요 객체(또는 클래스)", ", ".join(s["classes"]))],
                        png)
        scales.append((name, sc))

    # 3. 설계 클래스도
    page_break(doc)
    heading(doc, "3. 설계 클래스도", before=0)
    for n in dcd_notes:
        para(doc, "※ " + n, italic=True, color=(0x55, 0x5E, 0x6B), keep=True)
    for i, d in enumerate(dcds):
        if i:
            gap(doc)
        print("  그림:", d["id"])
        png = class_png(class_code(d["code"], byname, kinds), d["id"])
        produced.add(os.path.basename(png))
        sc = info_table(doc, [("설계 클래스도 ID", d["id"]), ("설계 클래스도명", d["name"])],
                        uc_text(expand_uc(d["uc"])), None, png)
        scales.append((d["id"], sc))

    # 4. 설계 클래스 정의 — 예시는 클래스마다 표 하나(6열 격자: 첫 행에 클래스 ID·클래스명,
    # 타입·파라미터 칸은 두 열 병합). 0.1 은 표 세 개로 나뉘어 쪽 경계에서 행이 떨어졌다.
    page_break(doc)
    heading(doc, "4. 설계 클래스 정의", before=0)
    widths = [3.0, 1.5, 1.5, 2.0, 3.0, 5.5]   # 반환타입 칸은 PredictionModel 이 한 줄에 드는 폭
    for i, c in enumerate(classes):
        if i:
            gap(doc)
        attrs = c["attrs"] or [{"name": "없음", "vis": "", "type": "", "default": "", "desc": ""}]
        ops = c["ops"] or [{"name": "없음", "vis": "", "params": "", "ret": "", "desc": ""}]
        t = new_table(doc, 1 + 2 + len(attrs) + 2 + len(ops), widths)
        put(t.cell(0, 0), "클래스 ID", head=True)
        put(t.cell(0, 1).merge(t.cell(0, 2)), c["id"])
        put(t.cell(0, 3), "클래스명", head=True)
        put(t.cell(0, 4).merge(t.cell(0, 5)), c["name"])
        r = 1
        for title, cols, items in (
                ("속성", ["속성명", "가시성", "타입", "기본값", "설명"],
                 [[a["name"], a["vis"], a["type"], a["default"], a["desc"]] for a in attrs]),
                ("오퍼레이션", ["오퍼레이션명", "가시성", "파라미터", "반환타입", "설명"],
                 [[o["name"], o["vis"],
                   # 예시처럼 파라미터는 한 줄에 하나씩 적는다
                   "\n".join(top_split(o["params"])) or ("없음" if o["name"] != "없음" else ""),
                   o["ret"], o["desc"]] for o in ops])):
            put(t.cell(r, 0).merge(t.cell(r, 5)), title, head=True)
            t.cell(r, 0).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
            r += 1
            for row_vals in [cols] + items:
                head = row_vals is cols
                put(t.cell(r, 0), row_vals[0], head=head)
                put(t.cell(r, 1), row_vals[1], head=head, align=CENTER)
                put(t.cell(r, 2).merge(t.cell(r, 3)), row_vals[2], head=head)
                put(t.cell(r, 4), row_vals[3], head=head)
                put(t.cell(r, 5), row_vals[4], head=head)
                r += 1
        keep_together(t, last_keeps=bool(c["notes"]))
        for k, n in enumerate(c["notes"]):
            para(doc, "※ " + n, size=8.5, color=(0x55, 0x5E, 0x6B), keep=k < len(c["notes"]) - 1)

    doc.save(DST)
    print("→ %s  (클래스 %d · 시퀀스도 %d · 클래스도 %d)" % (DST, len(classes), len(seqs), len(dcds)))
    # 이번에 만들지 않은 옛 그림은 지운다 — 이 폴더는 이 스크립트의 출력 전용이고, 남겨 두면
    # 장 구성이 바뀐 뒤(0.1 의 SS_DCD_000 등) 어느 그림이 현행인지 헷갈린다.
    for f in sorted(os.listdir(IMG)):
        if f.startswith("SS_") and f.endswith(".png") and f not in produced:
            os.remove(os.path.join(IMG, f))
            print("  옛 그림 지움:", f)
    # 그림을 쪽 너비에 맞추며 줄인 비율. 글자 크기는 11.25pt × 비율 — 7pt 아래면 읽기 어렵다.
    for name, sc in scales:
        pt = 11.25 * sc
        print("  %-14s 축소 %3.0f%%  글자 약 %.1fpt%s" % (name, sc * 100, pt, "  ← 작음" if pt < 7 else ""))


if __name__ == "__main__":
    build()
