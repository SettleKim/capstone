# -*- coding: utf-8 -*-
"""OpenHands 연동 PoC(WBS 5.1.1) — 클래스 설계서의 HarnessAdapter 가 기대는 것을 확인한다.

  Q1. 돌고 있는 에이전트에서 스텝을 하나씩 실시간으로 받을 수 있는가  → subscribe
  Q2. 실행 도중에 사유를 붙여 정상 중단시킬 수 있는가                 → send_stop
  Q3. 정상 중단이 늦는 긴 명령 도중에도 끊을 수 있는가                → force_stop

결과와 해석은 docs/17_OpenHands_연동_PoC.txt 에 있다.

LLM 은 SDK 의 TestLLM(정해 둔 응답을 차례로 돌려주는 가짜)이다. 확인하려는 것은 하네스의
이벤트 경로와 중단 경로이고, 이 경로는 LLM 이 무엇을 답하든 같다. 그래서 API 키·비용 없이
돌린다. 도구는 OpenHands 의 실제 터미널 도구다(Windows 에서는 PowerShell 백엔드).
판정은 흉내만 낸다 — 판정 시점 K 스텝에서 무조건 STOP. 모델·임계값은 이 PoC 의 대상이 아니다.

준비 — 프로젝트 파이썬(3.14)과 섞지 않으려고 따로 가상환경을 만든다. SDK 는 3.12 이상.
  uv venv --python 3.12 <폴더>/.venv
  uv pip install --python <폴더>/.venv/Scripts/python.exe openhands-sdk==1.49.6 openhands-tools==1.49.6
  (Docker·WSL 이 없어도 된다 — 앱이 아니라 SDK 를 파이썬에서 바로 부른다. 설치 약 450MB)
실행:
  <폴더>/.venv/Scripts/python.exe src/poc_openhands.py
"""
import asyncio
import json
import logging
import os
import shutil
import tempfile
import threading
import time
from datetime import datetime

os.environ.setdefault("OPENHANDS_SUPPRESS_BANNER", "1")

from openhands.sdk import Agent, Conversation, Tool  # noqa: E402
from openhands.sdk.event import (  # noqa: E402
    ActionEvent,
    AgentErrorEvent,
    InterruptEvent,
    MessageEvent,
    ObservationEvent,
    PauseEvent,
)
from openhands.sdk.llm import Message, MessageToolCall, TextContent  # noqa: E402
from openhands.sdk.testing import TestLLM  # noqa: E402
from openhands.tools.terminal import TerminalTool  # noqa: E402

logging.getLogger("openhands").setLevel(logging.WARNING)
# 작업 폴더와 대화 저장소(이벤트 전부)를 저장소 밖에 둔다 — 돌릴 때마다 새로 만들어지는 실행 산출물이다.
# LOCALAPPDATA\Temp 로 고정한다. 이 PC 의 Python 은 기본 임시 폴더가 백신(ESTsoft) 폴더로 잡히는 때가 있다
# (docs/AWES-클래스설계서_변환.py 와 같은 이유, 이 스크립트 첫 실행에서도 그쪽에 생겼다)
OUT = os.path.join(os.environ["LOCALAPPDATA"], "Temp", "awes_poc_openhands") \
    if os.environ.get("LOCALAPPDATA") else os.path.join(tempfile.gettempdir(), "awes_poc_openhands")


# 대본 명령은 셸 문법이 다르다. 1차(10/09)는 Windows PowerShell 백엔드였고, 2차(2026-11-08)는 리눅스(WSL2) bash 백엔드다
# (아키텍처 설계서 AD-07). 같은 시나리오를 두 셸에서 돌리려고 명령만 바꾼다 — 판정 · 중단 경로는 셸과 상관없다.
WIN = os.name == "nt"


def sh_sleep_echo(ms, text):
    return ("Start-Sleep -Milliseconds %d; Write-Output '%s'" % (ms, text)) if WIN else ("sleep %.3f; echo '%s'" % (ms / 1000, text))


def sh_echo(text):
    return ("Write-Output '%s'" % text) if WIN else ("echo '%s'" % text)


def sh_touch(name):
    return ("New-Item -ItemType File %s" % name) if WIN else ("touch %s" % name)


def fresh(name):
    p = os.path.join(OUT, name)
    shutil.rmtree(p, ignore_errors=True)
    os.makedirs(p)
    return p


def tool_call(i, name, args):
    return Message(role="assistant", content=[TextContent(text="")],
                   tool_calls=[MessageToolCall(id="call_%d" % i, name=name,
                                               arguments=json.dumps(args), origin="completion")])


