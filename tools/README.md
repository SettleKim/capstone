# teamctx 세팅

팀원 각자가 별도의 에이전트 세션에서 작업하면 서로의 컨텍스트가 보이지 않는다.
그래서 남이 고친 걸 또 고치고, 검토한 걸 또 검토하게 된다.
teamctx 는 "누가 지금 뭘 만지는 중인지"와 "뭐가 이미 끝났는지"만 따로 공유한다.

**쓰는 법은 `AGENTS.md` 의 팀 컨텍스트 절에 있다.** 이 문서는 처음 한 번 하는 세팅만 다룬다.

## 필요한 것

- **파이썬 3** — 설치할 패키지는 없다. 표준 라이브러리만 쓴다.
- **URL 과 토큰** — 팀장에게 비공개로 받는다. 레포에 없고, 앞으로도 커밋하면 안 된다.

## 1. 환경변수 설정

PowerShell 에서 (cmd 아님):

```powershell
[Environment]::SetEnvironmentVariable('TEAMCTX_URL','<받은 URL>','User')
[Environment]::SetEnvironmentVariable('TEAMCTX_TOKEN','<받은 토큰>','User')
[Environment]::SetEnvironmentVariable('TEAMCTX_USER','<본인 이름>','User')
```

- `TEAMCTX_URL` 은 `https://` 로 시작해 `.upstash.io` 로 끝난다. 토큰과 헷갈리기 쉬우니
  `https://` 로 시작하는 쪽이 URL 이라고 기억할 것.
- `TEAMCTX_USER` 는 **팀에서 겹치지 않는 이름**으로. 로그와 클레임에 이 이름으로 찍힌다.
  PC 를 두 대 쓰면 각각 다른 이름을 줘야 한다 (같은 이름끼리는 충돌로 치지 않는다).

## 2. 재시작 — 건너뛰면 안 된다

환경변수는 **새로 뜨는 프로세스에만** 적용된다.

- 터미널 창을 **완전히 닫고** 새로 연다. Windows Terminal 에서 탭만 새로 여는 건 소용없다.
- Claude Code 같은 에이전트 앱도 재시작한다.

## 3. 확인

레포 폴더에서:

```
python tools/teamctx.py read
```

팀 상태가 출력되면 끝이다.

## 안 될 때

먼저 값이 제대로 들어갔는지 본다. 값 자체는 찍지 않고 형태만 확인하는 명령이다.

```powershell
"URL   : 길이 $(($env:TEAMCTX_URL + '').Length), https시작 $($env:TEAMCTX_URL -like 'https://*')"
"TOKEN : 길이 $(($env:TEAMCTX_TOKEN + '').Length)"
```

| 증상 | 원인 |
|---|---|
| `환경변수가 설정되지 않았다` | 재시작을 안 했다 |
| `연결 실패` | URL 에 `https://` 가 빠졌다 |
| `서버가 4xx 를 반환했다` | 토큰 오타, 또는 readonly 토큰을 넣었다 |
| URL 이 암호문처럼 보인다 | URL 자리에 토큰을 넣었다 |
| 로그가 계속 비어 있다 | URL 오타로 다른 저장소를 보고 있다 |
| 남이 잡은 영역인데 충돌이 안 난다 | `TEAMCTX_USER` 가 그 사람과 같다 |

## 자동 확인 (Claude Code 전용)

레포의 `.claude/settings.json` 에 훅 두 개가 들어 있다. 클론만 하면 바로 돈다.

| 훅 | 명령 | 언제 | 무엇을 |
|---|---|---|---|
| `SessionStart` | `teamctx.py read` | 세션 시작·재개·`/clear`·압축 후 | 팀 상태 전체 |
| `UserPromptSubmit` | `teamctx.py watch` | 프롬프트 보낼 때마다 | **달라졌을 때만** |

세션 시작 스냅샷은 세션이 길어지면 낡는다. `watch` 가 그 틈을 메운다. 매 턴
전체를 다시 띄우면 컨텍스트만 먹으므로, 직전에 보여준 뒤로 클레임이나 로그가
달라졌을 때만 말한다. **조용하면 그대로라는 뜻이다.**

읽기에 실패하면(네트워크 끊김, 토큰 만료) 화면에 경고가 뜬다. 장애가 이어지는
동안은 한 번만 뜨고, 복구되면 다시 상태를 띄운다. 어떤 경우에도 프롬프트를
막지는 않는다 — `UserPromptSubmit` 훅은 종료 코드 2 면 사용자가 쓴 프롬프트를
지워버리므로, `read` 와 `watch` 는 훅으로 돌 때 그 코드를 쓰지 않는다.

직접 확인하려면 (훅과 같은 모양의 입력을 넣어 준다):

```bash
echo '{"session_id":"t","hook_event_name":"UserPromptSubmit"}' | python tools/teamctx.py watch
```

## 에이전트 도구로 붙이기 (선택)

CLI 로도 충분히 쓸 수 있지만, MCP 로 붙이면 에이전트가 알아서 호출한다.

- **Claude Code** — 레포의 `.mcp.json` 을 그대로 읽는다. 할 일 없음.
- **Gemini CLI** — 레포의 `.gemini/settings.json` 을 그대로 읽는다. 할 일 없음.
- **Codex CLI** — 설정이 홈 디렉터리에 있어서 **절대 경로**가 필요하다.
  `~/.codex/config.toml` 에 추가:

  ```toml
  [mcp_servers.teamctx]
  command = "python"
  args = ["C:/clone한/경로/capstone/tools/teamctx_mcp.py"]
  ```

## 보안

- 토큰을 **레포에 커밋하지 말 것.** 설정 파일에 자격증명을 넣지 않은 이유가 이것이다.
- 토큰을 가진 사람은 **모든 로그를 읽는다.** 비밀값을 로그 메시지에 쓰지 말 것.
- 유출이 의심되면 팀장에게 알린다. 저장소를 새로 만들고 값만 다시 뿌리면 된다.
