// 成熟表单组件唯一权威 (fe-suggest-a 片3, Hughes 全部批准 2026-12-19):
// Radix UI Select/Switch/Tabs/Popover + cmdk 搜索选择 (均为 MIT, 直接依赖
// 成熟开源核心, 不自研下拉/开关/分段交互)。各岛只从这里取表单控件,
// 原生 select/手写 switch/tablist 已逐面删除。形态保护: 触发器保留各面
// 原 className (set-sel/chip/宿主 cls 等) 与 id/aria-label/style, CSS 在
// ui2 单一样式表 .jf-* 段复刻原生 select 形态; 后端仍走各面既有 bridge
// 单通道, 本文件不发请求、不持有业务状态。
// 选项仍以 <option>/<optgroup> 子元素声明 (与原生写法一致), 本组件解析
// 为 Radix/cmdk 选项; 空值 "" 是合法业务值 (不选/全部), Radix Item 禁
// 空字符串, 内部以哨兵映射、对外仍回传 ""。
import React, { useMemo, useState } from "react";
import * as Select from "@radix-ui/react-select";
import * as Switch from "@radix-ui/react-switch";
import * as Tabs from "@radix-ui/react-tabs";
import * as Popover from "@radix-ui/react-popover";
import { Command } from "cmdk";

export interface FormOption {
  value: string;
  label: string;
  disabled?: boolean;
  group?: string;
}

const EMPTY = "__jf_empty__";
const toRadix = (v: string) => (v === "" ? EMPTY : v);
const fromRadix = (v: string) => (v === EMPTY ? "" : v);

function textOf(node: React.ReactNode): string {
  if (node == null || typeof node === "boolean") return "";
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(textOf).join("");
  if (React.isValidElement(node)) {
    return textOf((node.props as { children?: React.ReactNode }).children);
  }
  return "";
}

// 解析 <option>/<optgroup> 子元素 (含 map/片段产出的数组) 为选项表。
export function parseFormOptions(children: React.ReactNode): FormOption[] {
  const out: FormOption[] = [];
  const walk = (node: React.ReactNode, group?: string) => {
    React.Children.forEach(node, (child) => {
      if (!React.isValidElement(child)) return;
      const props = child.props as Record<string, unknown>;
      if (child.type === "option") {
        const label = textOf(props.children as React.ReactNode).trim();
        out.push({
          value: props.value != null ? String(props.value) : label,
          label,
          disabled: Boolean(props.disabled),
          group,
        });
      } else if (child.type === "optgroup") {
        walk(props.children as React.ReactNode, String(props.label ?? ""));
      } else if (child.type === React.Fragment) {
        walk(props.children as React.ReactNode, group);
      }
    });
  };
  walk(children);
  return out;
}

export interface FormSelectProps {
  id?: string;
  className?: string;
  style?: React.CSSProperties;
  "aria-label"?: string;
  value?: string;
  defaultValue?: string;
  disabled?: boolean;
  searchable?: boolean;
  searchPlaceholder?: string;
  placeholder?: string;
  onValueChange?: (value: string) => void;
  children?: React.ReactNode;
}

// 选择 / 搜索选择: searchable 时走 cmdk 命令面板式过滤 (长名单: 员工/
// 空间/模型), 否则 Radix Select (含键盘 typeahead)。触发器形态一致。
export function FormSelect(props: FormSelectProps) {
  const options = useMemo(
    () => parseFormOptions(props.children), [props.children]);
  const [inner, setInner] = useState(props.defaultValue ?? "");
  const current = props.value !== undefined ? props.value : inner;
  const [open, setOpen] = useState(false);
  const pick = (v: string) => {
    if (props.value === undefined) setInner(v);
    props.onValueChange?.(v);
  };
  const selected = options.find((o) => o.value === current);
  const triggerCls = ((props.className ?? "") + " jf-select").trim();
  const triggerInner = (<>
    <span className="jf-select-val">
      {selected ? selected.label : (props.placeholder ?? "")}
    </span>
    <span className="jf-select-chev" aria-hidden="true" />
  </>);
  const groups: { label?: string; items: FormOption[] }[] = [];
  for (const o of options) {
    const last = groups[groups.length - 1];
    if (last && last.label === o.group) last.items.push(o);
    else groups.push({ label: o.group, items: [o] });
  }

  if (props.searchable) {
    return (
      <Popover.Root open={open} onOpenChange={setOpen}>
        <Popover.Trigger asChild>
          <button type="button" id={props.id} className={triggerCls}
            style={props.style} disabled={props.disabled}
            aria-label={props["aria-label"]} aria-haspopup="listbox"
            data-jf-value={current}>
            {triggerInner}
          </button>
        </Popover.Trigger>
        <Popover.Portal>
          <Popover.Content className="jf-select-content jf-search-content"
            align="start" sideOffset={4}
            onOpenAutoFocus={(e) => e.preventDefault()}>
            <Command label={props["aria-label"] ?? "搜索选择"}>
              <Command.Input className="jf-search-input" autoFocus
                placeholder={props.searchPlaceholder ?? "搜索…"} />
              <Command.List className="jf-search-list">
                <Command.Empty className="jf-search-empty">没有找到匹配项，换个关键词试试</Command.Empty>
                {groups.map((g, gi) => (
                  <Command.Group key={gi} heading={g.label}
                    className="jf-select-group">
                    {g.items.map((o) => (
                      <Command.Item key={o.value + "\0" + o.label}
                        className="jf-select-item" disabled={o.disabled}
                        value={o.label + " " + o.value}
                        data-checked={o.value === current || undefined}
                        onSelect={() => { pick(o.value); setOpen(false); }}>
                        <span className="jf-select-item-label">{o.label}</span>
                        {o.value === current
                          ? <span className="jf-select-check" aria-hidden="true">✓</span>
                          : null}
                      </Command.Item>
                    ))}
                  </Command.Group>
                ))}
              </Command.List>
            </Command>
          </Popover.Content>
        </Popover.Portal>
      </Popover.Root>
    );
  }

  const hasCurrent = options.some((o) => o.value === current);
  return (
    <Select.Root value={hasCurrent ? toRadix(current) : undefined}
      disabled={props.disabled}
      onValueChange={(v) => pick(fromRadix(v))}>
      <Select.Trigger id={props.id} className={triggerCls} style={props.style}
        aria-label={props["aria-label"]} data-jf-value={current}>
        {triggerInner}
      </Select.Trigger>
      <Select.Portal>
        <Select.Content className="jf-select-content" position="popper"
          sideOffset={4}>
          <Select.Viewport className="jf-select-viewport">
            {groups.map((g, gi) => {
              const items = g.items.map((o) => (
                <Select.Item key={o.value + "\0" + o.label}
                  className="jf-select-item" value={toRadix(o.value)}
                  disabled={o.disabled}>
                  <Select.ItemText>{o.label}</Select.ItemText>
                  <Select.ItemIndicator className="jf-select-check">
                    ✓
                  </Select.ItemIndicator>
                </Select.Item>
              ));
              return g.label
                ? (<Select.Group key={gi} className="jf-select-group">
                    <Select.Label className="jf-select-group-label">
                      {g.label}
                    </Select.Label>
                    {items}
                  </Select.Group>)
                : <React.Fragment key={gi}>{items}</React.Fragment>;
            })}
          </Select.Viewport>
        </Select.Content>
      </Select.Portal>
    </Select.Root>
  );
}

