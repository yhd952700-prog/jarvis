import {cpSync,existsSync,mkdirSync,readdirSync,rmSync} from 'fs';import {execSync} from 'child_process';
const root=new URL('../../',import.meta.url).pathname;const next=root+'console-next';const cons=root+'console';
// Clean the staging dir BEFORE building so two generations of hashed
// assets can never mix (the vite build uses emptyOutDir:false).
rmSync(next,{recursive:true,force:true});
mkdirSync(next,{recursive:true});
execSync('npm run build',{stdio:'inherit'});
mkdirSync(next+'/theme',{recursive:true});
cpSync(cons+'/theme',next+'/theme',{recursive:true});
for(const f of ['manifest.webmanifest','sw.js','favicon.svg','apple-touch-icon.png','icon-192.png','icon-512.png','icon-512-maskable.png','xiaotie.webp','xiaotie-nobg.webp','xiaotie-original-cut.webp','pwa-shot-narrow.png','pwa-shot-wide.png']) if(existsSync(cons+'/'+f)) cpSync(cons+'/'+f,next+'/'+f);
for(const f of readdirSync(cons)) if(f.startsWith('splash-')) cpSync(cons+'/'+f,next+'/'+f);
console.log('staged console-next/');
