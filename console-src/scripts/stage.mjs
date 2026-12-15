import {cpSync,mkdirSync,rmSync} from 'fs';import {execSync} from 'child_process';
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
// Theme overlay remains canonical in console/theme/ per FRONTEND-CANON.md
// and is copied verbatim.
mkdirSync(next+'/theme',{recursive:true});
cpSync(cons+'/theme',next+'/theme',{recursive:true});
console.log('staged console-next/');
