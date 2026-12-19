# Third-party notices

Third-party components included in or adapted into this repository remain
under their own licenses; see the NOTICE / THIRD_PARTY_NOTICES files in
src/integrations/* and packaging/licenses/, and
docs/compliance/THIRD-PARTY-NOTICES.txt for the full inventory.

本仓库包含第三方开源组件，各组件分别适用其自身的许可证；完整清单见
docs/compliance/THIRD-PARTY-NOTICES.txt 与 packaging/licenses/ 目录。
本文件不改变、也不限制您依这些许可证享有的权利。

LGPL-2.1 组件例外（明示）：本软件对反向工程的限制（无论见于 LICENSE
还是随附的最终用户许可文本）不适用于 LGPL-2.1 组件（adodbapi、
libiconv）。您有权修改 libiconv 并按
packaging/licenses/LGPL-SOURCE-OFFER.txt 的步骤重新链接、替换使用；
为调试此类修改而进行的反向工程、反编译或反汇编不受本软件许可限制。
LGPL-2.1 组件的源码获取方式见同一 SOURCE-OFFER 文件。

## OpenClaw (MIT)

Portions of the ui2 workbench gateway-connection resilience code
(retry/backoff supervisor, reconnect jitter band, inbound-silence
watchdog, non-recoverable-error reconnect pause, connect
single-flight shape) are adapted from OpenClaw
(commit 66c4daa: packages/retry/src/index.ts,
packages/gateway-client/src/protocol-client.ts,
packages/gateway-client/src/reconnect-policy.ts,
ui/src/api/gateway.ts, ui/src/api/gateway-heartbeat-policy.ts).

MIT License

Copyright (c) 2026 OpenClaw Foundation

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
