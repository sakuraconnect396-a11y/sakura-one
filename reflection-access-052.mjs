import {parentMayRead} from './reflection-privacy-052.mjs';
// UI visibility only. Never use client predicates as database authorization.
export function canViewReflection(actor,record,preference){
 if(!actor?.active || !record || !actor.teamId || actor.teamId!==record.teamId || !record.athleteId)return false;
 if(actor.role==='athlete')return actor.athleteId===record.athleteId;
 if(record.status!=='submitted')return false;
 if(actor.role==='coach')return Array.isArray(actor.assignedAthleteIds)&&actor.assignedAthleteIds.includes(record.athleteId);
 if(actor.role==='parent')return parentMayRead(actor,record,preference);
 return false;
}