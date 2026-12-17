import { useEffect, useState } from "react";
import { api } from "../lib/api";
import {
  PRESERVE_SELECTION,
  agentOptionsForSpace,
  parseAgents,
  parseCompanies,
  staleAgentOption,
  type AgentOption,
  type CompanySpace,
} from "../lib/ownership";

// 旧控制台归属选择器（p1）：桌面与手机共用同一组件、同一真值来源
// GET /v1/companies，无分叉实现。无空间可选或读取失败时明示新条目
// 将落 global_legacy 未隔离，绝不静默。

export function useCompanies(): {
  companies: CompanySpace[];
  loadError: boolean;
} {
  const [companies, setCompanies] = useState<CompanySpace[]>([]);
  const [loadError, setLoadError] = useState(false);
  useEffect(() => {
    let alive = true;
    api("/v1/companies")
      .then((d) => {
        if (alive) setCompanies(parseCompanies(d));
      })
      .catch(() => {
        if (alive) setLoadError(true);
      });
    return () => {
      alive = false;
    };
  }, []);
  return { companies, loadError };
}

export function OwnershipPicker(props: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  companies: CompanySpace[];
  loadError?: boolean;
  allowPreserve?: boolean;
  preserveLabel?: string;
}) {
  const { companies, loadError } = props;
  return (
    <label className="a3-field">
      {props.label}
      <select
        aria-label={props.label}
        value={props.value}
        onChange={(e) => props.onChange(e.target.value)}
        style={{ minHeight: 44 }}
      >
        {props.allowPreserve && (
          <option value={PRESERVE_SELECTION}>
            {props.preserveLabel
              || "保持现有归属（重连不改；新建落 global_legacy 未隔离）"}
          </option>
        )}
        <option value="">全局旧条目 · 未隔离（global_legacy）</option>
        {companies.map((c) => (
          <option key={c.space_id} value={c.space_id}>
            空间「{c.name || c.space_id}」
          </option>
        ))}
      </select>
      <small>
        绑空间后仅本空间可见可用；选全局旧条目即未隔离（global_legacy），
        不冒充隔离。
        {loadError
          ? "空间列表暂时读不到：现在提交将按所选归属落 global_legacy 未隔离。"
          : companies.length === 0
            ? "暂无空间可选：新条目将落 global_legacy 未隔离。"
            : ""}
      </small>
    </label>
  );
}

// ---- q 批：员工（agent_id）选择器 ----
// 真值来源 GET /v1/workbench/bots?include_archived=true（含已归档
// 只为诚实标注当前绑定，选项只列所选空间未归档员工）。桌面与手机
// 共用同一组件、同一真值来源，无分叉实现。无空间/保持/全局态
// 员工不可选并明示原因（后端拒绝无 space 的 agent 假绑定）。

export function useAgents(): {
  agents: AgentOption[];
  loadError: boolean;
} {
  const [agents, setAgents] = useState<AgentOption[]>([]);
  const [loadError, setLoadError] = useState(false);
  useEffect(() => {
    let alive = true;
    api("/v1/workbench/bots?include_archived=true")
      .then((d) => {
        if (alive) setAgents(parseAgents(d));
      })
      .catch(() => {
        if (alive) setLoadError(true);
      });
    return () => {
      alive = false;
    };
  }, []);
  return { agents, loadError };
}

export function AgentPicker(props: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  agents: AgentOption[];
  spaceSelection: string;
  loadError?: boolean;
}) {
  const { agents, spaceSelection, loadError } = props;
  const options = agentOptionsForSpace(agents, spaceSelection);
  const stale = staleAgentOption(agents, spaceSelection, props.value);
  const noSpace = !spaceSelection
    || spaceSelection === PRESERVE_SELECTION;
  return (
    <label className="a3-field">
      {props.label}
      <select
        aria-label={props.label}
        value={props.value}
        disabled={noSpace}
        onChange={(e) => props.onChange(e.target.value)}
        style={{ minHeight: 44 }}
      >
        <option value="">不绑员工（仅绑空间）</option>
        {stale && <option value={stale.agent_id}>{stale.label}</option>}
        {options.map((o) => (
          <option key={o.agent_id} value={o.agent_id}>
            {o.label}
          </option>
        ))}
      </select>
      <small>
        {spaceSelection === PRESERVE_SELECTION
          ? "保持现有归属时员工绑定一并保持；先选空间才能改绑员工。"
          : !spaceSelection
            ? "全局旧条目未隔离（global_legacy），不能绑员工；先选空间。"
            : loadError
              ? "员工列表暂时读不到：现在提交将按所选员工绑定（未选即不绑员工）。"
              : options.length === 0
                ? "所选空间暂无可选员工：将只绑空间、不绑员工。"
                : "JARVIS 本体归属全部空间、任意空间可选；其余只列所选空间的员工，绑员工后归属落到该员工名下。"}
      </small>
    </label>
  );
}

// ---- q 批：scopes 选择器（仅 OAuth 面） ----
// 枚举只来自后端条目 default_scopes；selected=null 表示未改
// （全选=后端默认，提交省略）。后端读不到枚举时不显示假选项、
// 明示按后端默认申请。

export function ScopesPicker(props: {
  label: string;
  defaultScopes: string[];
  selected: string[] | null;
  onChange: (selected: string[] | null) => void;
}) {
  const { defaultScopes, selected } = props;
  if (defaultScopes.length === 0) {
    return (
      <p>
        {props.label}：后端未给出可选授权范围，将按后端默认范围申请。
      </p>
    );
  }
  const checked = selected === null ? defaultScopes : selected;
  function toggle(scope: string, on: boolean) {
    const next = on
      ? [...checked, scope]
      : checked.filter((s) => s !== scope);
    props.onChange(
      next.length === defaultScopes.length ? null : next,
    );
  }
  return (
    <fieldset className="a3-field">
      <legend>{props.label}（全选=后端默认范围）</legend>
      {defaultScopes.map((scope) => (
        <label key={scope} style={{ display: "block", minHeight: 44 }}>
          <input
            type="checkbox"
            aria-label={`${props.label} ${scope}`}
            checked={checked.includes(scope)}
            onChange={(e) => toggle(scope, e.target.checked)}
          />
          {scope}
        </label>
      ))}
      <small>
        只申请勾选的范围；全不选会被拦截（后端空范围会回落默认，
        不假装零授权）。
      </small>
    </fieldset>
  );
}
