import { useEffect, useRef, useState } from 'react';
import { X, Copy, ExternalLink } from 'lucide-react';
export default function WhatsAppModal({state,onClose}) {
  const [phone,setPhone]=useState('');
  const [copied,setCopied]=useState(false);
  const [error,setError]=useState('');
  const closeRef=useRef(null);
  useEffect(()=>{
    if(!state?.open)return;
    setPhone('');setCopied(false);setError('');
    const previous=document.activeElement;closeRef.current?.focus();
    const listener=e=>{if(e.key==='Escape')onClose();};
    document.addEventListener('keydown',listener);
    const overflow=document.body.style.overflow;document.body.style.overflow='hidden';
    return()=>{document.removeEventListener('keydown',listener);document.body.style.overflow=overflow;previous?.focus();};
  },[state,onClose]);
  if(!state?.open)return null;
  const valid=!phone||/^[6-9][0-9]{9}$/.test(phone);
  const url='https://wa.me/'+(phone?'91'+phone:'')+'?text='+encodeURIComponent(state.whatsappText);
  return <div className="modal-backdrop" onClick={e=>{if(e.target===e.currentTarget)onClose();}}>
    <section className="receipt-modal" role="dialog" aria-modal="true" aria-labelledby="receipt-heading">
      <header className="flex justify-between items-center mb-4"><div><h2 id="receipt-heading" className="font-bold text-lg">Share estimate</h2><p className="text-xs text-slate-500">Ready for your customer</p></div><button ref={closeRef} className="icon-button" aria-label="Close receipt" onClick={onClose}><X size={18}/></button></header>
      <pre className="font-sans whitespace-pre-wrap text-sm leading-6 p-4 bg-emerald-50/60 border border-emerald-200 rounded-xl text-slate-700">{state.whatsappText}</pre>
      <label className="block text-sm font-medium mt-4" htmlFor="phone">Customer mobile <span className="text-slate-400 font-normal">(optional)</span></label>
      <div className="flex border border-slate-200 rounded-xl mt-2 overflow-hidden"><span className="p-3 text-slate-500 bg-slate-50">+91</span><input id="phone" type="tel" inputMode="numeric" maxLength={10} className="p-3 w-full min-w-0" value={phone} onChange={e=>setPhone(e.target.value.replace(/\D/g,''))} placeholder="10-digit mobile number"/></div>
      {!valid&&<p className="text-xs text-red-700 mt-2">Enter a valid 10-digit Indian mobile number.</p>}
      {error&&<p role="alert" className="text-xs text-red-700 mt-2">{error}</p>}
      <div className="flex gap-2 mt-4">
        <button className="icon-button flex-1 text-sm" onClick={async()=>{try{await navigator.clipboard.writeText(state.whatsappText);setCopied(true);}catch{setError('Select and copy the estimate text above. Clipboard access is unavailable.');}}}><Copy size={16}/>{copied?'Copied!':'Copy Estimate'}</button>
        <a className="primary flex-1" href={valid?url:undefined} aria-disabled={!valid} onClick={e=>{if(!valid)e.preventDefault();}} target="_blank" rel="noreferrer"><ExternalLink size={16}/>Share on WhatsApp</a>
      </div>
    </section>
  </div>;
}
