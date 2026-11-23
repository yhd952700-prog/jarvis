import { lazy, type ComponentType, type LazyExoticComponent } from "react";

// Page registry (A3 batch convention): every face registers here as
// {id, title, lazy loader}. Navigation is hash based: #/p/<id>, and
// window.__jarvisNav(id) is the programmatic entry (used by the
// chat-driven open_view mechanism).
export type PageEntry = {
  id: string;
  title: string;
  loader: LazyExoticComponent<ComponentType>;
};

export const PAGES: PageEntry[] = [
  { id: "connections", title: "连接中心", loader: lazy(() => import("./ConnectionsPage")) },
  { id: "ops", title: "操作台", loader: lazy(() => import("./OpsPage")) },
  { id: "governance", title: "治理面", loader: lazy(() => import("./GovernancePage")) },
];

export function pageById(id: string): PageEntry | undefined {
  return PAGES.find((p) => p.id === id);
}
