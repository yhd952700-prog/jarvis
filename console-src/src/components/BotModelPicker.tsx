import React, {useEffect, useState} from "react";
import {useApi, api} from "../lib/api";
import {States} from "../lib/ui";
/* B11：每 Bot 模型选择器 —— 每个 Bot 用哪个模型，在这里单独指定。
   未指定时该 Bot 聊天走全局默认模型（GET /v1/models 的 default_id）。
   读：GET /v1/employees（名册摘要自带 model）+ GET /v1/models（可选模型）；
   写：PUT /v1/employees/{name}/model {model_id}，model_id 为 null 即清除、
   改回全局默认。只传模型配置 id，不传 Key。
   本组件只负责模型下拉；详情面板的接线由协调员在合线时完成。 */
type ModelRow = {id: string; name: string; provider: string; model: string};
type BotRow = {name: string; display_name?: string; model?: string | null};
export default function BotModelPicker() {
  const modelsQ = useApi("/v1/models");
  const botsQ = useApi("/v1/employees");
  const [picked, setPicked] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");
  const models: ModelRow[] = ((modelsQ.data as any)?.models || []) as ModelRow[];
  const defaultId: string = ((modelsQ.data as any)?.default_id || "") as string;
  const bots: BotRow[] = ((botsQ.data as any)?.employees || []) as BotRow[];
  useEffect(() => {
    const next: Record<string, string> = {};
    for (const b of bots) next[b.name] = b.model || "";
    setPicked(next);
  }, [botsQ.data]);
  async function save(name: string, modelId: string) {
    setBusy(name);
    setMsg("");
    try {
      const d: any = await api(`/v1/employees/${encodeURIComponent(name)}/model`, {
        method: "PUT",
        body: JSON.stringify({model_id: modelId || null}),
      });
      setPicked((p) => ({...p, [name]: (d.model as string) || ""}));
      setMsg(modelId ? `已把「${name}」的模型设为 ${modelId}。` : `已清除「${name}」的专用模型，改回全局默认。`);
    } catch (e: any) {
      setMsg(String(e.message || e));
    } finally {
      setBusy("");
    }
  }
  const loading = modelsQ.loading || botsQ.loading;
  const error = modelsQ.error || botsQ.error;
  return (
    <section className="wb-bot-model-picker" data-component="BotModelPicker">
      <h2>每 Bot 模型</h2>
      <p className="a3-sub">给每个 Bot 单独指定模型；不指定就用全局默认模型。换模型立即生效，下一轮对话就用新模型。</p>
      <States loading={loading} error={error} empty={!loading && !error && bots.length === 0} />
      {!loading && !error && bots.length > 0 && (
        <table className="wb-table">
          <thead>
            <tr><th>Bot</th><th>模型</th><th>当前</th></tr>
          </thead>
          <tbody>
            {bots.map((b) => (
              <tr key={b.name}>
                <td>{b.display_name || b.name}</td>
                <td>
                  <select
                    aria-label={`${b.name} 的模型`}
                    value={picked[b.name] ?? ""}
                    disabled={busy === b.name || models.length === 0}
                    onChange={(e) => save(b.name, e.target.value)}
                  >
                    <option value="">全局默认{defaultId ? `（${defaultId}）` : ""}</option>
                    {models.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.name}（{m.provider} / {m.model}）
                      </option>
                    ))}
                  </select>
                </td>
                <td>{picked[b.name] ? picked[b.name] : "全局默认"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {msg && <p role="status">{msg}</p>}
    </section>
  );
}
