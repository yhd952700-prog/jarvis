# 工具待装清零登记 (Hughes 2026-12-27 问为什么还是待装令处理)

结论：工具 42 = 能用 40 / 待账号 1（caldav）/ 待装 1（translate_argos，装不了原因见下）。
首跑待装 14 + 未接线 qrcode + 待网络 map 逐个装好复试，全表已更新
docs/SKILLS-FULL-TRIAL-20261227.md。

## 逐个结果（装什么 / 许可证 / 体积 / 复试证据）
| 工具 | 装的 | 许可证 | 体积 | 复试 |
|---|---|---|---|---|
| browser 6件 | Playwright Chromium headless shell 159.0.8154.6（分段下载拼包，CDN 直下被截断） | BSD-3/Chromium BSD | 解压 282MB，落 ~/workspace/.pw-browsers | 本地页 navigate/read/fill/select/click/wait 全 success |
| voice_speak | kokoro-onnx 0.7.0 已装；Kokoro 模型 310MB 配额装不下，代码加 Piper 回退 | Apache-2.0 | 库小，模型 310MB 待落数据目录 | Piper 回退 wav 真出 engine=piper |
| tts_piper | piper-tts + zh_CN-huayan-medium 模型 | GPL-3.0 外部进程绝不进包；声音模型逐个核 | 模型 63MB | wav 65580B |
| ocr_tesseract | apt tesseract-ocr 5.3.4 | Apache-2.0 | 系统包 | 识别 HELLO JARVIS 123 |
| media_download_ytdlp | yt-dlp 2026.12.12（声明进 tools-oss extra） | Unlicense | pip 包 | 本地 mp3 真下载+记录 |
| caldav_calendar_sync | caldav 3.7.0 + icalendar 7.3.3（calendar extra 已声明） | caldav 双许可按 Apache-2.0 | pip 包 | 库通，假地址诚实失败；真同步待 Hughes 账号 |
| document_docx_text | python-docx 1.2.0（运行期已声明） | MIT | pip 包 | 读 docx 正文 |
| notify_desktop | apt libnotify-bin + dunst 守护验证 | LGPL / dunst MIT | 系统包 | notify-send rc=0；无桌面会话诚实失败 |
| qrcode | 接线 qrcode 库（声明进 tools-oss extra）真出图写数据目录 | BSD-3-Clause | pip 包小 | PNG 581B 真二维码，目录 available=true，B 档默认关 |
| map_osm_search | 无需装，网络复试 | OSM ODbL | - | Tijuana 真结果 |
| translate_argos | 装不了：argostranslate 硬依赖 stanza→torch（轮子 547MB，装后 >2GB）+语言包；本机用户配额满、大文件下载截断，试最小依赖仍卡 torch。保留 translate 可选 extra，正式包按需装；首选模型网关翻译不受影响，工具诚实 unavailable 不编译文 | MIT（Argos） | >2GB | 未能复试，如实待装 |

## 代码改动
- src/ai/tools/oss_tools.py：新增 qrcode_generate；tts_piper 注释 MIT 误标改 GPL-3.0 不进包。
- src/ai/tools/plugin_tools.py：qrcode 目录 available=true + 注册工具。
- src/gateway/chat_tool_settings.py：jarvis.plugin.qrcode B 档默认关。
- src/ai/tools/voice_tools.py：voice_speak Kokoro 不可用时回退本机 Piper（成本上限不回退）。
- pyproject.toml：新增 tools-oss extra（qrcode/yt-dlp）+ 系统外部进程登记注释。
- tests/test_tools_install_clear_guard.py：先红 3 后绿 3。

## 未验如实
- Windows 真机：notify-send/Chromium/Kokoro 模型在 Hughes Windows 正式包内未验；正式包依赖清单已在 pyproject 登记，装包时按 extra + playwright install chromium + 模型落数据目录。
- caldav 真账号同步、Argos 真翻译、Kokoro 首选引擎真合成未验（模型未落）。
- CI 终态、全量 conftest 未验（高载 --noconftest 标注）。
