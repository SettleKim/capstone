#!/usr/bin/env python3
"""teamctx - 팀원들의 에이전트 세션 간 작업 상태 공유.

의존성 없음. 파이썬 표준 라이브러리만 쓴다.

환경변수:
  TEAMCTX_URL    Upstash Redis REST URL
  TEAMCTX_TOKEN  Upstash Redis REST 토큰
  TEAMCTX_USER   팀에서 쓸 내 이름 (없으면 OS 사용자명)
"""
import json
import os
import sys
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


def read(limit=30):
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

    lines = ["## 팀 상태 (%s 기준)" % _stamp(), "", "### 작업 중 (클레임)"]
    if claims:
        for c in claims:
            lines.append("- %s - %s (%s 시작)" % (c["user"], c["area"], c["at"]))
    else:
        lines.append("- (없음)")

    lines += ["", "### 최근 작업 로그"]
    if entries:
        for raw in entries:
            e = json.loads(raw)
            lines.append("- [%s %s] %s" % (e["at"], e["user"], e["msg"]))
    else:
        lines.append("- (없음)")

    return "\n".join(lines), True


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
  python teamctx.py claim "<영역>"     해당 영역 작업 시작 선언
  python teamctx.py unclaim "<영역>"   클레임 해제
  python teamctx.py log "<내용>"       작업 내용 한 줄 기록
"""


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

    if cmd == "read":
        if args and not args[0].isdigit():
            print("건수는 숫자여야 한다.\n%s" % USAGE, file=sys.stderr)
            return 2
        action = lambda: read(int(args[0]) if args else 30)
    elif cmd in ("claim", "unclaim", "log"):
        if not args:
            print("%s 에는 인자가 필요하다.\n%s" % (cmd, USAGE), file=sys.stderr)
            return 2
        # 따옴표 없이 여러 단어를 넘겨도 동작하도록 합친다.
        joined = " ".join(args)
        action = lambda: {"claim": claim, "unclaim": unclaim, "log": log}[cmd](joined)
    else:
        print("알 수 없는 명령: %s\n%s" % (cmd, USAGE), file=sys.stderr)
        return 2

    try:
        text, ok = action()
    except TeamctxError as e:
        print("teamctx: %s" % e, file=sys.stderr)
        return 1

    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
