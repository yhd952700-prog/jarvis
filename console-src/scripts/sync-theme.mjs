// F-04 theme 单源同步：console-src/theme/（唯一源）→ console/theme/
// （dist 生成副本，网关/打包只认副本）。改主题只改源，改完跑
//   node console-src/scripts/sync-theme.mjs           同步副本
//   node console-src/scripts/sync-theme.mjs --check   只查漂移，漂移非零退出
// 同步后须按 FRONTEND-CANON §3 重签 dist（scripts/resign_console.py）。
import { cpSync, existsSync, readFileSync, readdirSync, statSync } from 'fs';
import { createHash } from 'crypto';
import { dirname, join, relative } from 'path';
import { fileURLToPath } from 'url';

const here = dirname(fileURLToPath(import.meta.url));
const SRC = join(here, '..', 'theme');
const DST = join(here, '..', '..', 'console', 'theme');
const check = process.argv.includes('--check');

function walk(dir, base = dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) out.push(...walk(p, base));
    else out.push(relative(base, p));
  }
  return out.sort();
}
const md5 = (p) => createHash('md5').update(readFileSync(p)).digest('hex');

const files = walk(SRC);
if (check) {
  let drift = 0;
  for (const f of files) {
    const dst = join(DST, f);
    if (!existsSync(dst) || md5(dst) !== md5(join(SRC, f))) {
      console.error(`DRIFT: console/theme/${f} 与源 console-src/theme/${f} 不一致；禁手改副本，改源后跑 sync-theme.mjs`);
      drift++;
    }
  }
  const extra = existsSync(DST) ? walk(DST).filter((f) => !files.includes(f)) : [];
  for (const f of extra) {
    console.error(`DRIFT: console/theme/${f} 在源中不存在（dist 多余文件）`);
    drift++;
  }
  if (drift) process.exit(1);
  console.log(`OK: theme 源/副本 ${files.length} 文件 md5 一致`);
} else {
  cpSync(SRC, DST, { recursive: true });
  for (const f of files) {
    if (md5(join(DST, f)) !== md5(join(SRC, f))) {
      console.error(`sync 后仍不一致: ${f}`);
      process.exit(1);
    }
  }
  console.log(`synced console-src/theme -> console/theme (${files.length} files)`);
}
