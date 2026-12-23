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
  ownershipFields,
  ownershipLabel,
  parseDefaultScopes,
  scopesPayload,
  selectionOf,
  type OwnershipFields,
  type OwnershipView,
} from "../lib/ownership";

// 连接应用（B28 界面迁移）：服务目录 catalog + 多账号 accounts
// 客户端合并为一列——有账号的服务逐账号一行（可多账号），无账号
// 的目录服务一行未连接占位。详情/OAuth/WordPress/Notion/Slack
// 连接/撤销/可用名单/归属全部走账号面 /v1/connect-apps；连接类
// 动作先建账号（同归属已有活账号则复用重连，不造重复），再调
// 账号的 connect-*/oauth/start。员工选择落 visible-bots 名单
// （账号面无 agent 归属字段，员工可用性即 tool-grants 名单）。

type CatalogService = {
  service_id: string;
  display_name?: string;
  auth_method?: string | null;
  oauth_available?: boolean;
  default_scopes?: string[];
};

type Account = {
  account_id: string;
  service_id: string;
  display_name?: string;
  label?: string;
  status: string;
  status_label?: string;
  auth_method?: string;
  scopes?: string[];
  default_scopes?: string[];
  has_credential?: boolean;
  space_id?: string | null;
  company_id?: string | null;
  connected_at?: number | null;
  last_used_at?: number | null;
};

type AccountDetail = Account & {
  tool_grants?: { agent_id: string; tool_id: string }[];
};

type Conn = {
  account_id?: string;
  service_id: string;
  display_name?: string;
  label?: string;
  status: string;
  status_label?: string;
  auth_method?: string;
  oauth_available?: boolean;
  scopes?: string[];
  default_scopes?: string[];
  visible_bots?: string[];
  has_credential?: boolean;
  ownership?: OwnershipView;
};

type ListPayload = { connections: Conn[] };

const STATUS_LABEL: Record<string, string> = {
  connected: "已连接",
  not_connected: "未连接",
  pending_authorization: "待授权",
  saved_unverified: "已保存待验证",
  degraded: "异常降级",
  expired: "已过期",
  invalid: "凭证无效",
  revoked: "已撤销",
  disabled: "已停用",
};

// B28: OAuth 可用性由后端契约派生（catalog oauth_available），前端不硬编码服务集。

function accountConn(a: Account, svc?: CatalogService): Conn {
  return {
    account_id: a.account_id,
    service_id: a.service_id,
    display_name: svc?.display_name || a.display_name,
    label: a.label,
    status: a.status,
    status_label: a.status_label,
    auth_method: a.auth_method || svc?.auth_method || undefined,
    oauth_available: svc?.oauth_available,
    scopes: a.scopes,
    default_scopes:
      a.default_scopes && a.default_scopes.length
        ? a.default_scopes
        : svc?.default_scopes,
    has_credential: a.has_credential,
    ownership: { space_id: a.space_id, company_id: a.company_id },
  };
}

async function loadConnections(): Promise<ListPayload> {
  const [catalog, accounts] = await Promise.all([
    api.get<{ services: CatalogService[] }>("/v1/connect-apps/catalog"),
    api.get<{ accounts: Account[] }>("/v1/connect-apps/accounts"),
  ]);
  const byService = new Map(catalog.services.map((s) => [s.service_id, s]));
  const rows: Conn[] = accounts.accounts.map((a) =>
    accountConn(a, byService.get(a.service_id)),
  );
  const withAccount = new Set(accounts.accounts.map((a) => a.service_id));
  for (const svc of catalog.services) {
    if (!withAccount.has(svc.service_id)) {
      rows.push({
        service_id: svc.service_id,
        display_name: svc.display_name,
        status: "not_connected",
        auth_method: svc.auth_method || undefined,
        oauth_available: svc.oauth_available,
        default_scopes: svc.default_scopes,
      });
    }
  }
  return { connections: rows };
}

