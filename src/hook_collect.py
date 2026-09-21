# -*- coding: utf-8 -*-
"""상용 에이전트(Claude Code)의 도구 사용 분포를 재기 위한 수집 훅.

이건 감시자가 아니라 **자**다. 판정도 중단도 하지 않고, 특징 계산에 필요한
최소 정보만 기록한다. 목적은 미결 04 — 학습 데이터와 실제 실행의 분포가
얼마나 어긋나는지를 숫자로 확인하는 것.

수집 이벤트
  PostToolUse         도구 호출 성공 — tool_name / tool_input / tool_output
  PostToolUseFailure  도구 호출 실패 — 오류 횟수의 출처

PreToolUse 는 쓰지 않는다. 위 둘로 같은 정보가 다 오고, 호출 횟수가 절반이다.

기록하지 않는 것 (QUR.SEC.001)
  · 명령 문자열 · 파일 경로 · 파일 내용 · 도구 출력 본문 · 프롬프트
  길이와 해시만 남긴다. 셸 명령은 첫 토큰(pytest, ls 같은 실행 파일 이름)만,
  그것도 영숫자로만 이루어진 경우에 한해 남긴다.

설치 — .claude/settings.json 에 아래를 넣는다(사용자가 직접):
{
  "hooks": {
    "PostToolUse":        [{"hooks": [{"type": "command",
      "command": "python C:/Users/ggsej/Desktop/capstone/src/hook_collect.py"}]}],
    "PostToolUseFailure": [{"hooks": [{"type": "command",
      "command": "python C:/Users/ggsej/Desktop/capstone/src/hook_collect.py"}]}]
  }
}
"""
import hashlib
import json
import os
import re
import sqlite3
import sys
import time

DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                  "data", "collected.db")

SAFE_VERB = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,31}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS step(
  sid     TEXT NOT NULL,
  seq     INTEGER NOT NULL,
  ts      REAL NOT NULL,
  tool    TEXT NOT NULL,
  verb    TEXT,
  arglen  INTEGER NOT NULL,
  arghash TEXT NOT NULL,
  obslen  INTEGER NOT NULL,
  err     INTEGER NOT NULL,
  PRIMARY KEY(sid, seq)
);
CREATE INDEX IF NOT EXISTS ix_sid ON step(sid);
"""


def verb_of(tool, tin):
    """셸 명령의 첫 토큰. 의미 기반 사상(미결 04 ①)의 재료다."""
    cmd = tin.get("command")
    if not isinstance(cmd, str) or not cmd.strip():
        return None
    head = cmd.strip().split()[0]
    head = head.split("/")[-1].split("\\")[-1]          # 경로는 버린다
    if head in ("sudo", "env", "time", "nohup"):        # 껍데기는 한 겹 벗긴다
        parts = cmd.strip().split()
        head = parts[1].split("/")[-1] if len(parts) > 1 else head
    return head if SAFE_VERB.match(head) else "other"


def text_of(v):
    """tool_output 은 {type,text} 이거나 문자열이거나 목록일 수 있다."""
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return str(v.get("text") or v.get("content") or "")
    if isinstance(v, list):
        return "".join(text_of(x) for x in v)
    return str(v)


def main():
    try:
        p = json.load(sys.stdin)
    except Exception:
        return 0                                        # 훅은 절대 실패하지 않는다

    sid = p.get("session_id") or "unknown"
    tool = p.get("tool_name") or "unknown"
    tin = p.get("tool_input") or {}
    if not isinstance(tin, dict):
        tin = {}
    err = 1 if p.get("hook_event_name") == "PostToolUseFailure" else 0

    args = json.dumps(tin, ensure_ascii=False, sort_keys=True)
    row = (sid, time.time(), tool, verb_of(tool, tin), len(args),
           hashlib.sha1(args.encode("utf-8")).hexdigest()[:16],
           len(text_of(p.get("tool_output"))), err)

    try:
        os.makedirs(os.path.dirname(DB), exist_ok=True)
        con = sqlite3.connect(DB, timeout=10.0)
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA)
        con.execute(
            "INSERT OR IGNORE INTO step(sid,seq,ts,tool,verb,arglen,arghash,obslen,err) "
            "SELECT ?, COALESCE(MAX(seq),0)+1, ?,?,?,?,?,?,? FROM step WHERE sid=?",
            (row[0],) + row[1:] + (row[0],))
        con.commit()
        con.close()
    except Exception:
        pass                                            # 수집 실패가 작업을 막으면 안 된다
    return 0


if __name__ == "__main__":
    sys.exit(main())
