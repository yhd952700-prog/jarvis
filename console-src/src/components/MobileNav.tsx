import React from 'react';
import {mobileNavItems} from '../lib/nav';
import {workspaceName} from '../lib/workspaceName';
// E0：移动端底栏导航（七项）。仅窄视口显示（styles.css @media 720px 内放行），
// 宽屏由样式隐藏；管家项指向 pages/Butler.tsx（#/p/Butler）。
export default function MobileNav() {
  const items = mobileNavItems();
  const current =
    (typeof location !== 'undefined' &&
      location.hash.match(/#\/p\/(\w+)/)?.[1]) ||
    'workbench';
  return (
    <nav className="wb-mobile-nav" aria-label="底栏导航">
      {items.map((item) => (
        <a
          key={item.key}
          href={item.href}
          data-key={item.key}
          className={
            current === item.key ||
            (item.key === 'butler' && current === 'Butler')
              ? 'wb-active'
              : undefined
          }
          aria-label={item.key === 'butler' ? '管家' : item.title}
        >
          {item.key === 'butler'
            ? '管家'
            : item.key === 'workbench'
              ? workspaceName.name_zh
              : item.title}
        </a>
      ))}
    </nav>
  );
}
