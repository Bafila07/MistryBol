import { useState } from 'react';
import { Mic, Send, Square } from 'lucide-react';
const presets=[
  ['+ New Card','Ramesh ki Shine brake shoe aur oil estimate 950'],
  ['+ Spark Plug','Sharma ji ki Splendor mein 150 ka spark plug aur jod do'],
  ['Mark Ready','Sharma ji ki gaadi ready hai'],
  ['WhatsApp Quote','Sharma ji ko WhatsApp pe estimate bhej do'],
];
export default function VoiceDock({voice,onSubmitCommand,onUndo,canUndo,lastCommand,lastReply,busy}) {
  const [command,setCommand]=useState('');
  const yieldToTyping=()=>{voice.interruptSpeech();voice.stopListening(true);};
  const send=e=>{e.preventDefault();if(command.trim()){onSubmitCommand(command.trim(),.99,'text');setCommand('');}};
  return <aside className="dock">
    {(voice.isListening||lastCommand||lastReply)&&<div className="feedback" aria-live="polite">
      <div className="flex gap-2 justify-between"><p className="font-medium">{voice.isListening?(voice.interimTranscript||'Listening…'):lastCommand}</p>{canUndo&&<button className="text-blue-700 font-semibold shrink-0" disabled={busy} onClick={onUndo}>Undo</button>}</div>
      {!voice.isListening&&lastReply&&<p className="text-slate-600 mt-1">{lastReply}</p>}
    </div>}
    <form className="command-form" onSubmit={send}>
      <input aria-label="Voice or typed repair command" value={command} onFocus={yieldToTyping} onChange={e=>{yieldToTyping();setCommand(e.target.value);}} placeholder="Speak or type: Ramesh ki Splendor clutch plate 1200…" />
      <button className="primary" aria-label="Send command" disabled={busy||!command.trim()}><Send size={17}/></button>
    </form>
    <div className="samples">{presets.map(([label,text])=><button key={label} disabled={busy||voice.isListening} onClick={()=>onSubmitCommand(text,.99,'chip')} title={text}>{label}</button>)}</div>
    <div className="flex items-center gap-3 justify-between">
      <button className="icon-button text-xs px-3 rounded-full" disabled={busy} onClick={()=>{voice.interruptSpeech();voice.stopListening(true);voice.beginSession();onSubmitCommand('new voice',.99,'voice');}}>New Voice</button>
      <button aria-label={voice.isSpeaking?'Interrupt reply and speak':'Voice microphone'} className={'voice-orb '+(voice.isListening?'listening':voice.isSpeaking?'speaking':'')} disabled={busy} onClick={()=>{if(voice.isSpeaking){voice.interruptSpeech();voice.startListening();}else if(voice.isListening){voice.stopListening();}else{voice.startListening();}}}>{voice.isListening?<Square size={22}/>:<Mic size={24}/>}</button>
      <span className="text-xs text-slate-600 w-24 text-right" aria-live="polite">{busy?'Saving…':voice.isListening?'Listening…':voice.isSpeaking?'Speaking…':'Tap to Speak'}</span>
    </div>
    {(voice.micError||!voice.isSupported)&&<p className="text-xs text-slate-500 mt-2">{voice.micError||'Browser mic unavailable — type or tap a sample command.'}</p>}
  </aside>;
}
