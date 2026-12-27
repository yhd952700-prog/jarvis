# HOTKEY-CHECK 2026-12-26

判定收归新唯一权威 `src/common/hotkey_value.py`（委托
automation_value）；注册器 verdict 清洗已 automation-check
覆盖，未重做。探针先实证。

## 真缺陷与修复
1. **垃圾 env 开全局热键**：env 值 `True`/`1` 经 str() 读真
   启用，env 非 dict 崩。现只有真字符串真值启用。
2. **组合形状崩/repr 骑行**：`parse_combo(None)` 崩、裸串逐字
   拆、容器 token repr 进错误、巨长组合错误无界。现组合判定
   （1–6 个有界文本 token），错误有界不带原值。
3. **构造垃圾照存假注册**：`hotkey_id=True` 读 1、字符串崩、
   NaN 超时、负 poll、非可调用 trigger/backend 照存。现构造
   拒绝（id 0–0xBFFF、超时/poll 有限有界、trigger/backend
   可调用面）。
4. **垃圾消息忙转烧 CPU**：peek 返回垃圾串时 0.3 秒转
   1,076,322 次无 sleep；他 id 的 WM_HOTKEY 也触发急停。
   现只有本 id 的合法 WM_HOTKEY 触发，其余 sleep。
5. **已注册换组合假成功**：注册后 register 另一组合返回
   True 而旧组合仍生效。现同组合 True、异组合 False 留痕。
6. **记录/configure 形状**：`registered="false"` 直构读真、
   attempts/combo/reason 垃圾照存、`wait("x")` 崩、
   configure 垃圾 estop 崩/假 existing 返回。现记录清洗、
   wait 判定、configure 形状拒绝读 None。

## 残留
存量坏行读面清洗不回写（删数据待 Hughes 批）；Windows
真机热键未验。
