/* JARVIS Living Rig — self-built 2.5D mesh-warp + layered-part engine.
   Zero dependencies, raw WebGL1. Characters are programmatic segmentations
   of the flat 512x512 mascot PNGs (base/accessory/eyeL/eyeR/mouth layers,
   see tools/segment.py); nothing is redrawn. Deformation runs in the vertex
   shader over a 14x14 grid: breath/squash/bend/turn(yaw+parallax)/walk bob.
   Part motion: eye blink+gaze, mouth scale, accessory spring lag.
   NOTE: the mascot family has no arms/legs in the source art, so there is
   no limb rig — expression comes from eyes/mouth/accessory/body deform. */
'use strict';
/* IIFE: top-level names (STATES/POSES/...) must not collide with the
   host page globals when embedded in the workbench. */
(function(){

const STATES = ['idle','listening','thinking','planning','working','tool_running',
  'awaiting_approval','waiting_for_input','blocked','completed','error','paused','offline'];

/* Pose parameters per state. Blended smoothly on state change.
   bob: vertical bounce amp(px@200size)/freq(Hz); squash: y-squash amp;
   lean: forward hunch 0..1; tilt: side bend rad; gaze: eye offset center;
   eye: eye openness; mouth: mouth scale; acc: accessory lag gain;
   sat/bright: colour; walk: pacing speed; shake: x shake amp; blink: rate x */
const POSES = {
  idle:              {bob:1.2,bobF:0.45,squash:0.012,lean:0,   tilt:0,    gazeX:0,   gazeY:0,   eye:1,   mouth:1,   acc:0.5,sat:1,   bright:1,   walk:0, shake:0,  blink:1,  breath:1},
  listening:         {bob:0.8,bobF:0.6, squash:0.010,lean:0.25,tilt:0.10, gazeX:0,   gazeY:0.5, eye:1.10,mouth:0.9, acc:0.4,sat:1.05,bright:1.03,walk:0, shake:0,  blink:0.6,breath:0.8},
  thinking:          {bob:0.6,bobF:0.35,squash:0.008,lean:0.1, tilt:-0.16,gazeX:-0.8,gazeY:0.9, eye:0.85,mouth:0.75,acc:0.3,sat:0.95,bright:1,   walk:0, shake:0,  blink:0.45,breath:0.7},
  planning:          {bob:2.2,bobF:1.6, squash:0.03, lean:0.15,tilt:0.05, gazeX:0.4, gazeY:-0.3,eye:0.95,mouth:0.85,acc:0.8,sat:1,   bright:1,   walk:26,shake:0,  blink:0.8,breath:1.1},
  working:           {bob:1.6,bobF:3.4, squash:0.022,lean:0.45,tilt:0,    gazeX:0,   gazeY:-0.85,eye:0.92,mouth:0.8, acc:1.4,sat:1,   bright:1,   walk:0, shake:0,  blink:0.35,breath:0.6},
  tool_running:      {bob:2.0,bobF:5.2, squash:0.03, lean:0.5, tilt:0.04, gazeX:0,   gazeY:-0.7,eye:1.0, mouth:0.85,acc:1.8,sat:1.05,bright:1.02,walk:0, shake:0.6,blink:0.3,breath:0.5},
  awaiting_approval: {bob:0.5,bobF:0.8, squash:0.006,lean:-0.08,tilt:0,   gazeX:0,   gazeY:0.25,eye:1.15,mouth:1.05,acc:0.3,sat:1.08,bright:1.05,walk:0, shake:0,  blink:0.7,breath:0.9},
  waiting_for_input: {bob:3.2,bobF:1.9, squash:0.04, lean:0.05,tilt:0.12, gazeX:0,   gazeY:0.3, eye:1.12,mouth:1.25,acc:1.2,sat:1.05,bright:1.04,walk:0, shake:0,  blink:0.8,breath:1.2},
  blocked:           {bob:0.3,bobF:0.3, squash:0.005,lean:-0.15,tilt:-0.06,gazeX:0.3,gazeY:-0.8,eye:0.55,mouth:0.7, acc:0.2,sat:0.55,bright:0.92,walk:0, shake:0,  blink:0.5,breath:0.5},
  completed:         {bob:0,  bobF:1,   squash:0.05, lean:0,   tilt:0,    gazeX:0,   gazeY:0.2, eye:0.28,mouth:1.55,acc:2.2,sat:1.12,bright:1.06,walk:0, shake:0,  blink:0.2,breath:1.3},
  error:             {bob:0.8,bobF:2,   squash:0.015,lean:0.1, tilt:0.08, gazeX:0,   gazeY:0,   eye:1.18,mouth:0.65,acc:1.6,sat:0.7, bright:0.98,walk:0, shake:2.4,blink:1.6,breath:1.4},
  paused:            {bob:0,  bobF:1,   squash:0,    lean:0,   tilt:0,    gazeX:0,   gazeY:0,   eye:0.7, mouth:0.9, acc:0,  sat:0.4, bright:0.95,walk:0, shake:0,  blink:0,  breath:0},
  offline:           {bob:0,  bobF:1,   squash:0.01, lean:0.12,tilt:0.05, gazeX:0,   gazeY:-0.4,eye:0.12,mouth:0.8, acc:0,  sat:0.15,bright:0.78,walk:0, shake:0,  blink:0,  breath:0.25},
};
const LAYERS = ['base','accessory','eyeL','eyeR','mouth'];
const LAYER_DEPTH = {base:0, accessory:0.55, eyeL:1, eyeR:1, mouth:0.9};

const VERT = `
attribute vec2 aUv;
uniform vec2 uPos;      /* bottom-left of character quad, clip space */
uniform vec2 uSize;     /* quad size, clip space */
uniform float uYaw;     /* turn angle rad */
uniform float uDepth;   /* layer parallax depth 0..1 */
uniform vec2 uLayerOff; /* layer offset in uv units */
uniform vec2 uPivot;    /* layer scale pivot (uv) */
uniform vec2 uLayerScale;
uniform float uSquashY, uSquashX, uLean, uTilt, uBreath, uRock;
uniform vec4 uUvRect; /* layer sub-rect in character uv (x,y,w,h), bottom-left origin */
varying vec2 vUv; varying float vShade;
void main(){
  vec2 p = uUvRect.xy + aUv * uUvRect.zw;
  vUv = p;
  /* layer-local scale about pivot (blink / mouth / accessory pop) */
  p = uPivot + (p - uPivot) * uLayerScale + uLayerOff;
  /* breath bulge: belly widens mid-height */
  float bulge = uBreath * 0.016 * sin(3.14159 * clamp(p.y,0.0,1.0));
  p.x = 0.5 + (p.x - 0.5) * (1.0 + bulge);
  /* squash & stretch anchored at feet */
  p.y *= uSquashY;
  p.x = 0.5 + (p.x - 0.5) * uSquashX;
  /* forward hunch: top drops + shifts */
  p.y -= uLean * 0.055 * p.y * p.y;
  p.x += uLean * 0.012 * p.y;
  /* side bend (head tilt): grows with height */
  p.x += uTilt * p.y * p.y;
  /* turn: horizontal compression + layer parallax shift */
  float cy = cos(uYaw);
  p.x = 0.5 + (p.x - 0.5) * cy + sin(uYaw) * 0.075 * uDepth;
  /* rock about feet */
  float c = cos(uRock), s = sin(uRock);
  vec2 q = p - vec2(0.5, 0.0);
  p = vec2(0.5, 0.0) + vec2(q.x * c - q.y * s, q.x * s + q.y * c);
  vShade = 1.0 - 0.20 * sin(uYaw) * (vUv.x - 0.5) * 2.0;
  gl_Position = vec4(uPos + p * uSize, 0.0, 1.0);
}`;
const FRAG = `
precision mediump float;
uniform sampler2D uTex;
uniform float uSat, uBright, uTintR, uAlpha;
varying vec2 vUv; varying float vShade;
void main(){
  vec4 t = texture2D(uTex, vUv);
  float g = dot(t.rgb, vec3(0.299, 0.587, 0.114));
  vec3 col = mix(vec3(g), t.rgb, uSat) * uBright * vShade;
  col.r *= uTintR;
  gl_FragColor = vec4(col, t.a * uAlpha);
}`;

function compile(gl, type, src){
  const sh = gl.createShader(type); gl.shaderSource(sh, src); gl.compileShader(sh);
  if(!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
  return sh;
}
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const lerp=(a,b,t)=>a+(b-a)*t;
const ease=t=>t*t*(3-2*t);

class RigStage {
  constructor(canvas, opts={}){
    this.canvas = canvas;
    this.gl = canvas.getContext('webgl', {alpha:true, antialias:opts.antialias!==false, premultipliedAlpha:false});
    if(!this.gl) throw new Error('WebGL unavailable');
    this.chars = new Map();
    this.rigs = new Map();
    this._rigLoading = new Map();
    this._setupGL();
    /* 性能分级唯一判定在宿主 window.JarvisPerf（系统减少动画/手动/
       强制全动态/低配自动分级）；独立使用 rig 时回落媒体查询。 */
    this.reduced = opts.reducedMotion ??
      (window.JarvisPerf ? JarvisPerf.reducedMotion()
        : (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches));
    this.explode = 0; /* debug: layer separation 0..1 */
    /* POT required for mipmaps in WebGL1. 512 = source res; heroes display
       ~250 CSS px, so 256 visibly softens on retina. Crowd clones share
       the same textures, so this costs memory (~5MB/rig), not fill. */
    this.textureSize = opts.textureSize ?? 512;
    this.stats = {fps:0, frameMs:0, jsMs:0, frames:0, drawCalls:0};
    this._texCount = 0; this._texBytes = 0; /* live GPU texture accounting */
    this._last = performance.now(); this._acc = 0; this._accN = 0; this._jsAcc = 0;
    this._running = true; this._raf = 0; this._draws = 0;
    this.W = 0; this.H = 0;
    /* Cache layout size: reading clientWidth every frame after DOM writes
       (bubbles) forces synchronous reflow and was a real frame cost. */
    this._measure();
    if(window.ResizeObserver){
      this._ro = new ResizeObserver(()=>this._measure());
      this._ro.observe(canvas);
    }
    canvas.addEventListener('webglcontextlost', e=>{
      e.preventDefault(); this._contextLost = true;
    });
    canvas.addEventListener('webglcontextrestored', ()=>{
      this._contextLost = false;
      this._setupGL();
      for(const rig of this.rigs.values()) this._uploadRig(rig);
    });
    this._loop = this._loop.bind(this);
    this._raf = requestAnimationFrame(this._loop);
  }
  _setupGL(){
    const gl = this.gl;
    const prog = gl.createProgram();
    gl.attachShader(prog, compile(gl, gl.VERTEX_SHADER, VERT));
    gl.attachShader(prog, compile(gl, gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(prog); gl.useProgram(prog);
    this.prog = prog;
    this.U = {};
    for(const n of ['uPos','uSize','uYaw','uDepth','uLayerOff','uPivot','uLayerScale',
      'uSquashY','uSquashX','uLean','uTilt','uBreath','uRock','uTex','uSat','uBright','uTintR','uAlpha','uUvRect'])
      this.U[n] = gl.getUniformLocation(prog, n);
    /* 14x14 grid geometry (warp is low-frequency; 392 tris/layer), uv origin bottom-left */
    const N = 14, verts = [], idx = [];
    for(let j=0;j<=N;j++) for(let i=0;i<=N;i++) verts.push(i/N, j/N);
    for(let j=0;j<N;j++) for(let i=0;i<N;i++){
      const a=j*(N+1)+i, b=a+1, c=a+N+1, d=c+1; idx.push(a,b,c, b,d,c);
    }
    this.idxCount = idx.length;
    const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(verts), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'aUv');
    gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx), gl.STATIC_DRAW);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  }
  _measure(){
    let dpr = Math.min(window.devicePixelRatio||1, 2);
    /* E分片3:300 人舞台画布高数千 px, backing store 面积封顶
       ~1.5M px(超限降采样,坐标仍按 CSS px,仅清晰度让步),
       否则每帧 clear/合成数百万像素,软件渲染直接拖死主线程。 */
    const cw0 = this.canvas.clientWidth, ch0 = this.canvas.clientHeight;
    if(cw0 && ch0 && cw0*ch0*dpr*dpr > 1500000)
      dpr = Math.max(0.35, Math.sqrt(1500000/(cw0*ch0)));
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight;
    if(!w || !h) return;
    if(this.canvas.width !== Math.round(w*dpr) || this.canvas.height !== Math.round(h*dpr)){
      this.canvas.width = Math.round(w*dpr); this.canvas.height = Math.round(h*dpr);
    }
    this.W = w; this.H = h;
  }
  resize(){ this._measure(); }
  loadRig(id, baseUrl){
    if(this.rigs.has(id)) return Promise.resolve(this.rigs.get(id));
    if(this._rigLoading.has(id)) return this._rigLoading.get(id); /* dedupe concurrent loads */
    const p = (async ()=>{
      const resp = await fetch(baseUrl + '/rig.json');
      if(!resp.ok) throw new Error(`rig.json ${resp.status} for ${id}`);
      const meta = await resp.json();
      const sources = {};
      await Promise.all(LAYERS.map(layer => new Promise((res, rej)=>{
        const img = new Image();
        img.onload = ()=>{ sources[layer] = img; res(); };
        img.onerror = ()=>rej(new Error(`layer load failed: ${id}/${layer}.png`));
        img.src = baseUrl + '/' + layer + '.png';
      })));
      const rig = {id, meta, sources, textures:{}};
      this._uploadRig(rig);
      this.rigs.set(id, rig);
      return rig;
    })();
    this._rigLoading.set(id, p);
    p.catch(()=>this._rigLoading.delete(id)); /* allow retry after failure */
    return p;
  }
  _uploadRig(rig){ /* also used to re-upload after context restore */
    const gl = this.gl;
    for(const layer of LAYERS){
      const img = rig.sources[layer];
      const oldTex = rig.textures[layer];
      if(oldTex){ gl.deleteTexture(oldTex);
        this._texCount--; this._texBytes -= rig._texBytes?.[layer] || 0; }
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      let src = img;
      const ts = this.textureSize;
      if(ts && img.width > ts){
        const c = document.createElement('canvas'); c.width = c.height = ts;
        c.getContext('2d').drawImage(img, 0, 0, ts, ts); src = c;
      }
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
      gl.generateMipmap(gl.TEXTURE_2D);
      rig.textures[layer] = tex;
      const dim = src.width || img.width;
      const bytes = Math.round(dim * dim * 4 * 4 / 3); /* RGBA + mipmap chain */
      (rig._texBytes = rig._texBytes || {})[layer] = bytes;
      this._texCount++; this._texBytes += bytes;
    }
  }
  addCharacter(id, rigId, opts={}){
    const ch = {
      id, rigId,
      x: opts.x ?? 200, y: opts.y ?? 40, /* y = floor offset from bottom, px */
      size: opts.size ?? 220,
      homeX: opts.x ?? 200,
      state: 'idle', activity: null,
      pose: {...POSES.idle}, poseFrom: {...POSES.idle}, poseTo: {...POSES.idle}, blend: 1,
      phase: Math.random()*10, blinkT: 1+Math.random()*3, blink: 0,
      gaze: {x:0,y:0}, gazeTarget:{x:0,y:0}, gazeT: 0,
      accOff: {x:0,y:0}, accVel:{x:0,y:0},
      yaw: 0, yawTarget: 0, spin: null, jump: null, walkTo: null,
      stateT: 0, frozen: false, onBubble: opts.onBubble || null,
      seed: Math.random()*100,
    };
    this.chars.set(id, ch);
    return ch;
  }
  setState(id, state, activity){
    const ch = this.chars.get(id); if(!ch) return false;
    if(state && POSES[state] && state !== ch.state){
      ch.poseFrom = {...ch.pose}; ch.poseTo = {...POSES[state]}; ch.blend = 0;
      ch.state = state; ch.stateT = 0;
      if(state === 'completed' && !this.reduced) ch.jump = {t:0, dur:1.15, h:0.34};
      if(state === 'error') ch.jump = null;
    } else if(state === ch.state){
      /* re-asserting the same state replays its one-shot (celebration jump,
         error shake) instead of being a silent no-op */
      ch.stateT = 0;
      if(state === 'completed' && !this.reduced) ch.jump = {t:0, dur:1.15, h:0.34};
    }
    if(activity !== undefined) ch.activity = activity;
    return true;
  }
  /* walk to x (px), turning toward travel direction, face front on arrival */
  walkTo(id, x){
    const ch = this.chars.get(id); if(!ch) return;
    if(this.reduced){ ch.x = x; ch.walkTo = null; return; } /* no travel animation */
    ch.walkTo = x;
  }
  spin(id){ const ch=this.chars.get(id); if(ch && !this.reduced) ch.spin = {t:0, dur:0.9}; }
  setReducedMotion(v){ this.reduced = !!v; }
  /* Place at a desk: update home/floor/size. Snaps x only when the
     character is neither walking nor collaborating away from home, so a
     layout pass (resize, sibling load) never teleports a walker. */
  place(id, x, y, size){
    const ch = this.chars.get(id); if(!ch) return;
    ch.homeX = x; ch.y = y; if(size) ch.size = size;
    if(ch.walkTo === null && ch.activity !== 'collaborating') ch.x = x;
  }
  removeCharacter(id){ this.chars.delete(id); }
  textureStats(){ return {textures:this._texCount, textureBytes:this._texBytes,
    rigs:this.rigs.size, chars:this.chars.size, culled:this._culled||0}; }
  pause(){ this._paused = true; }
  resume(){ this._paused = false; this._last = performance.now(); }
  destroy(){
    this._running = false;
    cancelAnimationFrame(this._raf);
    if(this._ro) this._ro.disconnect();
    for(const rig of this.rigs.values())
      for(const layer of LAYERS)
        if(rig.textures[layer]) this.gl.deleteTexture(rig.textures[layer]);
    this._texCount = 0; this._texBytes = 0;
    const ext = this.gl.getExtension('WEBGL_lose_context');
    if(ext) ext.loseContext(); /* free the context slot on stage rebuild */
  }

  _update(ch, dt, t){
    ch.stateT += dt;
    if(ch.blend < 1){
      ch.blend = Math.min(1, ch.blend + dt/0.35);
      const e = ease(ch.blend);
      for(const k in ch.pose) ch.pose[k] = lerp(ch.poseFrom[k], ch.poseTo[k], e);
    }
    const p = ch.pose;
    const frozen = this.reduced || ch.state === 'paused' || ch.state === 'offline';
    ch.frozen = frozen;
    if(frozen){
      /* paused/offline/reduced: settle gaze+yaw to rest, then truly static
         (offline keeps a faint breath bulge; paused/reduced none). The old
         code only zeroed bob/blink, so gaze saccades + yaw sway kept a
         "paused" character visibly drifting. */
      const k = 1 - Math.exp(-dt*8);
      ch.gaze.x = lerp(ch.gaze.x, 0, k); ch.gaze.y = lerp(ch.gaze.y, p.gazeY, k);
      ch.yaw = lerp(ch.yaw, 0, k);
      ch.blink = 0; ch.jump = null; ch.spin = null;
      const breath = (!this.reduced && ch.state === 'offline')
        ? p.breath * (0.5 + 0.5*Math.sin(t*1.5 + ch.phase)) : 0;
      return {bobY:0, squashY:1-p.squash, squashX:1+(p.squash)*0.55, rock:p.tilt*0.25,
        breath, eye:clamp(p.eye,0.05,1.15), gaze:ch.gaze, acc:{x:0,y:0},
        yaw:ch.yaw, shakeX:0, jumpY:0, mouth:p.mouth};
    }
    /* blink */
    ch.blinkT -= dt * Math.max(p.blink, 0.001);
    if(ch.blinkT <= 0){ ch.blink = 1; ch.blinkT = 2.2 + Math.random()*3.2; }
    if(ch.blink > 0) ch.blink = Math.max(0, ch.blink - dt/0.22);
    const blinkEnv = ch.blink > 0 ? Math.sin((1-ch.blink)*Math.PI) : 0;
    /* gaze saccades around pose center; working periodically looks up */
    ch.gazeT -= dt;
    if(ch.gazeT <= 0){
      ch.gazeT = 1.4 + Math.random()*2.6;
      let gy = p.gazeY;
      if(ch.state === 'working' && Math.random() < 0.22) gy = 0.35; /* glance up */
      ch.gazeTarget = {x: p.gazeX + (Math.random()-0.5)*0.55,
                       y: gy + (Math.random()-0.5)*0.35};
    }
    ch.gaze.x = lerp(ch.gaze.x, clamp(ch.gazeTarget.x,-1,1), 1-Math.exp(-dt*10));
    ch.gaze.y = lerp(ch.gaze.y, clamp(ch.gazeTarget.y,-1,1), 1-Math.exp(-dt*10));
    /* walk / pace */
    let walking = 0;
    if(ch.walkTo !== null){
      const dx = ch.walkTo - ch.x, sp = 130*dt;
      if(Math.abs(dx) <= sp){ ch.x = ch.walkTo; ch.walkTo = null; ch.yawTarget = 0; }
      else { ch.x += Math.sign(dx)*sp; ch.yawTarget = Math.sign(dx)*0.85; walking = 1; }
    } else if(p.walk > 0){
      const target = ch.homeX + Math.sin(t*0.45 + ch.seed) * p.walk * 2.2;
      const dx = target - ch.x;
      ch.x += clamp(dx, -70*dt, 70*dt);
      ch.yawTarget = clamp(dx*0.02, -0.8, 0.8);
      walking = Math.abs(dx) > 4 ? 1 : 0;
    } else if(ch.activity === 'collaborating'){
      ch.yawTarget = ch.faceDir ? ch.faceDir*0.55 : 0.55;
    } else if(ch.state === 'blocked'){
      ch.yawTarget = Math.sin(t*1.7 + ch.seed) * 0.38; /* head shake: no */
    } else ch.yawTarget = Math.sin(t*0.3 + ch.seed) * 0.07;
    /* spin (celebrate turn) */
    if(ch.spin){
      ch.spin.t += dt;
      const k = ch.spin.t / ch.spin.dur;
      if(k >= 1){ ch.spin = null; ch.yaw = 0; }
      else ch.yaw = ease(k) * Math.PI * 2;
    } else {
      ch.yaw = lerp(ch.yaw, ch.yawTarget, 1-Math.exp(-dt*5));
    }
    /* jump (completed) with squash anticipation/landing */
    let jumpY = 0, jumpSquash = 0;
    if(ch.jump){
      ch.jump.t += dt;
      const k = ch.jump.t / ch.jump.dur;
      if(k >= 1) ch.jump = null;
      else {
        const hops = Math.abs(Math.sin(k*Math.PI*2));
        jumpY = hops * ch.jump.h * (1-k*0.35);
        jumpSquash = Math.cos(k*Math.PI*4) * 0.06 * (1-k);
      }
    }
    const wob = t * p.bobF * Math.PI * 2 + ch.phase;
    const walkBob = walking ? Math.abs(Math.sin(t*7.5 + ch.phase)) * 0.028 : 0;
    const bobY = (Math.sin(wob) * 0.5 + 0.5) * p.bob / 200 + walkBob + jumpY;
    const squashY = 1 - p.squash * (0.5 + 0.5*Math.sin(wob - 0.6)) + jumpSquash
                    - (walking ? Math.abs(Math.cos(t*7.5 + ch.phase)) * 0.02 : 0);
    const squashX = 1 + (1 - squashY) * 0.55;
    const rock = Math.sin(wob*0.5) * 0.012 + p.tilt * 0.25
               + (walking ? Math.sin(t*7.5 + ch.phase) * 0.045 : 0)
               + (ch.state === 'waiting_for_input' ? Math.sin(t*3.8+ch.phase)*0.05 : 0);
    /* accessory spring lag (secondary motion) */
    const accTarget = {x: -Math.sin(ch.yaw)*0.012*p.acc,
                       y: clamp(-(bobY - (ch._prevBobY||0)) * 2.4, -0.03, 0.03) * p.acc};
    ch._prevBobY = bobY;
    const stiff = 90, damp = 11;
    ch.accVel.x += ((accTarget.x - ch.accOff.x)*stiff - ch.accVel.x*damp) * dt;
    ch.accVel.y += ((accTarget.y - ch.accOff.y)*stiff - ch.accVel.y*damp) * dt;
    ch.accOff.x += ch.accVel.x * dt; ch.accOff.y += ch.accVel.y * dt;
    const shakeX = p.shake ? Math.sin(t*46 + ch.phase) * p.shake / 200 *
                   Math.max(0, 1 - ch.stateT/1.1) : 0;
    const talk = ch.state === 'waiting_for_input' ? 1 + Math.sin(t*9+ch.phase)*0.16 : 1;
    return {bobY, squashY, squashX, rock, breath: p.breath * (0.5+0.5*Math.sin(t*1.5+ch.phase)),
      eye: clamp(p.eye * (1 - blinkEnv*0.94), 0.05, 1.2), gaze: ch.gaze,
      acc: ch.accOff, yaw: ch.yaw, shakeX, jumpY, mouth: p.mouth * talk, walking};
  }

  _perfTier(){
    return window.JarvisPerf ? JarvisPerf.tier()
      : (this.reduced ? 'static' : 'full');
  }
  _loop(now){
    if(!this._running) return;
    this._raf = requestAnimationFrame(this._loop);
    /* 页面隐藏暂停绘制（rAF 本身亦停，双保险且回前台 dt 不跳变）。 */
    if(this._paused || this._contextLost || !this.W || !this.H ||
       document.hidden){ this._last = now; return; }
    if(window.JarvisPerf) this.reduced = JarvisPerf.reducedMotion();
    const tier = this._perfTier();
    this._tier = tier;
    /* 帧率分级：高配全动态不限（大舞台 >80 人仍 30fps，E分片3）；
       低配 30fps；减少动画静态档 5fps 只保状态/加载可见。 */
    const minGap = tier === 'static' ? 200
      : (tier === 'low' || this.chars.size > 80) ? 33 : 0;
    if(minGap && this._lastDraw && now - this._lastDraw < minGap) return;
    this._lastDraw = now;
    const jsStart = performance.now();
    /* Real elapsed time, substepped in _update calls below. Clamping dt to
       0.05 made every timed motion (spin/jump/blink/walk) run in slow
       motion whenever fps dropped under 20. Cap at 0.25s so a long stall
       does not teleport characters. */
    const dt = clamp((now - this._last)/1000, 0, 0.25);
    this._last = now;
    this._acc += dt; this._accN++;
    if(!this._wallStart) this._wallStart = now;
    if(now - this._wallStart >= 500){
      const wall = (now - this._wallStart)/1000;
      this.stats.fps = this._accN / wall;
      this.stats.frameMs = wall / this._accN * 1000;
      this._wallStart = now;
      this.stats.jsMs = this._jsAcc / this._accN;
      this.stats.frames += this._accN; this.stats.drawCalls = this._draws;
      this._acc = 0; this._accN = 0; this._jsAcc = 0;
      if(this.onStats) this.onStats(this.stats);
    }
    const gl = this.gl, t = now/1000;
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT);
    this._draws = 0;
    /* E分片3 视口裁剪:只画与视口相交的行。300 人全画=1800 draw/帧,
       可见行通常 <20 人。画布 rect 每帧只读一次;读不到(隐藏)全画
       交由宿主 IntersectionObserver 暂停,不在此误裁。 */
    let visTop = -Infinity, visBot = Infinity;
    try{
      const r = this.canvas.getBoundingClientRect();
      if(r.height > 0 && window.innerHeight){
        visTop = -r.top - 160; visBot = -r.top + window.innerHeight + 160;
      }
    }catch(e){}
    this._culled = 0;
    const sorted = [...this.chars.values()].sort((a,b)=>a.y-b.y);
    const steps = Math.max(1, Math.ceil(dt / (1/30)));
    for(const ch of sorted){
      const rig = this.rigs.get(ch.rigId); if(!rig) continue;
      /* ch.y 为距画布底的地板偏移;换算为距画布顶的区间再判交 */
      const topPx = this.H - (ch.y + ch.size), botPx = this.H - ch.y;
      if(botPx < visTop || topPx > visBot){ this._culled++; continue; }
      let s = null;
      for(let i=1;i<=steps;i++)
        s = this._update(ch, dt/steps, t - dt + dt*i/steps);
      const size = ch.size;
      const px = ch.x - size/2 + s.shakeX*size;
      const py = ch.y + s.bobY*size;
      const cx = px/this.W*2-1, cy = py/this.H*2-1;
      const cw = size/this.W*2, chh = size/this.H*2;
      const lm = rig.meta.landmarks;
      /* ground shadow: dark ellipse via squashed base silhouette alpha.
         低配/静态档跳过地面阴影绘制（只降阴影，形象与状态不变）。 */
      if(tier === 'full'){
      gl.uniform2f(this.U.uPos, cx + cw*0.18, (ch.y-6)/this.H*2-1);
      gl.uniform2f(this.U.uSize, cw*0.64, chh*0.055);
      gl.uniform1f(this.U.uYaw, 0); gl.uniform1f(this.U.uDepth, 0);
      gl.uniform2f(this.U.uLayerOff, 0, 0); gl.uniform2f(this.U.uPivot, 0.5, 0.5);
      gl.uniform2f(this.U.uLayerScale, 1, 1);
      gl.uniform1f(this.U.uSquashY, 1); gl.uniform1f(this.U.uSquashX, 1);
      gl.uniform1f(this.U.uLean, 0); gl.uniform1f(this.U.uTilt, 0);
      gl.uniform1f(this.U.uBreath, 0); gl.uniform1f(this.U.uRock, 0);
      gl.uniform1f(this.U.uSat, 0); gl.uniform1f(this.U.uBright, 0.25);
      gl.uniform1f(this.U.uTintR, 1);
      gl.uniform1f(this.U.uAlpha, 0.30 * clamp(1 - s.jumpY*1.6, 0.35, 1));
      gl.uniform4f(this.U.uUvRect, 0, 0, 1, 1);
      gl.bindTexture(gl.TEXTURE_2D, rig.textures.base);
      gl.drawElements(gl.TRIANGLES, this.idxCount, gl.UNSIGNED_SHORT, 0); this._draws++;
      }
      /* layers */
      gl.uniform1f(this.U.uAlpha, 1);
      gl.uniform1f(this.U.uSat, ch.pose.sat);
      gl.uniform1f(this.U.uBright, ch.pose.bright);
      gl.uniform1f(this.U.uTintR, ch.state === 'error' ? 1.18 : 1);
      gl.uniform2f(this.U.uPos, cx, cy);
      gl.uniform2f(this.U.uSize, cw, chh);
      gl.uniform1f(this.U.uYaw, s.yaw);
      gl.uniform1f(this.U.uSquashY, s.squashY);
      gl.uniform1f(this.U.uSquashX, s.squashX);
      gl.uniform1f(this.U.uLean, ch.pose.lean);
      gl.uniform1f(this.U.uTilt, ch.pose.tilt);
      gl.uniform1f(this.U.uBreath, s.breath);
      gl.uniform1f(this.U.uRock, s.rock);
      LAYERS.forEach((layer, li)=>{
        gl.uniform1f(this.U.uDepth, LAYER_DEPTH[layer]);
        let off = {x:0,y:0}, pivot = {x:0.5,y:0.5}, scale = {x:1,y:1};
        if(layer === 'accessory'){ off = {x:s.acc.x, y:s.acc.y}; }
        if(layer === 'eyeL' || layer === 'eyeR'){
          const m = lm[layer];
          pivot = {x:m.cx, y:1-m.cy};
          scale = {x:1, y:s.eye};
          off = {x:s.gaze.x*0.016, y:s.gaze.y*0.012 + (s.eye<0.4 ? 0.006 : 0)};
        }
        if(layer === 'mouth'){
          const m = lm.mouth;
          pivot = {x:m.cx, y:1-m.cy};
          scale = {x:0.7+s.mouth*0.3, y:s.mouth};
          off = {x:s.gaze.x*0.006, y:0};
        }
        if(this.explode) off = {x:off.x + (li-2)*0.16*this.explode, y:off.y + li*0.05*this.explode};
        const bb = (rig.meta.layer_bbox||{})[layer];
        if(bb) gl.uniform4f(this.U.uUvRect, bb[0]/512, 1-bb[3]/512, (bb[2]-bb[0])/512, (bb[3]-bb[1])/512);
        else gl.uniform4f(this.U.uUvRect, 0, 0, 1, 1);
        gl.uniform2f(this.U.uLayerOff, off.x, off.y);
        gl.uniform2f(this.U.uPivot, pivot.x, pivot.y);
        gl.uniform2f(this.U.uLayerScale, scale.x, scale.y);
        gl.bindTexture(gl.TEXTURE_2D, rig.textures[layer]);
        gl.drawElements(gl.TRIANGLES, this.idxCount, gl.UNSIGNED_SHORT, 0); this._draws++;
      });
      if(ch.onBubble) ch.onBubble(ch, {x: ch.x, y: ch.y + size*(1.02+s.bobY), state: ch.state});
    }
    this._jsAcc += performance.now() - jsStart;
  }
}

window.JarvisRig = {RigStage, STATES, POSES, LAYERS};
})();
