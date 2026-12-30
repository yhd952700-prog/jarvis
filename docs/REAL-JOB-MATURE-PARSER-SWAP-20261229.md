# real-job wiring116 矫正自研解析器逐面换 (2026-12-30 线4)

 Hughes叼:自研不用成熟、纸面交差。98件清单解析器此前多为手写
正则/JSON计数(wiring115自首剩98面待逐家审计换)。本批逐面换3面,
判定不算补,不新开99件:

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| bib | @type正则+doi/url正则+注释行手剥 | bibtexparser 2.1.1 parse_string | MIT |
| ris | TY/DO/UR正则 | rispy 0.10.0 loads | MIT |
| ipynb | 手写JSON结构计数(放行坏notebook) | nbformat 5.11.1 reads校验 | BSD-3-Clause |

传递依赖 pylatexenc MIT / jupyter-core BSD-3 / traitlets BSD-3 /
fastjsonschema BSD-3 逐家读LICENSE登记oss-registry。
配套同批:pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY(345项未登记0)/SBOM(1108组件对齐)再生。

审计拒绝:m3u8 6.0.0 MIT实测只认HLS、普通.m3u播放单segments为空,
不适用本面,不硬换;bencodepy只有2015年sdist不入锁,torrent面
待巡逻找维护中替代。

剩:手写面约37面(adoc/ciw/creole/cue/enw/fountain/ged/hosts/log/
lrc/m3u/mediawiki/nbib/org/patch/pod/reg/ris已换/rst/service/step/
tex/textile/torrent/typst/wrl + dxf/iges/obj/off/ply/stl/gltf/
bookmarks等),逐批换,不打包报完成。半成品标欠账:未推公开/CI未绿/
真后端未切换,Hughes在真后端点不到,不销账。

## wiring118 再换3面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| patch | 手写 diff 状态机+hunk正则 | unidiff 1.0.1 PatchSet | MIT |
| hosts | 手写行拆+ipaddress校验 | python-hosts 2.0.2 Hosts | MIT |
| tex | 手写注释剥+正则计数 | pylatexenc 2.12 LatexWalker | MIT |

python-hosts 静默丢无效行, 加 fail-closed 行数核对整文件拒绝。
审计拒绝:ged4py 0.5.5 MIT 但传递 pymeeus LGPLv3, 不加, ged面
待找无受限传递的替代。手写剩约34面逐批换。半成品标欠账:
未推公开/CI未绿/真后端未切换,不销账。

## wiring119 再换3面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| cron | 手写 schedule 正则(61分照收) | croniter is_valid(已在锁) | MIT |
| org | 手写 headline/TODO/日期正则 | orgparse loads | BSD-2-Clause |
| mediawiki | 手写 heading/link/template 正则 | mwparserfromhell parse | MIT |

审计拒绝:pylrc 仅 0.1.2 老 sdist 不入锁,lrc 面待替代;service 面
configparser strict=False 静默丢重复键,不硬换。配套同批
pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY(349项未登记0)/SBOM 再生 --check 绿。
手写剩约31面逐批换。半成品标欠账:未推公开/CI未绿/真后端未切换,
98+34 入口真后端点通欠线1 CI绿+线3切换,不销账。

## wiring123 再换2面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| textile | 手写 block/link/image 正则计数 | textile 4.0.8 渲染+结构计数 | BSD-3-Clause |
| fountain | 手写行型状态机 | fountain-parser 0.1.1 parse | MIT |

审计拒绝:cueparser 1.3.3 MIT 实测 parse 递归 bug+track 无
INDEX 崩,不硬换;creoleparser 0.7.5 MIT 仅老 sdist 不入锁。
配套同批 pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY(353项未登记0)/SBOM再生再生 --check 绿。
手写剩约29面逐批换。半成品标欠账:未推公开/CI未绿/真后端
未切换,98+34 入口真后端点通欠线1 CI绿+线3切换,不销账。

