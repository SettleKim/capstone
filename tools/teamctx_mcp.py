#!/usr/bin/env python3
"""teamctx MCP 서버 - teamctx.py 를 MCP 도구 네 개로 노출한다.

stdio 로 JSON-RPC 를 주고받는다. Claude Code / Gemini CLI / Codex CLI 가
모두 지원하는 방식이라 설정 몇 줄이면 세 툴에서 똑같이 동작한다.
의존성 없음. 파이썬 표준 라이브러리만 쓴다.
"""
import json
import os
import sys

# MCP 클라이언트는 임의의 작업 디렉터리에서 서버를 띄우므로
# teamctx.py 를 찾으려면 이 파일 기준 경로를 넣어줘야 한다.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import teamctx  # noqa: E402

PROTOCOL_FALLBACK = "2024-11-05"

TOOLS = [
    {
        "name": "team_read",
        "description": (
            "팀원들이 지금 어떤 영역을 작업 중인지(클레임)와 최근 작업 로그를 읽는다. "
            "코드를 고치거나 검토하기 전에 항상 먼저 호출해서 중복 작업을 피할 것."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "읽어올 로그 건수 (기본 30)"}
            },
        },
    },
    {
        "name": "team_claim",
        "description": (
            "특정 영역을 지금부터 작업한다고 팀에 선언한다. 2시간 뒤 자동 만료된다. "
            "다른 팀원이 이미 잡고 있으면 충돌을 알려주며, 그 경우 작업을 진행하지 말 것."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "area": {
                    "type": "string",
                    "description": "작업 영역. 예: 'auth 모듈', 'src/loader.py'",
                }
            },
            "required": ["area"],
        },
    },
    {
        "name": "team_unclaim",
        "description": (
            "작업이 끝난 영역의 클레임을 해제한다. "
            "만료를 기다리지 않고 팀원이 바로 그 영역에 들어올 수 있게 된다."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"area": {"type": "string", "description": "해제할 작업 영역"}},
            "required": ["area"],
        },
    },
    {
        "name": "team_log",
        "description": (
            "방금 한 작업을 한 줄로 팀 로그에 남긴다. 고친 것, 검토를 마친 것처럼 "
            "다른 팀원이 다시 할 필요가 없어진 일을 기록한다."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "무엇을 했는지 한 줄 요약"}
            },
            "required": ["message"],
        },
    },
]


def _dispatch(name, args):
    if name == "team_read":
        return teamctx.read(int(args.get("limit") or 30))
    if name == "team_claim":
        return teamctx.claim(args.get("area", ""))
    if name == "team_unclaim":
        return teamctx.unclaim(args.get("area", ""))
    if name == "team_log":
        return teamctx.log(args.get("message", ""))
    return "알 수 없는 도구: %s" % name, False


def _result(mid, payload):
    return {"jsonrpc": "2.0", "id": mid, "result": payload}


def handle(msg):
    method = msg.get("method")
    mid = msg.get("id")

    if method == "initialize":
        params = msg.get("params") or {}
        return _result(
            mid,
            {
                "protocolVersion": params.get("protocolVersion") or PROTOCOL_FALLBACK,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "teamctx", "version": "0.1.0"},
            },
        )

    if method == "tools/list":
        return _result(mid, {"tools": TOOLS})

    if method == "tools/call":
        params = msg.get("params") or {}
        try:
            text, ok = _dispatch(params.get("name"), params.get("arguments") or {})
        except teamctx.TeamctxError as e:
            text, ok = "teamctx: %s" % e, False
        except Exception as e:  # 서버가 죽으면 연결이 끊기므로 전부 잡아서 돌려준다
            text, ok = "teamctx 내부 오류: %s" % e, False
        return _result(
            mid, {"content": [{"type": "text", "text": text}], "isError": not ok}
        )

    if mid is None:
        return None  # 알림(notification)에는 응답하지 않는다

    return {
        "jsonrpc": "2.0",
        "id": mid,
        "error": {"code": -32601, "message": "지원하지 않는 메서드: %s" % method},
    }


def main():
    # JSON-RPC 본문은 UTF-8 이다. Windows 기본 인코딩으로 두면 한글이 깨진다.
    for stream in (sys.stdin, sys.stdout):
        try:
            stream.reconfigure(encoding="utf-8")
        except AttributeError:
            pass

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        response = handle(msg)
        if response is not None:
            # ensure_ascii 기본값을 그대로 둬 한글을 \uXXXX 로 내보낸다.
            # 전송 구간이 순수 ASCII 가 되어 인코딩 문제가 생길 여지가 없다.
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
