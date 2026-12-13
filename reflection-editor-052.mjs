export function createReflectionEditor({service,target,template,answers={},now=()=>new Date().toISOString()}){
 if(typeof service?.save!=='function')throw new Error('Invalid service');
 let state={answers:{...answers},busy:false,submitted:false,error:null};
 const snapshot=()=>({...state,answers:{...state.answers}});
 return {snapshot,setAnswer(id,value){
 if(state.busy||state.submitted)throw new Error('Editor locked');
 if(!template.fields.some(f=>f.id===id&&f.mode!=='hidden'))throw new Error('Unknown field');
 state={...state,answers:{...state.answers,[id]:value},error:null};return snapshot();
 },async save(submit=false){
 if(state.busy||state.submitted)throw new Error('Editor locked');
 state={...state,busy:true,error:null};
 try{const result=await service.save({target,template,answers:{...state.answers},submit,now:now()});
 if(!result.ok){state.error=result.errors??'Validation failed';return result}
 state.submitted=result.record?.status==='submitted';return result;
 }catch(e){state.error=e.message;throw e}finally{state.busy=false}
 }};
}
