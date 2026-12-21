import { useState } from "react";
import { api, humanOAuthError } from "../apiFaces";
import { StateView, useLoad } from "../hooks";
import {
  AgentPicker,
  OwnershipPicker,
  ScopesPicker,
  useAgents,
  useCompanies,
} from "../components/OwnershipPicker";
import {
  PRESERVE_SELECTION,
  agentLabel,
  agentSelectionOf,
  ownershipFields,
  ownershipLabel,
  parseDefaultScopes,
  scopesPayload,
  selectionOf,
  type OwnershipView,
} from "../lib/ownership";

// 连接中心 (S3-3 CONNCTR UI-READINESS): aggregated list from the
// connection center + integrations + tool services (read-only),
// detail, OAuth start, WordPress application-password connect,
// Notion internal-integration token connect,
// Slack Bot Token + Signing Secret connect,
// one-click revoke (entry stays, status becomes 已失效), and the
// per-service list of helpers allowed to use it (full-list submit).

type Conn = {
  service_id: string;
  display_name?: string;
  status: string;
  source?: string;
  auth_method?: string;
  oauth_available?: boolean;
  scopes?: string[];
  default_scopes?: string[];
  visible_bots?: string[];
  connected_at?: number | null;
  last_used?: number | null;
  ownership?: OwnershipView;
};

type ListPayload = { connections: Conn[]; center: Conn[] };

const SOURCE_LABEL: Record<string, string> = {
  connection_center: "连接中心",
  integrations: "已接入服务",
  mcp_servers_json: "工具服务",
};

const STATUS_LABEL: Record<string, string> = {
  connected: "已连接",
  not_connected: "未连接",
  invalid: "已失效",
};

// B28: OAuth 可用性由后端契约派生（payload oauth_available），前端不硬编码服务集。

