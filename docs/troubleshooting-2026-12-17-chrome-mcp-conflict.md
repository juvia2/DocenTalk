# 2026-12-17 Chrome DevTools MCP "The browser is already running" (환경 문제, 우회)

## 발견
`mcp__chrome-devtools__new_page`와 `mcp__plugin_ecc_chrome-devtools__new_page` 모두 "The browser is already running for ~/.cache/chrome-devtools-mcp/chrome-profile. Use --isolated"로 실패했다.

## 원인
다른 Claude 세션의 `chrome-devtools-mcp` 프로세스(PID 12391·14807)가 같은 프로필 폴더의 Chrome을 잡고 있다. 다른 세션 것이라 끄지 않았다.

## 조치
`agent-browser`(`~/.local/bin/agent-browser`, 세션 `agent-browser session id --scope worktree --prefix demo`)로 열어 스냅샷·캡처·입력을 했다. 같은 일을 하는 데 부족함이 없었다.

## 다음
이 세션을 다시 쓸 때도 Chrome MCP가 막히면 agent-browser를 바로 쓴다. 근본 해결은 MCP 설정에 `--isolated`를 주거나 세션마다 프로필 폴더를 다르게 하는 것(미적용).
