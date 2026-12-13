// UI helper only; database must independently authorize event access.
export function reflectionEventTarget(period,event,teamId){
 if(!['competition','camp'].includes(period)||!teamId||event?.team_id!==teamId||event.event_type!==period||event.cancelled!==false||typeof event.id!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(event.id))throw new Error('Event unavailable');
 return event.id;
}