## wiring124 再换2面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| ged | 手写记录正则计数 | gedcom7 1.4.0 loads | MIT |
| service | 手写 section/kv 正则 | stdlib configparser RawConfigParser 严格重复键 fail-closed | PSF |

审计拒绝:systemdunitparser GPL-3.0;ipytv 0.0.4 老 sdist;
iniparse MIT 丢重复键+键小写;configobj BSD-3 重复键报错但
stdlib 同效不加依赖;regipy MIT 是 hive 二进制非 .reg 文本。
配套同批 pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY/SBOM 再生 --check。手写剩约27面逐批换。
半成品标欠账:未推公开/CI未绿/真后端未切换,不销账。

## wiring125 再换2面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| gltf | 手写 JSON 结构计数 | pygltflib 1.16.5 GLTF2.from_json | MIT |
| stl | 手写 ASCII 行计数+binary struct 计数 | numpy-stl 4.1.4 Mesh.from_file | BSD-3-Clause |

numpy-stl 坏/空文件静默返回零面, 出口 fail-closed; binary 头以
solid 开头时 ASCII 尝试抛 RuntimeError 落回 binary。审计拒绝:
torf 4.3.1 GPL-3.0-or-later 不入锁, torrent 面待无受限替代; ezdxf
1.4.5 MIT 对残缺 LWPOLYLINE (缺 AcDbPolyline 子类) 严格拒绝, 与
现行 dxf 计数契约不合, dxf 面暂缓不硬换。传递依赖 dataclasses-
json/marshmallow/typing-inspect/mypy-extensions MIT、python-utils
BSD-3-Clause 逐家读 LICENSE 登记; deprecated/wrapt 已在锁。
配套同批 pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY/SBOM 再生 --check。手写剩约25面逐批换。
半成品标欠账:未推公开/CI未绿/真后端未切换,不销账。

## wiring126 再换2面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| rst | 手写 adornment/directive 正则计数 | docutils 0.23.2 publish_doctree | 公有领域/BSD-0-Clause |
| nbib | 手写 PMID/PT/AID 正则计数 | biopython 1.89 Bio.Medline.parse | Biopython License Agreement |

docutils lone section 被提升为 subtitle, 出口按 section 计;
file_insertion/raw 关闭防 include 读文件。审计拒绝: asciidoc/
asciidoc3 GPL/AGPL、vrmlxpy GPL 不入锁; steputils 0.1a 老 alpha
暂缓; srdedupe 0.1 新包不成熟。配套同批 pyproject/NOTICE/
oss-registry/uv.lock/requirements/LICENSE-INVENTORY(367项未登记0)/
SBOM(1130组件)再生 --check 绿。手写剩约23面逐批换。半成品标
欠账:未推公开/CI未绿/真后端未切换,不销账。

## wiring127 再换2面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| torrent | 手写 bencode reader | torrent-parser 0.4.1 TorrentFileParser/BEncoder | MIT |
| bookmarks | 手写 HTMLParser 状态机 | lxml.html fromstring (已声明) | BSD-3-Clause |

infohash 为 info dict 规范 bencode 的 sha1, 经同一库排序重编码;
pieces 等 hash 字段按库 hash_fields 编码, 盲抽与原始字节一致。
审计拒绝: pywavefront BSD 读外部 .mtl 文件崩溃且有外部读风险;
plyfile GPL; m3u-parser ISC 传递 pycountry LGPL; bookmarks-parser
无许可证登记。配套同批 pyproject/NOTICE/oss-registry/uv.lock/
requirements/LICENSE-INVENTORY(371项未登记0)/SBOM(1134组件)
再生 --check。手写剩约21面逐批换。半成品标欠账:未推公开/
CI未绿/真后端未切换,不销账。

## wiring128 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| gemtext | 手写行型计数状态机 | gemtext 1.1.0 Gemtext.content | MIT |