export default function ConnectionsPage() {
  const { state, reload } = useLoad<ListPayload>(loadConnections);
  const [selected, setSelected] = useState<Conn | null>(null);
  const [notice, setNotice] = useState("");
  const [botsDraft, setBotsDraft] = useState("");
  const [wp, setWp] = useState({ site_url: "", username: "", app_password: "" });
  const [notion, setNotion] = useState({ token: "" });
  const [slack, setSlack] = useState({ bot_token: "", signing_secret: "" });
  const [degraded, setDegraded] = useState<string[]>([]);
  const { companies, loadError: companiesError } = useCompanies();
  const { agents, loadError: agentsError } = useAgents();
  // 归属选择：默认保持现有归属（重连复用同归属账号、不改归属；
  // 无账号新建落全局并明示），选空间带真值 space_id/company_id，
  // 选全局即显式全局。显式选了与既有账号不同的空间时新建该空间
  // 的账号（多账号面），不静默改绑既有账号。
  const [oauthOwn, setOauthOwn] = useState(PRESERVE_SELECTION);
  const [wpOwn, setWpOwn] = useState(PRESERVE_SELECTION);
  const [notionOwn, setNotionOwn] = useState(PRESERVE_SELECTION);
  const [slackOwn, setSlackOwn] = useState(PRESERVE_SELECTION);
  const [detailOwn, setDetailOwn] = useState("");
  // 员工选择（q 批）：与空间选择配对，换空间即清员工；连接成功后
  // 所选员工写入该账号 visible-bots 名单（未选 = 名单不动/为空，
  // 没有助手能用，fail-closed）。
  const [oauthAgent, setOauthAgent] = useState("");
  const [wpAgent, setWpAgent] = useState("");
  const [notionAgent, setNotionAgent] = useState("");
  const [slackAgent, setSlackAgent] = useState("");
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

  // 建账号或复用同归属活账号重连：保持归属时复用该服务任一活
  // 账号；显式归属时只复用同空间账号，不同空间新建（多账号）。
  async function ensureAccount(
    serviceId: string,
    selection: string,
    own: OwnershipFields,
  ): Promise<string> {
    const listed = await api.get<{ accounts: Account[] }>(
      `/v1/connect-apps/accounts?service_id=${encodeURIComponent(serviceId)}`,
    );
    const live = listed.accounts.filter((a) => a.status !== "revoked");
    const match =
      selection === PRESERVE_SELECTION
        ? live[0]
        : live.find(
            (a) => (a.space_id || null) === (own.space_id || null),
          );
    if (match) return match.account_id;
    const created = await api.post<Account>("/v1/connect-apps/accounts", {
      service_id: serviceId,
      space_id: own.space_id || undefined,
      company_id: own.company_id || undefined,
    });
    return created.account_id;
  }

  // 所选员工写入可用名单；失败不冒充连接失败，如实回报名单未存。
  async function applyAgent(
    accountId: string,
    agentId: string,
  ): Promise<boolean> {
    if (!agentId) return true;
    try {
      await api.put(
        `/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/visible-bots`,
        { visible_bots: [agentId] },
      );
      return true;
    } catch {
      return false;
    }
  }

  async function openDetail(c: Conn) {
    if (!c.account_id) {
      setSelected(c);
      return;
    }
    try {
      const detail = await api.get<AccountDetail>(
        `/v1/connect-apps/accounts/${encodeURIComponent(c.account_id)}`,
      );
      const merged: Conn = {
        ...accountConn(detail),
        oauth_available: c.oauth_available,
        default_scopes:
          detail.default_scopes && detail.default_scopes.length
            ? detail.default_scopes
            : c.default_scopes,
        visible_bots: (detail.tool_grants || [])
          .filter((g) => g.tool_id === "*")
          .map((g) => g.agent_id),
      };
      setSelected(merged);
      setDetailOwn(selectionOf(merged.ownership));
      setBotsDraft((merged.visible_bots || []).join(", "));
    } catch {
      // Degraded: detail unavailable — show what the list gave us.
      setSelected(c);
      setDetailOwn(selectionOf(c.ownership));
      setBotsDraft((c.visible_bots || []).join(", "));
      setDegraded((d) => [...d, c.service_id]);
    }
  }

  async function startOAuth(row: Conn) {
    setNotice("");
    const serviceId = row.service_id;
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
      const accountId =
        row.account_id ||
        (await ensureAccount(serviceId, oauthOwn, own));
      if (
        row.account_id &&
        oauthOwn !== PRESERVE_SELECTION &&
        (row.ownership?.space_id || null) !== (own.space_id || null)
      ) {
        await api.put(
          `/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/ownership`,
          {
            space_id: own.space_id || undefined,
            company_id: own.company_id || undefined,
          },
        );
      }
      const out = await api.post<{ authorize_url: string }>(
        `/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/oauth/start`,
        {
          redirect_uri: `${window.location.origin}/v1/connect-apps/oauth/callback/${serviceId}`,
          scopes: scopeSel.scopes,
        },
      );
      const agentOk = await applyAgent(accountId, own.agent_id || "");
      window.open(out.authorize_url, "_blank", "noopener");
      setNotice(
        agentOk
          ? "已打开服务商的授权页面，请在那边确认授权。"
          : "已打开服务商的授权页面，请在那边确认授权。可用名单没保存成功，授权后请在详情里补名单。",
      );
    } catch (err) {
      setNotice(humanOAuthError(err));
    }
  }

  async function connectWordpress(ev: React.FormEvent) {
    ev.preventDefault();
    setNotice("");
    try {
      const own = ownershipFields(companies, wpOwn, wpAgent);
      const accountId = await ensureAccount("wordpress", wpOwn, own);
      await api.post(
        `/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/connect-wordpress`,
        {
          site_url: wp.site_url,
          username: wp.username,
          app_password: wp.app_password,
        },
      );
      const agentOk = await applyAgent(accountId, own.agent_id || "");
      setWp({ site_url: "", username: "", app_password: "" });
      setNotice(
        agentOk
          ? "网站已连接。"
          : "网站已连接，但可用名单没保存成功，请在详情里补名单。",
      );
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
      const accountId = await ensureAccount("notion", notionOwn, own);
      await api.post(
        `/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/connect-api-key`,
        { api_key: notion.token },
      );
      const agentOk = await applyAgent(accountId, own.agent_id || "");
      setNotion({ token: "" });
      setNotice(
        agentOk
          ? "Notion 已连接。记得把要用的页面/数据库分享给这个 Integration，不然 Jarvis 看不到它们。"
          : "Notion 已连接，但可用名单没保存成功，请在详情里补名单。记得把要用的页面/数据库分享给这个 Integration。",
      );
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
      const accountId = await ensureAccount("slack", slackOwn, own);
      await api.post(
        `/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/connect-slack`,
        {
          bot_token: slack.bot_token,
          signing_secret: slack.signing_secret,
        },
      );
      const agentOk = await applyAgent(accountId, own.agent_id || "");
      setSlack({ bot_token: "", signing_secret: "" });
      setNotice(
        agentOk
          ? "Slack 已连接。"
          : "Slack 已连接，但可用名单没保存成功，请在详情里补名单。",
      );
      reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "连接没成功，请检查填写内容。");
    }
  }

  async function revoke(accountId: string) {
    setNotice("");
    try {
      await api.post(
        `/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/revoke`,
      );
      setNotice("已撤销这个连接。它会保留在列表里并标为已撤销，方便日后查阅。");
      setSelected(null);
      reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "撤销没成功，请稍后再试。");
    }
  }

  async function saveBots(accountId: string) {
    const bots = botsDraft.split(",").map((s) => s.trim()).filter(Boolean);
    try {
      await api.put(
        `/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/visible-bots`,
        { visible_bots: bots },
      );
      setNotice("可用名单已保存。名单为空时，没有助手能用这个连接。");
      reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "名单没保存成功。");
    }
  }

  async function saveOwnership(accountId: string) {
    const own = ownershipFields(companies, detailOwn);
    try {
      await api.put(
        `/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/ownership`,
        {
          space_id: own.space_id || undefined,
          company_id: own.company_id || undefined,
        },
      );
      setNotice(
        detailOwn
          ? "归属已保存：这个连接只在本空间可见可用。"
          : "归属已保存：这个连接是全局条目，未隔离。",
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
            <li key={c.account_id || `catalog:${c.service_id}`} className="a3-card">
              <button type="button" className="wb-quiet-btn a3-card-main" onClick={() => openDetail(c)}>
                <span className="a3-card-title">
                  {c.display_name || c.service_id}
                  {c.label && c.label !== c.service_id
                    ? `（${c.label}）`
                    : ""}
                </span>
                <span className="a3-tag">{c.account_id ? "连接账号" : "服务目录"}</span>
                <span className="a3-tag">
                  {c.status_label || STATUS_LABEL[c.status] || c.status}
                </span>
                {c.account_id && (
                  <span className="a3-tag">{ownershipLabel(c.ownership, companies)}</span>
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
                  <button type="button" className="wb-primary-btn" onClick={() => startOAuth(c)}>
                    去授权连接
                  </button>
                </>
              )}
              {c.account_id && c.has_credential && c.status !== "revoked" && (
                <button type="button" className="wb-quiet-btn" onClick={() => revoke(c.account_id as string)}>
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
          <p>状态：{selected.status_label || STATUS_LABEL[selected.status] || selected.status}</p>
          {selected.scopes && selected.scopes.length > 0 && (
            <p>授权范围：{selected.scopes.join("、")}</p>
          )}
          {selected.account_id ? (
            <>
              <p>当前归属：{ownershipLabel(selected.ownership, companies)}</p>
              <OwnershipPicker
                label="连接归属空间"
                value={detailOwn}
                onChange={setDetailOwn}
                companies={companies}
                loadError={companiesError}
              />
              <button type="button" className="wb-primary-btn" onClick={() => saveOwnership(selected.account_id as string)}>
                保存归属
              </button>
              <label className="a3-field">
                能使用这个连接的助手（用逗号分开，留空 = 谁都不能用）
                <input value={botsDraft} onChange={(e) => setBotsDraft(e.target.value)} />
              </label>
              <button type="button" className="wb-primary-btn" onClick={() => saveBots(selected.account_id as string)}>
                保存名单
              </button>
            </>
          ) : (
            <p>这个服务还没有连接账号。授权连接或在下方表单连接后，这里可以改归属和可用名单。</p>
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
