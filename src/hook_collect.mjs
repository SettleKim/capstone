// 상용 에이전트(Claude Code)의 도구 사용 분포를 재기 위한 수집 훅.
//
// 수집 이벤트
//   PostToolUse         도구 호출 성공
//   PostToolUseFailure  도구 호출 실패 — 오류 횟수의 출처
// PreToolUse 는 쓰지 않는다. 위 둘로 같은 정보가 다 오고 호출이 절반이다.
//
// 기록하지 않는 것 (QUR.SEC.001)
//   명령 문자열 · 파일 경로 · 파일 내용 · 도구 출력 본문 · 프롬프트.
//   길이와 해시만 남긴다. 셸 명령은 실제로 일하는 토큰(pytest, ls 같은 실행 파일
//   이름)만, 그것도 영숫자로 이루어진 경우에 한해 남긴다.
//
// 설치 — 사용자 수준 C:\Users\<you>\.claude\settings.json 에:
//   "hooks": {
//     "PostToolUse":        [{ "hooks": [{ "type": "command",
//       "command": "node C:/Users/ggsej/Desktop/capstone/src/hook_collect.mjs" }] }],
//     "PostToolUseFailure": [{ "hooks": [{ "type": "command",
//       "command": "node C:/Users/ggsej/Desktop/capstone/src/hook_collect.mjs" }] }]
//   }

import { appendFileSync, mkdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const OUT = join(dirname(dirname(fileURLToPath(import.meta.url))), "data", "collected.jsonl");

const SAFE = /^[A-Za-z0-9][A-Za-z0-9._+-]{0,31}$/;
// 껍데기 — 이 뒤에 오는 것이 진짜 명령이다.
const WRAPPER = new Set(["sudo", "env", "time", "nohup", "xargs", "nice", "timeout"]);
// 자리 이동·환경 설정 — 그 자체로는 아무 일도 하지 않으므로 건너뛴다.
const NAV = new Set(["cd", "pushd", "popd", "export", "set", "source", ".", "unset"]);

/**
 * 셸 명령에서 실제로 일하는 첫 토큰. 의미 기반 사상(미결 04 ①)의 재료다.
 * `cd foo && pytest -q` 는 pytest 로 잡아야 한다 — cd 로 잡으면 전부 cd 가 된다.
 */
function verbOf(tin) {
  const cmd = tin && tin.command;
  if (typeof cmd !== "string" || !cmd.trim()) return null;
  const segs = cmd.split(/&&|\|\||;|\n|\|/).map((s) => s.trim()).filter(Boolean);
  for (const seg of segs) {
    const parts = seg.split(/\s+/).filter((t) => !/^[A-Za-z_][A-Za-z0-9_]*=/.test(t));
    if (!parts.length) continue;
    let k = 0;
    let head = parts[k++].split(/[/\\]/).pop();
    while (WRAPPER.has(head) && parts[k]) head = parts[k++].split(/[/\\]/).pop();
    if (NAV.has(head)) continue;
    return SAFE.test(head) ? head : "other";
  }
  return "nav"; // 전부 자리 이동뿐이었다
}

/** 도구 결과 본문. 필드 이름이 하네스마다 다를 수 있어 후보를 훑는다. */
function textOf(v) {
  if (v == null) return "";
  if (typeof v === "string") return v;
  if (Array.isArray(v)) return v.map(textOf).join("");
  if (typeof v === "object") {
    if (typeof v.text === "string") return v.text;
    if (typeof v.content === "string") return v.content;
    if (Array.isArray(v.content)) return v.content.map(textOf).join("");
    if (typeof v.stdout === "string") return v.stdout + (v.stderr || "");
    if (typeof v.output === "string") return v.output;
    return JSON.stringify(v);
  }
  return String(v);
}

let raw = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  try {
    const p = JSON.parse(raw);
    const tin = p.tool_input && typeof p.tool_input === "object" ? p.tool_input : {};
    const args = JSON.stringify(tin, Object.keys(tin).sort());
    // 실측(2026-09-19): PostToolUse 는 tool_response 로 온다. Bash 는
    // {stdout, stderr, interrupted, isImage, noOutputExpected} 모양이다.
    // PostToolUseFailure 에는 결과 대신 error 가 온다. 문서 예시(tool_output)와
    // 다르므로 빌드가 바뀔 것에 대비해 후보를 훑는다.
    const CAND = ["tool_response", "tool_output", "tool_result", "result", "output", "error"];
    const hit = CAND.find((k) => p[k] !== undefined);
    const res = hit ? p[hit] : undefined;
    const row = {
      sid: p.session_id || "unknown",
      ts: Date.now() / 1000,
      tool: p.tool_name || "unknown",
      verb: verbOf(tin),
      arglen: args.length,
      arghash: createHash("sha1").update(args).digest("hex").slice(0, 16),
      obslen: textOf(res).length,
      err: p.hook_event_name === "PostToolUseFailure" ? 1 : 0,
      // 사람이 끊은 것과 에이전트가 실패한 것은 다르다. 오류 발생 비율에서 갈라내야 한다.
      intr: (p.is_interrupt === true || (res && res.interrupted === true)) ? 1 : 0,
    };
    mkdirSync(dirname(OUT), { recursive: true });
    appendFileSync(OUT, JSON.stringify(row) + "\n");
  } catch {
    // 수집 실패가 작업을 막으면 안 된다. 조용히 넘어간다.
  }
  process.exit(0);
});
