import { useState } from 'react';
import { Share2 } from 'lucide-react';
export const rupees = n => '₹' + Number(n || 0).toLocaleString('en-IN');
export default function JobCardList({ jobs, onApprove, onReady, onWhatsApp, busyId, busy }) {
  const [filter, setFilter] = useState('All');
  const filters = [['All','All'],['Pending','Diagnosed'],['Approved','Approved'],['Ready','Ready']];
  const visible = jobs.filter(j => filter === 'All' || j.status === filter);
  return <section>
    <div className="flex justify-between items-end mb-4">
      <div><h2 className="text-lg font-semibold">Workshop board</h2><p className="text-xs text-slate-500 mt-1">{jobs.length} job cards in your workshop</p></div>
      <div className="text-right"><p className="text-[10px] uppercase tracking-wide text-slate-500">Workshop value</p><strong className="money text-base">{rupees(jobs.reduce((sum,j)=>sum+j.total_estimate,0))}</strong></div>
    </div>
    <div className="flex bg-slate-200/70 p-1 rounded-xl mb-4 gap-1" aria-label="Filter job cards">
      {filters.map(([label,status])=><button key={status} onClick={()=>setFilter(status)} aria-pressed={filter===status} className={'flex-1 py-2.5 rounded-lg text-[11px] font-medium '+(filter===status?'bg-white text-blue-800 shadow-sm':'text-slate-600')}>{label} <span className="opacity-60">{jobs.filter(j=>status==='All'||j.status===status).length}</span></button>)}
    </div>
    <div className="space-y-3">
      {visible.map(job=><article className="card" key={job.id}>
        <div className="flex justify-between gap-2 items-start mb-4">
          <div><h3 className="font-bold text-base">{job.vehicle_model}</h3><p className="text-xs text-slate-500 mt-1">{job.customer_name} · #MB-{String(job.id).padStart(2,'0')}</p></div>
          <span className={'badge '+job.status}>{job.status}</span>
        </div>
        <ul>{job.items.map((item,i)=><li key={i} className="border-t border-slate-100 flex justify-between gap-3 py-2.5 text-sm"><span className="text-slate-600">{item.name}</span><span className="money font-medium">{rupees(item.price)}</span></li>)}</ul>
        <div className="border-t border-slate-100 pt-3 mt-1 flex justify-between items-center gap-2">
          <div><p className="text-[10px] text-slate-500">Total estimate</p><strong className="money text-lg">{rupees(job.total_estimate)}</strong></div>
          <div className="flex gap-2">
            <button disabled={busy||busyId===job.id} className="primary" onClick={()=>job.status==='Diagnosed'?onApprove(job):job.status==='Approved'?onReady(job):onWhatsApp(job)}>{job.status==='Diagnosed'?'Approve':job.status==='Approved'?'Mark Ready':'WhatsApp Bill'}</button>
            <button className="icon-button" aria-label={'Share estimate for '+job.customer_name} onClick={()=>onWhatsApp(job)}><Share2 size={16}/></button>
          </div>
        </div>
      </article>)}
      {!visible.length&&<div className="card text-center py-10"><p className="font-medium">No cards here yet</p><p className="text-sm text-slate-500 mt-2">Speak or type a repair request to get started.</p></div>}
    </div>
  </section>;
}
