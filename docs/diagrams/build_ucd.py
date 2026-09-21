# -*- coding: utf-8 -*-
"""유스케이스 다이어그램(UCD) 생성기 — SVG 를 직접 그린다.

사용법:  python build_ucd.py                (전체 생성)
         python build_ucd.py SS_UCD_020     (한 장만)

SVG 를 만들고, 크롬이 있으면 2배 해상도 PNG 까지 함께 뽑는다(한글 문서에 붙일 용도).
바꿀 것은 아래 DIAGRAMS 블록뿐이다.

표기 규칙
  · 실선(화살촉 없음) = 연관(association).
      UML 연관에는 방향이 없다. 화살표를 달면 "누가 먼저 부르는가"를 주장하게 되는데,
      SS_AC_030 은 실행 정보를 주기도 하고 중단 신호를 받기도 해서 한 방향으로 못 적는다.
      그 정보는 기술서의 기본 시나리오가 진다.
  · 점선 + 빈 화살촉  = 포함(«include»). 부르는 쪽 → 불리는 쪽.
      기본 시나리오가 다른 유스케이스를 실제로 호출할 때만 긋는다.
      전제조건이 걸려 있을 뿐인 선후 관계, 산출물을 읽기만 하는 관계는 긋지 않는다.
  · 가는 점선(화살촉 없음) = 숨은 액터의 이해관계.
  · 사각형 = 시스템 경계. 액터는 바깥에 둔다.
"""
import io
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

RY = 33.0
GAP_Y = 108.0
TOP = 100.0
MARGIN = 34.0
BOX_TOP = 28.0
LANE_STEP = 36.0

# ── 색 ──────────────────────────────────────────────
# 두 벌을 뽑는다. 밝은 판은 명세서 · PDF 에 들어가고(흰 바탕 문서라 검은 판은 안 맞는다),
# 어두운 판은 다이어그램만 따로 볼 때 쓴다. 파일명 뒤에 _dark 가 붙는다.
THEMES = {
    "light": dict(BG="#FFFFFF", INK="#14181E", ACCENT="#1B5E8C", FILL="#F1F6FA",
                  LINE="#6B7684", ACTOR="#333B45", MUTED="#5A6573", BOX="#AEB8C4"),
    "dark":  dict(BG="#0B0D10", INK="#E8ECF1", ACCENT="#9FC7E8", FILL="#12161C",
                  LINE="#8A94A3", ACTOR="#B8C4D2", MUTED="#8A94A3", BOX="#4A5562"),
}
BG = INK = ACCENT = FILL = LINE = ACTOR = MUTED = BOX = ""


def set_theme(name):
    """팔레트를 통째로 갈아끼운다. 그리기 코드는 이름만 쓰므로 여기만 바꾸면 된다."""
    global BG, INK, ACCENT, FILL, LINE, ACTOR, MUTED, BOX
    t = THEMES[name]
    BG, INK, ACCENT, FILL = t["BG"], t["INK"], t["ACCENT"], t["FILL"]
    LINE, ACTOR, MUTED, BOX = t["LINE"], t["ACTOR"], t["MUTED"], t["BOX"]


set_theme("light")

FONT = "'Malgun Gothic','맑은 고딕',sans-serif"
MONO = "Consolas,'D2Coding',monospace"


