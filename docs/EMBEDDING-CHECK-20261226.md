# EMBEDDING-CHECK 2026-12-26（向量嵌入核查）

范围：embedding 构造/配置/本地 ONNX 残留面。provider 返回批、
texts、维度、env 超时、搜索形状归 `vector_value`（vector-check
已覆盖），未重做。新唯一权威 `src/common/embedding_value.py`。

## 真缺陷与修复

1. **构造垃圾照收/崩面**：OpenAI/Ollama embedder base_url 整数
   AttributeError 崩，model 列表/None、api_key 空照收进请求；
   显式 timeout NaN/inf/负数/字符串原样进 urlopen。现构造判定
   （model/api_key 非空串、base_url http(s)、timeout 有限钳制
   0.2..600 垃圾回默认）。
2. **Pipeline 参数垃圾**：chunk_size 字符串 TypeError、overlap
   >=size 重复分片、provider_key 列表进注册表、embed(123) 照出
   零向量。现构造判定 size/overlap/separator/provider_key，
   embed 单文本必须字符串。
3. **本地模型路径/池化**：model_dir 整数 TypeError 崩状态面；
   _cls_pool_normalize 垃圾隐藏态 ValueError 裸崩、批数不符
   静默截断（向量与文本错位）、NaN 行骑行。现路径判定（状态面
   读 False、构造拒绝），池化计数须与批一致且有限，垃圾转
   EmbeddingUnavailableError。
4. **_model_available 垃圾行崩**：installed 非字符串行/None、
   requested 非字符串 AttributeError。现跳过坏行、垃圾读 False。

## 验证

新测 `tests/test_embedding_check_20261226.py` 5 项绿；回归见
journal（`--noconftest` 高载如实标注，终态以 CI 为准）。

## 登记残留

- 存量坏行不回写（删数据待 Hughes 批）。
- 真 provider/ONNX 模型未验（无真账号/模型文件）。
