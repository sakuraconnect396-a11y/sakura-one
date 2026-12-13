// Pure reflection form logic. No persistence or authorization implied.
export const periods = Object.freeze(['daily','weekly','monthly','annual','competition','camp']);
export const modes = Object.freeze(['hidden','optional','required']);
export const defaultFields = Object.freeze([
 ['rating','自己評価','rating'],['good','良かったこと','text'],['growth','成長したこと','text'],
 ['reflection','反省点','text'],['issue','改善すべき課題','text'],['goal','次の目標','text'],
 ['action','具体的な取り組み','text'],['previous','前回の目標の達成状況','text']
].map(([id,label,type])=>Object.freeze({id,label,type,mode:'hidden'})));
export function normalizeTemplate(template) {
 if (!template || !periods.includes(template.period) || typeof template.enabled !== 'boolean' || !Array.isArray(template.fields)) throw new Error('Invalid template');
 const seen=new Set();
 const fields=template.fields.map(f=>{
 if(!f || typeof f.id!=='string' || !/^[a-zA-Z0-9_-]{1,80}$/.test(f.id) || seen.has(f.id) || typeof f.label!=='string' || !f.label.trim() || f.label.length>120 || !['text','rating'].includes(f.type) || !modes.includes(f.mode)) throw new Error('Invalid field');
 seen.add(f.id); return {id:f.id,label:f.label.trim(),type:f.type,mode:f.mode};
 });
 return {period:template.period,enabled:template.enabled,fields};
}
export function prepareSubmission(template, answers, submit=true) {
 const snapshot=normalizeTemplate(template);
 if(!snapshot.enabled) throw new Error('Reflection disabled');
 if(!answers || typeof answers!=='object' || Array.isArray(answers)) throw new Error('Invalid answers');
 const values=Object.create(null), errors=[];
 for(const f of snapshot.fields){
 if(f.mode==='hidden') continue;
 const raw=Object.hasOwn(answers,f.id)?answers[f.id]:null;
 const empty=raw==null || (typeof raw==='string' && !raw.trim());
 if(empty){if(submit && f.mode==='required') errors.push({id:f.id,reason:'required'});continue;}
 if(f.type==='rating' ? !Number.isInteger(raw)||raw<1||raw>5 : typeof raw!=='string'||raw.length>10000){errors.push({id:f.id,reason:'invalid'});continue;}
 values[f.id]=typeof raw==='string'?raw.trim():raw;
 }
 return {ok:errors.length===0,errors,values,snapshot};
}
