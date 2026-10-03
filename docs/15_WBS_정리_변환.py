# -*- coding: utf-8 -*-
"""팀원이 만든 WBS 엑셀(ADMS-WBS-1.0.xlsx)을 읽을 수 있는 마크다운으로 바꾼다.

엑셀은 99개 세부 작업이 한 시트에 늘어서 있어 훑기가 어렵다. 단계별로 접어
보여 주고, 가중치 합·담당자 분포·빈칸 같은 정합성 점검을 같이 찍는다.

사용법:  python docs/15_WBS_정리_변환.py [엑셀경로]
         기본 경로는 Downloads 의 ADMS-WBS-1.0.xlsx
출력:    docs/15_WBS_정리.md

엑셀이 갱신되면 이 스크립트를 다시 돌린다. 마크다운을 직접 고치지 않는다 —
원본은 엑셀이고, 손으로 고치면 다음 갱신 때 조용히 덮인다.
"""
import datetime
import io
import os
import sys
from collections import Counter, OrderedDict

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expandvars(
    r"%USERPROFILE%\Downloads\ADMS-WBS-1.0.xlsx")
DST = os.path.join(HERE, "15_WBS_정리.md")

# 엑셀 열 순서. 바뀌면 여기만 고친다.
C_ID, C_TASK, C_OUT, C_BEG, C_END, C_W = 0, 1, 2, 3, 4, 5
C_OWNER, C_PREV, C_DONE = 11, 12, 13


def ymd(v):
    return v.strftime("%Y.%m.%d") if isinstance(v, datetime.datetime) else (
        "" if v is None else str(v))


def md(v):
    return v.strftime("%m.%d") if isinstance(v, datetime.datetime) else ""


def esc(s):
    return str(s or "").replace("|", "\\|").replace("\n", " ").strip()


