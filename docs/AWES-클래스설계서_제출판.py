# -*- coding: utf-8 -*-
"""클래스 설계서 제출판을 편집본 docx 에서 만든다.

사용법:  python docs/AWES-클래스설계서_변환.py            (md → 편집본 docx, 먼저 돌린다)
         python docs/AWES-클래스설계서_제출판.py <버전>     예: 1.2
출력:    드라이브_업로드/제출본/AWES-클래스설계서-<버전>.docx  (docx 그대로 내므로 변환대기를 거치지 않는다)

제출판은 교수님이 읽는 판이라 작업 경과(요구사항 몇 판에서 더해졌는지, 확정 날짜, 저장소 경로)를 뺀다
(2026-11-02 사용자 결정, 컴포넌트 설계서 제출판과 같은 기준). 설계 내용은 건드리지 않고, 편집본 md 에는
그대로 둔다. 0절(결정 사항 · 판별 변경 내역)은 변환 스크립트가 이미 docx 에 넣지 않는다.
편집본의 문구가 바뀌면 아래 assert 가 멈춘다. 멈추면 그 줄을 새 문구에 맞춘다.
"""
import os
import re
import sys
import zipfile

from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "AWES-클래스설계서.docx")
OUT = os.path.join(HERE, "..", "드라이브_업로드", "제출본", "AWES-클래스설계서-%s.docx")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

# (옛 문구, 새 문구, 나오는 횟수)
REPLACE = [
    (", 요구사항 1.2)", ")", 4),
    ("(docs/17 PoC: ", "(", 1),
    ("(계획서 IS-03, 2026.10.31)", "(계획서 IS-03)", 1),
    ("(계획서 IS-01, 2026.10.31 확정)", "(계획서 IS-01)", 1),
    # 2026-12-05 제출본 일괄 교체 때 더함 — 1.6 이후 본문에 생긴 집계 파일 경로. LEFTOVER 에 data/ 가 없어 걸리지 않았다
    ("(data/_양성률.txt 의 재라벨링과 같은 방법)", "(공개 데이터 양성률 집계의 재라벨링과 같은 방법)", 1),
]
# 다 고친 뒤 남아 있으면 안 되는 표기. 개정이력 행은 양식이라 예외다(건드리지 않는다)
LEFTOVER = re.compile(r"요구사항 1\.\d\)|docs/|data/|src/|AGENTS\.md|편집본|\.md\b|2026\.10\.31[ )]")
HISTORY_ROW = re.compile(r"요구사항 1\.2 · 1\.3 의 요구사항 ID")


def main(version):
    out = OUT % version
    z = zipfile.ZipFile(SRC)
    infos = z.infolist()
    files = {i.filename: z.read(i.filename) for i in infos}
    z.close()
    root = etree.fromstring(files["word/document.xml"])
    ts = list(root.iter("{%s}t" % W))
    # 표지 식별자가 곧 문서 안 버전이다 — 파일 이름과 어긋난 판이 나오지 않게 여기서 멈춘다
    assert any(t.text == "AWES-클래스설계서-%s" % version for t in ts), "편집본 버전이 %s 가 아님" % version
    for old, new, count in REPLACE:
        hits = [t for t in ts if old in (t.text or "")]
        assert len(hits) == count, "편집본 문구가 달라짐(%d곳): %s" % (len(hits), old)
        for t in hits:
            t.text = t.text.replace(old, new)
    bad = [t.text for t in ts if t.text and LEFTOVER.search(t.text) and not HISTORY_ROW.search(t.text)]
    assert not bad, "작업 경과 표기가 남음: %s" % bad
    files["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as o:
        for i in infos:
            o.writestr(i, files[i.filename], compress_type=i.compress_type)
    print("->", os.path.normpath(out))


if __name__ == "__main__":
    main(sys.argv[1])
