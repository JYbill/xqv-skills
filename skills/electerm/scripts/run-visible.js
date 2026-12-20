// 在 Codex 的 JS 工具编排环境中使用。tabId 必须来自已核对的可见标签。
async function runVisible(tabId, command, timeoutMs = 15000) {
  function unpack(result) {
    if (result.isError) throw Error("Electerm 调用失败，核对原标签，勿自动重发");
    const data = result.structuredContent ?? JSON.parse(result.content[0].text);
    if (data.success === false) throw Error("Electerm 操作未确认，勿自动重发");
    return data;
  }

  if (!tabId || !command.trim() || /[\x00-\x1f\x7f]/.test(command) ||
      !Number.isFinite(timeoutMs) || timeoutMs <= 0) {
    throw Error("需要明确的标签、单行命令和正数超时");
  }
  const status = unpack(await tools.mcp__electerm__get_electerm_terminal_status({ tabId }));
  if (status.tabId !== tabId || status.isRunning !== false || status.hasPasswordPrompt !== false ||
      !/^(sh|bash|zsh|dash|ash)$/.test(status.shell?.split("/").pop())) {
    throw Error("先核对终端、当前 shell 和交互状态");
  }
  const active = unpack(await tools.mcp__electerm__get_electerm_active_tab({}));
  if (active.activeTabId !== tabId) throw Error("目标标签未激活");

  const id = Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  // 让 shell 输出完整标记，输入行回显中不含完整标记。
  const line = `printf '\\nB_%s\\n' ${id}; ( ${command} ); printf '\\nE_%s=%d\\n' ${id} "$?"`;
  const start = Date.now();
  unpack(await tools.mcp__electerm__send_electerm_terminal_command({ tabId, command: line }));
  const end = new RegExp("^E_" + id + "=([0-9]{1,3})$", "m");
  for (let delay = 100; ; delay = Math.min(1500, delay * 2)) {
    const remaining = timeoutMs - (Date.now() - start);
    if (remaining > 0) await new Promise(resolve => setTimeout(resolve, Math.min(delay, remaining)));
    const read = unpack(await tools.mcp__electerm__get_electerm_terminal_output({ tabId, lines: 200 }));
    if (read.tabId !== tabId) throw Error("回读标签不匹配，勿重发");
    const buffer = read.output.replace(/\r\n?/g, "\n");
    const match = end.exec(buffer);
    const elapsedMs = Date.now() - start;
    if (match) {
      const begin = "B_" + id + "\n";
      const pos = buffer.lastIndexOf(begin, match.index);
      const output = pos < 0 ? null : buffer.slice(pos + begin.length, match.index).replace(/\n$/, "");
      return { tabId, id, elapsedMs, exitCode: Number(match[1]), timedOut: false, output, truncated: pos < 0 };
    }
    if (elapsedMs >= timeoutMs) {
      return { tabId, id, elapsedMs, exitCode: null, timedOut: true, output: null };
    }
  }
}
