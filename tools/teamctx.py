#!/usr/bin/env python3
"""teamctx - 팀원들의 에이전트 세션 간 작업 상태 공유.

의존성 없음. 파이썬 표준 라이브러리만 쓴다.

환경변수:
  TEAMCTX_URL    Upstash Redis REST URL
  TEAMCTX_TOKEN  Upstash Redis REST 토큰
  TEAMCTX_USER   팀에서 쓸 내 이름 (없으면 OS 사용자명)
"""
import hashlib
import json
import os
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

LOG_KEY = "teamctx:log"
CLAIM_PREFIX = "teamctx:claim:"

# 보관할 로그 줄 수. read 기본값(30건)의 여러 배라 과거를 거슬러 봐도 충분하고,
# 이보다 오래된 것은 아무도 읽지 않으므로 LTRIM 으로 잘라낸다.
LOG_CAP = 200

# 클레임 유효 시간. 한 번 앉아서 하는 작업 길이를 기준으로 잡았다.
# 해제를 잊고 세션을 닫아도 이 시간이 지나면 저절로 풀린다.
CLAIM_TTL_SEC = 2 * 3600

# 훅에서 실행되므로 세션 시작을 오래 붙잡으면 안 된다.
HTTP_TIMEOUT_SEC = 5

# watch 가 "이 세션에 이미 보여준 상태"를 적어두는 곳. 레포를 더럽히지 않도록
# 임시 디렉터리에 두고, 세션마다 따로 잡아 두 세션이 서로의 알림을 먹지 않게 한다.
SEEN_DIR = os.path.join(tempfile.gettempdir(), "teamctx")


class TeamctxError(Exception):
    pass


def _call(*commands):
    """Upstash REST 파이프라인. 여러 Redis 명령을 HTTP 요청 한 번으로 보낸다.

    명령과 인자를 JSON 본문에 실어 보내므로 한글이나 공백이 들어간
    키와 값도 URL 인코딩 없이 그대로 처리된다.
    """
    url = os.environ.get("TEAMCTX_URL")
    token = os.environ.get("TEAMCTX_TOKEN")
    if not url or not token:
        raise TeamctxError(
            "TEAMCTX_URL / TEAMCTX_TOKEN 환경변수가 설정되지 않았다. README.md 참고."
        )

    req = Request(
        url.rstrip("/") + "/pipeline",
        data=json.dumps(commands).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(req, timeout=HTTP_TIMEOUT_SEC) as res:
            payload = json.loads(res.read().decode("utf-8"))
    except HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:200]
        raise TeamctxError("서버가 %s 를 반환했다: %s" % (e.code, detail))
    except URLError as e:
        raise TeamctxError("연결 실패: %s" % e.reason)

    for item in payload:
        if isinstance(item, dict) and item.get("error"):
            raise TeamctxError("Redis 오류: %s" % item["error"])
    return [item.get("result") for item in payload]


def _me():
    for var in ("TEAMCTX_USER", "USERNAME", "USER"):
        name = os.environ.get(var)
        if name:
            return name
    return "unknown"


def _stamp():
    return time.strftime("%m/%d %H:%M")


def _norm(area):
    """'Auth  모듈' 과 'auth 모듈' 이 같은 클레임을 가리키도록 정규화한다."""
    return " ".join(area.split())


def _josa(word, with_final, without_final):
    """한글 받침 유무에 맞는 조사를 고른다. '김세준 가' 같은 출력을 막는다."""
    last = word[-1] if word else ""
    if "가" <= last <= "힣":
        return with_final if (ord(last) - 0xAC00) % 28 else without_final
    return without_final


# --- 명령 구현. 모두 (출력할 문자열, 정상 여부) 를 돌려준다. --------------


def _fetch(limit):
    keys, entries = _call(
        ["KEYS", CLAIM_PREFIX + "*"],
        ["LRANGE", LOG_KEY, str(-limit), "-1"],
    )

    claims = []
    if keys:
        # KEYS 와 MGET 사이에 만료된 키는 None 으로 돌아오므로 걸러낸다.
        for raw in _call(["MGET"] + list(keys))[0] or []:
            if raw:
                claims.append(json.loads(raw))
    claims.sort(key=lambda c: c.get("at", ""))

    return claims, [json.loads(raw) for raw in (entries or [])]


def _render(claims, entries, title):
    lines = ["## %s (%s 기준)" % (title, _stamp()), "", "### 작업 중 (클레임)"]
    if claims:
        for c in claims:
            lines.append("- %s - %s (%s 시작)" % (c["user"], c["area"], c["at"]))
    else:
        lines.append("- (없음)")

    lines += ["", "### 최근 작업 로그"]
    if entries:
        for e in entries:
            lines.append("- [%s %s] %s" % (e["at"], e["user"], e["msg"]))
    else:
        lines.append("- (없음)")

    return "\n".join(lines)


