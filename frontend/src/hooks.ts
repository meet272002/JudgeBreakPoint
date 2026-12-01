import {useEffect,useState} from 'react';
export function useData<T>(load:(signal:AbortSignal)=>Promise<T>,key:string){
 const [state,setState]=useState<{data?:T;error?:string;loading:boolean}>({loading:true});
 useEffect(()=>{const controller=new AbortController();setState({loading:true});load(controller.signal).then(data=>{if(!controller.signal.aborted)setState({data,loading:false})}).catch(error=>{if(!controller.signal.aborted)setState({error:error instanceof Error?error.message:'Request failed',loading:false})});return()=>controller.abort()},[key]);return state;
}