def main():
    if not os.path.exists(SRC):
        raise SystemExit("엑셀을 못 찾았다: %s" % SRC)
    wb = openpyxl.load_workbook(SRC, data_only=True)
    ws = wb["WBS"]

    meta = {}
    for r in ws.iter_rows(min_row=1, max_row=7, values_only=True):
        if r[0] and str(r[0]).strip():
            meta.setdefault("head", []).append(str(r[0]).strip())
        if r[0] == "계획 기준일":
            meta["기준일"] = ymd(r[1])
            meta["작업수"] = r[3]

    rows = [r for r in ws.iter_rows(min_row=9, values_only=True)
            if r[C_ID] not in (None, "")]
    lvl = lambda r: str(r[C_ID]).count(".")
    L1 = [r for r in rows if lvl(r) == 0 and str(r[C_ID]) != "0"]
    L2 = [r for r in rows if lvl(r) == 1]
    L3 = [r for r in rows if lvl(r) == 2]

    # 하위를 상위 아래로 묶는다
    kids = OrderedDict()
    for r in L2 + L3:
        parent = str(r[C_ID]).rsplit(".", 1)[0]
        kids.setdefault(parent, []).append(r)

    o = []
    o.append("# WBS 정리 — %s" % (meta["head"][0] if meta.get("head") else "프로젝트"))
    o.append("")
    o.append("> 팀원이 만든 `ADMS-WBS-1.0.xlsx` 를 읽기 쉽게 옮긴 것이다. "
             "**원본은 엑셀이고 이 파일은 생성물이다** — 고칠 것이 있으면 엑셀을 고치고 "
             "`python docs/15_WBS_정리_변환.py` 를 다시 돌린다.")
    o.append("")
    o.append("| | |")
    o.append("|---|---|")
    o.append("| 계획 기준일 | %s |" % meta.get("기준일", "-"))
    o.append("| 전체 기간 | %s ~ %s |" % (ymd(rows[0][C_BEG]), ymd(rows[0][C_END])))
    o.append("| 구성 | 단계 %d · 중분류 %d · 세부작업 %d |" % (len(L1), len(L2), len(L3)))
    o.append("")

    # ── 정합성 점검 ──
    o.append("## 정합성 점검")
    o.append("")
    o.append("| 항목 | 결과 |")
    o.append("|---|---|")
    for name, grp in (("단계 8개", L1), ("중분류", L2), ("세부작업", L3)):
        s = sum(r[C_W] or 0 for r in grp)
        o.append("| 가중치 합 · %s | %.6f %s |" % (name, s, "✅" if abs(s - 1) < 1e-9 else "⚠"))
    for idx, name in ((C_OUT, "산출물"), (C_OWNER, "담당자"), (C_DONE, "완료 기준"), (C_PREV, "선행 WBS")):
        n = sum(1 for r in L3 if r[idx] in (None, ""))
        mark = "✅" if n == 0 else ("—" if idx == C_PREV else "⚠")
        o.append("| 빈칸 · %s | %d / %d %s |" % (name, n, len(L3), mark))
    o.append("")
    o.append("선행 WBS 빈칸은 각 묶음의 첫 작업이라 정상이다.")
    o.append("")

    # ── 담당자 ──
    o.append("## 담당자 배분 (세부작업 %d건)" % len(L3))
    o.append("")
    o.append("| 담당자 | 건수 | 비중 | 가중치 합 |")
    o.append("|---|---:|---:|---:|")
    cnt = Counter(esc(r[C_OWNER]) or "(없음)" for r in L3)
    wsum = {}
    for r in L3:
        wsum[esc(r[C_OWNER]) or "(없음)"] = wsum.get(esc(r[C_OWNER]) or "(없음)", 0) + (r[C_W] or 0)
    for who, n in cnt.most_common():
        o.append("| %s | %d | %.0f%% | %.1f%% |" % (who, n, 100 * n / len(L3), 100 * wsum[who]))
    o.append("")

    # ── 단계 요약 ──
    o.append("## 단계 요약")
    o.append("")
    o.append("| ID | 단계 | 기간 | 가중치 | 세부작업 |")
    o.append("|---|---|---|---:|---:|")
    for r in L1:
        n = sum(1 for x in L3 if str(x[C_ID]).startswith(str(r[C_ID]) + "."))
        o.append("| %s | **%s** | %s ~ %s | %.0f%% | %d |"
                 % (r[C_ID], esc(r[C_TASK]), md(r[C_BEG]), md(r[C_END]), 100 * (r[C_W] or 0), n))
    o.append("")

    # ── 단계별 상세 ──
    o.append("## 단계별 상세")
    for r1 in L1:
        o.append("")
        o.append("### %s. %s  ·  %s ~ %s  ·  가중치 %.0f%%"
                 % (r1[C_ID], esc(r1[C_TASK]), ymd(r1[C_BEG]), ymd(r1[C_END]), 100 * (r1[C_W] or 0)))
        for r2 in kids.get(str(r1[C_ID]), []):
            o.append("")
            o.append("**%s %s** — %s ~ %s" % (r2[C_ID], esc(r2[C_TASK]), md(r2[C_BEG]), md(r2[C_END])))
            o.append("")
            o.append("| ID | 세부 작업 | 산출물 | 기간 | 담당 | 완료 기준 |")
            o.append("|---|---|---|---|---|---|")
            for r3 in kids.get(str(r2[C_ID]), []):
                o.append("| %s | %s | %s | %s~%s | %s | %s |"
                         % (r3[C_ID], esc(r3[C_TASK]), esc(r3[C_OUT]),
                            md(r3[C_BEG]), md(r3[C_END]), esc(r3[C_OWNER]), esc(r3[C_DONE])))
    o.append("")

    # ── 기준 시트 ──
    if "일정 및 작성기준" in wb.sheetnames:
        s2 = wb["일정 및 작성기준"]
        o.append("## 릴리즈 일정")
        o.append("")
        o.append("| 구분 | 계획서 | WBS 제안일 | 완료 범위 | 관련 WBS |")
        o.append("|---|---|---|---|---|")
        for r in s2.iter_rows(values_only=True):
            if r[0] and str(r[0]).strip().endswith(("Release", "인도")):
                o.append("| %s | %s | %s | %s | %s |"
                         % (esc(r[0]), esc(r[1]), ymd(r[2]) or esc(r[2]), esc(r[3]), esc(r[4])))
        o.append("")
        o.append("## 작성 기준 (엑셀 2번 시트)")
        o.append("")
        hit = False
        for r in s2.iter_rows(values_only=True):
            if r[0] == "항목" and r[1] == "설명":
                hit = True
                continue
            if hit and r[0] and r[1]:
                o.append("- **%s** — %s" % (esc(r[0]), esc(r[1])))
        o.append("")

    o.append("---")
    o.append("")
    o.append("생성 %s · 원본 `%s`"
             % (datetime.date.today().strftime("%Y-%m-%d"), os.path.basename(SRC)))
    io.open(DST, "w", encoding="utf-8").write("\n".join(o) + "\n")
    print("→ %s  (%d줄)" % (DST, len(o)))


if __name__ == "__main__":
    main()