Spartan 提示关 (with_spartan_support=False), "=:" 保持纯文本与
换前一致; 空行 Paragraph 不计 text。审计拒绝: m3u8 6.0.0 MIT
普通播放单 segments 空; meshio 5.3.5 MIT off 四边面崩 (Can only
read triangular faces); pyiges 0.4.0 MIT 样本 ValueError; creole
1.2 build 失败; pylrc 0.1.2/pycue 0.1.3 老 sdist 不入锁。配套同批
pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY(373项未登记0)/SBOM再生 --check。手写剩约20面
逐批换。半成品标欠账:未推公开/CI未绿/真后端未切换,不销账。

## wiring129 再换2面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| typst | 手写行型正则计数 | Pygments 2.21.1 Typst lexer (已声明, code_highlight 单出口) | BSD-2-Clause |
| reg | 手写 key/value 正则 | Pygments 2.21.1 Registry lexer (已声明, code_highlight 单出口) | BSD-2-Clause |

math 按 $ 配对计 (行内数学也计, 旧版只计整行); 注释/代码块内
#table/#figure 不再误计。reg 值只读类型 token, 值内容不导出;
hex 续行 Error token 不造行。审计拒绝: trimesh 5.2.6 MIT 三角化
四边面破 face_count 契约且丢 vt/vn/material; pyasciidoc 0.5.1 MIT
内联 image:: 不渲染破 image_count; creole Python2 语法 build 失败;
cuesheet/LRC 同名异物 (LLM 回放/局域网遥控); srdedupe 0.1 不成熟;
pysubs2 不支持 LRC。零新依赖, 配套已在册 (pyproject/NOTICE/
oss-registry/uv.lock/requirements/SBOM 无变更)。手写剩约18面逐批换。
半成品标欠账:未推公开/CI未绿/真后端未切换,不销账。

## wiring131 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| creole | 手写正则结构计数 | creoleparser 0.7.5 text2html + lxml.html 计数 (已声明) | MIT / BSD-3-Clause |

传递 Genshi BSD-3-Clause、six MIT 逐家读 LICENSE (six 已在册不
重复登记)。审计拒绝: cueparser 1.3.3 MIT 标题先行丢 performer
且多 FILE 只记首文件破 file_count; ezdxf 1.4.5 MIT recover 仍拒
缺 AcDbPolyline 子类; meshio 5.3.5 MIT obj 的 vt 数 != v 数崩且
ply 不露 format/property_count; m3u8 6.0.0 MIT 裸行条目 0 段;
lrcparser 0.2.0 MIT 多时间戳行展开丢 timed_line/timestamp 区分
破契约。配套同批 pyproject/NOTICE/oss-registry/uv.lock/
requirements/LICENSE-INVENTORY(379项未登记0)/SBOM再生 --check
绿。手写剩约17面逐批换。半成品标欠账:未推公开/CI未绿/真后端
未切换,不销账。

## wiring133 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| adoc | 手写正则结构计数 | all2md 1.21 AsciiDoc AST 节点计数 | MIT |

传递 mistune BSD-3-Clause、tomli-w MIT 逐家读 LICENSE
(platformdirs/pyyaml 已在锁)。审计拒绝: plyfile GPLv3;
asciidoc GPL/asciidoc3 AGPL; pyiges 0.4.0 MIT 样本 ValueError;
PyWavefront 1.3.3 BSD 混合面格式 IndexError; ezdxf 1.4.5 MIT
recover 仍拒缺 AcDbPolyline 子类; cuetools 1.1.2 MIT 不支持
REM 注释行 CueParseError; dxfgrabber 1.0.1 MIT 静默丢
DIMENSION/HATCH/VIEWPORT 实体 (盲抽50坏36) 破 entity_count;
ply_parser 3.0.1 MIT 不露 format/property_count。配套同批
pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY(386项未登记0, rebase追平后再生)/SBOM再生 --check 绿。手写剩
约16面逐批换。半成品标欠账:未推公开/CI未绿/真后端未切换,
不销账。

