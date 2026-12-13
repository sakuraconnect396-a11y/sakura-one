import {normalizeTemplate} from './reflection-core-052.mjs';
import {normalizeSummarySettings} from './reflection-summary-settings-052.mjs';
import {normalizeFeedbackSettings} from './reflection-feedback-settings-052.mjs';
export function prepareTeamReflectionSettings(input){
 const t=normalizeTemplate(input);
 const summaryMetrics=normalizeSummarySettings({[t.period]:input.summaryMetrics??[]})[t.period];
 const feedbackEnabled=normalizeFeedbackSettings({[t.period]:input.feedbackEnabled??false})[t.period];
 const submissionMode=input.submissionMode??'submission';
 if(!['submission','memo'].includes(submissionMode))throw new Error('Invalid submission mode');
 return {...t,summaryMetrics,feedbackEnabled,submissionMode};
}
export function createTeamReflectionSettingsApi(client){
 if(typeof client?.rpc!=='function')throw new Error('Invalid client');
 return {async save(teamId,input,expectedVersion){
 if(typeof teamId!=='string'||!teamId.trim()||!Number.isSafeInteger(expectedVersion)||expectedVersion<0)throw new Error('Invalid settings scope');
 const t=prepareTeamReflectionSettings(input);
 const {data,error}=await client.rpc('reflection_settings_save_052',{p_team:teamId,p_period:t.period,p_enabled:t.enabled,p_fields:t.fields,p_metrics:t.summaryMetrics,p_feedback:t.feedbackEnabled,p_expected_version:expectedVersion,p_submission_mode:t.submissionMode});
 if(error)throw new Error(error.message||'Settings save failed');
 return data;
 }};
}
