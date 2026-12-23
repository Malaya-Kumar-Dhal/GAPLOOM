// Browser-native capture. Audio stays local and is uploaded as original evidence.
let recorder, chunks=[];
const capture=document.createElement('div');
capture.className='panel';
capture.innerHTML='<h2>Voice note</h2><p class="muted">Record a note, then upload it as source evidence. Transcription requires manual confirmation in local mode.</p><div class="row"><button id="startRecording">Start recording</button><button id="stopRecording" class="secondary" disabled>Stop and save</button></div><p id="recordingState" class="muted">Microphone idle</p>';
document.querySelector('#upload').closest('.panel').prepend(capture);
document.querySelector('#startRecording').onclick=async()=>{
  try{
    const stream=await navigator.mediaDevices.getUserMedia({audio:true});
    recorder=new MediaRecorder(stream);chunks=[];
    recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
    recorder.onstop=async()=>{
      stream.getTracks().forEach(t=>t.stop());
      document.querySelector('#recordingState').textContent='Saving recording…';
      try{
        const blob=new Blob(chunks,{type:recorder.mimeType||'audio/webm'});
        const response=await fetch('/api/tasks/'+current.task.id+'/evidence',{method:'POST',headers:{'X-Evidence-Kind':'audio','X-Filename':'voice-note.webm'},body:blob});
        const data=await response.json();if(!response.ok)throw Error(data.error||'Upload failed');current=data;render();
        document.querySelector('#recordingState').textContent='Recording saved. Enter and confirm its transcript below.';
      }catch(e){document.querySelector('#recordingState').textContent=e.message}
    };
    recorder.start();document.querySelector('#startRecording').disabled=true;document.querySelector('#stopRecording').disabled=false;
    document.querySelector('#recordingState').textContent='Recording…';
  }catch(e){document.querySelector('#recordingState').textContent='Microphone unavailable: '+e.message}
};
document.querySelector('#stopRecording').onclick=()=>{if(recorder?.state==='recording')recorder.stop();document.querySelector('#startRecording').disabled=false;document.querySelector('#stopRecording').disabled=true};
const camera=document.createElement('div');camera.className='row';camera.innerHTML='<label style="flex:1">Capture photograph<input id="cameraInput" type="file" accept="image/*" capture="environment"></label>';
document.querySelector('#upload').after(camera);
document.querySelector('#cameraInput').onchange=async e=>{const file=e.target.files[0];if(!file||!current)return;try{const r=await fetch('/api/tasks/'+current.task.id+'/evidence',{method:'POST',headers:{'X-Evidence-Kind':'camera','X-Filename':file.name||'camera.jpg'},body:file});const d=await r.json();if(!r.ok)throw Error(d.error||'Capture upload failed');current=d;render();notice('Photograph stored')}catch(err){notice(err.message)}};

// Speech services are explicitly browser-dependent. A transcript still needs confirmation.
const speech=document.createElement('div');speech.className='panel';
speech.innerHTML='<h2>Voice guidance</h2><label>Language<select id="speechLang"><option value="hi-IN">Hindi / Hindi-English</option><option value="en-IN">Indian English</option><option value="or-IN">Odia (if browser supports it)</option></select></label><div class="row"><button id="speakNext" class="secondary">Speak next action</button><button id="dictate" class="secondary">Dictate observation</button></div><p id="speechState" class="muted">Speech availability depends on the browser and device.</p>';
capture.after(speech);
document.querySelector('#speakNext').onclick=()=>{
  if(!('speechSynthesis' in window)){document.querySelector('#speechState').textContent='Text to speech is unavailable in this browser';return}
  const instruction=current?.recommendations[0]?.action||'All requirements are covered. Request expert review.';
  const u=new SpeechSynthesisUtterance(instruction);u.lang=document.querySelector('#speechLang').value;window.speechSynthesis.speak(u);
};
document.querySelector('#dictate').onclick=()=>{
  const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!Recognition){document.querySelector('#speechState').textContent='Speech recognition unavailable; record audio and enter a transcript manually.';return}
  const recognition=new Recognition();recognition.lang=document.querySelector('#speechLang').value;recognition.interimResults=false;
  recognition.onresult=e=>{const words=Array.from(e.results).map(r=>r[0].transcript).join(' ');document.querySelector('#value').value=words;document.querySelector('#confirmed').checked=false;document.querySelector('#speechState').textContent='Transcript ready. Confirm it against the source recording before saving.'};
  recognition.onerror=e=>document.querySelector('#speechState').textContent='Recognition failed: '+e.error;
  recognition.start();document.querySelector('#speechState').textContent='Listening…';
};

