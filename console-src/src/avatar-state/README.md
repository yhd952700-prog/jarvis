# E线 13状态前端独立模块（协调点）

- 本目录为独立文件，未改集成波在途的 `console-src/src/pages/Workbench.tsx`
  与 `styles.css`，避免覆盖冲突。
- 接入方式（集成波执行，约 3 处）：
  1. 工作台顶层建一个 `AvatarStateStore`，`connect(baseUrl, token)` 一次；
     左列表/中聊天/右电脑区/手机用 `selectors.*` 读同一 store
     （React 侧 `useSyncExternalStore(store.subscribe, store.getSnapshot)`）。
  2. 全局样式引入一次 `avatarState.css`。
  3. 吉祥物元素 className 加 `presentation.animation_class`，
     徽标渲染 `presentation.badge`（reduced-motion 由 CSS 静态降级，
     文案用 `presentation.static_badge`）。
- 数据源唯一：`GET /v1/avatar-state/snapshot` + SSE
  `/v1/avatar-state/stream`（桌面/手机同流）；store 内 seq 去重/乱序
  丢弃，断线 onerror 先拉快照对齐。
- 素材开关默认关：`avatar_asset_url` 为 null 时走占位/自定义头像，
  本模块不下发素材。
