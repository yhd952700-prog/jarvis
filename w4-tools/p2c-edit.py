import pathlib
p = pathlib.Path("console-src/src/pages/Reminders.tsx")
s = p.read_text()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    assert c == n, (c, old[:80])
    s = s.replace(old, new)

helpers = '''
/* P2(c) 提醒时间按账号时区换算：datetime-local 控件只给墙钟时间（本机时钟），
   后端把无偏移的 run_at_local 按账号时区理解（走查 F14）。换算分两头：
   - 发送：本机墙钟 -> 瞬时 -> 账号时区墙钟字符串再发，后端按账号时区读回同一瞬时；
   - 显示/剩余：后端回的 run_at_local 是账号时区墙钟，按账号时区解析成瞬时再算。
   账号时区未加载成功时退回旧行为（原样发送、本机解析），不回归。 */
function tzParts(zone: string, utcMs: number) {
  const dtf = new Intl.DateTimeFormat("en-US", { timeZone: zone, hour12: false, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const parts = dtf.formatToParts(new Date(utcMs));
  const get = (t: string) => parts.find((x) => x.type === t)?.value || "";
  return { y: Number(get("year")), mo: Number(get("month")), d: Number(get("day")), h: Number(get("hour")) % 24, mi: Number(get("minute")), se: Number(get("second")) };
}
function tzOffsetMs(zone: string, utcMs: number): number {
  const w = tzParts(zone, utcMs);
  return Date.UTC(w.y, w.mo - 1, w.d, w.h, w.mi, w.se) - utcMs;
}
function wallInZoneToUtcMs(wall: string, zone: string): number {
  const m = wall.match(/^(\\d{4})-(\\d{2})-(\\d{2})[T ](\\d{2}):(\\d{2})/);
  if (!m) return NaN;
  const naive = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]));
  let utc = naive - tzOffsetMs(zone, naive);
  utc = naive - tzOffsetMs(zone, utc);
  return utc;
}
function utcMsToWallInZone(utcMs: number, zone: string): string {
  const w = tzParts(zone, utcMs);
  const p2 = (n: number) => String(n).padStart(2, "0");
  return `${w.y}-${p2(w.mo)}-${p2(w.d)}T${p2(w.h)}:${p2(w.mi)}`;
}
function runAtMs(t: string | undefined, zone: string | null): number {
  if (!t) return NaN;
  if (zone) { const ms = wallInZoneToUtcMs(t, zone); if (!Number.isNaN(ms)) return ms; }
  return new Date(t).getTime();
}
'''

rep(
  'export default function Reminders(){',
  helpers + 'export default function Reminders(){',
)

rep(
  ' const pending=useApi("/v1/reminders/pending");',
  ' const pending=useApi("/v1/reminders/pending");\n const settings=useApi("/v1/a2a/settings");\n const acctTz=typeof (settings.data as any)?.timezone==="string"&&(settings.data as any).timezone||null;',
)

rep(
  'const ms=new Date(t).getTime();return ms>now&&ms-now<=24*3600*1000}).sort((a:any,b:any)=>new Date(a.run_at_local||a.run_at).getTime()-new Date(b.run_at_local||b.run_at).getTime());',
  'const ms=runAtMs(t,acctTz);return ms>now&&ms-now<=24*3600*1000}).sort((a:any,b:any)=>runAtMs(a.run_at_local||a.run_at,acctTz)-runAtMs(b.run_at_local||b.run_at,acctTz));',
)

rep(
  'body:JSON.stringify({title:title.trim(),run_at_local:runAt||undefined,repeat:repeat||undefined,lead_minutes:lead?Number(lead):undefined})});const r=d.reminder||{id:"local-"+Date.now(),title:title.trim(),run_at_local:runAt};',
  'body:JSON.stringify({title:title.trim(),run_at_local:runAt?(acctTz?utcMsToWallInZone(new Date(runAt).getTime(),acctTz):runAt):undefined,repeat:repeat||undefined,lead_minutes:lead?Number(lead):undefined})});const r=d.reminder||{id:"local-"+Date.now(),title:title.trim(),run_at_local:runAt?(acctTz?utcMsToWallInZone(new Date(runAt).getTime(),acctTz):runAt):runAt};',
)

rep(
  '<label>时间<input type="datetime-local" aria-label="待办时间" value={runAt} onChange={e=>setRunAt(e.target.value)}/></label>',
  '<label>时间（账号时区）<input type="datetime-local" aria-label="待办时间" value={runAt} onChange={e=>setRunAt(e.target.value)}/></label>',
)

rep(
  '<button type="button" className="wb-primary-btn" onClick={create}>创建待办</button></div>',
  '<button type="button" className="wb-primary-btn" onClick={create}>创建待办</button></div>\n <p className="a3-sub">填你本机时钟的时间，保存时换算成账号时区{acctTz?`（${acctTz}）`: ""}再发送；列表里的时间都是账号时区时间。</p>',
)

rep(
  '<thead><tr><th>内容</th><th>时间</th><th>重复</th>',
  '<thead><tr><th>内容</th><th>时间（账号时区）</th><th>重复</th>',
)

rep(
  'const ms=new Date(r.run_at_local||r.run_at).getTime()-now;',
  'const ms=runAtMs(r.run_at_local||r.run_at,acctTz)-now;',
)

p.write_text(s)
print("p2c-edit OK")
