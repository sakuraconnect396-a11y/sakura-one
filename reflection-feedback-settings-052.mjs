import {periods} from './reflection-core-052.mjs';
export function normalizeFeedbackSettings(settings={}){
 return Object.fromEntries(periods.map(period=>{
 const enabled=settings[period]??false;
 if(typeof enabled!=='boolean')throw new Error('Invalid feedback setting');
 return [period,enabled];
 }));
}
export function canAddFeedback(period,settings){
 if(!periods.includes(period))throw new Error('Invalid period');
 return normalizeFeedbackSettings(settings)[period];
}
