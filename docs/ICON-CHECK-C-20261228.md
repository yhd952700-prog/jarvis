# ICON-CHECK-C 20261228 图标核查续批 c

范围：图标残留新形状；首批（打包缺失/损坏拒绝、必备清单十件）、b（快捷方式损坏退品牌、icon_value ICO 容器）已判定面未重做。探针只临时目录先实证全中。24 家嘲讽按 Hughes 令常开到变态真狠；本批还账点：损坏托盘/窗口图标停回退链、垃圾载荷读合法、打包弱判定副本。

## 真缺陷与修复
1. 容器判定收垃圾载荷：1 字节载荷、截断 PNG、PNG 尺寸与 entry 不符、CRC 坏、planes=999/bits=7、entry reserved 非零、双帧同 offset 重叠、evil bytearray 子类照读合法，Windows 渲染不了却不触发回退。现唯一权威 `src/common/icon_value.py`：exact 类型、entry 字段判定、帧不重叠、PNG chunk/CRC/IEND 走查且尺寸对 entry、DIB 头判定（宽对 entry、高双倍、单 plane）。
2. 托盘只查存在：`tray_icons` 候选 `is_file` 即命中，损坏 override/包内/数据目录 ICO 停回退链，损坏 placeholder 照 keep。现命中事实 = `ico_file_valid`，损坏走下一候选/占位，损坏 placeholder 重写；选择判定仍 TS `tray.icons`。
3. 窗口只查存在：`window_icon` 首个损坏 jarvis.ico/PNG 停回退链（pywebview icon 指向坏图标、splash data URI 塞坏 PNG 且 read_bytes 无界）。现命中事实 = `ico_file_valid`/`png_file_valid`（新增 PNG 权威判定，8MiB 界），损坏走包内白蛋回退链；选择判定仍 TS `window.icon`。
4. 打包弱判定副本：`stage_payload._write_ico` 本地容器副本只查头/越界，垃圾/截断载荷照出包，与 icon_value 不一致。现删副本委托 `ico_bytes_valid`。
5. 文件读竞态：stat 后 read_bytes，文件增长/FIFO 换入可无界/挂起。现有界读（O_NONBLOCK + fstat 常规文件 + 上限+1），Path 子类钩子剥离。

## 验证
守卫 `tests/test_icon_check_c_20261228.py` 先红 4 后绿 5；真资产五状态/xiaotie/jarvis-app/吉祥物 PNG 全仍合法；活体探针：损坏 override 托盘图标退包内 idle、损坏 root 窗口图标退 xiaotie（TS 判定核真跑）。窄回归见 journal（--noconftest 高载标注，终态以 CI 为准）。

## 残留/部署
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：损坏/垃圾载荷 ICO 今后不再命中托盘/窗口/快捷方式/打包，自动走回退或拒绝出包；外部资产图标须真 PNG/DIB 帧。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机托盘/任务栏渲染。
