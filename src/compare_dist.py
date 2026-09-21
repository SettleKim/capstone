# -*- coding: utf-8 -*-
"""수집한 상용 에이전트 실행과 학습 데이터의 특징 분포를 대조한다.

사용법:  python compare_dist.py [창크기]        기본 40
선행:    baseline_nebius.py 로 _baseline_K40.json 생성
         hook_collect.py 로 collected.db 축적

출력: 특징별로 (학습 1~99% 범위) vs (수집 평균) 을 나란히 놓고,
      범위를 벗어난 특징에 ← 를 붙인다. 미결 04 ④의 이탈 탐지가 실제로
      무엇을 걸러낼지를 미리 보는 것이다.
"""
import io
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
K = int(sys.argv[1]) if len(sys.argv) > 1 else 40

FEATS = ["ntools", "shellcmd", "edittool", "thinktool",
         "dupcmd", "errrate", "obslen", "arglen"]
LABEL = {"ntools": "사용 도구 종류 수", "shellcmd": "셸 명령 비율",
         "edittool": "편집 도구 비율", "thinktool": "사고 도구 비율",
         "dupcmd": "동일 명령 반복 비율", "errrate": "오류 발생 비율",
         "obslen": "관측 결과 평균 길이", "arglen": "명령 인자 평균 길이"}

# ── 현행: 도구 이름으로 가른다 (학습 데이터의 사상표와 짝) ──
SHELL = {"Bash"}
EDIT = {"Edit", "Write", "NotebookEdit"}
THINK = {"TodoWrite", "Task"}

# ── 교정: 명령 의도로 가른다 (미결 04 ①) ──
#    OpenHands 의 execute_bash 가 겸하던 일을 Claude Code 가 쪼개 놓은 것을 되돌린다.
SEARCH_VERB = {"cat", "ls", "grep", "rg", "find", "head", "tail", "less",
               "wc", "tree", "which", "file", "stat", "diff", "pwd", "echo"}
EDIT_VERB = {"sed", "tee", "touch", "mkdir", "cp", "mv", "rm", "patch"}
SEARCH_TOOL = {"Read", "Grep", "Glob", "NotebookRead"}


def sessions(k):
    """collected.jsonl 을 세션별로 묶는다. k회 이상 호출된 세션만 돌려준다."""
    p = os.path.join(DATA, "collected.jsonl")
    if not os.path.exists(p):
        print("collected.jsonl 이 없다 — hook_collect.mjs 를 먼저 붙여야 한다.")
        sys.exit(1)
    by = {}
    for line in io.open(p, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        by.setdefault(r["sid"], []).append(r)
    for v in by.values():
        v.sort(key=lambda r: r["ts"])
    return [v for v in by.values() if len(v) >= k]


def features(steps, k, corrected):
    s = steps[:k]
    names = [r["tool"] for r in s]
    verbs = [r.get("verb") for r in s]
    if corrected:
        def cat(n, v):
            if n in SEARCH_TOOL:
                return "search"
            if n in SHELL:
                if v in SEARCH_VERB:
                    return "search"
                if v in EDIT_VERB:
                    return "edit"
                if v in ("nav", None):
                    return "other"
                return "shell"
            if n in EDIT:
                return "edit"
            if n in THINK:
                return "think"
            return "other"
        c = [cat(n, v) for n, v in zip(names, verbs)]
        shell = sum(x == "shell" for x in c)
        edit = sum(x == "edit" for x in c)
        think = sum(x == "think" for x in c)
        ntools = float(len({x for x in c if x != "other"}))
    else:
        shell = sum(n in SHELL for n in names)
        edit = sum(n in EDIT for n in names)
        think = sum(n in THINK for n in names)
        ntools = float(len(set(names)))
    seen, dup = set(), 0
    for r in s:
        if r["arghash"] in seen:
            dup += 1
        seen.add(r["arghash"])
    # 사람이 끊은 것은 에이전트의 오류가 아니다.
    errs = sum(1 for r in s if r.get("err") and not r.get("intr"))
    return {"ntools": ntools, "shellcmd": shell / k, "edittool": edit / k,
            "thinktool": think / k, "dupcmd": dup / k, "errrate": errs / k,
            "obslen": float(np.mean([r["obslen"] for r in s])),
            "arglen": float(np.mean([r["arglen"] for r in s]))}


def main():
    bp = os.path.join(DATA, "_baseline_K%d.json" % K)
    if not os.path.exists(bp):
        print("기준선이 없다 — python baseline_nebius.py %d 를 먼저 돌린다." % K)
        sys.exit(1)
    base = json.load(io.open(bp, encoding="utf-8"))
    ses = sessions(K)
    if not ses:
        print("%d회 이상 호출된 세션이 아직 없다. 더 모아야 한다." % K)
        sys.exit(0)

    L = []
    L.append("특징 분포 대조 · 창 %d회 호출" % K)
    L.append("학습 %s건  vs  수집 %d세션" % (format(base["n"], ","), len(ses)))
    for corrected in (False, True):
        X = np.array([[features(s, K, corrected)[n] for n in FEATS] for s in ses])
        L.append("")
        L.append("── %s ──" % ("교정: 명령 의도 기반 사상 (미결 04 ①)" if corrected
                               else "현행: 도구 이름 기반 사상"))
        L.append("%-18s %11s %11s %11s   %s"
                 % ("특징", "학습 1%", "학습 99%", "수집 평균", "판정"))
        L.append("-" * 72)
        out_cnt = 0
        for i, n in enumerate(FEATS):
            p = base["percentiles"][n]
            lo, hi, m = p["1"], p["99"], float(X[:, i].mean())
            bad = m < lo or m > hi
            out_cnt += bad
            L.append("%-18s %11.3f %11.3f %11.3f   %s"
                     % (LABEL[n], lo, hi, m, "← 범위 밖" if bad else "안"))
        L.append("범위를 벗어난 특징 %d / %d" % (out_cnt, len(FEATS)))
    txt = "\n".join(L)
    io.open(os.path.join(DATA, "_대조_K%d.txt" % K), "w",
            encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
