import { useCallback, useEffect, useRef, useState } from 'react';
import { Volume2, VolumeX } from 'lucide-react';
import useVoiceEngine from './hooks/useVoiceEngine';
import JobCardList from './components/JobCardList';
import VoiceDock from './components/VoiceDock';
import WhatsAppModal from './components/WhatsAppModal';

export default function App(){
  const [data,setData]=useState({jobs:[],counts:{},can_undo:false,cloud_ai_status:''});
  const [loading,setLoading]=useState(true);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [lastCommand,setLastCommand]=useState('');
  const [lastReply,setLastReply]=useState('');
  const [ambiguity,setAmbiguity]=useState(null);
  const [modal,setModal]=useState(null);
  const handler=useRef(null);
  const lock=useRef(false);
  const voice=useVoiceEngine((text,confidence)=>handler.current?.(text,confidence,'voice'));
  const apply=useCallback(payload=>setData(previous=>({...previous,...payload})),[]);
  useEffect(()=>{
    const controller=new AbortController();
    fetch('/api/jobs',{signal:controller.signal}).then(async response=>{
      if(!response.ok)throw new Error('Unable to load workshop cards.');
      apply(await response.json());
    }).catch(e=>{if(e.name!=='AbortError')setError(e.message);}).finally(()=>setLoading(false));
    return()=>controller.abort();
  },[apply]);
  async function request(path,body,method='POST',source='text'){
    if(lock.current)return;
    const speechTurn=voice.getSpeechTurn();
    lock.current=true;setBusy(true);setError('');
    try{
      const response=await fetch(path,{method,headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
      const payload=await response.json();
      if(!response.ok)throw new Error(typeof payload.detail==='string'?payload.detail:'Unable to save this command.');
      apply(payload);
      setLastReply(payload.spoken_response||'');

      if(payload.open_whatsapp_modal)setModal({open:true,whatsappText:payload.whatsapp_text});
      setAmbiguity(payload.needs_disambiguation?payload:null);
      if (payload.intent === 'STOP_LISTENING') voice.interruptSpeech();
      if (source === 'voice' && payload.intent === 'NEW_SESSION') voice.beginSession();
      if (speechTurn === voice.getSpeechTurn() || payload.intent === 'STOP_LISTENING')
        void voice.speak(payload.spoken_response, source === 'voice' && payload.keep_listening);
      return payload;
    }catch(e){setError(e.message);}
    finally{lock.current=false;setBusy(false);}
  }
  async function submit(text,confidence=.95,source='text'){
    if(lock.current)return;
    if (source !== 'voice') { voice.interruptSpeech(); voice.stopListening(true); }
    setLastCommand(text);
    return request('/api/voice-command',{transcript:text,confidence},'POST',source);
  }
  handler.current=submit;
  function share(job){
    const lines=['MistryBol • Workshop Estimate',job.customer_name,job.vehicle_model,'',
      ...job.items.map(item=>item.name+' — ₹'+item.price.toLocaleString('en-IN')),'',
      'Total: ₹'+job.total_estimate.toLocaleString('en-IN'),'Status: '+job.status,'Dhanyavaad! Please confirm this estimate.'];
    setModal({open:true,whatsappText:lines.join('\n')});
  }
  function resolve(job){
    // Preserve the original action when adding the missing vehicle.
    submit((ambiguity.transcript||lastCommand)+' '+job.vehicle_model,.99);
  }
  const closeModal=useCallback(()=>setModal(null),[]);
  const matches=ambiguity?data.jobs.filter(job=>ambiguity.spoken_response.includes(job.vehicle_model)):[];
  return <div className="workspace flex flex-col">
    <header className="workspace-header">
      <div><h1>MistryBol<span className="text-blue-700">.</span></h1><p>Workshop Voice Job Cards</p></div>
      <div className="flex gap-2"><button className="icon-button text-[11px] font-semibold px-2" disabled={voice.isListening} onClick={voice.toggleSttLang} aria-label="Switch recognition language">{voice.sttLang.toUpperCase()}</button><button className="icon-button" onClick={voice.toggleMute} aria-label={voice.isMuted?'Unmute replies':'Mute replies'}>{voice.isMuted?<VolumeX size={18}/>:<Volume2 size={18}/>}</button></div>
    </header>
    <main className="p-4 flex-1">
      {error&&<div role="alert" className="error">{error}</div>}
      {ambiguity&&<div className="feedback mb-4"><p className="font-semibold">{ambiguity.spoken_response}</p><div className="flex flex-wrap gap-2 mt-2">{matches.map(job=><button key={job.id} disabled={busy} className="primary" onClick={()=>resolve(job)}>{job.vehicle_model}</button>)}</div></div>}
      {loading?<p className="text-sm text-slate-500 py-10 text-center">Loading workshop…</p>:<JobCardList jobs={data.jobs} busy={busy} onApprove={job=>{setLastCommand('Approve '+job.customer_name);request('/api/jobs/'+job.id+'/status',{status:'Approved'},'PATCH');}} onReady={job=>{setLastCommand('Mark ready: '+job.customer_name);request('/api/jobs/'+job.id+'/status',{status:'Ready'},'PATCH');}} onWhatsApp={share}/>}
      <p className="text-[10px] text-slate-400 mt-5 text-center">{data.cloud_ai_status||'Connecting to workshop'} · Saved locally</p>
    </main>
    <VoiceDock voice={voice} onSubmitCommand={submit} onUndo={()=>{setLastCommand('Undo karo');request('/api/undo');}} canUndo={data.can_undo} lastCommand={lastCommand} lastReply={lastReply} busy={busy}/>
    <WhatsAppModal state={modal} onClose={closeModal}/>
  </div>;
}