# ── 그릴 내용 ────────────────────────────────────────────
# actors : x = 액터 중심, y = 연결선이 붙는 어깨 높이
# cases  : (유스케이스 ID, 이름, [연결되는 액터 ID])
# incl   : (부르는 쪽, 불리는 쪽, 경로)   경로 = "mid" | ("R", n) | ("L", n)
DIAGRAMS = {
    "SS_UCD_010": {
        "file": "SS_UCD_010",
        "system": ("SS_ANL_010", "궤적 분석"),
        "cx": 530.0, "rx": 168.0, "w": 1258.0, "box": (330.0, 946.0),
        "lane_r": 730.0,
        "actors": {
            "SS_AC_010": {"name": "분석 담당자", "x": 95.0, "y": 424.0},
            "SS_AC_040": {"name": "공개 궤적 데이터셋", "x": 1108.0, "y": 100.0},
        },
        "cases": [
            ("SS_UCD_010-01", "궤적 데이터 적재", ["SS_AC_010", "SS_AC_040"]),
            ("SS_UCD_010-02", "궤적 품질 검증", ["SS_AC_010"]),
            ("SS_UCD_010-03", "특징 추출", ["SS_AC_010"]),
            ("SS_UCD_010-04", "예측 모델 학습", ["SS_AC_010"]),
            ("SS_UCD_010-05", "모델 성능 평가", ["SS_AC_010"]),
            ("SS_UCD_010-06", "판정 기준 도출", ["SS_AC_010"]),
            ("SS_UCD_010-07", "학습 데이터 갱신", ["SS_AC_010"]),
        ],
        # 근거는 각 유스케이스의 기본 시나리오다. 통로는 걸치는 구간이 긴 것이 바깥이다.
        #  07 2) 신규 실행을 선별한다 → 품질 검증 02 가 그 일을 한다
        #  07 6) "예측 모델 학습 04 와 모델 성능 평가 05 를 재수행한다"
        #  06 2) "각 시점에서 특징을 산출하고(03) 모델을 학습하여(04) 평가한다(05)"
        "incl": [
            ("SS_UCD_010-07", "SS_UCD_010-02", ("R", 5)),
            ("SS_UCD_010-07", "SS_UCD_010-04", ("R", 4)),
            ("SS_UCD_010-06", "SS_UCD_010-03", ("R", 3)),
            ("SS_UCD_010-07", "SS_UCD_010-05", ("R", 2)),
            ("SS_UCD_010-06", "SS_UCD_010-04", ("R", 1)),
            ("SS_UCD_010-06", "SS_UCD_010-05", ("R", 0)),
        ],
    },

    "SS_UCD_020": {
        "file": "SS_UCD_020",
        "system": ("SS_MON_020", "실행 감시"),
        "cx": 560.0, "rx": 168.0, "w": 1100.0, "box": (312.0, 822.0),
        "lane_r": 790.0,
        "actors": {
            # 020 기술서 4건 모두 '주요 액터' 칸에 SS_AC_030 을 적어 두었고
            # 기본 시나리오도 에이전트가 먼저 움직인다. 그래서 왼쪽에 둔다.
            "SS_AC_030": {"name": "AI 코딩 에이전트", "x": 120.0, "y": 282.0},
            "SS_AC_020": {"name": "운영자", "x": 962.0, "y": 120.0},
            "SS_AC_050": {"name": "에이전트 사용자", "x": 962.0, "y": 300.0,
                          "hidden": True},
        },
        "cases": [
            ("SS_UCD_020-01", "에이전트 실행 감시", ["SS_AC_030", "SS_AC_020"]),
            ("SS_UCD_020-02", "중단 여부 판정", ["SS_AC_030", "SS_AC_050"]),
            ("SS_UCD_020-03", "실행 중단", ["SS_AC_030", "SS_AC_050"]),
            ("SS_UCD_020-04", "감시 이력 기록", ["SS_AC_030"]),
        ],
        # 01 기본 6) "중단 여부 판정 020-02 을 호출한다"
        # 02 기본 7) "STOP인 경우 실행 중단 020-03 을 수행한다"
        # 03 기본 5) "중단 이력을 기록한다 020-04"
        # 04 주요 액터 칸 "이 유스케이스는 020-02 · 020-03 이 호출한다"
        "incl": [
            ("SS_UCD_020-01", "SS_UCD_020-02", "mid"),
            ("SS_UCD_020-02", "SS_UCD_020-03", "mid"),
            ("SS_UCD_020-03", "SS_UCD_020-04", "mid"),
            ("SS_UCD_020-02", "SS_UCD_020-04", ("R", 0)),
        ],
    },

    "SS_UCD_030": {
        "file": "SS_UCD_030",
        "system": ("SS_OPS_030", "운영 관리"),
        "cx": 540.0, "rx": 168.0, "w": 800.0, "box": (296.0, 766.0),
        "lane_r": 736.0,
        "actors": {
            "SS_AC_020": {"name": "운영자", "x": 112.0, "y": 208.0},
        },
        "cases": [
            ("SS_UCD_030-01", "중단 정책 적용", ["SS_AC_020"]),
            ("SS_UCD_030-02", "감시 결과 조회", ["SS_AC_020"]),
            ("SS_UCD_030-03", "운영 통계 확인", ["SS_AC_020"]),
        ],
        # 030-01 이 SS_UCD_010-06 의 곡선을 '읽는' 것은 산출물 참조이지 호출이 아니다.
        "incl": [],
    },
}


