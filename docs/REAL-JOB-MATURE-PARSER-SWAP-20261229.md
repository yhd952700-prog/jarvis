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
