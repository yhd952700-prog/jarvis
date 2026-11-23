import {cpSync,existsSync,mkdirSync} from 'fs';import {execSync} from 'child_process';
execSync('npm run build',{stdio:'inherit'});
const root=new URL('../../',import.meta.url).pathname;const next=root+'console-next';const cons=root+'console';
mkdirSync(next+'/theme',{recursive:true});
cpSync(cons+'/theme',next+'/theme',{recursive:true});
for(const f of ['manifest.webmanifest','sw.js','favicon.svg','apple-touch-icon.png','icon-192.png','icon-512.png','icon-512-maskable.png','xiaotie.webp','xiaotie-original-cut.webp','pwa-shot-narrow.png','pwa-shot-wide.png']) if(existsSync(cons+'/'+f)) cpSync(cons+'/'+f,next+'/'+f);
for(let i=0;i<20;i++){/* splash files */} 
import {readdirSync} from 'fs'; for(const f of readdirSync(cons)) if(f.startsWith('splash-')) cpSync(cons+'/'+f,next+'/'+f);
console.log('staged console-next/');