// 开关: Radix Switch 核心。默认渲染滑块 (jc-switch 形态, checked 时带
// .on 保旧 CSS); 传 children 文本时为文本钮形态 (settings 已开启/已关闭,
// 视觉不变, 补 role=switch/aria-checked 语义)。
export function FormSwitch(props: {
  className?: string;
  checked: boolean;
  disabled?: boolean;
  "aria-label"?: string;
  onCheckedChange: (checked: boolean) => void;
  children?: React.ReactNode;
}) {
  const cls = ((props.className ?? "") +
    (props.checked && !props.children ? " on" : "")).trim();
  return (
    <Switch.Root type="button" className={cls} checked={props.checked}
      disabled={props.disabled} aria-label={props["aria-label"]}
      onCheckedChange={props.onCheckedChange}>
      {props.children ?? <Switch.Thumb asChild><span /></Switch.Thumb>}
    </Switch.Root>
  );
}

// 分段选择: Radix Tabs 核心 (键盘方向键/aria-selected 由 Radix 管),
// 保留各面容器 class 与 .on 选中形态。
export function FormSegmented(props: {
  className?: string;
  "aria-label"?: string;
  value: string;
  options: { value: string; label: string }[];
  onValueChange: (value: string) => void;
}) {
  return (
    <Tabs.Root value={props.value} onValueChange={props.onValueChange}>
      <Tabs.List className={props.className} aria-label={props["aria-label"]}>
        {props.options.map((o) => (
          <Tabs.Trigger key={o.value} type="button" value={o.value}
            className={props.value === o.value ? "on" : ""}>
            {o.label}
          </Tabs.Trigger>
        ))}
      </Tabs.List>
    </Tabs.Root>
  );
}

// 日期时间: 现状审计无原生 date/time 输入面 (例行时间为自然语言文本,
// 后端契约如此, 不擅改); 本组件为唯一权威入口, 新日期面一律用它,
// 不再手写 input type=date/time。形态与 set-in 一致。
export function FormDateTime(props: {
  id?: string;
  className?: string;
  "aria-label"?: string;
  mode?: "datetime-local" | "date" | "time";
  value: string;
  disabled?: boolean;
  onValueChange: (value: string) => void;
}) {
  return (
    <input type={props.mode ?? "datetime-local"} id={props.id}
      className={((props.className ?? "set-in") + " jf-datetime").trim()}
      aria-label={props["aria-label"]} value={props.value}
      disabled={props.disabled}
      onChange={(e) => props.onValueChange(e.target.value)} />
  );
}

// Field 校验提示: 标签 + 控件 + 错误/提示统一结构; 错误 role=alert
// 并以 aria-describedby 关联 (id 由调用方给控件, 错误段 id=控件id-err)。
export function FormField(props: {
  label: string;
  htmlFor?: string;
  error?: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="jf-field">
      <label htmlFor={props.htmlFor}>{props.label}</label>
      {props.children}
      {props.error
        ? <p className="jf-field-err" role="alert"
            id={props.htmlFor ? props.htmlFor + "-err" : undefined}>
            {props.error}
          </p>
        : props.hint
          ? <p className="jf-field-hint">{props.hint}</p>
          : null}
    </div>
  );
}