## wiring134 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| obj | 手写行型计数 | tinyobjloader 2.0.1 内存 loads (triangulate=False) | MIT AND ISC |

LICENSE 原文已读, 无传递依赖; 外部 .mtl 不读盘。审计拒绝:
trimesh 5.2.6 MIT 顶点合并/quad 三角化/vt 丢失破契约;
m3u-ipytv 1.0.2 MIT 无 #EXTM3U 裸单拒绝破契约; bibliograpy
0.9.9 Unlicense enw 未知 %B 标签崩; pylibcue GPLv2 拒绝;
ipytv 重依赖 pafy/youtube_dl。配套同批 pyproject/NOTICE/
oss-registry/uv.lock/requirements/LICENSE-INVENTORY/SBOM再生
--check 绿。手写剩约15面逐批换。半成品标欠账:未推公开/CI未绿/
真后端未切换,不销账。

## wiring137 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| enw | 手写 %0/%R/%U 正则计数 | bibliography-io 0.6 load_enl(normalize=False) | MIT |

LICENSE 原文已读, 零运行时依赖。审计拒绝: srdedupe MIT 传递
datasketch/scipy 重; bibliograpy 未知 %B 标签崩; meshio MIT 拒
COFF 破 has_color; pylrc 无 LICENSE 原文且分钟上限破契约;
m3u_parser ISC 重依赖; syncedlyrics 联网抓取; PyVRML97 触发
执行风险检查弃用未碰。配套同批 pyproject/NOTICE/oss-registry/
uv.lock/requirements/LICENSE-INVENTORY/SBOM再生 --check 绿。
手写剩约14面逐批换。半成品标欠账:未推公开/CI未绿/真后端
未切换,不销账。

## wiring138 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| ciw | 手写 %0/%R/%U 正则计数 | bibliography-io 0.6 load_enl(normalize=False) 复用 wiring137 已入锁依赖 | MIT |

ciw 与 enw 同为 EndNote tagged 格式, 同一解析器唯一权威,
零新依赖故 lock/NOTICE/oss-registry/LICENSE-INVENTORY/SBOM
不变, stage_payload 已含 bibliography_io 测量图。守卫先红1
后绿, 盲抽50与旧正则零不一致。手写剩约13面逐批换。
半成品标欠账:未推公开/CI未绿/真后端未切换,不销账。

## wiring139 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| step | 手写实体正则计数 | pygments-step 0.3 StepFileLexer token 计数 | MIT |

LICENSE 原文已读, 传递 Pygments>=2.14 已在锁。审计拒绝:
ply-parser 3.0.1 MIT 公开 API 不露 format/property_count 破契约;
cuetools 不支持 REM; ezdxf recover 严格。配套同批
pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY/SBOM再生 --check 绿。手写剩约12面逐批换。
半成品标欠账:未推公开/CI未绿/真后端未切换,不销账。

## wiring140 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| dxf | 手写 group-code pair 计数 | ezdxf 1.4.5 lldxf.tags.text2tags 上游 tag 解析 | MIT |

LICENSE 原文已读, 传递 pyparsing/typing-extensions/numpy/fonttools
已在锁。审计拒绝: plyfile GPLv3; m3u8 6.0.0 MIT 裸行 0 段破契约;
cuetools 1.1.2 MIT REM 仍拒; lrclib-synced 0.4.0 MIT 丢空定时行/
ti/ar 不露破契约; pyiges 0.4.0 MIT 样例严格崩; ezdxf recover
严格拒残缺 LWPOLYLINE 故用 tag 层。配套同批 pyproject/NOTICE/
oss-registry/uv.lock/requirements/LICENSE-INVENTORY/SBOM再生
--check 绿。手写剩约11面逐批换。半成品标欠账:未推公开/CI未绿/
真后端未切换,不销账。

## wiring141 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| pod | 手写正则结构计数 | tree-sitter-pod 1.1.0 grammar AST 节点计数 | Artistic-2.0 |

