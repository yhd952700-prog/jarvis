/**
 * P2(a) 自动刷新行为测试（Wave 5，裁定 W4M-9）——真执行 auth.ts。
 * 运行：node --experimental-strip-types --test tests/w5_auth_refresh.test.mjs
 * 覆盖：首次/连续多次刷新、并发 401 合并、refresh 过期/吊销回登录、
 * 锁定不刷新、解锁恢复、两种存储寿命、网络失败不清会话、防循环、
 * 只重试一次、无到期前定时刷新（被动）。
 */
import { test, beforeEach } from 'node:test'
import assert from 'node:assert/strict'

class Store {
  constructor() { this.m = new Map() }
  getItem(k) { return this.m.has(k) ? this.m.get(k) : null }
  setItem(k, v) { this.m.set(k, String(v)) }
  removeItem(k) { this.m.delete(k) }
}
globalThis.localStorage = new Store()
globalThis.sessionStorage = new Store()
globalThis.location = { origin: 'http://127.0.0.1:8973' }
const listeners = new Map()
globalThis.addEventListener = (t, f) => { (listeners.get(t) || listeners.set(t, []).get(t)).push(f) }
globalThis.dispatchEvent = (e) => { (listeners.get(e.type) || []).forEach(f => f(e)); return true }
globalThis.CustomEvent = class { constructor(type) { this.type = type } }

// auth.ts 以 bundler 口径无扩展名 import lib/mode；node 直跑需补全。
// 临时副本只改 import 路径，逻辑逐字不变。
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
const srcDir = join(dirname(fileURLToPath(import.meta.url)), '..', 'console-src', 'src')
const authSrc = readFileSync(join(srcDir, 'auth.ts'), 'utf8')
  .replaceAll('./lib/mode', pathToFileURL(join(srcDir, 'lib', 'mode.ts')).href)
const authPath = join(mkdtempSync(join(tmpdir(), 'w5-auth-')), 'auth.ts')
writeFileSync(authPath, authSrc)
const auth = await import(pathToFileURL(authPath).href)
const { authFetch, loadSession, saveSession, clearSession, setSessionLocked, refreshSession } = auth

let calls, handler, expiredEvents
function jsonRes(status, body) {
  return { status, ok: status >= 200 && status < 300,
    json: async () => body, clone() { return jsonRes(status, body) } }
}
function session(over = {}) {
  return { token: 'access-1', refreshToken: 'refresh-1', principal: 'u1',
    displayName: null, scope: null, permissions: [],
    expiresAt: Math.floor(Date.now() / 1000) - 60,
    refreshExpiresAt: Math.floor(Date.now() / 1000) + 86400,
    client: 'web', isRoot: false, isOwner: false, canRotateRecovery: false, ...over }
}
beforeEach(() => {
  localStorage.m.clear(); sessionStorage.m.clear()
  setSessionLocked(false); calls = []; expiredEvents = 0
  listeners.set('jarvis:auth-expired', [() => expiredEvents++])
  globalThis.fetch = async (input, init = {}) => {
    const url = typeof input === 'string' ? input : input.url
    const token = new Headers(init.headers).get('Authorization') || ''
    calls.push({ url, token, body: init.body })
    return handler(url, token, init)
  }
})
const refreshCalls = () => calls.filter(c => c.url.includes('/v1/me/session/refresh'))

test('首次 401：刷新一次、重试一次、成功静默', async () => {
  saveSession(session(), true)
  handler = (url, token) => url.includes('/refresh')
    ? jsonRes(200, { access_token: 'access-2', refresh_token: 'refresh-2', expires_at: 9999999999, refresh_expires_at: 9999999999 })
    : jsonRes(token.includes('access-2') ? 200 : 401, {})
  const res = await authFetch('/v1/auth/me')
  assert.equal(res.status, 200)
  assert.equal(refreshCalls().length, 1)
  assert.equal(calls.filter(c => c.url.includes('/me')).length, 2)
  assert.equal(loadSession().token, 'access-2')
  assert.equal(loadSession().refreshToken, 'refresh-2')
  assert.equal(expiredEvents, 0)
})

test('连续多次刷新：每轮 401 各刷新一次（轮换链不断）', async () => {
  saveSession(session(), true)
  let n = 1
  handler = (url, token) => {
    if (url.includes('/refresh')) { n++; return jsonRes(200, { access_token: 'access-' + n, refresh_token: 'refresh-' + n, expires_at: 9999999999, refresh_expires_at: 9999999999 }) }
    return jsonRes(token.includes('access-' + n) && n > 1 ? 200 : 401, {})
  }
  for (let round = 0; round < 3; round++) {
    // 每轮把 access 置为过期旧值，模拟 15 分钟到期
    const s = loadSession(); saveSession({ ...s, token: 'stale-' + round }, true)
    const res = await authFetch('/v1/auth/me')
    assert.equal(res.status, 200)
  }
  assert.equal(refreshCalls().length, 3)
})

test('并发 401 合并为单次刷新', async () => {
  saveSession(session(), true)
  handler = async (url, token) => {
    if (url.includes('/refresh')) { await new Promise(r => setTimeout(r, 30));
      return jsonRes(200, { access_token: 'access-2', refresh_token: 'refresh-2', expires_at: 9999999999, refresh_expires_at: 9999999999 }) }
    return jsonRes(token.includes('access-2') ? 200 : 401, {})
  }
  const rs = await Promise.all([authFetch('/v1/a'), authFetch('/v1/b'), authFetch('/v1/c')])
  assert.deepEqual(rs.map(r => r.status), [200, 200, 200])
  assert.equal(refreshCalls().length, 1)
})

