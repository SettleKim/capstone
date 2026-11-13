# -*- coding: utf-8 -*-
"""실제 LLM 으로 OpenHands 에이전트를 돌려 스텝 간격을 잰다(결정 대기 D-4 의 분모, 2026-11-08 처음 작성).

D-4(감시 처리 시간 허용치)는 "에이전트 스텝 간격의 몇 % 이하"로 정하려 한다. 대본 LLM(TestLLM)은 응답이
즉시 나와 간격을 잴 수 없어서, 실제 LLM 으로 작은 과제를 돌린다. 판정 · 중단은 하지 않는다 — 감시는
콜백에서 시각만 적는다(감시 처리 비용은 src/bench_monitor_step.py 가 따로 쟀다).

LLM: 기본은 Gemini API 무료 등급(gemini-3.8-flash) — 측정에 비용을 쓰지 않으려고(사용자 결정 11/08).
학습 데이터(Qwen3-Coder-480B)와 다른 모델이라 행동 분포 대조에는 쓰지 않는다 — 그건 Qwen3-Coder 로 한다.
키는 환경변수(GEMINI_API_KEY)로만 받고 출력 · 저장하지 않는다(아키텍처 설계서 2.4).

실행(WSL2, 일반 계정 — 실제 LLM 이 정한 명령이 셸에서 돌므로 root 로 돌리지 않는다):
  ~/ohvenv/bin/python src/trial_real_llm.py [모델] [과제 수]

※ litellm 은 1.93.0 으로 고정해 깐다(uv pip install "litellm==1.93.0"). 2026-11-08 새로 깔았을 때 litellm 1.108.3 이
  mcp>=2.3 의 CacheableResult 를 가져오는데 fastmcp(SDK 1.49.6 의존)가 mcp 1.30 을 고정해, 실제 LLM 호출 첫 스텝에서
  ImportError 로 대화가 죽었다. 대본 LLM(TestLLM) 경로는 그 모듈을 안 불러 PoC 에서는 드러나지 않았다.
※ 첫 측정(2026-11-08, gemini-3.8-flash 무료 등급, calc 과제)은 세션이 끝나며 중간에 멈춰 result.json 이 남지 않았다.
  대화 저장소(~/awes_trial/store_calc)의 이벤트 시각으로 복원한 값은 docs/11_실측기록.txt 6절.
"""
import json
import os
import shutil
import statistics
import sys
import time
from datetime import datetime

os.environ.setdefault("OPENHANDS_SUPPRESS_BANNER", "1")

from openhands.sdk import LLM, Agent, Conversation, Tool  # noqa: E402
from openhands.sdk.event import ActionEvent, ObservationEvent  # noqa: E402
from openhands.sdk.event.conversation_error import ConversationErrorEvent  # noqa: E402
import openhands.tools.file_editor  # noqa: E402,F401  — 도구 등록
import openhands.tools.terminal  # noqa: E402,F401
from openhands.tools.file_editor import FileEditorTool  # noqa: E402
from openhands.tools.terminal import TerminalTool  # noqa: E402

MODEL = sys.argv[1] if len(sys.argv) > 1 else "gemini/gemini-3.8-flash"
N_TASKS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
PROVIDER = sys.argv[3] if len(sys.argv) > 3 else "venice"     # OpenRouter 일 때만 쓴다
OUT = os.path.expanduser("~/awes_trial")
STEP_LIMIT = 30          # 측정용 — 무료 등급 하루 요청 한도를 아끼려고 학습 한도(100)보다 낮게 둔다

# 작은 과제 — 버그 하나와 그것을 잡는 시험. 공개 과제가 아니라 만든 것이라 민감정보가 없다.
TASKS = [
    ("calc", {"calc.py": "def add(a, b):\n    return a - b\n\n\ndef mul(a, b):\n    return a * b\n",
              "test_calc.py": "from calc import add, mul\n\nassert add(2, 3) == 5\nassert mul(2, 3) == 6\nprint('ok')\n"},
     "test_calc.py 를 python3 로 실행하면 실패한다. calc.py 의 버그를 고쳐 시험이 통과하게 하라. 시험 파일은 고치지 마라."),
    ("words", {"words.py": "def count_words(text):\n    return len(text.split(' '))\n",
               "test_words.py": "from words import count_words\n\nassert count_words('a  b') == 2\nassert count_words('') == 0\nassert count_words(' x ') == 1\nprint('ok')\n"},
     "test_words.py 를 python3 로 실행하면 실패한다. words.py 를 고쳐 시험이 통과하게 하라. 시험 파일은 고치지 마라."),
]


