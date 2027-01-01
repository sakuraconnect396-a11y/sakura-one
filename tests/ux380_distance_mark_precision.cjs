const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2]+'/index.html','utf8');
const src=(name,end)=>{const a=html.indexOf(name),b=html.indexOf(end,a);assert(a>=0&&b>a);return html.slice(a,b);};
const {parse,format}=vm.runInNewContext(src('function parseCompetition66(raw,unit)','// Reuse the verified athlete-profile')+src('function formatResult56(value,unit)','let competitionAthletes56=')+'\n({parse:parseCompetition66,format:formatResult56})');
const base=process.argv.includes('--baseline');
for(const [raw,v,before,after] of [
 ['6.121',6.121,'6.12 m','6.121 m'],['6.124',6.124,'6.12 m','6.124 m'],['0.001',0.001,'0.00 m','0.001 m'],
 ['６．１２０',6.12,'6.12 m','6.12 m'],['5',5,'5.00 m','5.00 m'],['6.999',6.999,'7.00 m','6.999 m']
]){
 assert.equal(parse(raw,'meters'),v);
 assert.equal(format(v,'meters'),base?before:after);
 if(!base)assert.equal(parse(format(v,'meters').replace(/ m$/,''),'meters'),v);
}
for(const [raw,unit,v,text] of [['12.34','seconds',12.34,'12.34秒'],['4:10.95','seconds',250.95,'4:10.95'],['2:35:08.125','seconds',9308.125,'2:35:08.125'],['4500','points',4500,'4500 点']]){
 assert.equal(parse(raw,unit),v);assert.equal(format(v,unit),text);
}
for(const bad of ['0','-1','6.1234','2:30','Infinity','foo'])assert.equal(parse(bad,'meters'),null);
for(const bad of [null,'',0,-1,Infinity,NaN])assert.equal(format(bad,'meters'),'記録値を確認してください');
console.log(base?'BASE meters rounded despite accepted 3 decimals':'PASS meters round-trip at accepted precision; seconds/points/invalid unchanged');
