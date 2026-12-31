 ports | Latency of the polling interval; needs the file-access preference |
| CEP panel server | Node.js in a CEP panel listens on loopback and calls `evalScript` per request | Immediate replies, rich panel | A listening socket to secure; tied to CEP's retirement |
| AEGP | A native plugin accepts connections and runs work from its idle hook with `AEGP_ExecuteScript` | Fast, no panel needed | C++, per-platform builds, main-thread-only rules |

An MCP server sits in front of one of these. The rules that keep it safe and
reliable:

- **Use stdio** unless something requires HTTP. A stdio server has no
  listener at all, and writes nothing to stdout except protocol messages; log
  to stderr. Over HTTP, bind to `127.0.0.1`, validate the `Origin` header,
  and require a token.
- **Use the official SDK** and read the specification revision it targets.
  The 2026-07-28 revision changed sessions and transports, so examples
  written for older revisions may no longer apply.
- **Expose specific tools** (create a composition, add a layer, set a
  property, queue a render, describe the project) rather than one tool that
  runs any script. A run-anything tool is arbitrary code execution inside an
  application allowed to write files and reach the network. If one exists,
  keep it off by default and say so in its description.
- **Never build ExtendScript by pasting strings together.** Send arguments as
  data, serialized once and parsed inside After Effects, or escape every
  string with a single, tested function.
- **Run one command at a time.** All of it lands on After Effects' main
  thread. Queue requests, time them out, and report "After Effects is busy"
  when a render or a modal dialog holds it, rather than hanging. A request
  that timed out can still run later, so never resend it automatically.
- **Wrap each tool call in an undo group**, so the person at the keyboard can
  undo what an agent did, and return structured results with the error
  message and line when a script fails.

Patterns, open-source examples and the security detail are in
[references/bridges-and-mcp.md](references/bridges-and-mcp.md).

## Sources

- CEP resources and cookbook: <https://github.com/Adobe-CEP/CEP-Resources>
- CEP retirement and UXP announcement:
  <https://blog.developer.adobe.com/en/publish/2026/09/investing-in-the-future-of-creative-cloud-extensibility-uxp-comes-to-our-flagship-applications>
- After Effects UXP: <https://developer.adobe.com/after-effects/uxp/>
- After Effects C++ SDK Guide: <https://ae-plugins.docsforadobe.dev/>
- Model Context Protocol: <https://modelcontextprotocol.io/>
- UPIA: <https://blog.developer.adobe.com/en/publish/2021/06/new-command-line-tool-for-plugin-installation-replaces-exmancmd>
