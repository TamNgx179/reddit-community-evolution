import ForceGraph3D from '3d-force-graph';
import {bounds,interpolate,displayFrame,playbackTiming,zoomAt,project2D} from './motion.js';
import {edgeStyle,incident,userNodeSize} from './edges.js';

// A component instance survives host reruns. Timers and WebGL objects are owned
// by that instance, while immutable Python payloads are never handed to d3.
const instances = new WeakMap();
const fmt = n => Number(n).toLocaleString('en-US');
// Presentation-only palette: keep stable group assignments legible on slate.
const graphColor = color => ({'#2563eb':'#75b8ff','#0f766e':'#4eddbb','#a16207':'#f2cf6d','#7e22ce':'#bca0ff','#be185d':'#ff8fbd','#0369a1':'#71d4f2','#b45309':'#ffae75','#4d7c0f':'#b2db72'}[color]||color);
const escapeHtml = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icons = {
  back:'<path d="m14 6-6 6 6 6"/>', next:'<path d="m10 6 6 6-6 6"/>',
  play:'<path d="m8 5 11 7-11 7z"/>', pause:'<path d="M8 5v14M16 5v14"/>',
  fit:'<path d="M9 4H4v5M15 4h5v5M4 15v5h5M20 15v5h-5"/>',
  info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7h.01"/>',
  settings:'<path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="3" fill="currentColor"/><circle cx="15" cy="17" r="3" fill="currentColor"/>',
  reset:'<path d="M4 10a8 8 0 1 1 1 7M4 4v6h6"/>',
  plus:'<path d="M12 5v14M5 12h14"/>', minus:'<path d="M5 12h14"/>'
};
const icon = name => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[name]}</svg>`;

function create(parent, setStateValue) {
  const root = document.createElement('section'); root.className='ce'; root.setAttribute('aria-label','Community evolution explorer');
  root.dataset.instance=crypto.randomUUID();
  root.innerHTML=`
    <div class="ce-workspace">
      <aside class="ce-browser" aria-label="Community chooser">
        <div class="ce-browser-title"><strong>Communities</strong><span class="ce-list-count"></span></div>
        <label class="ce-search-label"><span class="ce-sr-only">Search by community ID</span><input class="ce-search" type="search" placeholder="Find a community"></label>
        <div class="ce-community-list" aria-label="Community list"></div>
        <button class="ce-overview ce-secondary">All communities</button>
      </aside>
      <main class="ce-main">
        <div class="ce-canvas-toolbar"><div><strong class="ce-view-title">All communities</strong><span class="ce-representation"></span></div>
          <div class="ce-tools"><button class="ce-detail-toggle" aria-expanded="false" aria-controls="ce-inspector">${icon('info')}<span>Details</span></button>
          <div class="ce-options"><button class="ce-settings-toggle" aria-expanded="false" aria-controls="ce-settings">${icon('settings')}<span>Settings</span></button>
          <section class="ce-options-panel" id="ce-settings" aria-label="View settings" hidden>
            <div class="ce-settings-heading"><strong>View settings</strong><button class="ce-settings-close" aria-label="Close settings">Close</button></div>
            <fieldset class="ce-setting-group"><legend>Display</legend><div class="ce-modes" role="group" aria-label="View mode"><button data-mode="3d" aria-pressed="true">3D</button><button data-mode="2d" aria-pressed="false">2D</button></div></fieldset>
            <fieldset class="ce-setting-group"><legend>Playback</legend><label class="ce-setting-row ce-speed"><span>Speed</span><select aria-label="Playback speed"><option value="2000">0.5×</option><option value="1200" selected>1×</option><option value="700">2×</option></select></label><label class="ce-check"><span>Reduce motion</span><input class="ce-motion" type="checkbox"></label></fieldset>
            <fieldset class="ce-setting-group"><legend>Communities</legend><label class="ce-field"><span>Event</span><select class="ce-filter" aria-label="Filter by event"><option value="all">All events</option><option>stable</option><option>grow</option><option>shrink</option><option>merge</option><option>split</option><option>dissolve</option><option>unresolved</option></select></label><label class="ce-check ce-new-members"><span>New members only</span><input class="ce-changes" type="checkbox"></label></fieldset>
            <details class="ce-about"><summary>Data information</summary><p>Communities come from monthly reply networks. Position is a display aid.</p><p class="ce-contexts"></p><p class="ce-full-counts"></p><p>Forecasts are not loaded in this viewer.</p></details>
          </section></div></div>
        </div>
        <div class="ce-stage" tabindex="0" role="group" aria-label="Interactive graph. Use the community list for keyboard selection."><div class="ce-graph"></div><canvas class="ce-2d" hidden aria-label="2D graph projection"></canvas><div class="ce-fallback" role="status" hidden></div>
          <div class="ce-loading" role="status" hidden><span class="ce-spinner" aria-hidden="true"></span><strong>Opening community…</strong><button class="ce-cancel">Cancel</button></div><div class="ce-transition-progress" hidden></div><div class="ce-canvas-actions"><button class="ce-fit" aria-label="Fit graph to view" title="Fit graph to view">${icon('fit')}</button><button class="ce-reset" aria-label="Reset graph camera" title="Reset graph camera">${icon('reset')}</button></div>
          <div class="ce-canvas-caption"><span class="ce-scope"></span><span class="ce-absence"></span></div>
        </div>
        <div class="ce-timeline" aria-label="Monthly playback"><div class="ce-transport"><button class="ce-prev" aria-label="Previous month">${icon('back')}</button><button class="ce-play" aria-label="Play timeline">${icon('play')}<span>Play</span></button><button class="ce-next" aria-label="Next month">${icon('next')}</button></div>
          <div class="ce-track"><div class="ce-track-labels"><strong class="ce-month"></strong><span class="ce-range"></span></div><input class="ce-slider" type="range" min="0" value="0" step="1" aria-label="Observed month"><div class="ce-ticks"></div></div>
        </div><p class="ce-status" role="status" aria-live="polite"></p>
      </main>
      <aside class="ce-inspector" id="ce-inspector" aria-label="Community details" hidden><div class="ce-inspector-head"><strong>Community details</strong><button class="ce-detail-close" aria-label="Close community details">Close</button></div><div class="ce-detail"></div></aside>
    </div>`;
  parent.appendChild(root);
  const $ = selector => root.querySelector(selector);
  const state={root,$,payload:null,viewKey:null,index:0,mode:'3d',timer:null,graph:null,selected:null,
    setStateValue,cleanup:[],reduced:window.matchMedia('(prefers-reduced-motion: reduce)').matches,timings:[]};
  state.view2d={scale:1,x:0,y:0};
  $('.ce-motion').checked=state.reduced;
  $('.ce-speed select').innerHTML='<option value="slow">Slow</option><option value="normal" selected>Normal</option><option value="fast">Fast</option>';
  for(const [name,factor,glyph] of [['Zoom out',1/1.3,'minus'],['Zoom in',1.3,'plus']]){
    const button=document.createElement('button');button.className='ce-zoom';button.setAttribute('aria-label',name);button.title=name;button.innerHTML=icon(glyph);
    $('.ce-canvas-actions').prepend(button);button.onclick=()=>{state.view2d=zoomAt(state.view2d,factor);renderGraph(state);};
  }
  const anchor=document.createElement('button');anchor.className='ce-anchor';anchor.textContent='Return to selected month';anchor.hidden=true;
  $('.ce-stage').append(anchor);anchor.onclick=()=>{stop(state);setFrame(state,state.payload.months.indexOf(state.payload.selection.month));};
  const listen=(target,event,handler,options)=>{target.addEventListener(event,handler,options);state.cleanup.push(()=>target.removeEventListener(event,handler,options));};
  for(const cls of ['ce-evolution','ce-observation']){const note=document.createElement('p');note.className=cls;note.hidden=true;$('.ce-stage').append(note);}
  const edgeHint=document.createElement('p');edgeHint.className='ce-edge-hint';edgeHint.textContent='Hover a node to trace its connections';$('.ce-stage').append(edgeHint);
  const setSettings=(open,restore=true)=>{state.settingsOpen=open;$('.ce-options-panel').hidden=!open;$('.ce-settings-toggle').setAttribute('aria-expanded',String(open));if(open){if(state.detailsOpen)showDetails(false,false);$('.ce-settings-close').focus();}else if(restore)$('.ce-settings-toggle').focus();};
  const showDetails=(open,restore=true)=>{state.detailsOpen=open;$('.ce-inspector').hidden=!open;$('.ce-detail-toggle').setAttribute('aria-expanded',String(open));if(open){setSettings(false,false);$('.ce-detail-close').focus();}else if(restore)$('.ce-detail-toggle').focus();};
  listen($('.ce-detail-toggle'),'click',()=>showDetails(!state.detailsOpen));
  listen($('.ce-detail-close'),'click',()=>showDetails(false));
  listen($('.ce-settings-toggle'),'click',()=>setSettings(!state.settingsOpen));
  listen($('.ce-settings-close'),'click',()=>setSettings(false));
  listen(document,'pointerdown',e=>{if(state.settingsOpen&&!e.composedPath().includes($('.ce-options')))setSettings(false,false);});
  listen(root,'keydown',e=>{if(e.key==='Escape'){if(state.settingsOpen)setSettings(false);else if(state.detailsOpen)showDetails(false);}});
  listen($('.ce-cancel'),'click',()=>{state.pending=null;requestSelection(state,null);});
  const seek=delta=>setFrame(state,state.index+delta);
  listen($('.ce-prev'),'click',()=>seek(-1)); listen($('.ce-next'),'click',()=>seek(1));
  listen($('.ce-slider'),'input',e=>setFrame(state,Number(e.target.value)));
  listen($('.ce-play'),'click',()=>togglePlay(state));
  listen($('.ce-speed select'),'change',()=>{if(state.timer){stop(state);togglePlay(state);}});
  listen($('.ce-search'),'input',()=>renderList(state)); listen($('.ce-filter'),'change',()=>renderList(state));
  listen($('.ce-changes'),'change',()=>renderGraph(state));
  listen($('.ce-motion'),'change',e=>{state.reduced=e.target.checked;if(state.reduced){stop(state);cancelAnimationFrame(state.motionFrame);$('.ce-transition-progress').hidden=true;if(state.payload)renderGraph(state);}});
  for (const button of root.querySelectorAll('[data-mode]')) listen(button,'click',()=>{state.mode=button.dataset.mode;if(state.mode==='3d')state.compatibility=false;setSettings(false);renderGraph(state);});
  listen($('.ce-overview'),'click',()=>requestSelection(state,null));
  listen($('.ce-fit'),'click',()=>{if(state.mode==='3d'&&state.graph)state.graph.zoomToFit(0,40);else {state.view2d={scale:1,x:0,y:0};renderGraph(state);}});
  listen($('.ce-reset'),'click',()=>{const b=bounds(displayFrame(state.payload.frames[state.index]).nodes);if(state.graph)state.graph.cameraPosition({x:b.x,y:b.y,z:b.z+b.radius*3},{x:b.x,y:b.y,z:b.z},state.reduced?0:250);state.view2d={scale:1,x:0,y:0};renderGraph(state);});
  listen($('.ce-2d'),'wheel',e=>{e.preventDefault();const r=e.currentTarget.getBoundingClientRect();state.view2d=zoomAt(state.view2d,Math.exp(-e.deltaY*.0015),e.clientX-r.left-r.width/2,e.clientY-r.top-r.height/2);renderGraph(state);},{passive:false});
  let drag=null;
  listen($('.ce-2d'),'pointerdown',e=>{drag={x:e.clientX,y:e.clientY,moved:false};e.currentTarget.setPointerCapture(e.pointerId);});
  listen($('.ce-2d'),'pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>2)drag.moved=true;state.view2d.x+=dx;state.view2d.y+=dy;drag.x=e.clientX;drag.y=e.clientY;renderGraph(state);});
  listen($('.ce-2d'),'pointermove',e=>{if(drag)return;const r=e.currentTarget.getBoundingClientRect();const x=e.clientX-r.left,y=e.clientY-r.top;const nearest=[...(state.projectedPoints?.values()||[])].filter(p=>Math.hypot(p.x-x,p.y-y)<12).sort((a,b)=>Math.hypot(a.x-x,a.y-y)-Math.hypot(b.x-x,b.y-y))[0];focusEdges(state,nearest?.node.id??null);});
  listen($('.ce-stage'),'pointerleave',()=>focusEdges(state,null));
  listen($('.ce-2d'),'pointerup',()=>{state.ignoreCanvasClick=!!drag?.moved;drag=null;});
  listen($('.ce-2d'),'pointercancel',()=>{drag=null;});
  listen($('.ce-stage'),'keydown',e=>{if(['INPUT','SELECT','BUTTON','TEXTAREA'].includes(e.target.tagName))return;
    if(e.key==='ArrowRight'){e.preventDefault();seek(1);} if(e.key==='ArrowLeft'){e.preventDefault();seek(-1);}
    if(e.code==='Space'){e.preventDefault();togglePlay(state);}});
  let lastWidth=0,lastHeight=0;
  const resize=new ResizeObserver(()=>{
    const w=$('.ce-stage').clientWidth,h=$('.ce-stage').clientHeight;
    if(w!==lastWidth||h!==lastHeight){lastWidth=w;lastHeight=h;if(state.payload)renderGraph(state);}
  }); resize.observe($('.ce-stage'));
  state.cleanup.push(()=>resize.disconnect());
  const motion=window.matchMedia('(prefers-reduced-motion: reduce)');
  listen(motion,'change',e=>{state.reduced=e.matches;$('.ce-motion').checked=e.matches;if(e.matches){stop(state);cancelAnimationFrame(state.motionFrame);$('.ce-transition-progress').hidden=true;if(state.payload)renderGraph(state);}});
  return state;
}

function busy(s,on){
  s.$('.ce-loading').hidden=!on;s.root.setAttribute('aria-busy',String(on));
  for(const el of s.root.querySelectorAll('button,input,select')){
    if(el.classList.contains('ce-cancel'))continue;
    if(on){if(!('wasDisabled' in el.dataset))el.dataset.wasDisabled=String(el.disabled);el.disabled=true;}
    else if('wasDisabled' in el.dataset){el.disabled=el.dataset.wasDisabled==='true';delete el.dataset.wasDisabled;}
  }
  clearTimeout(s.pendingTimer);
  if(on)s.pendingTimer=setTimeout(()=>{s.$('.ce-loading strong').textContent='Still preparing. You can cancel.';},12000);
}

function requestSelection(s,cid){
  if(s.pending)return;
  stop(s);cancelAnimationFrame(s.motionFrame);
  s.detailsOpen=false;s.settingsOpen=false;s.$('.ce-inspector').hidden=true;s.$('.ce-options-panel').hidden=true;
  s.$('.ce-detail-toggle').setAttribute('aria-expanded','false');s.$('.ce-settings-toggle').setAttribute('aria-expanded','false');
  const frame=s.payload.frames[s.index],id=crypto.randomUUID();
  s.pending={id,started:performance.now()};busy(s,true);
  s.$('.ce-loading strong').textContent=cid?'Opening community…':'Opening overview…';
  s.setStateValue('selection',{bundle_id:s.payload.bundle_id,cohort_id:s.payload.cohort_id,month:frame.month,community_id:cid,request_id:id});
}

function stop(s){clearInterval(s.timer);s.timer=null;s.$('.ce-play').innerHTML=icon('play')+'<span>Play</span>';s.$('.ce-play').setAttribute('aria-label','Play timeline');}
function togglePlay(s){
  if(s.timer){stop(s);return;} if(s.reduced){s.$('.ce-status').textContent='Reduced motion is on. Use Previous and Next to inspect each month.';return;}
  if(s.index===s.payload.frames.length-1)setFrame(s,0);
  s.$('.ce-play').innerHTML=icon('pause')+'<span>Pause</span>';s.$('.ce-play').setAttribute('aria-label','Pause timeline');
  s.timer=setInterval(()=>{if(s.index<s.payload.frames.length-1)setFrame(s,s.index+1);else stop(s);},playbackTiming(s.$('.ce-speed select').value).interval);
}

function setFrame(s,index){
  const start=performance.now();
  if(index<0||index>=s.payload.frames.length)return;
  if(s.pending)return;
  const previous=displayFrame(s.payload.frames[s.index]);
  cancelAnimationFrame(s.motionFrame);
  s.index=index; const f=displayFrame(s.payload.frames[index]);
  s.edgeFocus=null;
  s.root.dataset.month=f.month;s.$('.ce-month').textContent=new Date(f.month+'-01T00:00:00Z').toLocaleDateString('en-US',{month:'long',year:'numeric',timeZone:'UTC'});
  s.$('.ce-slider').value=String(index);s.$('.ce-slider').setAttribute('aria-valuetext',f.month);
  s.$('.ce-prev').disabled=index===0;s.$('.ce-next').disabled=index===s.payload.frames.length-1;
  if(index===s.payload.frames.length-1)stop(s);
  s.$('.ce-full-counts').textContent=`Full snapshot: ${fmt(f.counts.nodes)} people, ${fmt(f.counts.edges)} reply edges, ${fmt(f.counts.communities)} communities and ${fmt(f.counts.isolates)} observed isolates.`;
  s.$('.ce-status').textContent=index===s.payload.frames.length-1?'End of this period':`Observed ${f.month} → ${s.payload.frames[index+1].month}`;
  s.$('.ce-contexts').textContent=s.payload.contexts.join(' / ');
  s.$('.ce-overview').hidden=!s.payload.selection;
  const currentIds=new Set(f.nodes.map(n=>n.id));
  const missing=s.payload.selection&&previous?previous.nodes.filter(n=>!currentIds.has(n.id)).length:0;
  s.$('.ce-absence').textContent=missing?`${fmt(missing)} previously shown people absent`:'';
  const candidates=s.payload.selection?f.communities.filter(c=>f.focus_groups.includes(c.id)):f.communities;
  // IDs are month-local. An inspector selection can only survive within its
  // full month/reference key; lineage candidates come from archived links.
  s.selected=candidates.find(c=>JSON.stringify(c.key)===JSON.stringify(s.selected?.key))||candidates[0]||null;
  renderList(s);renderDetail(s);
  s.$('.ce-evolution').hidden=!previous||previous.month===f.month;
  s.$('.ce-evolution').textContent=previous?`${previous.month} → ${f.month}   ${previous.nodes.length} → ${f.nodes.length} ${f.representation==='user_graph'?'people':'communities'}   ${previous.links.length} → ${f.links.length} connections`:'';
  if(!s.reduced&&previous&&previous.month!==f.month){
    const started=performance.now(),duration=playbackTiming(s.$('.ce-speed select').value).duration;
    s.root.dataset.transition='running';
    s.$('.ce-transition-progress').hidden=false;
    s.$('.ce-status').textContent=`${previous.month} → ${f.month}`;
    const tick=now=>{
      const t=Math.min(1,(now-started)/duration),ease=t*t*(3-2*t);
      renderGraph(s,interpolate(previous,f,ease));
      s.$('.ce-transition-progress').style.width=(t*100)+'%';
      if(t<1)s.motionFrame=requestAnimationFrame(tick);
      else{s.$('.ce-transition-progress').hidden=true;s.root.dataset.transition='done';s.root.dataset.transitionMs=(now-started).toFixed(1);renderGraph(s);}
    };
    s.motionFrame=requestAnimationFrame(tick);
  }else{s.$('.ce-transition-progress').hidden=true;s.root.dataset.transition='done';s.root.dataset.transitionMs='0';renderGraph(s);}
  s.timings.push(performance.now()-start);if(s.timings.length>100)s.timings.shift();
  s.root.dataset.lastFrameMs=s.timings[s.timings.length-1].toFixed(2);
  requestAnimationFrame(()=>requestAnimationFrame(()=>{
    if(s.index===index){s.root.dataset.lastPaintMs=(performance.now()-start).toFixed(2);s.root.dataset.paintedMonth=f.month;}
  }));
}

function renderList(s){
  const f=s.payload.frames[s.index],search=s.$('.ce-search').value.toLowerCase(),filter=s.$('.ce-filter').value;
  const list=f.communities.filter(c=>c.id.toLowerCase().includes(search)&&(filter==='all'||c.label===filter||c.status===filter));
  s.$('.ce-list-count').textContent=fmt(list.length);
  const box=s.$('.ce-community-list');box.replaceChildren();
  if(!list.length){const p=document.createElement('p');p.className='ce-muted';p.textContent='No communities match. Clear the search or filter.';box.append(p);}
  for(const item of list.slice(0,30)){
    const button=document.createElement('button');button.className='ce-community';button.setAttribute('aria-label',`Explore community ${item.id}`);
    if(item.id===s.selected?.id)button.classList.add('is-selected');
    const swatch=document.createElement('i');swatch.style.background=item.color;
    const text=document.createElement('span');const name=document.createElement('strong');name.textContent=item.id;const small=document.createElement('small');small.textContent=fmt(item.size)+' people';text.append(name,small);
    const badge=document.createElement('span');badge.className='ce-event';badge.textContent=item.label|| (item.status==='loaded_range_boundary'?'—':item.status);
    button.append(swatch,text,badge);button.onclick=()=>requestSelection(s,item.id);
    button.onfocus=()=>{if(f.representation==='community_aggregate')focusEdges(s,f.month+':'+item.id);};button.onblur=()=>focusEdges(s,null);box.append(button);
  }
}

function renderDetail(s){
  const el=s.$('.ce-detail'),c=s.selected,f=s.payload.frames[s.index];el.replaceChildren();
  const add=(tag,text,cls)=>{const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;el.append(e);return e;};
  if(!c){add('h2','Original member activity');const context=f.member_context;add('p',context?`${context.observed_members} of ${context.anchor_members} original members are observed in this snapshot. No successor community was accepted by the tracker. Displayed connections are actual replies between these members.`:'No accepted community or observed original members in this frame.','ce-muted');return;}
  add('h2','Community '+c.id);add('p',f.month+' / '+fmt(c.size)+' observed members','ce-detail-sub');
  add('span',c.label||c.status.replaceAll('_',' '),'ce-label');
  add('h3','What the tracker observed');add('p',c.reason.replaceAll('_',' '),'ce-explanation');
  if(c.comparison){const rows=[['Retained in accepted successors',c.comparison.retained_members],['Not in accepted successors',c.comparison.members_not_in_successors],['Still observed next month',c.comparison.old_members_still_observed],['Incoming successor members',c.comparison.incoming_members],['Internal edges retained',`${c.comparison.retained_internal_edges} / ${c.comparison.internal_edges}`]];
    const dl=document.createElement('dl');for(const [key,value] of rows){const dt=document.createElement('dt');dt.textContent=key;const dd=document.createElement('dd');dd.textContent=typeof value==='number'?fmt(value):value;dl.append(dt,dd);}el.append(dl);
  }
  add('h3','Accepted successors');
  if(!c.successors.length)add('p',c.status==='loaded_range_boundary'?'Outside the loaded range.':'No accepted tracking link. Inspect overlap evidence below.','ce-muted');
  for(const successor of c.successors){const p=add('p',`Community ${successor.id} / ${fmt(successor.size)} people`,'ce-successor');p.title=`${successor.month}, match score ${successor.score.toFixed(4)}`;}
  if(c.pairs.length){const details=document.createElement('details');const summary=document.createElement('summary');summary.textContent=`Overlap evidence (${c.pairs.length})`;details.append(summary);
    for(const pair of c.pairs.slice(0,12)){const p=document.createElement('p');p.className='ce-muted';p.textContent=`→ ${pair.target_community_id}: ${pair.shared_members} shared, inclusion ${pair.inclusion_forward.toFixed(3)} / ${pair.inclusion_backward.toFixed(3)}${pair.accepted?' / accepted':' / below link threshold'}`;details.append(p);}el.append(details);}
  const note=add('div','Tracker labels describe the observed network, not a social ground truth.','ce-insight');
  note.setAttribute('role','note');
  const download=add('button','Export current evidence','ce-secondary');
  download.onclick=()=>{
    const blob=new Blob([JSON.stringify({bundle_id:s.payload.bundle_id,cohort_id:s.payload.cohort_id,month:f.month,
      graph_reference:f.graph_reference,community:c,full_counts:f.counts,display_counts:f.shown,sampling:s.payload.sampling},null,2)],{type:'application/json'});
    const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=`evidence-${s.payload.cohort_id}-${f.month}-${c.id}.json`;a.click();URL.revokeObjectURL(url);
  };
}

function pickNode(s,node){const f=s.payload.frames[s.index];s.selected=f.communities.find(c=>c.id===node.community_id)||null;renderDetail(s);if(f.representation==='community_aggregate')requestSelection(s,node.community_id);}

function focusEdges(s,id){
  if(s.edgeFocus===id||!s.payload)return;s.edgeFocus=id;
  const frame=displayFrame(s.payload.frames[s.index]);
  const count=id==null?0:frame.links.filter(e=>incident(e,id)).length;
  s.$('.ce-edge-hint').textContent=id==null?'Hover a node to trace its connections':`${count} connected edges highlighted`;
  s.$('.ce-stage').dataset.edgeFocus=id??'';s.$('.ce-stage').dataset.highlightedEdges=String(count);
  if(s.mode==='2d')renderGraph(s);
  else if(s.graph)s.graph.linkColor(s.graph.linkColor()).linkWidth(s.graph.linkWidth());
}

function renderGraph(s,animated=null){
  const f=animated||displayFrame(s.payload.frames[s.index]);
  const measured=displayFrame(s.payload.frames[s.index]);
  s.edgeDensity=measured.links.length/Math.max(1,measured.nodes.length);
  s.edgeMaxWeight=Math.max(1,...measured.links.map(e=>e.weight||1));
  if(s.edgeFocus==null)s.$('.ce-edge-hint').textContent='Hover a node to trace its connections';
  let empty=s.$('.ce-empty');
  if(!empty){empty=document.createElement('p');empty.className='ce-empty';empty.setAttribute('role','status');s.$('.ce-stage').append(empty);}
  empty.hidden=f.nodes.length>0;
  empty.textContent=s.payload.selection?'No original members observed in this snapshot':'No communities in this month';
  s.$('.ce-anchor').hidden=!s.payload.selection||f.nodes.length>0;
  s.$('.ce-observation').hidden=!measured.context_only;
  s.$('.ce-observation').textContent=measured.context_only?`No accepted successor. ${measured.member_context.observed_members} of ${measured.member_context.anchor_members} original members observed.`:'';
  let nodes=f.nodes,links=f.links;
  if(s.$('.ce-changes').checked&&f.representation==='user_graph'&&!f.context_only){
    nodes=nodes.filter(n=>n.change==='new');const ids=new Set(nodes.map(n=>n.id));links=links.filter(e=>ids.has(e.source)&&ids.has(e.target));
  }
  s.$('.ce-view-title').textContent=f.representation==='user_graph'?'Community '+(s.payload.selection?.community_id||''):'All communities';
  s.$('.ce-representation').textContent=measured.context_only?'Original members observed elsewhere':f.representation==='user_graph'?'Each dot is a person':'Each dot is a community';
  const changeFilter=s.$('.ce-changes').checked&&measured.representation==='user_graph'&&!measured.context_only;
  const evidenceNodes=measured.nodes.filter(n=>!changeFilter||n.change==='new'),evidenceIds=new Set(evidenceNodes.map(n=>n.id));
  const evidenceEdges=measured.links.filter(e=>evidenceIds.has(e.source)&&evidenceIds.has(e.target));
  const partial=measured.sampled||changeFilter;
  s.$('.ce-scope').textContent=`${fmt(evidenceNodes.length)}${partial?' of '+fmt(measured.scope_counts.nodes):''} ${measured.representation==='user_graph'?'people':'communities'} / ${fmt(evidenceEdges.length)}${partial?' of '+fmt(measured.scope_counts.edges):''} connections${partial?' shown':''}`;
  s.$('.ce-stage').dataset.shownNodes=nodes.length;s.$('.ce-stage').dataset.shownEdges=links.length;
  s.$('.ce-new-members').hidden=f.representation!=='user_graph'||measured.context_only;
  for(const button of s.root.querySelectorAll('[data-mode]'))button.setAttribute('aria-pressed',String(button.dataset.mode===s.mode));
  s.$('.ce-graph').hidden=s.mode!=='3d';s.$('.ce-2d').hidden=s.mode!=='2d';
  s.$('.ce-fallback').hidden=!s.compatibility;
  for(const button of s.root.querySelectorAll('.ce-zoom'))button.hidden=s.mode!=='2d';
  if(s.mode==='2d'){if(s.graph)s.graph.pauseAnimation();draw2D(s,nodes,links);return;}
  try{
    if(!s.graph){
      s.graph=new ForceGraph3D(s.$('.ce-graph')).backgroundColor('#172b35').showNavInfo(false)
        .nodeId('id').nodeLabel(n=>escapeHtml(n.label+' / '+n.change)).nodeColor(n=>n._leaving?'#e78c8c':n._entering||n.change==='new'?'#ecc783':graphColor(n.color))
        .nodeVal(n=>(s.payload.frames[s.index].representation==='user_graph'?1:Math.max(2,Math.min(24,Math.log2(n.size+1)*2)))*Math.max(.001,n._scale??1)**3)
        .nodeOpacity(1).nodeResolution(16)
        .linkColor(e=>edgeStyle(e,s.edgeFocus,s.edgeDensity,s.edgeMaxWeight).color).linkOpacity(1)
        .linkWidth(e=>edgeStyle(e,s.edgeFocus,s.edgeDensity,s.edgeMaxWeight).width).nodeRelSize(4.5)
        .enableNodeDrag(false).cooldownTicks(0).onNodeClick(n=>pickNode(s,n)).onNodeHover(n=>focusEdges(s,n?.id??null))
        ;
      const canvas=s.$('.ce-graph canvas');if(canvas)canvas.addEventListener('webglcontextlost',event=>{event.preventDefault();fallback(s);});
    }
    s.graph.resumeAnimation();s.graph.width(s.$('.ce-stage').clientWidth).height(s.$('.ce-stage').clientHeight);
    const camera=s.graph.cameraPosition();
    s.graph.graphData({nodes:nodes.map(n=>({...n,x:n.position[0],y:n.position[1],z:n.position[2],fx:n.position[0],fy:n.position[1],fz:n.position[2]})),links:links.map(l=>({...l}))});
    // Set the initial camera after graphData: the graph's own initial framing
    // otherwise overwrites an earlier cameraPosition call for a small network.
    if(!s.cameraInitialized){s.graph.cameraPosition({x:0,y:0,z:500},{x:0,y:0,z:0},0);s.cameraInitialized=true;}
    if(s.needsFit&&nodes.length){const b=bounds(f.nodes);s.graph.cameraPosition({x:b.x,y:b.y,z:b.z+b.radius*3.0},{x:b.x,y:b.y,z:b.z},0);s.needsFit=false;}
    s.graph.nodeRelSize(f.representation==='user_graph'?userNodeSize(measured.nodes.length):4.5);
    s.graph.linkOpacity(1);
    s.$('.ce-stage').dataset.camera=JSON.stringify(s.graph.cameraPosition());
    const center=bounds(f.nodes);const screen=s.graph.graph2ScreenCoords(center.x,center.y,center.z);
    s.$('.ce-stage').dataset.projectedCenter=JSON.stringify(screen);
    s.$('.ce-stage').dataset.renderer='webgl';
    s.$('.ce-stage').dataset.nodeOpacity=String(s.graph.nodeOpacity());
    s.$('.ce-stage').dataset.nodeSize=String(s.graph.nodeRelSize());
  }catch(error){fallback(s);}
}

function fallback(s){
  s.compatibility=true;s.mode='2d';if(s.graph)s.graph.pauseAnimation();
  s.$('.ce-fallback').hidden=false;s.$('.ce-fallback').textContent='Compatibility mode: showing the same data in 2D. Use the community list to inspect groups.';
  s.$('.ce-graph').hidden=true;s.$('.ce-2d').hidden=false;
  const frame=displayFrame(s.payload.frames[s.index]);draw2D(s,frame.nodes,frame.links);
  for(const button of s.root.querySelectorAll('.ce-zoom'))button.hidden=false;
  for(const b of s.root.querySelectorAll('[data-mode]'))b.setAttribute('aria-pressed',String(b.dataset.mode==='2d'));
}

function draw2D(s,nodes,links){
  const canvas=s.$('.ce-2d'),width=s.$('.ce-stage').clientWidth,height=s.$('.ce-stage').clientHeight,dpr=window.devicePixelRatio||1;
  canvas.width=width*dpr;canvas.height=height*dpr;canvas.style.width=width+'px';canvas.style.height=height+'px';
  const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);ctx.fillStyle='#172b35';ctx.fillRect(0,0,width,height);
  const b=s.bounds||{x:0,y:0,radius:150};
  const points=new Map(nodes.map(n=>[n.id,{...project2D(n.position,b,width,height,s.view2d),node:n}]));
  s.projectedPoints=points;
  ctx.strokeStyle='#87aaa9';ctx.lineWidth=.6;ctx.globalAlpha=.55;
  for(const link of links){const a=points.get(link.source),b=points.get(link.target);if(a&&b){const style=edgeStyle(link,s.edgeFocus,s.edgeDensity,s.edgeMaxWeight);ctx.strokeStyle=style.color;ctx.globalAlpha=1;ctx.lineWidth=style.canvasWidth;ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();}}
  ctx.globalAlpha=1;for(const {x,y,node} of points.values()){const radius=(s.payload.frames[s.index].representation==='user_graph'?3:Math.min(15,4+Math.log2(node.size+1)))*Math.sqrt(s.view2d.scale);ctx.fillStyle=node._leaving?'#e78c8c':node._entering||node.change==='new'?'#ecc783':graphColor(node.color);ctx.beginPath();ctx.arc(x,y,radius*(node._scale??1),0,Math.PI*2);ctx.fill();}
  canvas.onclick=event=>{if(s.ignoreCanvasClick){s.ignoreCanvasClick=false;return;}const rect=canvas.getBoundingClientRect();const x=event.clientX-rect.left,y=event.clientY-rect.top;const item=[...points.values()].find(p=>Math.hypot(p.x-x,p.y-y)<16);if(item)pickNode(s,item.node);};
  s.$('.ce-stage').dataset.zoom2d=String(s.view2d.scale);
  s.$('.ce-stage').dataset.pan2d=JSON.stringify({x:s.view2d.x,y:s.view2d.y});
  s.$('.ce-stage').dataset.renderer='canvas2d';
}


export default function({parentElement,data,setStateValue}){
  let s=instances.get(parentElement);
  if(!s){s=create(parentElement,setStateValue);instances.set(parentElement,s);}s.setStateValue=setStateValue;
  const viewKey=data.bundle_id+':'+data.cohort_id+':'+JSON.stringify(data.selection);
  const changedScope=s.payload&&(data.bundle_id!==s.payload.bundle_id||data.cohort_id!==s.payload.cohort_id);
  if(changedScope){s.pending=null;busy(s,false);s.edgeFocus=null;s.$('.ce-search').value='';s.$('.ce-filter').value='all';s.$('.ce-changes').checked=false;}
  if(s.pending){
    if(data.response_request_id!==s.pending.id)return;
    s.root.dataset.selectionMs=(performance.now()-s.pending.started).toFixed(1);
    s.pending=null;busy(s,false);
  }
  if(s.viewKey!==viewKey){s.needsFit=true;s.view2d={scale:1,x:0,y:0};s.bounds=bounds(displayFrame(data.frames[Math.max(0,data.months.indexOf(data.initial_month))]).nodes);}
  if(s.viewKey!==viewKey){stop(s);s.payload=data;s.viewKey=viewKey;s.selected=null;s.$('.ce-slider').max=String(data.frames.length-1);s.$('.ce-range').textContent=data.months[0]+' — '+data.months.at(-1);s.$('.ce-ticks').replaceChildren();for(const month of data.months){const span=document.createElement('span');span.textContent=month.slice(5);s.$('.ce-ticks').append(span);}setFrame(s,Math.max(0,data.months.indexOf(data.initial_month)));}
  s.root.dataset.datasetKind=data.dataset_kind;
  s.root.dataset.serverMs=String(data.server_prepare_ms??'');s.root.dataset.cohort=data.cohort_id;
  if(data.dataset_kind==='synthetic')s.$('.ce-status').textContent='Synthetic demonstration';
  return ()=>{stop(s);clearTimeout(s.pendingTimer);cancelAnimationFrame(s.motionFrame);s.cleanup.forEach(fn=>fn());if(s.graph)s.graph._destructor();s.root.remove();instances.delete(parentElement);};
}