def _signature(claims, entries):
    """바뀐 것이 있는지 가릴 지문.

    read 와 watch 가 서로 다른 건수를 읽어도 같은 값이 나와야 하므로 건수에
    기대지 않는다. 로그는 뒤에만 붙으므로 마지막 한 줄이면 변경을 다 잡는다.
    시각 표시(_stamp)는 1분마다 달라지니 넣지 않는다.
    """
    mark = [
        sorted((c.get("user", ""), c.get("area", ""), c.get("at", "")) for c in claims),
        entries[-1] if entries else None,
    ]
    blob = json.dumps(mark, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()


def _seen_path(sid):
    return os.path.join(SEEN_DIR, hashlib.sha1(sid.encode("utf-8")).hexdigest()[:16])


def _seen_get(sid):
    try:
        with open(_seen_path(sid), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return None


def _seen_put(sid, sig):
    # 기록 실패가 작업을 막으면 안 된다. 최악이라도 다음번에 한 번 더 보일 뿐이다.
    try:
        os.makedirs(SEEN_DIR, exist_ok=True)
        with open(_seen_path(sid), "w", encoding="utf-8") as f:
            f.write(sig)
    except OSError:
        pass


def read(limit=30, sid=None):
    claims, entries = _fetch(limit)
    if sid:
        # 전부 보여줬으니 watch 가 같은 것을 또 띄우지 않게 지문을 갱신한다.
        _seen_put(sid, _signature(claims, entries))
    return _render(claims, entries, "팀 상태"), True


def watch(limit=30, sid="default"):
    """세션 시작 이후 팀 상태가 달라졌을 때만 출력한다.

    UserPromptSubmit 훅에 걸어 쓴다. SessionStart 스냅샷은 세션이 길어지면
    낡는데, 매 턴 전체를 다시 띄우면 컨텍스트만 먹는다. 그래서 달라졌을
    때만 말한다. 조용하면 직전에 보여준 상태가 그대로라는 뜻이다.
    """
    claims, entries = _fetch(limit)
    sig = _signature(claims, entries)

    if sig == _seen_get(sid):
        return "", True

    _seen_put(sid, sig)
    return _render(claims, entries, "팀 상태 변경됨 - 겹치는 영역인지 확인할 것"), True


def claim(area):
    area = _norm(area)
    if not area:
        return "클레임할 영역 이름이 비어 있다.", False

    key = CLAIM_PREFIX + area.lower()
    holder_raw = _call(["GET", key])[0]
    if holder_raw:
        holder = json.loads(holder_raw)
        if holder["user"] != _me():
            return (
                "[충돌] '%s'%s 이미 %s%s %s부터 작업 중이다.\n"
                "겹치는 작업이면 진행하지 말고 사용자에게 알릴 것."
                % (
                    holder["area"],
                    _josa(holder["area"], "은", "는"),
                    holder["user"],
                    _josa(holder["user"], "이", "가"),
                    holder["at"],
                ),
                False,
            )

    value = json.dumps({"user": _me(), "area": area, "at": _stamp()}, ensure_ascii=False)
    _call(["SET", key, value, "EX", str(CLAIM_TTL_SEC)])
    return "[ok] '%s' 클레임. %d시간 뒤 자동 만료." % (area, CLAIM_TTL_SEC // 3600), True


def unclaim(area):
    area = _norm(area)
    removed = _call(["DEL", CLAIM_PREFIX + area.lower()])[0]
    if removed:
        return "[ok] '%s' 클레임 해제." % area, True
    return "[--] '%s' 에 해당하는 클레임이 없다." % area, True


def log(message):
    message = _norm(message)
    if not message:
        return "기록할 내용이 비어 있다.", False

    entry = json.dumps(
        {"user": _me(), "at": _stamp(), "msg": message}, ensure_ascii=False
    )
    _call(["RPUSH", LOG_KEY, entry], ["LTRIM", LOG_KEY, str(-LOG_CAP), "-1"])
    return "[ok] 기록했다: %s" % message, True


# --- CLI ------------------------------------------------------------------

USAGE = """
사용법:
  python teamctx.py read [건수]        팀 상태 읽기 (기본 30건)
  python teamctx.py watch [건수]       직전에 보여준 뒤로 달라졌을 때만 출력
  python teamctx.py claim "<영역>"     해당 영역 작업 시작 선언
  python teamctx.py unclaim "<영역>"   클레임 해제
  python teamctx.py log "<내용>"       작업 내용 한 줄 기록

read 와 watch 는 훅에서 돈다. 훅으로 돌 때는 실패해도 종료 코드 0 을 돌려주되,
실패 사실은 systemMessage 로 사용자 화면에 띄운다. 사람이 직접 부르면 평소대로
종료 코드로 실패를 알린다.
"""

# 훅에서 도는 명령. 실패가 대화를 막으면 안 된다.
HOOK_CMDS = ("read", "watch")

# 읽기에 실패한 상태를 지문 자리에 적어두는 표식. 지문 비교 로직을 그대로
# 재사용해서, 장애가 이어지는 동안은 조용하고 복구되는 순간 다시 말하게 된다.
FAIL_MARK = "!fail"


def _hook_input():
    """훅으로 불렸으면 stdin 에 이벤트 JSON 이 온다. 세션 ID 와 이벤트 이름을 꺼낸다.

    사람이 터미널에서 직접 부르면 stdin 이 터미널이라 읽는 순간 멈춘다.
    그때는 건드리지 않고, 이벤트 이름 없음(=훅이 아님)으로 돌려준다.
    """
    try:
        if sys.stdin.isatty():
            return "default", None
        payload = json.load(sys.stdin)
        if isinstance(payload, dict):
            return (
                str(payload.get("session_id") or "default"),
                payload.get("hook_event_name"),
            )
    except Exception:
        pass
    return "default", None


def _bad_usage_code(event):
    """설정이나 인자가 틀렸을 때 돌려줄 종료 코드.

    훅으로 돌고 있다면 2 를 주면 안 된다. UserPromptSubmit 에서 2 는 사용자가
    쓴 프롬프트를 지운다 — settings.json 오타 하나가 대화를 막는 셈이다.
    사람이 터미널에서 부른 것이면 평소대로 2 를 준다.
    """
    return 0 if event else 2


def _emit_hook(event, text, warning=None):
    """훅 출력 JSON. 경고는 사용자 화면(systemMessage)에, 본문은 모델 컨텍스트에.

    종료 코드 0 으로 내보내므로 프롬프트를 막지 않는다. UserPromptSubmit 은
    코드 2 면 사용자가 쓴 프롬프트를 지워버리기 때문에 그 길은 쓰지 않는다.
    """
    out = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}
    if warning:
        out["systemMessage"] = warning
    return json.dumps(out, ensure_ascii=False)


def main(argv):
    # Windows 에서 출력이 파이프로 넘어가면 기본 인코딩이 cp949 라 한글이 깨진다.
    # 훅은 항상 파이프로 받으므로 UTF-8 로 고정한다.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass

    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__ + USAGE)
        return 0

    cmd, args = argv[0], argv[1:]

    sid, event = "default", None
    if cmd in HOOK_CMDS:
        # 인자를 보기 전에 먼저 읽는다. 훅으로 도는 중인지 알아야 설정 오타에
        # 어떤 종료 코드를 줄지 정할 수 있다.
        sid, event = _hook_input()
        if args and not args[0].isdigit():
            print("건수는 숫자여야 한다.\n%s" % USAGE, file=sys.stderr)
            return _bad_usage_code(event)
        limit = int(args[0]) if args else 30
        fn = read if cmd == "read" else watch
        action = lambda: fn(limit, sid)
    elif cmd in ("claim", "unclaim", "log"):
        if not args:
            print("%s 에는 인자가 필요하다.\n%s" % (cmd, USAGE), file=sys.stderr)
            return 2
        # 따옴표 없이 여러 단어를 넘겨도 동작하도록 합친다.
        joined = " ".join(args)
        action = lambda: {"claim": claim, "unclaim": unclaim, "log": log}[cmd](joined)
    else:
        print("알 수 없는 명령: %s\n%s" % (cmd, USAGE), file=sys.stderr)
        return _bad_usage_code(_hook_input()[1])

    try:
        text, ok = action()
    except TeamctxError as e:
        if not event:
            print("teamctx: %s" % e, file=sys.stderr)
            return 1
        # 훅으로 돌던 중이다. 대화를 막지 않되 조용히 죽지도 않는다 — 감시가
        # 꺼진 줄 모르고 낡은 스냅샷을 믿는 것이 원래 막으려던 실패다.
        # 다만 장애가 이어지는 동안 매 턴 같은 경고를 띄우면 훅을 꺼버리게
        # 되므로, 표식을 남겨 처음 한 번만 말하고 복구되면 다시 말한다.
        if _seen_get(sid) != FAIL_MARK:
            _seen_put(sid, FAIL_MARK)
            print(_emit_hook(
                event,
                "teamctx 가 팀 상태를 읽지 못했다: %s\n"
                "겹침 확인이 지금 꺼져 있다. 사용자에게 알리고, 팀 상태가 최신이라고 "
                "가정하지 말 것." % e,
                "⚠ teamctx 연결 실패 — 팀 상태 확인이 꺼져 있다 (%s)" % e,
            ))
        return 0

    if text:
        print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
