import {cpSync,mkdirSync,readFileSync,rmSync,writeFileSync} from 'fs';import {execSync} from 'child_process';
const root=new URL('../../',import.meta.url).pathname;const next=root+'console-next';const cons=root+'console';
// Clean the staging dir BEFORE building so two generations of hashed
// assets can never mix (the vite build uses emptyOutDir:false).
rmSync(next,{recursive:true,force:true});
mkdirSync(next,{recursive:true});
execSync('npm run build',{stdio:'inherit'});
// PWA files (manifest.webmanifest, sw.js, icons, splash-*, pwa-shot-*)
// are source-owned in console-src/public/ and copied into console-next/
// by the vite build itself. They must NOT be copied back from the old
// console/ dist: that made dist the only source of truth, so deleting
// console/ made the PWA surface unrebuildable from source (B2).
// NOTE: public/sw.js carries the precache asset list + VERSION for the
// current dist; after a rebuild that changes hashed asset names, update
// VERSION/PRECACHE_ASSETS in public/sw.js before promoting (same manual
// alignment step as before, now in the source tree).
// Theme overlay source of truth is console-src/theme/ (F-04); the
// console/theme/ tree is a generated copy (sync-theme.mjs). Stage
// copies from source, never back from the old dist.
mkdirSync(next+'/theme',{recursive:true});
cpSync(root+'console-src/theme',next+'/theme',{recursive:true});
// Vite drops the /theme/*.css <link> tags from index.html at build time
// (they are not bundle assets); the theme overlays are presentation-only
// files served from theme/, so re-inject their links into the staged
// index.html or the promoted dist silently loses both themes (ci-e1
// rebuild found the links missing; dist contract test locks them).
const indexPath=next+'/index.html';
let indexHtml=readFileSync(indexPath,'utf8');
for(const href of ['/theme/jarvis-theme.css','/theme/jarvis-future-theme.css']){
 if(!indexHtml.includes(href)){
  indexHtml=indexHtml.replace('</head>',
   '    <link rel="stylesheet" href="'+href+'">\n  </head>');
 }
}
writeFileSync(indexPath,indexHtml);
console.log('staged console-next/');
