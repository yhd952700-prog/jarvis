import React from "react";import {createRoot} from "react-dom/client";import App from "./App";import "./styles/tokens.css";import "./styles.css";import {applyClientAttributes} from "./lib/mode";
// E0：首屏前先把客户端身份写到 <html> dataset 上（桌面壳/网页/手机分流），
// 尺寸变化时重算（桌面壳 UA 命中时恒为 desktop，不受尺寸影响）。
applyClientAttributes();
window.addEventListener("resize", () => applyClientAttributes());
createRoot(document.getElementById("root")!).render(<React.StrictMode><App/></React.StrictMode>);
