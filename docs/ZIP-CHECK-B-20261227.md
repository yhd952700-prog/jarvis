# ZIP-CHECK-B 20261227

范围：压缩残留影子/隐形/一致性形状；zip 首批、archive a/b
已判定面未重做，探针只临时目录先实证全中。判定仍归唯一
权威 `src/common/archive_value.py` + `src/common/zip_value.py`
（影子折叠委托 `principal_names.shadow_fold_text`，zip label
委托 archive 影子助手，不另立副本）。

## 真缺陷与修复
1. **影子身份分裂**：全角拼写是第二个成员/label/root/pattern
   身份（`ＳＵＭＭＡＲＹ.txt` 与 `SUMMARY.txt` 双行、唤醒解压
   `ａ.bin`+`a.bin` 双文件），多空格拼写双行。现 NFKC 规范
   一身份、空格收敛，重复判定同判；全角标点合法名规范化
   保留（`报告（最终）.txt`→`报告(最终).txt`），NBSP 等
   非 ASCII Zs 与全角分隔符 `／＼` 仍拒绝（旧契约不推翻）。
2. **同形/填充/非字符/纯标点**：混排同形（`аdmin`）、盲文
   空白/Hangul 填充/对象替换后缀、U+FDD0/U+FFFE、纯标点段
   （`!!!/a.txt`）、影子保留名（`ＣＯＮ`/`cоn.txt`）、
   joiner 边缘照作段/label/pattern。现拒绝；café/中文/★/
   纯非拉丁名（`Москва/a.txt`）保留，同形只判混排词内。
3. **marker 影子键**：全角 `ｖｅｒｓｉｏｎ` 与 `version`
   双键、全角/空格拆分敏感键（`ｐａｓｓｗｏｒｄ`/`pass word`）、
   纯标点键、填充/非字符文本照收，-0.0 非规范。现影子折叠
   重复/敏感同判拒绝、文本填充/非字符拒绝、-0.0 归一 0.0、
   键 NFKC 规范；全角版本号读真值（`１.0`→`1.0`）。
4. **evil Path 钩子**：`open_fresh_file` 跑 evil `Path` 子类
   `__fspath__` 并回吐其文本。现 exact Path 判定，垃圾中性
   拒绝；exact text 填充/非字符拒绝。

## 验证
守卫 `tests/test_zip_check_b_20261227.py` 先红 6 后绿
**6 passed**；窄回归 zip 两批+archive 两批+glob-b+path-b
**39 passed**、diagnostics+archive-sweep **8 passed**
（`--noconftest` 高载标注，终态以 CI 为准；批内修正：
NBSP 旧契约与全角反斜杠影子分隔由窄回归抓出后修）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：全角成员/label
今后规范化为同一身份，混排同形/填充/纯标点段拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真模型下载/真账号。
