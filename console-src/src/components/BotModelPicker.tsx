import React, {useEffect, useState} from "react";
import {useApi, api} from "../lib/api";
import {States} from "../lib/ui";
/* B11 + B-13/B-17 调用方清零：每 Bot 模型选择器 —— 唯一权威是
   Model Hub。读：GET /v1/workbench/bots（员工名册）+
   GET /api/v2/model-hub/models（可选模型）+
   GET /api/v2/model-hub/global-default（全局默认）+
   GET /api/v2/model-bindings（每员工绑定）；
   写：PUT /api/v2/agents/{id}/model-binding，选模型=
   independent+default_model_pk，清选=inherit_global。
   只传 model_pk 引用，不传 Key、不回显凭证。 */
type ModelRow = {model_pk: string; display_name?: string; upstream_model_id: string; model_ref?: string};
type BotRow = {id: string; name: string};
type BindingRow = {agent_id: string; mode: string; default_model_pk?: string | null};
export default function BotModelPicker() {
  const modelsQ = useApi("/api/v2/model-hub/models");
  const defaultQ = useApi("/api/v2/model-hub/global-default");
  const bindingsQ = useApi("/api/v2/model-bindings");
  const botsQ = useApi("/v1/workbench/bots");
  const [picked, setPicked] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");
  const models: ModelRow[] = ((modelsQ.data as any)?.models || []) as ModelRow[];
  const defaultModel: any = (defaultQ.data as any)?.model || null;
  const bots: BotRow[] = (((botsQ.data as any)?.bots || []) as BotRow[]).filter((b: any) => !b.hidden);
  const bindings: BindingRow[] = ((bindingsQ.data as any)?.bindings || []) as BindingRow[];
  useEffect(() => {
    const next: Record<string, string> = {};
    for (const b of bots) {
      const bind = bindings.find((x) => x.agent_id === b.id);
      next[b.id] = bind && bind.mode === "independent" ? (bind.default_model_pk || "") : "";
    }
    setPicked(next);
  }, [botsQ.data, bindingsQ.data]);
  async function save(bot: BotRow, modelPk: string) {
    setBusy(bot.id);
    setMsg("");
    try {
      await api(`/api/v2/agents/${encodeURIComponent(bot.id)}/model-binding`, {
        method: "PUT",
        body: JSON.stringify(modelPk
          ? {mode: "independent", default_model_pk: modelPk}
          : {mode: "inherit_global", default_model_pk: null}),
      });
      setPicked((p) => ({...p, [bot.id]: modelPk}));
      const label = models.find((m) => m.model_pk === modelPk);
      setMsg(modelPk
        ? `已把「${bot.name}」的模型设为 ${label?.display_name || label?.upstream_model_id || modelPk}。`
        : `已清除「${bot.name}」的专用模型，改回全局默认。`);
    } catch (e: any) {
      setMsg(String(e.message || e));
    } finally {
      setBusy("");
    }
  }
  const loading = modelsQ.loading || botsQ.loading || bindingsQ.loading;
  const error = modelsQ.error || botsQ.error || bindingsQ.error;
  const modelLabel = (pk: string) => {
    const m = models.find((x) => x.model_pk === pk);
    return m ? (m.display_name || m.upstream_model_id) : pk;
  };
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
              <tr key={b.id}>
                <td>{b.name}</td>
                <td>
                  <select
                    aria-label={`${b.name} 的模型`}
                    value={picked[b.id] ?? ""}
                    disabled={busy === b.id || models.length === 0}
                    onChange={(e) => save(b, e.target.value)}
                  >
                    <option value="">全局默认{defaultModel ? `（${defaultModel.display_name || defaultModel.upstream_model_id}）` : ""}</option>
                    {models.map((m) => (
                      <option key={m.model_pk} value={m.model_pk}>
                        {m.display_name || m.upstream_model_id}（{m.upstream_model_id}）
                      </option>
                    ))}
                  </select>
                </td>
                <td>{picked[b.id] ? modelLabel(picked[b.id]) : "全局默认"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {msg && <p role="status">{msg}</p>}
    </section>
  );
}
