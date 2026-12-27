// Exercise the exact holiday helper and government dataset without external services.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const h=fs.readFileSync(process.argv[2]+'/index.html','utf8');
const s=h.indexOf('const publicHolidays245='),e=h.indexOf('function calendarInfo245(',s),a=h.indexOf('const dates120=(()=>{'),b=h.indexOf('function plannerTools120',a);assert(s>=0&&e>s&&a>=0&&b>a);
const f=h.indexOf('function calendarAnnotate245(',e);assert(f>e);
const ctx=vm.createContext({});vm.runInContext(h.slice(s,f)+h.slice(a,b)+';globalThis.D=dates120;globalThis.H=publicHolidays245;globalThis.I=calendarInfo245;',ctx);
assert.strictEqual(ctx.H.size,1067);
for(let d=new Date('1955-01-01T00:00:00Z');d.getUTCFullYear()<=2027;d.setUTCDate(d.getUTCDate()+1)){const s=d.toISOString().slice(0,10);assert.strictEqual(ctx.D.holiday(s),ctx.H.has(s),s);assert.strictEqual(ctx.I(s).length,ctx.H.has(s)?1:0,s);if(ctx.I(s).length)assert.strictEqual(ctx.I(s)[0].kind,'holiday',s)}
for(const d of ['2026-05-06','2026-09-22','2027-03-22'])assert(ctx.D.holiday(d));
assert(!ctx.D.holiday('2026-12-25'));
assert.throws(()=>ctx.D.holiday('2028-03-20'),/未掲載/);assert.strictEqual(ctx.I('2028-03-20').length,0);
assert.strictEqual(ctx.I('2027-02-23')[0].name,'天皇誕生日');
assert.strictEqual(ctx.I('2027-01-11')[0].name,'成人の日');
console.log('PASS all published dates and non-holidays 1955–2027; no future guess');
