// Paired with public.training_metric_scope_matches_v2; don't enable client alone.
const known={"100":"100m","1000":"1000m","10000":"10000m","10000m":"10000m","10000mw":"10000mW","1000m":"1000m","100m":"100m","100mh":"100mH","10km":"10km","10km競歩":"10km競歩","110mh":"110mH","150":"150m","1500":"1500m","1500m":"1500m","150m":"150m","200":"200m","2000":"2000m","2000m":"2000m","2000msc":"2000mSC","200m":"200m","20km競歩":"20km競歩","300":"300m","3000":"3000m","3000m":"3000m","3000msc":"3000mSC","3000mw":"3000mW","300m":"300m","300mh":"300mH","35km競歩":"35km競歩","400":"400m","400m":"400m","400mh":"400mH","4x100m":"4×100mR","4x100mr":"4×100mR","4x200m":"4×200mR","4x200mr":"4×200mR","4x400m":"4×400mR","4x400mr":"4×400mR","4x800m":"4×800mR","4x800mr":"4×800mR","4×100m":"4×100mR","4×100mr":"4×100mR","4×200m":"4×200mR","4×200mr":"4×200mR","4×400m":"4×400mR","4×400mr":"4×400mR","4×800m":"4×800mR","4×800mr":"4×800mR","50":"50m","5000":"5000m","5000m":"5000m","5000mw":"5000mW","50km競歩":"50km競歩","50m":"50m","5km":"5km","60":"60m","600":"600m","600m":"600m","60m":"60m","60mh":"60mH","80":"80m","800":"800m","800m":"800m","80m":"80m","80mh":"80mH","やり投":"やり投","やり投げ":"やり投","クロスカントリー":"クロスカントリー","コンバインドa":"コンバインドA","コンバインドb":"コンバインドB","ジャベリックスロー":"ジャベリックスロー","ジャベリックボール投":"ジャベリックボール投","ソフトボール投":"ソフトボール投","ハンマー投":"ハンマー投","ハンマー投げ":"ハンマー投","ハーフ":"ハーフマラソン","ハーフマラソン":"ハーフマラソン","ハーフマラソン競歩":"ハーフマラソン競歩","フルマラソン":"マラソン","マラソン":"マラソン","マラソン競歩":"マラソン競歩","ロードレース":"ロードレース","七種競技":"七種競技","三段跳":"三段跳","三段跳び":"三段跳","三種競技":"三種競技","五種競技":"五種競技","八種競技":"八種競技","円盤投":"円盤投","円盤投げ":"円盤投","十種競技":"十種競技","四種競技":"四種競技","棒高跳":"棒高跳","棒高跳び":"棒高跳","男女混合4x100m":"男女混合4×100mR","男女混合4x100mr":"男女混合4×100mR","男女混合4x400m":"男女混合4×400mR","男女混合4x400mr":"男女混合4×400mR","男女混合4×100m":"男女混合4×100mR","男女混合4×100mr":"男女混合4×100mR","男女混合4×400m":"男女混合4×400mR","男女混合4×400mr":"男女混合4×400mR","砲丸投":"砲丸投","砲丸投げ":"砲丸投","競歩":"競歩","走り幅跳び":"走幅跳","走り高跳び":"走高跳","走幅跳":"走幅跳","走幅跳び":"走幅跳","走高跳":"走高跳","走高跳び":"走高跳","駅伝":"駅伝"};
const trim=x=>String(x??'').normalize('NFKC').trim();
function canonical(value){const s=trim(value).toLowerCase().replace(/\s+/gu,'').replace(/^([0-9]+(?:m(?:h|sc|w)?)?)[.。]+$/i,'$1');return Object.hasOwn(known,s)?known[s]:null}
export function metricEventKeysV2(value){
 const raw=trim(value),out=new Set();if(!raw||[...raw].length>1000)return [];
 for(const part of raw.split(/[、,;\/|\n]+/u)){const piece=part.trim();if(!piece)continue;
  const bits=piece.split(/[\s.。・]+/u).filter(Boolean),parsed=bits.map(canonical);
  if(bits.length>1&&parsed.every(Boolean)&&(!/[.。]/u.test(piece)||parsed.every(x=>/^\d+m(?:H|SC|W)?$/u.test(x))))for(const x of parsed)out.add(x);else out.add(canonical(piece)??piece);
 }return [...out];
}
export function metricMatchesEventV2(scope,event){
 if(!Array.isArray(scope))return false;if(scope.length===0)return true;if(scope.length>100)return false;
 if(scope.includes(String(event??'').trim()))return true;
 const keys=new Set(metricEventKeysV2(event));return scope.some(value=>typeof value==='string'&&metricEventKeysV2(value).some(x=>keys.has(x)));
}
