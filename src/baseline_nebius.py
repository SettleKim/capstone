# -*- coding: utf-8 -*-
"""학습 데이터(nebius OpenHands 궤적)에서 특징 8종의 기준 분포를 뽑는다.

온라인 훅(hook_collect.py)이 계산하는 것과 **같은 정의**를 써야 한다.
정의가 어긋나면 SS_UCD_010-05 의 누수 검사(QUR.EVL.001)에 걸린다.

사용법:  python baseline_nebius.py [창크기]      기본 40
출력:    data/_baseline_K40.json   (퍼센타일 표 + 라벨별 평균)
         data/_baseline_K40.txt    (사람이 읽을 표)
"""
import io
import json
import os
import re
import sys
import time

import numpy as np
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
PARQUET = os.path.join(DATA, "nebius_openhands.parquet")

K = int(sys.argv[1]) if len(sys.argv) > 1 else 40

MAX_ITER = ("RuntimeError: Agent reached maximum iteration. "
            "Current iteration: 100, max iteration: 100")

# ── 도구 범주 ────────────────────────────────────────────
# 지금은 이름 대응이다. 미결 04 ①(명령 의도 기반)으로 바꾸면 이 표만 고치면 된다.
SHELL = {"execute_bash"}
EDIT = {"str_replace_editor", "edit_file", "create"}
THINK = {"think", "task_tracker"}

# ── 오류 표지 ────────────────────────────────────────────
# 셸은 종료 코드를, 편집 도구는 ERROR 문자열을 남긴다(표본 300궤적에서 확인).
ERR_EXIT = re.compile(r"exit code [1-9]")
ERR_WORD = re.compile(r"\bERROR\b")

FEATS = ["ntools", "shellcmd", "edittool", "thinktool",
         "dupcmd", "errrate", "obslen", "arglen"]


def is_error(text):
    if not text:
        return False
    return bool(ERR_EXIT.search(text) or ERR_WORD.search(text))


def features(msgs, k):
    """앞 k 회 도구 호출로 특징 8종을 계산한다. 호출이 k 회 미만이면 None."""
    calls = []          # (tool, args)
    obs = []            # 각 호출에 대응하는 도구 응답 길이
    errs = 0
    pending = []        # 응답을 기다리는 호출 수
    for m in msgs:
        for tc in (m["tool_calls"] or []):
            f = tc["function"]
            calls.append((f["name"], f["arguments"] or ""))
            pending.append(True)
            if len(calls) >= k:
                break
        if m["role"] == "tool" and pending:
            pending.pop(0)
            c = m["content"] or ""
            obs.append(len(c))
            if is_error(c):
                errs += 1
        if len(calls) >= k:
            break
    if len(calls) < k:
        return None

    names = [c[0] for c in calls]
    seen, dup = set(), 0
    for c in calls:
        if c in seen:
            dup += 1
        seen.add(c)
    obs = obs[:k]
    return {
        "ntools": float(len(set(names))),
        "shellcmd": sum(n in SHELL for n in names) / k,
        "edittool": sum(n in EDIT for n in names) / k,
        "thinktool": sum(n in THINK for n in names) / k,
        "dupcmd": dup / k,
        "errrate": errs / k,
        "obslen": float(np.mean(obs)) if obs else 0.0,
        "arglen": float(np.mean([len(a) for _, a in calls])),
    }


def main():
    t0 = time.time()
    pf = pq.ParquetFile(PARQUET)
    cols = ["trajectory.list.element.role",
            "trajectory.list.element.content",
            "trajectory.list.element.tool_calls.list.element.function.name",
            "trajectory.list.element.tool_calls.list.element.function.arguments",
            "exit_status"]
    rows, labels, skipped = [], [], 0
    done = 0
    for b in pf.iter_batches(batch_size=1500, columns=cols):
        traj = b.column("trajectory").to_pylist()
        es = b.column("exit_status").to_pylist()
        for msgs, status in zip(traj, es):
            f = features(msgs, K)
            done += 1
            if f is None:
                skipped += 1
                continue
            rows.append([f[n] for n in FEATS])
            labels.append(1 if status == MAX_ITER else 0)
        print("  ... %6d건 (%.0fs)" % (done, time.time() - t0), flush=True)

    X = np.array(rows, dtype=float)
    y = np.array(labels, dtype=int)
    out = {"window": K, "n": int(len(y)), "skipped": int(skipped),
           "positive": int(y.sum()), "positive_rate": float(y.mean()),
           "features": FEATS, "percentiles": {}, "by_label": {}}

    qs = [0, 1, 5, 25, 50, 75, 95, 99, 100]
    for i, n in enumerate(FEATS):
        out["percentiles"][n] = {str(q): float(np.percentile(X[:, i], q)) for q in qs}
        out["by_label"][n] = {
            "pos_mean": float(X[y == 1, i].mean()),
            "neg_mean": float(X[y == 0, i].mean()),
            "pos_std": float(X[y == 1, i].std()),
            "neg_std": float(X[y == 0, i].std()),
        }
    json.dump(out, io.open(os.path.join(DATA, "_baseline_K%d.json" % K), "w",
                           encoding="utf-8"), ensure_ascii=False, indent=1)

    L = []
    L.append("학습 데이터 기준 분포 · 창 %d회 호출" % K)
    L.append("궤적 %d건 (호출 %d회 미만이라 제외: %d) · 한도 도달 %d건 (%.2f%%)"
             % (len(y), K, skipped, y.sum(), 100 * y.mean()))
    L.append("")
    L.append("%-10s %10s %10s %10s %10s %10s %10s"
             % ("특징", "1%", "25%", "중앙", "75%", "99%", "정상범위폭"))
    L.append("-" * 76)
    for i, n in enumerate(FEATS):
        p = out["percentiles"][n]
        L.append("%-10s %10.3f %10.3f %10.3f %10.3f %10.3f %10.3f"
                 % (n, p["1"], p["25"], p["50"], p["75"], p["99"],
                    p["99"] - p["1"]))
    L.append("")
    L.append("%-10s %12s %12s %10s" % ("특징", "한도도달 평균", "정상 평균", "Cohen d"))
    L.append("-" * 50)
    for i, n in enumerate(FEATS):
        b = out["by_label"][n]
        sp = np.sqrt((b["pos_std"] ** 2 + b["neg_std"] ** 2) / 2) or 1e-9
        L.append("%-10s %12.3f %12.3f %10.3f"
                 % (n, b["pos_mean"], b["neg_mean"],
                    (b["pos_mean"] - b["neg_mean"]) / sp))
    txt = "\n".join(L)
    io.open(os.path.join(DATA, "_baseline_K%d.txt" % K), "w",
            encoding="utf-8").write(txt + "\n")
    print("\n" + txt)
    print("\n완료 %.0fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