// Extend the landing screen with a real task-pack importer.
const packPanel=document.createElement('div');packPanel.className='panel';
packPanel.innerHTML='<h2>Task-pack manager</h2><p class="muted">Import a JSON pack with a name and weighted requirements. New tasks can use it immediately.</p><input id="packFile" type="file" accept="application/json,.json"><div class="row"><button id="importPack" class="secondary">Import pack</button><select id="packChoice" style="width:auto;margin:0"></select><button id="createPackTask" class="secondary">Start with selected pack</button></div><p id="packState" class="muted"></p>';
document.querySelector('#home').append(packPanel);
async function refreshPacks(){const packs=await api('/api/packs');document.querySelector('#packChoice').innerHTML=packs.map(p=>`<option value="${p.id}">${esc(p.name)}</option>`).join('')}
document.querySelector('#importPack').onclick=async()=>{try{const file=document.querySelector('#packFile').files[0];if(!file)throw Error('Choose a JSON file');const pack=JSON.parse(await file.text());const result=await api('/api/packs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(pack)});await refreshPacks();document.querySelector('#packChoice').value=result.id;document.querySelector('#packState').textContent='Imported '+result.pack.name}catch(e){document.querySelector('#packState').textContent=e.message}};
document.querySelector('#createPackTask').onclick=async()=>{try{const packId=document.querySelector('#packChoice').value;const d=await api('/api/tasks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pack_id:packId,name:'Inspection with '+document.querySelector('#packChoice').selectedOptions[0].textContent})});openTask(d.task.id)}catch(e){document.querySelector('#packState').textContent=e.message}};
refreshPacks().catch(e=>document.querySelector('#packState').textContent=e.message);
const lab=document.createElement('div');lab.className='panel';lab.innerHTML='<h2>Intelligence laboratory</h2><p class="muted">Measured deterministic fixtures. Speech and vision accuracy are not measured.</p><button id="runEvaluation" class="secondary">Run local evaluation</button><pre id="labResults" style="white-space:pre-wrap"></pre>';
document.querySelector('#home').append(lab);
document.querySelector('#runEvaluation').onclick=async()=>{document.querySelector('#labResults').textContent='Running…';try{const d=await api('/api/evaluation');document.querySelector('#labResults').textContent=`${d.passed}/${d.total} cases passed\n`+d.cases.map(c=>`${c.case}: ${c.passed?'PASS':'FAIL'} · debt ${c.debt}% · active ${c.active_next||'none'} · sequential ${c.sequential_next||'none'} · ${c.snapshot_latency_ms} ms`).join('\n')}catch(e){document.querySelector('#labResults').textContent=e.message}};
const mediaResults=document.createElement('div');mediaResults.innerHTML='<button id="showMediaResults" class="secondary">Show measured media results</button><pre id="mediaResultText" style="white-space:pre-wrap"></pre>';
document.querySelector('#labResults').after(mediaResults);
document.querySelector('#showMediaResults').onclick=async()=>{try{const d=await api('/api/media-results');document.querySelector('#mediaResultText').textContent=`Image quality: ${d['fictional_readable_gauge.png']?.quality?.status} / ${d['fictional_blurred_gauge.png']?.quality?.status}\nOCR fields: ${d.readable_fields?.found?.join(', ')}\nHuman Hindi WER: ${d['cv_000801.mp3']?.wer}\nHuman Hindi-English WER: ${d['cv_000802.mp3']?.wer}\nNoise rejection: ${d['synthetic_noise_only.wav']?.result}`}catch(e){document.querySelector('#mediaResultText').textContent=e.message}};
const settings=document.createElement('div');settings.className='panel';settings.innerHTML='<h2>Local settings and availability</h2><div id="availability"></div>';
document.querySelector('#home').append(settings);
document.querySelector('#availability').textContent=`Speech recognition: ${window.SpeechRecognition||window.webkitSpeechRecognition?'browser API present':'unavailable'} · Speech synthesis: ${window.speechSynthesis?'browser API present':'unavailable'} · Provider: local only`;
api('/api/capabilities').then(c=>document.querySelector('#availability').textContent+=` · Local Whisper: ${c.speech_local?'ready':'unavailable'} · OCR: ${c.ocr?'ready':'unavailable'} · PDF text: ${c.pdf_text?'ready':'unavailable'} · Blur scoring: ${c.blur?'ready':'unavailable'}`).catch(()=>{});

const pdf=document.createElement('button');pdf.className='secondary';pdf.textContent='Download PDF dossier';pdf.onclick=()=>{if(current)location.href='/api/tasks/'+current.task.id+'/dossier.pdf'};
document.querySelector('#reviews').parentNode.append(pdf);
downloadDossier=async function(){if(!current)return;const data=await api('/api/tasks/'+current.task.id+'/dossier');current=data;render();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='gaploom-'+current.task.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};

// Show machine extraction separately from verified worker observations.
const processing=document.createElement('div');processing.className='panel';processing.innerHTML='<h2>Document intelligence</h2><div id="processingResults"></div>';
document.querySelector('#evidence').closest('.panel').after(processing);
const graphTools=document.createElement('div');graphTools.className='row';graphTools.innerHTML='<button class="secondary" id="zoomIn">Zoom +</button><button class="secondary" id="zoomOut">Zoom −</button><button class="secondary" id="zoomReset">Reset</button>';
document.querySelector('#graph').before(graphTools);
let graphZoom=1;const applyGraphZoom=()=>{document.querySelector('#graph').style.zoom=graphZoom};
document.querySelector('#zoomIn').onclick=()=>{graphZoom=Math.min(2,graphZoom+.2);applyGraphZoom()};
document.querySelector('#zoomOut').onclick=()=>{graphZoom=Math.max(.5,graphZoom-.2);applyGraphZoom()};
document.querySelector('#zoomReset').onclick=()=>{graphZoom=1;applyGraphZoom()};
const originalRender=render;
const history=document.createElement('div');history.className='panel';history.innerHTML='<h2>Observation history</h2><div id="observationHistory"></div>';
document.querySelector('#requirements').closest('.panel').after(history);
async function correctObservation(id){const old=current.observations.find(o=>o.id===id);if(!old)return;const value=prompt('Corrected observation',old.value);if(value===null)return;const evidenceId=prompt('Evidence ID supporting the correction',old.evidence_id||'');if(evidenceId===null)return;try{current=await api('/api/tasks/'+current.task.id+'/observations/'+id+'/supersede',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({value,evidence_id:evidenceId,confirmed:true})});render()}catch(e){notice(e.message)}}
render=function(){originalRender();document.querySelector('#processingResults').innerHTML=current.evidence.map(e=>{const p=e.processing;if(!p)return '';return `<div class="item"><b>${esc(e.filename)}</b><br><small>Machine result: ${esc(p.text?.status||'unavailable')}${p.quality?' · image quality: '+esc(p.quality.status)+' (score '+esc(p.quality.score)+')':''}</small><pre style="white-space:pre-wrap;max-height:150px;overflow:auto">${esc(p.text?.text||p.text?.reason||'')}</pre></div>`}).join('')||'<p class="muted">No processed files yet.</p>';document.querySelector('#observationHistory').innerHTML=current.observations.map(o=>`<div class="item"><b>${esc(o.requirement)}: ${esc(o.value)}</b> <small>${o.active?'active':'superseded'} · source ${esc(o.evidence_id||'unsupported')}</small>${o.active?`<br><button class="secondary" onclick="correctObservation('${o.id}')">Correct</button>`:''}</div>`).join('')||'<p class="muted">No observations yet.</p>'};

const renderWithHistory=render; render=function(){renderWithHistory(); document.querySelector("#issues").innerHTML += (current.validation||[]).map(v=>"<div class=\"item danger\">Rule check: "+esc(v.requirement)+" — "+esc(v.result)+"</div>").join("")};

const dashboard=document.createElement('div');dashboard.className='panel';dashboard.innerHTML='<h2>Operations dashboard</h2><div class="triple" id="operationsMetrics"></div>';
document.querySelector('#tasks').before(dashboard);
const baseShowHome=showHome;
showHome=async function(){await baseShowHome();try{const tasks=await api('/api/tasks');const snapshots=await Promise.all(tasks.map(t=>api('/api/tasks/'+t.id)));const review=snapshots.filter(s=>s.task.state==='REVIEW_REQUIRED').length;const conflicts=snapshots.reduce((n,s)=>n+s.contradictions.length,0);const debt=snapshots.length?Math.round(snapshots.reduce((n,s)=>n+s.debt,0)/snapshots.length):0;document.querySelector('#operationsMetrics').innerHTML=`<div><div class="metric">${tasks.length}</div><small>Inspections</small></div><div><div class="metric">${debt}%</div><small>Average evidence debt</small></div><div><div class="metric">${review}</div><small>Awaiting review · ${conflicts} contradictions</small></div>`}catch(e){document.querySelector('#operationsMetrics').textContent=e.message}};
showHome();

const actionHistory=document.createElement('div');actionHistory.className='panel';actionHistory.innerHTML='<h2>Acquisition outcomes</h2><div id="actionHistory"></div>';
document.querySelector('#recommendations').closest('.panel').after(actionHistory);
const renderWithActions=render;
render=function(){renderWithActions();document.querySelector('#actionHistory').innerHTML=(current.acquisition||[]).map(a=>`<div class="item"><b>${esc(a.action_id)}</b> <small>${esc(a.requirements)}</small><br>Debt: ${a.before_debt}% → ${a.after_debt===null?'pending':a.after_debt+'%'}</div>`).join('')||'<p class="muted">No evidence action recorded yet.</p>'};

const reopenButton=document.createElement('button');reopenButton.className='secondary';reopenButton.textContent='Reopen task';reopenButton.onclick=async()=>{if(!current)return;try{current=await api('/api/tasks/'+current.task.id+'/reopen',{method:'POST'});render()}catch(e){notice(e.message)}};
document.querySelector('#state').after(reopenButton);

async function transcribeAudio(id){try{notice('Local transcription started');current=await api('/api/tasks/'+current.task.id+'/evidence/'+id+'/transcribe',{method:'POST'});render();const result=current.evidence.find(e=>e.id===id)?.processing?.speech;if(result?.text){document.querySelector('#value').value=result.text;document.querySelector('#source').value=id;document.querySelector('#confirmed').checked=false;notice('Review and confirm the transcript before saving')}else notice(result?.reason||'No speech detected')}catch(e){notice(e.message)}}
const renderWithSpeech=render;
render=function(){renderWithSpeech();document.querySelector('#processingResults').innerHTML += current.evidence.filter(e=>/\.(wav|mp3|webm)$/i.test(e.filename)).map(e=>`<div class="item"><b>${esc(e.filename)}</b><br><button class="secondary" onclick="transcribeAudio('${e.id}')">Transcribe locally</button><br><small>${esc(e.processing?.speech?.status||'Not transcribed')} · ${esc(e.processing?.speech?.language||'')}</small><pre style="white-space:pre-wrap">${esc(e.processing?.speech?.text||'')}</pre></div>`).join('')};
const renderWithQuality=render;
render=function(){renderWithQuality();const blurred=current.evidence.filter(e=>e.processing?.quality?.status==='blurred');if(blurred.length)document.querySelector('#issues').innerHTML+=blurred.map(e=>`<div class="item danger">Recapture requested: ${esc(e.filename)} is blurred. Keep its observations unverified until reviewed.</div>`).join('')};