def edge(cx, cy, rx, ax, ay, pad=0.0):
    """타원 중심(cx,cy)에서 점(ax,ay) 방향의 타원 경계점."""
    dx, dy = ax - cx, ay - cy
    k = math.hypot(dx / rx, dy / RY)
    if k == 0:
        return cx, cy
    t = (1.0 / k) + (pad / math.hypot(dx, dy))
    return cx + dx * t, cy + dy * t


def actor_glyph(x, y, aid, name):
    """스틱 피겨 한 명. y 는 어깨(연결선이 붙는) 높이."""
    top = y - 28.0
    g = ['<circle cx="%.1f" cy="%.1f" r="9.5" fill="#fff" stroke="%s" stroke-width="1.9"/>'
         % (x, top + 9.5, ACTOR),
         '<path d="M%.1f %.1f V%.1f M%.1f %.1f H%.1f M%.1f %.1f L%.1f %.1f '
         'M%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" stroke-width="1.9" '
         'stroke-linecap="round"/>'
         % (x, top + 19, top + 44, x - 15, y, x + 15,
            x, top + 44, x - 13, top + 63, x, top + 44, x + 13, top + 63, ACTOR),
         '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="14.5" font-weight="600" '
         'fill="%s">%s</text>' % (x, top + 84, INK, name),
         '<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-size="11.5" '
         'fill="%s">%s</text>' % (x, top + 101, MONO, MUTED, aid)]
    return "\n  ".join(g), top + 101


def elbow(x0, y_from, y_to, lane, r=11.0):
    """오른쪽 통로를 돌아가는 ㄷ 자 경로."""
    s = -1 if y_to < y_from else 1
    return ("M%.1f %.1f H%.1f Q%.1f %.1f %.1f %.1f V%.1f Q%.1f %.1f %.1f %.1f H%.1f"
            % (x0, y_from, lane - r, lane, y_from, lane, y_from + s * r,
               y_to - s * r, lane, y_to, lane - r, y_to, x0 + 4))


