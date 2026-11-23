import { Suspense, useCallback, useEffect, useState } from "react";
import { api, ApiError } from "./api";
import { PAGES, pageById } from "./pages/registry";

// Shell for the rebuilt console (console-next). Provides the wb DOM
// vocabulary the theme overlays hook onto (.wb-shell/.wb-rail/
// .wb-main/.wb-chat/.wb-composer), hash routing #/p/<id>, the
// programmatic navigation entry window.__jarvisNav(id), and the
// chat box wired to the backend open_view mechanism: saying
// "打开操作台" in chat really opens that face.

declare global {
  interface Window {
    __jarvisNav?: (id: string) => void;
  }
}

function currentPageId(): string {
  const m = window.location.hash.match(/^#\/p\/([a-z0-9-]+)/i);
  return m && pageById(m[1]) ? m[1] : "ops";
}

export default function App() {
  const [pageId, setPageId] = useState<string>(currentPageId);
  const [theme, setTheme] = useState<"future" | "classic">("future");
  const [chatText, setChatText] = useState("");
  const [chatMsg, setChatMsg] = useState("");

  const nav = useCallback((id: string) => {
    if (!pageById(id)) return;
    window.location.hash = `#/p/${id}`;
    setPageId(id);
  }, []);

  useEffect(() => {
    window.__jarvisNav = nav;
    const onHash = () => setPageId(currentPageId());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [nav]);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  async function sendChat(ev: React.FormEvent) {
    ev.preventDefault();
    const text = chatText.trim();
    if (!text) return;
    setChatMsg("");
    try {
      const out = await api.post<{ page_id: string; title: string }>(
        "/v1/chat-nav/open-view",
        { text },
      );
      setChatMsg(`好，正在打开${out.title}。`);
      setChatText("");
      nav(out.page_id);
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        setChatMsg("没听出要打开哪个页面。可以试着说「打开操作台」「打开连接中心」或「打开治理面」。");
      } else if (err instanceof ApiError && err.status === 403) {
        setChatMsg("只有机主本人能用聊天打开页面。");
      } else {
        setChatMsg("这次没能打开，请稍后再试一次。");
      }
    }
  }

  const page = pageById(pageId) || PAGES[0];
  const PageComp = page.loader;

  return (
    <div className="wb-shell">
      <nav className="wb-rail" aria-label="主导航">
        <div className="wb-rail-top">
          <span className="wb-jarvis-name">贾维斯</span>
          {PAGES.map((p) => (
            <button
              key={p.id}
              type="button"
              className={`wb-rail-item${p.id === pageId ? " wb-active" : ""}`}
              onClick={() => nav(p.id)}
            >
              {p.title}
            </button>
          ))}
        </div>
        <div className="wb-rail-bottom">
          <button
            type="button"
            className="wb-quiet-btn"
            onClick={() => setTheme(theme === "future" ? "classic" : "future")}
          >
            {theme === "future" ? "换经典外观" : "换未来外观"}
          </button>
        </div>
      </nav>

      <div className="wb-main-wrap">
        <Suspense fallback={<div className="wb-empty">正在加载…</div>}>
          <PageComp key={page.id} />
        </Suspense>

        <div className="wb-chat a3-chat">
          <form className="wb-composer" onSubmit={sendChat}>
            <label className="a3-chat-label" htmlFor="a3-chat-input">
              跟贾维斯说话（例如：打开操作台）
            </label>
            <div className="wb-composer-row">
              <input
                id="a3-chat-input"
                value={chatText}
                onChange={(e) => setChatText(e.target.value)}
                placeholder="说一句，例如：打开连接中心"
              />
              <button type="submit" className="wb-send-btn wb-primary-btn">发送</button>
            </div>
            {chatMsg && <p className="wb-composer-hint" role="status">{chatMsg}</p>}
          </form>
        </div>
      </div>
    </div>
  );
}
