"""docs/14_계획서_회의안건.md 를 보기용 .html 과 A4 .pdf 로 만든다.

사용: python docs/14_계획서_회의안건_변환.py
  .md 를 고친 뒤 다시 돌린다. .html·.pdf 를 직접 고치면 .md·claude.ai 문서와 판이 갈린다.

- 이 문서가 쓰는 마크다운만 다룬다: 제목(# ## ###), 문단, 목록(4칸 들여쓰기로 중첩), 표,
  **굵게**, `코드`. 모르는 모양이 나오면 조용히 넘기지 않고 멈춘다.
- 문장은 바꾸지 않고 배치만 바꾼다. 안건 문장은 사용자가 하나씩 확인한 것이라서, 만든 뒤
  .md 와 .html 의 글자를 순서대로 대조해 하나라도 빠지거나 더해졌으면 쓰지 않고 멈춘다.
- PDF 는 설치된 Chrome(없으면 Edge)의 headless 인쇄로 만든다. 따로 설치할 것이 없다.
"""
import html
import re
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path

FIELD_CLASS = {
    "정할 것": "ask",
    "초안은 지금": "now",
    "걸리는 점": "issue",
    "판단 재료": "data",
    "선택지": "options",
    "제안": "proposal",
    "왜 지금": "why",
    "정하면 고칠 곳": "fix",
    "정하지 않고 옮겨 적으면 되는 것": "copy",
}
SECTION_ID = {"이 회의에서 할 일": "agenda", "정할 것": "decide", "혼자 고칠 것": "solo"}
AGENDA_TARGET = {"1": "#d1", "2": "#d2", "3": "#d3", "4": "#d4", "5": "#d5", "6": "#solo"}

LIST_RE = re.compile(r"^( *)(- |\d+\. )(.*)$")
FIELD_RE = re.compile(r"^\*\*(.+?)\*\*(?::\s*(.*))?$")
H3_RE = re.compile(r"^(\d+)\. (.+?) · (\d+분)$")
KEY_RE = re.compile(r"^([A-Z])\. (.+)$")
LEAD_RE = re.compile(r"^([^:]{1,12}): (.+)$")


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)


def lead(s):
    """'초안대로: …', '1번: …' 처럼 짧은 머리말이 있으면 머리말만 굵게."""
    m = LEAD_RE.match(s)
    return f"<strong>{inline(m[1])}:</strong> {inline(m[2])}" if m else inline(s)


def tree(flat):
    root = {"children": []}
    stack = [(-1, root)]
    for level, ordered, text in flat:
        node = {"text": text, "ordered": ordered, "children": []}
        while stack[-1][0] >= level:
            stack.pop()
        stack[-1][1]["children"].append(node)
        stack.append((level, node))
    return root["children"]


