import {normalizeTemplate} from './reflection-core-052.mjs';
import {normalizeSummarySettings} from './reflection-summary-settings-052.mjs';
import {normalizeFeedbackSettings} from './reflection-feedback-settings-052.mjs';
export function prepareTeamReflectionSettings(input){
 const t=normalizeTemplate(input);
 const summaryMetrics=normalizeSummarySettings({[t.period]:input.summaryMetrics??[]})[t.period];
 const feedbackEnabled=normalizeFeedbackSettings({[t.period]:input.feedbackEnabled??false})[t.period];
 return {...t,summaryMetrics,feedbackEnabled};
}
export function createTeamReflectionSettingsApi(client){
 if(typeof client?.rpc!=='function')throw new Error('Invalid client');
 return {async save(teamId,input,expectedVersion){
 if(typeof teamId!=='string'||!teamId.trim()||!Number.isSafeInteger(expectedVersion)||expectedVersion<0)throw new Error('Invalid settings scope');
 const t=prepareTeamReflectionSettings(input);
 const {data,error}=await client.rpc('reflection_save_template_052',{p_team:teamId,p_period:t.period,p_enabled:t.enabled,p_fields:t.fields,p_summary_metrics:t.summaryMetrics,p_feedback_enabled:t.feedbackEnabled,p_expected_version:expectedVersion});
 if(error)throw new Error(error.message||'Settings save failed');
 return data;
 }};
}
