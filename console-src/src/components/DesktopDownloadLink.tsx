import React from 'react';
// E0：下载入口仅网页端可见（CSS 按 html[data-client] 分流，本组件只负责链接
// 本身）；桌面壳与手机端由样式隐藏，绝不在组件里按宽度猜身份。
export const DESKTOP_RELEASE_URL =
  'https://github.com/yhd952700-prog/YHD/releases/latest';
export default function DesktopDownloadLink() {
  return (
    <a
      className="os-download-link"
      href={DESKTOP_RELEASE_URL}
      target="_blank"
      rel="noreferrer"
    >
      下载 Windows 桌面版
    </a>
  );
}
