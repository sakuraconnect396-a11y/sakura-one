// UI/domain logic only. Server must independently verify ownership and revision.
export function prepareParentSharing(actor,record,shared){
 if(typeof shared!=='boolean'||actor?.role!=='athlete'||actor.active!==true||!actor.teamId||!actor.athleteId||actor.teamId!==record?.teamId||actor.athleteId!==record.athleteId||record.status!=='submitted')throw new Error('Sharing unavailable');
 if(!Number.isSafeInteger(record.revision)||record.revision<1)throw new Error('Invalid revision');
 return {parentShared:shared,expectedRevision:record.revision};
}