def build(key, suffix=""):
    d = DIAGRAMS[key]
    cx, rx, W = d["cx"], d["rx"], d["w"]
    box_l, box_r = d["box"]
    cases = d["cases"]
    ys = [TOP + GAP_Y * i for i in range(len(cases))]
    ypos = {uid: y for y, (uid, _n, _a) in zip(ys, cases)}

    box_bottom = ys[-1] + RY + 22.0
    height = box_bottom
    for a in d["actors"].values():
        height = max(height, a["y"] - 28.0 + 106.0)
    height += MARGIN

    o = []
    o.append('<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" '
             'viewBox="0 0 %.0f %.0f" font-family=%s>'
             % (W, height, W, height, '"%s"' % FONT))
    o.append('<defs><marker id="inc" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="11" '
             'markerHeight="11" orient="auto-start-reverse">'
             '<path d="M0.6 0.8 L9.6 5 L0.6 9.2" fill="none" stroke="%s" stroke-width="1.5" '
             'stroke-linecap="round" stroke-linejoin="round"/></marker></defs>' % ACCENT)
    o.append('<rect width="100%%" height="100%%" fill="%s"/>' % BG)

    # 시스템 경계
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="none" '
             'stroke="%s" stroke-width="1.4"/>'
             % (box_l, BOX_TOP, box_r - box_l, box_bottom - BOX_TOP, BOX))
    sid, sname = d["system"]
    o.append('<text x="%.1f" y="%.1f" font-size="14" font-weight="600" fill="%s">%s</text>'
             % (box_l + 16, BOX_TOP + 24, MUTED, sname))
    o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="11.5" fill="%s">%s</text>'
             % (box_l + 16 + len(sname) * 14 + 10, BOX_TOP + 24, MONO, BOX, sid))

    # 연관 — 타원 아래로 깔리게 먼저
    for y, (uid, _n, links) in zip(ys, cases):
        for aid in links:
            a = d["actors"][aid]
            hx = a["x"] + (16.0 if a["x"] < cx else -16.0)
            hy = a["y"]
            ex, ey = edge(cx, y, rx, hx, hy, pad=2.0)
            dash = ' stroke-dasharray="4 4"' if a.get("hidden") else ""
            wdt = 1.0 if a.get("hidden") else 1.3
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                     'stroke-width="%.1f"%s/>' % (hx, hy, ex, ey, LINE, wdt, dash))

    # 포함
    for src, dst, route in d.get("incl", []):
        y0, y1 = ypos[src], ypos[dst]
        if route == "mid":
            s = 1 if y1 > y0 else -1
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                     'stroke-width="1.3" stroke-dasharray="6 4" marker-end="url(#inc)"/>'
                     % (cx, y0 + s * (RY + 3), cx, y1 - s * (RY + 5), ACCENT))
            ym = (y0 + y1) / 2.0
            o.append('<rect x="%.1f" y="%.1f" width="62" height="15" fill="%s"/>'
                     % (cx + 11, ym - 11, BG))
            o.append('<text x="%.1f" y="%.1f" font-size="10.5" fill="%s">'
                     '&#171;include&#187;</text>' % (cx + 14, ym + 1, ACCENT))
        else:
            side, n = route
            lane = d["lane_r"] + LANE_STEP * n
            o.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.3" '
                     'stroke-dasharray="6 4" marker-end="url(#inc)"/>'
                     % (elbow(cx + rx + 2, y0, y1, lane), ACCENT))
            ym = (y0 + y1) / 2.0
            o.append('<rect x="%.1f" y="%.1f" width="17" height="62" fill="%s"/>'
                     % (lane - 8.5, ym - 31, BG))
            o.append('<text x="%.1f" y="%.1f" font-size="10.5" fill="%s" text-anchor="middle" '
                     'transform="rotate(-90 %.1f %.1f)">&#171;include&#187;</text>'
                     % (lane + 3.5, ym, ACCENT, lane + 3.5, ym))

    # 타원
    for y, (uid, name, _l) in zip(ys, cases):
        o.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" stroke="%s" '
                 'stroke-width="1.7"/>' % (cx, y, rx, RY, FILL, ACCENT))
        o.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-size="11.5" '
                 'fill="%s">%s</text>' % (cx, y - 6, MONO, ACCENT, uid))
        o.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="15" font-weight="600" '
                 'fill="%s">%s</text>' % (cx, y + 15, INK, name))

    for aid, a in d["actors"].items():
        g, _ = actor_glyph(a["x"], a["y"], aid, a["name"])
        o.append("  " + g)

    o.append("</svg>")
    path = os.path.join(HERE, d["file"] + suffix + ".svg")
    io.open(path, "w", encoding="utf-8").write("\n".join(o) + "\n")
    print("%-16s %.0f x %.0f   유스케이스 %d · 액터 %d · 포함 %d"
          % (os.path.basename(path), W, height, len(cases), len(d["actors"]),
             len(d.get("incl", []))))
    return path, W, height


CHROME = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def to_png(svg_path, w, h, scale=2):
    exe = next((c for c in CHROME if os.path.exists(c)), None)
    if exe is None:
        print("   (크롬을 찾지 못해 PNG 는 건너뜀 — SVG 를 브라우저에서 열어 저장하면 된다)")
        return None
    png = os.path.splitext(svg_path)[0] + ".png"
    subprocess.run([exe, "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                    "--default-background-color=" + BG.lstrip("#") + "FF",
                    "--window-size=%d,%d" % (w, h),
                    "--force-device-scale-factor=%d" % scale,
                    "--virtual-time-budget=6000",
                    "--screenshot=" + png,
                    "file:///" + svg_path.replace("\\", "/")], capture_output=True)
    print("   -> %s  (%dx%d)" % (os.path.basename(png), w * scale, h * scale))
    return png


if __name__ == "__main__":
    # 인자로 테마를 고를 수 있다: light | dark | both(기본)
    args = sys.argv[1:]
    themes = ["light", "dark"]
    if args and args[0] in ("light", "dark", "both"):
        themes = ["light", "dark"] if args[0] == "both" else [args[0]]
        args = args[1:]
    keys = args or list(DIAGRAMS)
    for theme in themes:
        set_theme(theme)
        suffix = "" if theme == "light" else "_dark"
        print("── %s ──" % theme)
        for k in keys:
            p, w, h = build(k, suffix)
            to_png(p, int(w), int(h))