LICENSE 原文 Artistic-2.0 (PyPI metadata 误标 MIT 如实登记),
tree-sitter 0.25.2 运行时已在锁。审计拒绝: meshio 5.3.5 MIT
OFF 只认 OFF 拒 COFF 破 has_color; lrc-tools 0.3.0 MIT 丢空
定时行/多时间戳/分钟>99 破契约; CueParser 1.3.3 标题先行丢
performer; Pygments perl 把 POD 整段当注释。配套同批
pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY(398项未登记0)/SBOM再生 --check 绿。
手写剩约10面逐批换。半成品标欠账:未推公开/CI未绿/真后端
未切换,不销账。

## wiring142 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| geojson | 手写 Feature/FeatureCollection 校验 | geojson 3.3.0 loads Feature/FeatureCollection 对象 | BSD-3-Clause |

LICENSE 原文已读, 零传递依赖。审计拒绝: meshio 5.3.5 MIT
ply 丢 format/property_count、off quad 崩/COFF 拒;
m3u-parser 0.4.2 传递 aiohttp/requests 重;
iptv-stream-validator 0.1.0 Beta 非成熟; tree-sitter
cue/vrml/m3u/lrc/ply/off/iges/log 无包。配套同批
pyproject/NOTICE/oss-registry/uv.lock/requirements/
LICENSE-INVENTORY/SBOM再生 --check 绿。手写剩约9面
(估计)逐批换。半成品标欠账:未推公开/CI未绿/真后端
未切换,不销账。

## wiring143 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| svg | 手写 SHAPES 标签计数 | svgelements 1.9.6 SVG.parse 元素对象计数 | MIT |

LICENSE 原文已读 Copyright (c) 2019 meerk40t, 零传递依赖;
xml_parse 仍先行 DOCTYPE/实体 fail-closed 门。审计拒绝:
cuetools 1.1.2 小写/MP3/SONGWRITER 拒破 cue 契约;
haralyzer 2.4.0 按页重排条目破 document order;
pycollada 0.9.3 material 无 effect 样本崩; openmesh 1.2.1
仅 cp39 wheel 须源码编译; meshioplusplus 46MB+ 原生
MIT AND MPL-2.0 过重; m3u-ipytv 拒裸单; pyiges 0.4.0
样本仍崩。配套同批 pyproject/NOTICE/oss-registry/uv.lock/
requirements/LICENSE-INVENTORY/SBOM再生 --check 绿。
手写剩约9面 (cue/lrc/m3u/iges/log/off/ply/wrl 等, 估计)
逐批换。半成品标欠账:未推公开/CI未绿/真后端未切换,不销账。

## wiring144 再换1面 (2026-12-30 线4)

| 面 | 删掉的自研 | 换入成熟开源 | 许可证 |
|---|---|---|---|
| log | 手写 _TS/_ERR/_WARN 正则 | pygrok 1.0.0 Grok TIMESTAMP_ISO8601/LOGLEVEL 预定义模式计数 | MIT |

LICENSE 原文已读 Copyright (c) 2014, 传递 regex 已在锁。
无效月13/秒60 时间戳不再导出 (grok 范围校验)。
审计拒绝: cuesheet 0.2.0 名撞 LLM 回放非 cue 解析;
playlistparser 3.0.0b10 AGPL-3.0; karaoke 0.0.2 未成熟;
syncedlyrics 1.0.1 在线抓取无本地解析 API;
point-cloud-utils 0.34.0 原生 9.7MB+scipy 过重;
PyVRML97 2.3.1 老 sdist; pylrc sdist 无 LICENSE 原文。
配套同批 pyproject/NOTICE/oss-registry/uv.lock/
requirements/LICENSE-INVENTORY/SBOM再生 --check 绿。
手写剩约8面 (cue/lrc/m3u/iges/off/ply/wrl 等, 估计)
逐批换。半成品标欠账:未推公开/CI未绿/真后端未切换,不销账。