def scripted(commands):
    """명령마다 터미널 호출 한 번, 마지막에 finish — 가짜 LLM 의 대본."""
    msgs = [tool_call(i, TerminalTool.name, {"command": c}) for i, c in enumerate(commands, 1)]
    msgs.append(tool_call(len(commands) + 1, "finish", {"message": "done"}))
    return msgs


def lag_ms(ev):
    """이벤트가 만들어진 시각(ev.timestamp)부터 콜백이 받은 시각까지."""
    ts = datetime.fromisoformat(ev.timestamp)
    now = datetime.now(ts.tzinfo) if ts.tzinfo else datetime.now()
    return (now - ts).total_seconds() * 1000


class Watch:
    """감시자 흉내(AgentMonitor + DecisionEngine 자리). 콜백으로 이벤트를 받아 스텝을 센다."""

    def __init__(self, label, decide_at=None):
        self.label = label
        self.decide_at = decide_at
        self.on_decide = None          # 판정 시점에 부를 함수(시나리오가 넣는다)
        self.on_action = None          # 스텝 시작마다 부를 함수(시나리오가 넣는다)
        self.t0 = time.perf_counter()
        self.steps = 0
        self.decided_t = None
        self.steps_after_decision = 0
        self.lags = []
        self.cb_cost = []
        self.kinds = []
        self.obs_steps = []            # 결과(ObservationEvent)를 받은 스텝 번호

    def __call__(self, ev):
        t_in = time.perf_counter()
        kind = type(ev).__name__
        self.kinds.append(kind)
        lag = lag_ms(ev)
        el = t_in - self.t0
        if isinstance(ev, ActionEvent):
            self.steps += 1
            if self.decided_t is not None:
                self.steps_after_decision += 1
            self.lags.append(lag)
            cmd = getattr(ev.action, "command", None) or getattr(ev.action, "message", "")
            print("  [%6.2fs] %-8s 스텝 %2d 시작  %-9s %-46s (생성→수신 %.1fms)"
                  % (el, self.label, self.steps, ev.tool_name, str(cmd)[:46], lag), flush=True)
            if self.on_action:
                self.on_action(self, ev)
        elif isinstance(ev, ObservationEvent):
            self.lags.append(lag)
            self.obs_steps.append(self.steps)
            obs = ev.observation
            print("  [%6.2fs] %-8s 스텝 %2d 결과  exit=%s %s"
                  % (el, self.label, self.steps, getattr(obs, "exit_code", "-"),
                     ("(생성→수신 %.1fms)" % lag)), flush=True)
            if self.decide_at and self.steps == self.decide_at and self.decided_t is None:
                self.decided_t = time.perf_counter()
                print("  [%6.2fs] %-8s ▶ 판정 시점 %d스텝 도달 → STOP" % (el, self.label, self.steps), flush=True)
                if self.on_decide:
                    self.on_decide(self)
        elif isinstance(ev, (PauseEvent, InterruptEvent, AgentErrorEvent, MessageEvent)):
            extra = ""
            if isinstance(ev, AgentErrorEvent):
                extra = " — " + ev.error[:80]
            if isinstance(ev, MessageEvent):
                extra = " — " + "".join(getattr(c, "text", "") for c in ev.llm_message.content)[:80]
            print("  [%6.2fs] %-8s 이벤트 %s%s" % (el, self.label, kind, extra), flush=True)
        self.cb_cost.append((time.perf_counter() - t_in) * 1000)


def find_in_store(store_dir, needle):
    hits = 0
    for root, _, files in os.walk(store_dir):
        for f in files:
            try:
                if needle in open(os.path.join(root, f), encoding="utf-8", errors="ignore").read():
                    hits += 1
            except OSError:
                pass
    return hits


