export function reflectionTarget(period,date){
 if(typeof date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(date))throw new Error('Invalid date');
 const d=new Date(date+'T00:00:00Z');
 if(!Number.isFinite(+d)||d.toISOString().slice(0,10)!==date)throw new Error('Invalid date');
 switch(period){
 case 'daily':return date;
 case 'weekly':d.setUTCDate(d.getUTCDate()-(d.getUTCDay()+6)%7);return d.toISOString().slice(0,10);
 case 'monthly':return date.slice(0,7);
 case 'annual':return String(d.getUTCFullYear()-(d.getUTCMonth()<3?1:0));
 default:throw new Error('Event target requires an existing event ID');
 }
}
