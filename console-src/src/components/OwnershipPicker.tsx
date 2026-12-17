import { useEffect, useState } from "react";
import { api } from "../lib/api";
import {
  PRESERVE_SELECTION,
  parseCompanies,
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