export default function ConnectionsPage() {
  const { state, reload } = useLoad<ListPayload>(() =>
    api.get<ListPayload>("/v1/connection-center"),
  );
  const [selected, setSelected] = useState<Conn | null>(null);
  const [notice, setNotice] = useState("");
  const [botsDraft, setBotsDraft] = useState("");
  const [wp, setWp] = useState({ site_url: "", username: "", app_password: "" });
  const [notion, setNotion] = useState({ token: "" });
  const [slack, setSlack] = useState({ bot_token: "", signing_secret: "" });
  const [degraded, setDegraded] = useState<string[]>([]);
  const { companies, loadError: companiesError } = useCompanies();
  const { agents, loadError: agentsError } = useAgents();
  // 归属选择（p1）：默认保持现有归属（重连不改、新建落 global_legacy
  // 明示），选空间带真值 space_id/company_id，选全局即显式解绑。
  const [oauthOwn, setOauthOwn] = useState(PRESERVE_SELECTION);
  const [wpOwn, setWpOwn] = useState(PRESERVE_SELECTION);
  const [notionOwn, setNotionOwn] = useState(PRESERVE_SELECTION);
  const [slackOwn, setSlackOwn] = useState(PRESERVE_SELECTION);
  const [detailOwn, setDetailOwn] = useState("");
  // 员工选择（q 批）：与空间选择配对，换空间即清员工（跨 Space
  // 绑定后端拒绝，不留假选项）；详情默认条目当前绑定真值。
  const [oauthAgent, setOauthAgent] = useState("");
  const [wpAgent, setWpAgent] = useState("");
  const [notionAgent, setNotionAgent] = useState("");
  const [slackAgent, setSlackAgent] = useState("");
  const [detailAgent, setDetailAgent] = useState("");
  // scopes 选择（q 批）：按服务分开，null=未改（后端默认省略）。
  const [oauthScopes, setOauthScopes] = useState<
    Record<string, string[] | null>
  >({});
  function ownSetter(
    setOwn: (v: string) => void,
    setAgent: (v: string) => void,
  ) {
    return (v: string) => {
      setOwn(v);
      setAgent("");
    };
  }

  async function openDetail(c: Conn) {
    if (c.source && c.source !== "connection_center") {
      setSelected(c);
      return;
    }
    try {
      const detail = await api.get<Conn>(
        `/v1/connection-center/${encodeURIComponent(c.service_id)}`,
      );
      setSelected(detail);
      setDetailOwn(selectionOf(detail.ownership));
      setDetailAgent(agentSelectionOf(detail.ownership));
      setBotsDraft((detail.visible_bots || []).join(", "));
    } catch {
      // Degraded: one source unavailable — show what the list gave us.
      setSelected(c);
      setDetailOwn(selectionOf(c.ownership));
      setDetailAgent(agentSelectionOf(c.ownership));
      setBotsDraft((c.visible_bots || []).join(", "));
      setDegraded((d) => [...d, c.service_id]);
    }
  }

  async function startOAuth(serviceId: string) {
    setNotice("");
    const row = rows.find((c) => c.service_id === serviceId);
    const scopeSel = scopesPayload(
      parseDefaultScopes(row),
      oauthScopes[serviceId] ?? null,
    );
    if (scopeSel.error) {
      setNotice(scopeSel.error);
      return;
    }
    try {
      const own = ownershipFields(companies, oauthOwn, oauthAgent);
      const out = await api.post<{ authorize_url: string }>(
        `/v1/connection-center/${encodeURIComponent(serviceId)}/oauth/start`,
        {
          redirect_uri: `${window.location.origin}/v1/connection-center/oauth/callback/${serviceId}`,
          scopes: scopeSel.scopes,
          space_id: own.space_id,
          company_id: own.company_id,
          agent_id: own.agent_id,
        },
      );
      window.open(out.authorize_url, "_blank", "noopener");
      setNotice("已打开服务商的授权页面，请在那边确认授权。");
    } catch (err) {
      setNotice(humanOAuthError(err));
    }
  }

  async function connectWordpress(ev: React.FormEvent) {
    ev.preventDefault();
    setNotice("");
    try {
      const own = ownershipFields(companies, wpOwn, wpAgent);
      await api.post("/v1/connection-center/wordpress/connect", {
        site_url: wp.site_url,
        username: wp.username,
        app_password: wp.app_password,
        visible_bots: [],
        space_id: own.space_id,
        company_id: own.company_id,
        agent_id: own.agent_id,
      });
      setWp({ site_url: "", username: "", app_password: "" });
      setNotice("网站已连接。");
      reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "连接没成功，请检查填写内容。");
    }
  }

  async function connectNotion(ev: React.FormEvent) {
    ev.preventDefault();
    setNotice("");
    try {
      const own = ownershipFields(companies, notionOwn, notionAgent);
      await api.post("/v1/connection-center/notion/connect", {
        token: notion.token,
        visible_bots: [],
        space_id: own.space_id,
        company_id: own.company_id,
        agent_id: own.agent_id,
      });
      setNotion({ token: "" });
      setNotice("Notion 已连接。记得把要用的页面/数据库分享给这个 Integration，不然 Jarvis 看不到它们。");
      reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "连接没成功，请检查填写内容。");
    }
  }

  async function connectSlack(ev: React.FormEvent) {
    ev.preventDefault();
    setNotice("");
    try {
      const own = ownershipFields(companies, slackOwn, slackAgent);
      await api.post("/v1/connection-center/slack/connect", {
        bot_token: slack.bot_token,
        signing_secret: slack.signing_secret,
        visible_bots: [],
        space_id: own.space_id,
        company_id: own.company_id,
        agent_id: own.agent_id,
      });
      setSlack({ bot_token: "", signing_secret: "" });
      setNotice("Slack 已连接。");
      reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "连接没成功，请检查填写内容。");
    }
  }
  async function revoke(serviceId: string) {
    setNotice("");
    try {
      await api.post(`/v1/connection-center/${encodeURIComponent(serviceId)}/revoke`);
      setNotice("已撤销这个连接。它会保留在列表里并标为已失效，方便日后查阅。");
      setSelected(null);
      reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "撤销没成功，请稍后再试。");
    }
  }

  async function saveBots(serviceId: string) {
    const bots = botsDraft.split(",").map((s) => s.trim()).filter(Boolean);
    try {
      await api.put(
        `/v1/connection-center/${encodeURIComponent(serviceId)}/visible-bots`,
        {
          visible_bots: bots,
          // 写作用域带条目自身归属真值；global_legacy 条目省略，
          // 后端按条目归属解析，不编造空间。
          space_id: selected?.ownership?.space_id || undefined,
        },
      );
      setNotice("可用名单已保存。名单为空时，没有助手能用这个连接。");
      reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "名单没保存成功。");
    }
  }

  async function saveOwnership(serviceId: string) {
    const own = ownershipFields(companies, detailOwn, detailAgent);
    try {
      await api.put(
        `/v1/connection-center/${encodeURIComponent(serviceId)}/ownership`,
        {
          space_id: own.space_id,
          company_id: own.company_id,
          agent_id: own.agent_id,
        },
      );
      setNotice(
        detailOwn
          ? "归属已保存：这个连接只在本空间可见可用。"
          : "归属已保存：这个连接是全局旧条目，未隔离（global_legacy）。",
      );
      reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "归属没保存成功。");
    }
  }

  const rows = state.kind === "ready" ? state.data.connections : [];

  return (
    <section className="a3-page">
      <h1>连接中心</h1>
      <p className="a3-sub">把外部服务接到这里，统一查看、连接和撤销。页面上永远不会显示任何密码或密钥原文。</p>
      {notice && <div className="wb-notice" role="status">{notice}</div>}
      {degraded.length > 0 && (
        <div className="wb-notice" role="status">
          有个别服务暂时读不到详情，先显示列表里的信息，不影响其他服务。
        </div>
      )}
      <OwnershipPicker
        label="授权连接归属空间"
        value={oauthOwn}
        onChange={ownSetter(setOauthOwn, setOauthAgent)}
        companies={companies}
        loadError={companiesError}
        allowPreserve
      />
      <AgentPicker
        label="授权连接归属员工"
        value={oauthAgent}
        onChange={setOauthAgent}
        agents={agents}
        spaceSelection={oauthOwn}
        loadError={agentsError}
      />
      <StateView state={state} empty={rows.length === 0} emptyText="还没有任何连接。在下方连接第一个服务吧。">
        <ul className="a3-list">
          {rows.map((c) => (
            <li key={`${c.source || "center"}:${c.service_id}`} className="a3-card">
              <button type="button" className="wb-quiet-btn a3-card-main" onClick={() => openDetail(c)}>
                <span className="a3-card-title">{c.display_name || c.service_id}</span>
                <span className="a3-tag">{SOURCE_LABEL[c.source || "connection_center"] || "连接"}</span>
                <span className="a3-tag">{STATUS_LABEL[c.status] || c.status}</span>
                {c.source === "connection_center" && (
                  <span className="a3-tag">{ownershipLabel(c.ownership, companies)}</span>
                )}
                {c.source === "connection_center" && (
                  <span className="a3-tag">{agentLabel(c.ownership, agents)}</span>
                )}
              </button>
              {c.oauth_available && c.status !== "connected" && (
                <>
                  <ScopesPicker
                    label={`${c.display_name || c.service_id} 授权范围`}
                    defaultScopes={parseDefaultScopes(c)}
                    selected={oauthScopes[c.service_id] ?? null}
                    onChange={(sel) =>
                      setOauthScopes((m) => ({ ...m, [c.service_id]: sel }))
                    }
                  />
                  <button type="button" className="wb-primary-btn" onClick={() => startOAuth(c.service_id)}>
                    去授权连接
                  </button>
                </>
              )}
              {c.source === "connection_center" && c.status === "connected" && (
                <button type="button" className="wb-quiet-btn" onClick={() => revoke(c.service_id)}>
                  撤销连接
                </button>
              )}
            </li>
          ))}
        </ul>
      </StateView>

      {selected && (
        <div className="a3-panel">
          <h2>{selected.display_name || selected.service_id}</h2>
          <p>状态：{STATUS_LABEL[selected.status] || selected.status}</p>
          {selected.scopes && selected.scopes.length > 0 && (
            <p>授权范围：{selected.scopes.join("、")}</p>
          )}
          {selected.source === "connection_center" ? (
            <>
              <p>当前归属：{ownershipLabel(selected.ownership, companies)} · {agentLabel(selected.ownership, agents)}</p>
              <OwnershipPicker
                label="连接归属空间"
                value={detailOwn}
                onChange={ownSetter(setDetailOwn, setDetailAgent)}
                companies={companies}
                loadError={companiesError}
              />
              <AgentPicker
                label="连接归属员工"
                value={detailAgent}
                onChange={setDetailAgent}
                agents={agents}
                spaceSelection={detailOwn}
                loadError={agentsError}
              />
              <button type="button" className="wb-primary-btn" onClick={() => saveOwnership(selected.service_id)}>
                保存归属
              </button>
              <label className="a3-field">
                能使用这个连接的助手（用逗号分开，留空 = 谁都不能用）
                <input value={botsDraft} onChange={(e) => setBotsDraft(e.target.value)} />
              </label>
              <button type="button" className="wb-primary-btn" onClick={() => saveBots(selected.service_id)}>
                保存名单
              </button>
            </>
          ) : (
            <p>这个条目来自其他服务清单，这里只能查看，不能在这里改动。</p>
          )}
        </div>
      )}

      <form className="a3-panel" onSubmit={connectNotion}>
        <h2>连接 Notion</h2>
        <p>
          请填 Notion 里新建的「内部 Integration」的 secret token（ntn_…，只显示一次），不要填你的登录密码。
          在 Notion 的「设置 → 连接/Integration」里新建内部 Integration 就能拿到。提交时会实测校验这个 token，通过后才保存，这个页面不会再显示它。
          连好之后，还要把想给 Jarvis 用的页面/数据库分享给这个 Integration（页面右上角 Share → 选它），不分享的 Jarvis 看不到。
        </p>
        <label className="a3-field">Integration secret token<input required type="password" autoComplete="off" value={notion.token} onChange={(e) => setNotion({ token: e.target.value })} placeholder="ntn_…" /></label>
        <OwnershipPicker label="Notion 连接归属空间" value={notionOwn} onChange={ownSetter(setNotionOwn, setNotionAgent)} companies={companies} loadError={companiesError} allowPreserve />
        <AgentPicker label="Notion 连接归属员工" value={notionAgent} onChange={setNotionAgent} agents={agents} spaceSelection={notionOwn} loadError={agentsError} />
        <p>授权范围由后端固定{
          (() => {
            const fixed = parseDefaultScopes(
              rows.find((c) => c.service_id === "notion"),
            );
            return fixed.length ? `（${fixed.join("、")}）` : "";
          })()
        }，此处不可选。</p>
        <button type="submit" className="wb-primary-btn">连接 Notion</button>
      </form>

      <form className="a3-panel" onSubmit={connectWordpress}>
        <h2>连接 WordPress 网站</h2>
        <p>
          请填网站后台生成的「应用程序密码」（Application Password），不要填你的登录密码。
          在网站后台的「用户 → 个人资料 → 应用程序密码」里可以生成。提交后密码只发给服务器保存，这个页面不会再显示它。
        </p>
        <label className="a3-field">网站地址<input required value={wp.site_url} onChange={(e) => setWp({ ...wp, site_url: e.target.value })} placeholder="https://example.com" /></label>
        <label className="a3-field">用户名<input required value={wp.username} onChange={(e) => setWp({ ...wp, username: e.target.value })} /></label>
        <label className="a3-field">应用程序密码<input required type="password" autoComplete="off" value={wp.app_password} onChange={(e) => setWp({ ...wp, app_password: e.target.value })} /></label>
        <OwnershipPicker label="网站连接归属空间" value={wpOwn} onChange={ownSetter(setWpOwn, setWpAgent)} companies={companies} loadError={companiesError} allowPreserve />
        <AgentPicker label="网站连接归属员工" value={wpAgent} onChange={setWpAgent} agents={agents} spaceSelection={wpOwn} loadError={agentsError} />
        <p>授权范围由后端固定{
          (() => {
            const fixed = parseDefaultScopes(
              rows.find((c) => c.service_id === "wordpress"),
            );
            return fixed.length ? `（${fixed.join("、")}）` : "";
          })()
        }，此处不可选。</p>
        <button type="submit" className="wb-primary-btn">连接网站</button>
      </form>

      <form className="a3-panel" onSubmit={connectSlack}>
        <h2>连接 Slack</h2>
        <p>
          请填 Slack App 的 Bot Token（以 xoxb- 开头）和 Signing Secret，不要填你的登录密码。
          在 api.slack.com/apps 建 App 后，Bot Token 在「OAuth &amp; Permissions」里，Signing Secret 在「Basic Information」里。
          提交后密钥只发给服务器保存，这个页面不会再显示它。发消息须另走审批，连接本身不发任何消息。
        </p>
        <label className="a3-field">Bot Token<input required type="password" autoComplete="off" value={slack.bot_token} onChange={(e) => setSlack({ ...slack, bot_token: e.target.value })} placeholder="xoxb-..." /></label>
        <label className="a3-field">Signing Secret<input required type="password" autoComplete="off" value={slack.signing_secret} onChange={(e) => setSlack({ ...slack, signing_secret: e.target.value })} /></label>
        <OwnershipPicker label="Slack 连接归属空间" value={slackOwn} onChange={ownSetter(setSlackOwn, setSlackAgent)} companies={companies} loadError={companiesError} allowPreserve />
        <AgentPicker label="Slack 连接归属员工" value={slackAgent} onChange={setSlackAgent} agents={agents} spaceSelection={slackOwn} loadError={agentsError} />
        <p>授权范围由后端固定{
          (() => {
            const fixed = parseDefaultScopes(
              rows.find((c) => c.service_id === "slack"),
            );
            return fixed.length ? `（${fixed.join("、")}）` : "";
          })()
        }，此处不可选。</p>
        <button type="submit" className="wb-primary-btn">连接 Slack</button>
      </form>
    </section>
  );
}