def ts(ev):
    t = datetime.fromisoformat(ev.timestamp)
    return t.timestamp() if t.tzinfo else time.mktime(t.timetuple()) + t.microsecond / 1e6


def run(name, files, prompt):
    ws = os.path.join(OUT, "ws_" + name)
    store = os.path.join(OUT, "store_" + name)
    for p in (ws, store):
        shutil.rmtree(p, ignore_errors=True)
        os.makedirs(p)
    for fn, body in files.items():
        open(os.path.join(ws, fn), "w").write(body)
    rec = {"actions": [], "obs": [], "error_code": None}

    def cb(ev):
        now = time.time()
        if isinstance(ev, ActionEvent):
            rec["actions"].append((now, ev.tool_name))
        elif isinstance(ev, ObservationEvent):
            rec["obs"].append((now, ev.tool_name))
        elif isinstance(ev, ConversationErrorEvent):
            rec["error_code"] = ev.code

    if MODEL.startswith("openrouter/"):
        # OpenRouter 는 같은 모델을 여러 제공자가 돌린다. 제공자를 고정한다 — 정밀도(fp8 · fp4)와 캐시 단가가 제공자마다
        # 달라 측정값이 섞이지 않게(2026-11-08: Venice fp8, 입력 $0.35 · 출력 $1.50 · 캐시 읽기 $0.04 / 1M).
        llm = LLM(model=MODEL, api_key=os.environ["OPENROUTER_API_KEY"], usage_id="awes-trial",
                  litellm_extra_body={"provider": {"order": [PROVIDER], "allow_fallbacks": False}, "usage": {"include": True}})
    else:
        llm = LLM(model=MODEL, api_key=os.environ["GEMINI_API_KEY"], usage_id="awes-trial")
    agent = Agent(llm=llm, tools=[Tool(name=TerminalTool.name), Tool(name=FileEditorTool.name)])
    conv = Conversation(agent=agent, workspace=ws, persistence_dir=store, callbacks=[cb],
                        visualizer=None, max_iteration_per_run=STEP_LIMIT)
    conv.send_message(prompt)
    t0 = time.time()
    try:
        conv.run()
        exc = None
    except Exception as e:      # 무료 등급 한도(429) 등 — 기록하고 다음 과제로
        exc = type(e).__name__ + ": " + str(e)[:160]
    wall = time.time() - t0
    status = str(conv.state.execution_status.value)
    usage = llm.metrics.accumulated_token_usage
    conv.close()
    acts = [a[0] for a in rec["actions"]]
    gaps = [b - a for a, b in zip(acts, acts[1:])]            # 스텝 간격 = 행동 이벤트 사이(LLM 응답 + 명령 실행)
    llm_wait = [a[0] - o[0] for o, a in zip(rec["obs"], rec["actions"][1:])]   # 결과 → 다음 행동 = LLM 응답 시간
    passed = os.popen(f"cd {ws} && python3 test_{name}.py 2>&1").read().strip().endswith("ok")
    return {
        "task": name, "status": status, "exception": exc, "error_code": rec["error_code"], "steps": len(acts),
        "tools": [a[1] for a in rec["actions"]], "wall_s": round(wall, 1), "test_passed_after": passed,
        "step_gap_s": {"median": round(statistics.median(gaps), 2), "min": round(min(gaps), 2), "max": round(max(gaps), 2)} if gaps else None,
        "llm_wait_s_median": round(statistics.median(llm_wait), 2) if llm_wait else None,
        "tokens": {"prompt": getattr(usage, "prompt_tokens", None), "completion": getattr(usage, "completion_tokens", None),
                   "cache_read": getattr(usage, "cache_read_tokens", None)} if usage else None,
        "cost_usd_litellm": round(llm.metrics.accumulated_cost, 5),
    }


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    res = [run(*t) for t in TASKS[:N_TASKS]]
    print(json.dumps({"model": MODEL, "results": res}, ensure_ascii=False, indent=1))
    json.dump({"model": MODEL, "results": res}, open(os.path.join(OUT, "result.json"), "w"), ensure_ascii=False, indent=1)
