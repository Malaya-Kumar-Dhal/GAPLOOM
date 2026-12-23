// Spatial graph built only from the current task snapshot.
const graphHost=document.querySelector('#graph');
graphHost.style.display='block';graphHost.style.overflow='hidden';graphHost.style.minHeight='320px';
graphHost.style.background='#101b17';graphHost.style.borderRadius='10px';
let graphView={x:0,y:0,w:800,h:420};
function drawEvidenceGraph(){
  if(!current)return;
  const nodes=current.graph.nodes, edges=current.graph.edges;
  const pos=new Map();const groups={task:[],requirement:[],rule:[],evidence:[],observation:[],contradiction:[]};
  nodes.forEach(n=>(groups[n.type]??groups.observation).push(n));
  const columns=[['task',80],['requirement',225],['rule',340],['observation',460],['evidence',630],['contradiction',720]];
  columns.forEach(([type,x])=>groups[type].forEach((n,i)=>pos.set(n.id,{x,y:45+i*68})));
  const height=Math.max(420,...Array.from(pos.values()).map(p=>p.y+50));graphView.h=Math.max(graphView.h,height);
  const escSvg=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const lines=edges.map(e=>{const a=pos.get(e.from),b=pos.get(e.to);return a&&b?`<line x1="${a.x+42}" y1="${a.y+16}" x2="${b.x}" y2="${b.y+16}" stroke="${e.type==='CONTRADICTS'?'#d99178':'#658474'}" stroke-width="1.5"><title>${escSvg(e.type)}</title></line>`:''}).join('');
  const shapes=nodes.map(n=>{const p=pos.get(n.id);if(!p)return '';const color=n.type==='contradiction'?'#a65342':n.type==='evidence'?'#71986d':n.type==='observation'?'#638fa1':'#415f4d';return `<g data-node="${escSvg(n.id)}" style="cursor:pointer"><rect x="${p.x}" y="${p.y}" width="102" height="38" rx="5" fill="${color}"/><text x="${p.x+6}" y="${p.y+15}" fill="white" font-size="10">${escSvg(n.type)}</text><text x="${p.x+6}" y="${p.y+29}" fill="white" font-size="10">${escSvg(n.label.slice(0,16))}</text></g>`}).join('');
  graphHost.innerHTML=`<svg viewBox="${graphView.x} ${graphView.y} ${graphView.w} ${graphView.h}" style="width:100%;height:340px;touch-action:none" role="img" aria-label="Evidence relationship graph">${lines}${shapes}</svg>`;
  graphHost.querySelectorAll('[data-node]').forEach(g=>g.addEventListener('click',()=>inspectNode(g.dataset.node)));
  const svg=graphHost.querySelector('svg');let dragging=false,last=null;
  svg.onpointerdown=e=>{if(e.target.closest('[data-node]'))return;dragging=true;last=[e.clientX,e.clientY];svg.setPointerCapture(e.pointerId)};
  svg.onpointermove=e=>{if(!dragging)return;graphView.x-=(e.clientX-last[0])*graphView.w/svg.clientWidth;graphView.y-=(e.clientY-last[1])*graphView.h/svg.clientHeight;last=[e.clientX,e.clientY];svg.setAttribute('viewBox',`${graphView.x} ${graphView.y} ${graphView.w} ${graphView.h}`)};
  svg.onpointerup=()=>dragging=false;
  svg.onwheel=e=>{e.preventDefault();const factor=e.deltaY>0?1.12:.88;graphView.w=Math.max(300,Math.min(2000,graphView.w*factor));graphView.h=Math.max(180,Math.min(1800,graphView.h*factor));svg.setAttribute('viewBox',`${graphView.x} ${graphView.y} ${graphView.w} ${graphView.h}`)};
}
const baseGraphRender=render;
render=function(){baseGraphRender();drawEvidenceGraph()};