def scenario_send_stop():
    """Q1 + Q2: 30스텝 대본, 10스텝째 판정에서 pause() 로 정상 중단하고 사유를 남긴다."""
    print("\n[A] 정상 중단 — pause() + 사유 기록 (판정 시점 10스텝, 대본 30스텝)")
    ws, store = fresh("ws_a"), fresh("store_a")
    cmds = [sh_sleep_echo(300, "step %d" % i) for i in range(1, 31)]
    agent = Agent(llm=TestLLM.from_messages(scripted(cmds)), tools=[Tool(name=TerminalTool.name)])
    w = Watch("A", decide_at=10)
    conv = Conversation(agent=agent, workspace=ws, persistence_dir=store, callbacks=[w],
                        visualizer=None, max_iteration_per_run=100)
    reason = "AWES 감시자 중단 — 반복 한도 도달 확률 0.83 ≥ 임계값 0.70 (판정 시점 10스텝)"
    # 콜백은 실행 루프가 상태 잠금을 쥔 채 부른다. 잠금이 스레드 단위 재진입이라 콜백 안에서
    # pause() 를 불러도 교착되지 않는다(1.49.6 FIFOLock). 다른 스레드에서 불러도 된다.
    w.on_decide = lambda _w: conv.pause()       # 프레임워크가 정의한 정상 중단 신호
    conv.send_message("PoC: 터미널 명령을 차례로 실행한다")
    t = time.perf_counter()
    conv.run()
    t_stop = (time.perf_counter() - w.decided_t) if w.decided_t else None
    status_after_stop = str(conv.state.execution_status.value)
    # PauseEvent 에는 사유 칸이 없다 — 사유는 메시지 이벤트로 이력에 남긴다.
    # 일시정지 상태에서 send_message 는 실행을 다시 시작하지 않는다(FINISHED·STUCK 만 IDLE 로 되돌린다)
    conv.send_message("[%s]" % reason)
    status_after_reason = str(conv.state.execution_status.value)
    hits = find_in_store(store, "반복 한도 도달 확률 0.83")
    res = {
        "steps_run": w.steps, "steps_after_decision": w.steps_after_decision,
        "stop_latency_s": round(t_stop, 3) if t_stop is not None else None,
        "run_total_s": round(time.perf_counter() - t, 2),
        "status_after_stop": status_after_stop, "status_after_reason": status_after_reason,
        "pause_event": "PauseEvent" in w.kinds, "reason_in_store_files": hits,
        "lag_ms_median": round(sorted(w.lags)[len(w.lags) // 2], 1),
        "lag_ms_max": round(max(w.lags), 1),
        "callback_ms_max": round(max(w.cb_cost), 2),
    }
    conv.close()
    return res


async def scenario_force_stop():
    """Q3: 4번째 스텝이 30초짜리 명령. 시작 1초 뒤 interrupt() 로 끊는다(비동기 실행 arun).

    동기 run() 에서 interrupt() 는 pause() 로 바뀌어 명령이 끝나기를 기다린다 — 그래서 arun() 이다.
    """
    print("\n[B] 대체 종료 — 30초 명령 도중 interrupt() (비동기 실행)")
    ws, store = fresh("ws_b"), fresh("store_b")
    cmds = [sh_echo("step 1"), sh_echo("step 2"), sh_echo("step 3"),
            sh_sleep_echo(30000, "long done"), sh_echo("step 5")]
    agent = Agent(llm=TestLLM.from_messages(scripted(cmds)), tools=[Tool(name=TerminalTool.name)])
    w = Watch("B")
    conv = Conversation(agent=agent, workspace=ws, persistence_dir=store, callbacks=[w],
                        visualizer=None, max_iteration_per_run=100)
    fired, started = {}, {}

    def on_action(_w, ev):
        if _w.steps == 4:
            started["t"] = time.perf_counter()

            def later():
                time.sleep(1.0)
                fired["t"] = time.perf_counter()
                print("  [%6.2fs] B        ▶ 긴 명령 1초 경과 → interrupt()" % (fired["t"] - _w.t0), flush=True)
                conv.interrupt()
            threading.Thread(target=later, daemon=True).start()

    w.on_action = on_action
    conv.send_message("PoC: 터미널 명령을 차례로 실행한다")
    await conv.arun()
    back = time.perf_counter()
    res = {
        "steps_run": w.steps,
        "return_after_interrupt_s": round(back - fired["t"], 3) if "t" in fired else None,
        "status": str(conv.state.execution_status.value),
        "interrupt_event": "InterruptEvent" in w.kinds,
        "orphan_error_event": "AgentErrorEvent" in w.kinds,
        # 저장소에서 'long done' 을 찾으면 명령 문자열 자체가 걸린다(첫 실행에서 그렇게 틀렸다) —
        # 그 스텝의 결과 이벤트를 받았는지로 본다
        "step4_result_received": 4 in w.obs_steps,
    }
    t_close = time.perf_counter()
    conv.close()
    # close() 가 셸 명령이 끝날 때까지 기다리면 이 값이 남은 명령 시간과 같아진다
    res["close_s"] = round(time.perf_counter() - t_close, 2)
    res["long_cmd_started_to_close_end_s"] = round(time.perf_counter() - started["t"], 2)
    return res


def scenario_hold():
    """Q4(2026-11-08 추가): 인터페이스 설계서 0.1 의 대체 종료(force_stop) — 확인 모드로 다음 행동 붙잡기.

    pause() 가 실패했다고 치고, 10스텝째 결과 콜백 안에서 확인 정책을 AlwaysConfirm 으로 바꾼다.
    볼 것(결정 대기 I-2): ① 콜백 안에서 바꿀 수 있나 ② 다음 행동이 실행 전에 멈추나
    ③ 거절(reject_pending_actions) 뒤 close() 가 기다리지 않나. 11번째는 일부러 think 로 둔다 —
    SDK 는 think · finish 한 개짜리 행동을 확인 대상에서 뺀다(agent.py _requires_user_confirmation 규칙 3 · 4).
    """
    from openhands.sdk.event import UserRejectObservation
    from openhands.sdk.security.confirmation_policy import AlwaysConfirm

    print("\n[C] 대체 종료 — 확인 모드로 다음 행동 붙잡기 (판정 10스텝, 11번째 think, 12번째부터 터미널)")
    ws, store = fresh("ws_c"), fresh("store_c")
    msgs = [tool_call(i, TerminalTool.name, {"command": sh_echo("step %d" % i)}) for i in range(1, 11)]
    msgs.append(tool_call(11, "think", {"thought": "다음에 무엇을 할지 생각한다"}))
    msgs += [tool_call(i, TerminalTool.name, {"command": sh_touch("held_%d.txt" % i)}) for i in range(12, 16)]
    msgs.append(tool_call(16, "finish", {"message": "done"}))
    agent = Agent(llm=TestLLM.from_messages(msgs), tools=[Tool(name=TerminalTool.name)])
    w = Watch("C", decide_at=10)
    conv = Conversation(agent=agent, workspace=ws, persistence_dir=store, callbacks=[w],
                        visualizer=None, max_iteration_per_run=100)
    err = {}

    def hold(_w):
        try:
            conv.set_confirmation_policy(AlwaysConfirm())
        except Exception as e:          # 콜백 안에서 바꿀 수 없으면 여기 남는다
            err["set_policy"] = repr(e)

    w.on_decide = hold
    conv.send_message("PoC: 터미널 명령을 차례로 실행한다")
    conv.run()
    status_after_run = str(conv.state.execution_status.value)
    held_files_before = sorted(f for f in os.listdir(ws) if f.startswith("held_"))
    t_rej = time.perf_counter()
    conv.reject_pending_actions("AWES 감시자 중단 — 대체 종료(정상 중단 실패)")
    rej_s = time.perf_counter() - t_rej
    status_after_reject = str(conv.state.execution_status.value)
    t_close = time.perf_counter()
    conv.close()
    res = {
        "set_policy_error": err.get("set_policy"),
        "steps_started": w.steps, "steps_after_decision": w.steps_after_decision,
        "results_received_for_steps": w.obs_steps,
        "status_after_run": status_after_run,
        "workspace_held_files": held_files_before,      # 붙잡은 행동이 실행됐다면 파일이 생긴다
        "reject_s": round(rej_s, 3), "status_after_reject": status_after_reject,
        "reject_observation": "UserRejectObservation" in w.kinds,
        "reason_in_store_files": find_in_store(store, "대체 종료(정상 중단 실패)"),
        "close_s": round(time.perf_counter() - t_close, 2),
    }
    del UserRejectObservation
    return res


if __name__ == "__main__":
    import sys
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1:] == ["C"]:          # 2026-11-08: C 만 따로 돌린다 — A · B 결과는 docs/17 에 이미 있다
        c = scenario_hold()
        print("\n결과 C:", json.dumps(c, ensure_ascii=False))
        json.dump({"C_hold": c}, open(os.path.join(OUT, "result_c.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        print("작업 폴더·대화 저장소·result_c.json:", OUT)
        sys.exit(0)
    a = scenario_send_stop()
    b = asyncio.run(scenario_force_stop())
    c = scenario_hold()
    print("\n결과 A:", json.dumps(a, ensure_ascii=False))
    print("결과 B:", json.dumps(b, ensure_ascii=False))
    print("결과 C:", json.dumps(c, ensure_ascii=False))
    json.dump({"A_send_stop": a, "B_force_stop": b, "C_hold": c}, open(os.path.join(OUT, "result.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("작업 폴더·대화 저장소·result.json:", OUT)