test('refresh 被吊销/过期（网关 401）：清会话 + 回登录事件，不重试原请求', async () => {
  saveSession(session(), true)
  handler = (url) => jsonRes(401, {})
  const res = await authFetch('/v1/auth/me')
  assert.equal(res.status, 401)
  assert.equal(refreshCalls().length, 1)
  assert.equal(calls.filter(c => c.url.includes('/me')).length, 1)
  assert.equal(loadSession(), null)
  assert.equal(expiredEvents, 1)
})

test('refreshExpiresAt 已过期：loadSession 直接清会话，不发刷新', async () => {
  saveSession(session({ refreshExpiresAt: Math.floor(Date.now() / 1000) - 10 }), true)
  assert.equal(loadSession(), null)
  handler = () => jsonRes(401, {})
  const res = await authFetch('/v1/auth/me')
  assert.equal(res.status, 401)
  assert.equal(refreshCalls().length, 0)
})

test('锁定时绝不刷新；解锁后恢复正常 401→刷新', async () => {
  saveSession(session(), true)
  handler = (url, token) => url.includes('/refresh')
    ? jsonRes(200, { access_token: 'access-2', refresh_token: 'refresh-2', expires_at: 9999999999, refresh_expires_at: 9999999999 })
    : jsonRes(token.includes('access-2') ? 200 : 401, {})
  setSessionLocked(true)
  let res = await authFetch('/v1/auth/me')
  assert.equal(res.status, 401)
  assert.equal(refreshCalls().length, 0)
  await assert.rejects(refreshSession(), /锁定/)
  assert.equal(refreshCalls().length, 0)
  setSessionLocked(false)
  res = await authFetch('/v1/auth/me')
  assert.equal(res.status, 200)
  assert.equal(refreshCalls().length, 1)
})

test('423 SESSION_LOCKED 置锁并派发锁屏事件', async () => {
  saveSession(session({ expiresAt: 9999999999 }), true)
  let lockedEvents = 0
  listeners.set('jarvis:session-locked', [() => lockedEvents++])
  handler = () => jsonRes(423, { detail: { code: 'SESSION_LOCKED' } })
  const res = await authFetch('/v1/auth/me')
  assert.equal(res.status, 423)
  assert.equal(auth.isSessionLocked(), true)
  assert.equal(lockedEvents, 1)
  assert.equal(refreshCalls().length, 0)
})

test('两种存储：刷新回写保持原存储类型，寿命随类型', async () => {
  handler = (url, token) => url.includes('/refresh')
    ? jsonRes(200, { access_token: 'access-2', refresh_token: 'refresh-2', expires_at: 9999999999, refresh_expires_at: 9999999999 })
    : jsonRes(token.includes('access-2') ? 200 : 401, {})
  saveSession(session(), false)  // 仅本标签页
  assert.ok(sessionStorage.getItem('jarvis.session.tab'))
  assert.equal(localStorage.getItem('jarvis.session'), null)
  await authFetch('/v1/auth/me')
  assert.ok(sessionStorage.getItem('jarvis.session.tab').includes('access-2'))
  assert.equal(localStorage.getItem('jarvis.session'), null)
  saveSession(session(), true)   // 记住我
  assert.ok(localStorage.getItem('jarvis.session'))
  assert.equal(sessionStorage.getItem('jarvis.session.tab'), null)
  await authFetch('/v1/auth/me')
  assert.ok(localStorage.getItem('jarvis.session').includes('access-2'))
})

test('网络失败不清会话、不回登录；下次 401 再试成功', async () => {
  saveSession(session(), true)
  let failNet = true
  handler = (url, token) => {
    if (url.includes('/refresh')) {
      if (failNet) throw new TypeError('Failed to fetch')
      return jsonRes(200, { access_token: 'access-2', refresh_token: 'refresh-2', expires_at: 9999999999, refresh_expires_at: 9999999999 })
    }
    return jsonRes(token.includes('access-2') ? 200 : 401, {})
  }
  let res = await authFetch('/v1/auth/me')
  assert.equal(res.status, 401)
  assert.ok(loadSession(), '会话保留')
  assert.equal(expiredEvents, 0)
  failNet = false
  res = await authFetch('/v1/auth/me')
  assert.equal(res.status, 200)
})

test('防循环：本机直达/刷新端点 401 不触发刷新；重试后仍 401 只刷一次并静默重换本机会话', async () => {
  saveSession(session(), true)
  handler = (url, token) => url.includes('/refresh')
    ? jsonRes(200, { access_token: 'access-2', refresh_token: 'refresh-2', expires_at: 9999999999, refresh_expires_at: 9999999999 })
    : jsonRes(401, {})
  let res = await authFetch('/v1/auth/local-session', { method: 'POST' })
  assert.equal(res.status, 401); assert.equal(refreshCalls().length, 0)
  res = await authFetch('/v1/auth/me')
  assert.equal(res.status, 401)
  assert.equal(refreshCalls().length, 1)
  assert.equal(calls.filter(c => c.url.includes('/me')).length, 2)
  // 无账号墙：重试仍 401 后静默重换本机会话（此处 handler 对
  // local-session 也回 401，重换失败），绝不回登录屏、不清会话、
  // 不派发过期事件；原 401 如实返回。
  assert.ok(loadSession(), '会话保留，不回登录屏')
  assert.equal(expiredEvents, 0)
})

test('只被动：无请求时不刷新（无到期前定时器）', async () => {
  saveSession(session(), true)  // access 已过期
  handler = () => jsonRes(200, {})
  await new Promise(r => setTimeout(r, 60))
  assert.equal(calls.length, 0)
  assert.ok(loadSession(), 'access 过期但 refresh 有效时会话保留')
})