def parse(src):
    src = re.sub(r"^\s*<!--.*?-->\s*", "", src, flags=re.S)
    lines = src.splitlines()
    blocks, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            blocks.append((f"h{level}", line[level:].strip()))
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            blocks.append(("table", rows[0], rows[2:]))  # rows[1] 은 | --- | 구분선
        elif LIST_RE.match(line):
            flat = []
            while i < len(lines) and (m := LIST_RE.match(lines[i])):
                flat.append((len(m[1]) // 4, m[2] != "- ", m[3]))
                i += 1
            blocks.append(("list", tree(flat)))
        else:
            para = []
            while (i < len(lines) and lines[i].strip()
                   and not lines[i].startswith(("#", "|")) and not LIST_RE.match(lines[i])):
                para.append(lines[i].strip())
                i += 1
            blocks.append(("p", " ".join(para)))
    return blocks


def ul(nodes, fmt=inline):
    tag = "ol" if nodes[0]["ordered"] else "ul"
    items = "".join(
        f"<li>{fmt(n['text'])}{ul(n['children']) if n['children'] else ''}</li>" for n in nodes)
    return f"<{tag}>{items}</{tag}>"


def table(head, rows, cls=""):
    th = "".join(f"<th>{inline(h)}</th>" for h in head)
    body = "".join(
        "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
    return (f'<div class="table-wrap"><table{cls}><thead><tr>{th}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def agenda(head, rows):
    th = (f"<th>{inline(head[0])}</th><th>{inline(head[1])}</th>"
          f'<th class="time">{inline(head[2])}</th>')
    out = []
    for num, what, time in rows:
        title, dash, sub = what.partition(" — ")
        text = f"<strong>{inline(title)}</strong>"
        if dash:
            text += f' <span class="sub">— {inline(sub)}</span>'
        if num in AGENDA_TARGET:
            text = f'<a href="{AGENDA_TARGET[num]}">{text}</a>'
            out.append(f'<tr><td class="num"><span class="dot">{num}</span></td>'
                       f'<td>{text}</td><td class="time">{inline(time)}</td></tr>')
        else:
            out.append(f'<tr class="spare"><td class="num"><span class="dot none">{inline(num)}</span></td>'
                       f'<td>{text}</td><td class="time">{inline(time)}</td></tr>')
    return (f'<div class="table-wrap"><table class="agenda"><thead><tr>{th}</tr></thead>'
            f'<tbody>{"".join(out)}</tbody></table></div>')


def keyed(text):
    m = KEY_RE.match(text)
    return f'<span class="key">{m[1]}</span><div>{lead(m[2])}</div>' if m else None


def options(nodes):
    out = []
    for n in nodes:
        row = keyed(n["text"])
        if row is None or n["children"]:
            raise ValueError(f"선택지 모양이 예상과 다름: {n['text']}")
        out.append(f'<div class="opt">{row}</div>')
    return f'<div class="opts">{"".join(out)}</div>'


def field(label, parts):
    cls = FIELD_CLASS.get(label, "plain")
    head = f'<div class="label">{html.escape(label)}</div>' if label else ""
    return f'<div class="field {cls}">{head}<div class="body">{"".join(parts)}</div></div>'


def card(h3, blocks):
    m = H3_RE.match(h3)
    if not m:
        raise ValueError(f"안건 제목 모양이 예상과 다름: {h3}")
    num, title, time = m[1], m[2], m[3]
    fields = []  # [label, parts]
    for b in blocks:
        if b[0] == "list":
            for n in b[1]:
                fm = FIELD_RE.match(n["text"])
                if not fm or fm[1] not in FIELD_CLASS:
                    raise ValueError(f"항목 머리말을 모름: {n['text']}")
                label, body = fm[1], fm[2]
                parts = []
                if body:
                    row = keyed(body) if label == "제안" else None
                    # <p> 안에 <div> 를 넣으면 브라우저가 <p> 를 먼저 닫아 A 와 문장이 두 줄로 갈린다
                    parts.append(f'<div class="pick">{row}</div>' if row else f"<p>{inline(body)}</p>")
                if n["children"]:
                    if label == "선택지":
                        parts.append(options(n["children"]))
                    else:
                        parts.append(ul(n["children"], lead if label == "제안" else inline))
                fields.append([label, parts])
        elif b[0] == "table":
            fields[-1][1].append(table(b[1], b[2]))  # 표는 바로 앞 항목(판단 재료)에 딸린 것
        elif b[0] == "p":
            fields.append([None, [f"<p>{inline(b[1])}</p>"]])
        else:
            raise ValueError(f"안건 안에서 모르는 블록: {b[0]}")
    rows = "".join(field(label, parts) for label, parts in fields)
    return (f'<section class="item" id="d{num}"><header class="item-head">'
            f'<span class="num">{num}</span><h3>{inline(title)}</h3>'
            f'<span class="time">{time}</span></header><div class="fields">{rows}</div></section>')


def render(blocks):
    out, i, section = [], 0, None
    while i < len(blocks):
        kind = blocks[i][0]
        if kind == "h1":
            out.append(f'<header class="doc-head"><h1>{inline(blocks[i][1])}</h1>')
            if i + 1 < len(blocks) and blocks[i + 1][0] == "p":
                out.append(f'<p class="meta">{inline(blocks[i + 1][1])}</p>')
                i += 1
            out.append("</header>")
            i += 1
        elif kind == "h2":
            section = blocks[i][1]
            out.append(f'<h2 id="{SECTION_ID.get(section, "ref")}">{inline(section)}</h2>')
            i += 1
        elif kind == "h3":
            j = i + 1
            while j < len(blocks) and blocks[j][0] not in ("h2", "h3"):
                j += 1
            out.append(card(blocks[i][1], blocks[i + 1:j]))
            i = j
        elif kind == "table":
            _, head, rows = blocks[i]
            if section == "이 회의에서 할 일":
                out.append(agenda(head, rows))
            elif section == "혼자 고칠 것":
                out.append(table(head, rows, ' class="fixes"'))
            else:
                out.append(table(head, rows))
            i += 1
        elif kind == "list":
            out.append(f'<div class="notes">{ul(blocks[i][1])}</div>')
            i += 1
        elif kind == "p":
            out.append(f"<p>{inline(blocks[i][1])}</p>")
            i += 1
        else:
            raise ValueError(f"모르는 블록: {kind}")
    return "\n".join(out)


CSS = """
:root {
  color-scheme: light dark;
  --bg: #f5f6f8;
  --paper: #ffffff;
  --fg: #1b2130;
  --muted: #586174;
  --faint: #8b93a3;
  --line: #e0e3e9;
  --soft: #f2f4f7;
  --accent: #2b59d3;
  --accent-soft: #eef3ff;
  --warn: #9b4a06;
}
@media screen and (prefers-color-scheme: dark) {
  :root {
    --bg: #111418;
    --paper: #191d24;
    --fg: #e5e8ee;
    --muted: #a2abba;
    --faint: #737c8c;
    --line: #2c323d;
    --soft: #20252e;
    --accent: #8eaeff;
    --accent-soft: #1d2740;
    --warn: #f0b37c;
  }
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--fg);
  font-family: "Pretendard Variable", Pretendard, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", system-ui, sans-serif;
  font-size: 15.5px;
  line-height: 1.7;
  word-break: keep-all;
  overflow-wrap: break-word;
}
main { max-width: 880px; margin: 0 auto; padding: 44px 20px 72px; }
p { margin: 0 0 10px; }
a { color: inherit; }
code {
  font-family: inherit;
  font-size: .93em;
  background: var(--soft);
  border: 1px solid var(--line);
  border-radius: 4px;
  padding: 0 .35em;
  overflow-wrap: anywhere;
}

.doc-head { padding-bottom: 14px; margin-bottom: 26px; border-bottom: 2px solid var(--fg); }
h1 { font-size: 27px; line-height: 1.35; letter-spacing: -.015em; margin: 0 0 4px; }
.meta { color: var(--muted); font-size: 14px; margin: 0; }
h2 { font-size: 20px; letter-spacing: -.01em; margin: 46px 0 12px; scroll-margin-top: 16px; }
.doc-head + h2 { margin-top: 0; }

.notes { background: var(--paper); border: 1px solid var(--line); border-left: 3px solid var(--accent); border-radius: 8px; padding: 10px 16px; margin: 14px 0 16px; }
.notes ul { margin: 0; padding-left: 1.1em; }

.table-wrap { background: var(--paper); border: 1px solid var(--line); border-radius: 10px; overflow-x: auto; margin: 12px 0; }
table { width: 100%; border-collapse: collapse; font-size: 14.5px; line-height: 1.6; }
th, td { text-align: left; vertical-align: top; padding: 9px 12px; border-top: 1px solid var(--line); }
thead th { border-top: 0; background: var(--soft); color: var(--muted); font-size: 12.5px; font-weight: 700; white-space: nowrap; }

.agenda td { vertical-align: middle; }
.agenda td.num { width: 3.4em; }
.agenda .time { width: 5em; text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
.agenda a { display: block; text-decoration: none; }
.agenda a:hover strong { text-decoration: underline; }
.agenda .sub { color: var(--muted); }
.agenda tr.spare td { color: var(--faint); }
.dot { display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: var(--accent-soft); color: var(--accent); font-size: 12.5px; font-weight: 700; }
.dot.none { background: none; color: var(--faint); }

.item { background: var(--paper); border: 1px solid var(--line); border-radius: 12px; margin: 16px 0 20px; overflow: hidden; scroll-margin-top: 16px; }
.item-head { display: flex; align-items: center; gap: 12px; padding: 13px 18px; background: var(--soft); border-bottom: 1px solid var(--line); }
.item-head .num { flex: none; display: grid; place-items: center; width: 30px; height: 30px; border-radius: 50%; background: var(--accent); color: #fff; font-weight: 700; }
.item-head h3 { flex: 1; margin: 0; font-size: 18.5px; letter-spacing: -.01em; }
.item-head .time { flex: none; font-size: 13px; color: var(--muted); background: var(--paper); border: 1px solid var(--line); border-radius: 999px; padding: 1px 11px; }

.field { display: grid; grid-template-columns: 8.2em minmax(0, 1fr); gap: 4px 18px; padding: 12px 18px; border-top: 1px solid var(--line); }
.field:first-child { border-top: 0; }
.field .label { font-size: 13px; font-weight: 700; color: var(--muted); line-height: 1.5; padding-top: 3px; }
.field .body > :last-child { margin-bottom: 0; }
.field .body ul, .field .body ol { margin: 0 0 8px; padding-left: 1.3em; }
.field .body li + li { margin-top: 3px; }
.field .table-wrap { margin: 8px 0 0; }
.field.ask .label { color: var(--accent); }
.field.ask .body > p { font-weight: 700; font-size: 16.5px; }
.field.issue .label { color: var(--warn); }
.field.proposal { background: var(--accent-soft); }
.field.proposal .label { color: var(--accent); }

.opts { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px; }
.opt { display: flex; gap: 10px; align-items: flex-start; background: var(--paper); border: 1px solid var(--line); border-radius: 9px; padding: 10px 12px; }
.pick { display: flex; gap: 10px; align-items: flex-start; margin: 0 0 10px; }
.key { flex: none; display: inline-grid; place-items: center; width: 24px; height: 24px; margin-top: 1px; border: 1.5px solid currentColor; border-radius: 6px; font-size: 13px; font-weight: 700; line-height: 1; }

table.fixes th:nth-child(1) { width: 15%; }
table.fixes th:nth-child(2) { width: 29%; }
table.fixes th:nth-child(4) { width: 11%; }
table.fixes td:nth-child(4) { background: var(--soft); min-width: 4.5em; }

@media (max-width: 640px) {
  body { font-size: 15px; }
  main { padding: 28px 16px 56px; }
  h1 { font-size: 23px; }
  .item-head { padding: 12px 14px; }
  .field { grid-template-columns: 1fr; padding: 11px 14px; }
  table.fixes { min-width: 640px; }
}

@page {
  size: A4;
  margin: 14mm 14mm 16mm;
  @bottom-center { content: counter(page) " / " counter(pages); font-size: 8.5pt; color: #8b93a3; }
}
@media print {
  :root { --bg: #ffffff; }
  body { font-size: 10pt; line-height: 1.6; }
  main { max-width: none; padding: 0; }
  h1 { font-size: 18pt; }
  h2 { font-size: 13.5pt; margin: 20pt 0 8pt; break-after: avoid; }
  .item { margin: 10pt 0 14pt; border-radius: 8px; }
  .item-head { padding: 8pt 12pt; break-after: avoid; }
  .item-head h3 { font-size: 12pt; }
  .field { padding: 7pt 12pt; }
  .field.ask .body > p { font-size: 10.8pt; }
  table { font-size: 9.3pt; }
  .doc-head, .notes, .field, .opt, tr { break-inside: avoid; }
}
"""

PAGE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<!-- {src} 에서 {tool} 로 만든 보기용 사본. Drive 에는 올리지 않는다(사용자 지시, 2026-09-27).
     내용은 .md 를 고치고 {tool} 를 다시 돌려 고친다. 이 파일을 직접 고치면 .md·claude.ai 문서와 판이 갈린다. -->
<style>{css}</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""


class _Text(HTMLParser):
    """<body> 안의 글자만 모은다(<style>·<title> 제외)."""

    def __init__(self):
        super().__init__()
        self.parts, self.skip, self.in_body = [], 0, False

    def handle_starttag(self, tag, attrs):
        self.in_body |= tag == "body"
        self.skip += tag in ("style", "script", "title")

    def handle_endtag(self, tag):
        self.skip -= tag in ("style", "script", "title")

    def handle_data(self, data):
        if self.in_body and not self.skip:
            self.parts.append(data)


def check(md, page):
    """.md 의 글자(한글·영문·숫자)가 .html 에 같은 순서로 빠짐없이, 더한 것 없이 들어갔는지 본다.
    문장부호·공백·마크다운 기호는 배치가 바뀌면 달라지므로 빼고 비교한다."""
    def norm(s):
        return re.sub(r"[^0-9A-Za-z가-힣]", "", s)
    md = re.sub(r"^\s*<!--.*?-->\s*", "", md, flags=re.S)
    md = re.sub(r"(?m)^ *\d+\. (?=\S)", "", md)  # 번호 목록의 번호는 html 에서 CSS 가 그린다
    p = _Text()
    p.feed(page)
    a, b = norm(md), norm("".join(p.parts))
    if a != b:
        i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
        raise SystemExit(f"글자 불일치 @{i} — html 을 쓰지 않음\n md  : {a[max(0, i - 30):i + 30]}"
                         f"\n html: {b[max(0, i - 30):i + 30]}")
    return len(a)


BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def print_pdf(html_path, pdf_path):
    exe = next((b for b in BROWSERS if Path(b).exists()), None)
    if exe is None:
        return False
    # 켜 둔 Chrome 과 프로필이 겹치지 않게 빈 프로필로 띄운다
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run",
                        f"--user-data-dir={prof}", "--no-pdf-header-footer",
                        f"--print-to-pdf={pdf_path}", html_path.resolve().as_uri()],
                       check=True, timeout=120, capture_output=True)
    return pdf_path.exists()


def main():
    src = Path(__file__).resolve().with_name("14_계획서_회의안건.md")
    out_html, out_pdf = src.with_suffix(".html"), src.with_suffix(".pdf")
    md = src.read_text(encoding="utf-8")
    blocks = parse(md)
    title = next(text for kind, text, *_ in blocks if kind == "h1")
    page = PAGE.format(title=html.escape(title), src=src.name, tool=Path(__file__).name,
                       css=CSS.strip(), body=render(blocks))
    n = check(md, page)
    out_html.write_text(page, encoding="utf-8", newline="\n")
    pdf = print_pdf(out_html, out_pdf)
    print(f"{out_html.name} (글자 {n}개 대조 일치)"
          + (f", {out_pdf.name}" if pdf else ", PDF 는 Chrome·Edge 를 찾지 못해 건너뜀"))


if __name__ == "__main__":
    main()
