// Display interpolation only. Snapshot keys, labels and measured positions
// remain immutable; month-local community IDs are never matched across months.
export function displayFrame(frame){
  const context=frame.member_context;
  return context?{...frame,nodes:context.nodes,links:context.links,scope_counts:context.scope_counts,
    sampled:context.sampled,context_only:true}:frame;
}

export function playbackTiming(speed){
  const duration=({'slow':2600,'normal':1800,'fast':1200})[speed]??1800;
  return {duration,interval:duration+1100};
}

export function blendColor(from,to,progress){
  const rgb=color=>[1,3,5].map(offset=>parseInt(color.slice(offset,offset+2),16));
  const a=rgb(from),b=rgb(to),t=Math.max(0,Math.min(1,progress));
  return '#'+a.map((value,i)=>Math.round(value+(b[i]-value)*t).toString(16).padStart(2,'0')).join('');
}

// Pan is measured in CSS pixels, with zoom anchored under the pointer.
export function zoomAt(view,factor,x=0,y=0){
  const scale=Math.max(.2,Math.min(8,view.scale*factor)),ratio=scale/view.scale;
  return {scale,x:x-(x-view.x)*ratio,y:y-(y-view.y)*ratio};
}

export function project2D(position,center,width,height,view){
  const unit=Math.min(width,height)/(center.radius*3.2)*view.scale;
  return {x:width/2+view.x+(position[0]-center.x)*unit,
    y:height/2+view.y+(position[1]-center.y)*unit};
}

export function bounds(nodes) {
  if(!nodes.length)return {x:0,y:0,z:0,radius:100};
  const low=[0,1,2].map(i=>Math.min(...nodes.map(n=>n.position[i])));
  const high=[0,1,2].map(i=>Math.max(...nodes.map(n=>n.position[i])));
  return {x:(low[0]+high[0])/2,y:(low[1]+high[1])/2,z:(low[2]+high[2])/2,
    radius:Math.max(28,...high.map((v,i)=>(v-low[i])/2))};
}

export function interpolate(previous,next,progress,maxNodes=500,maxEdges=2000){
  const t=Math.max(0,Math.min(1,progress)),old=new Map(previous.nodes.map(n=>[n.id,n]));
  const target=new Set(next.nodes.map(n=>n.id));
  const nodes=next.nodes.slice(0,maxNodes).map(n=>({...n,_scale:old.has(n.id)?1:t,_entering:!old.has(n.id),
    position:n.position.map((v,i)=>old.has(n.id)?old.get(n.id).position[i]+(v-old.get(n.id).position[i])*t:v)}));
  const room=Math.max(0,maxNodes-nodes.length);
  if(t<1)nodes.push(...previous.nodes.filter(n=>!target.has(n.id)).slice(0,room).map(n=>({...n,_scale:1-t,_leaving:true})));
  const ids=new Set(nodes.map(n=>n.id));
  const edgeKey=e=>[e.source,e.target].sort().join('|');
  const oldEdges=new Set(previous.links.map(edgeKey)),nextEdges=new Set(next.links.map(edgeKey));
  const links=next.links.filter(e=>ids.has(e.source)&&ids.has(e.target)).slice(0,maxEdges).map(e=>({...e,_entering:!oldEdges.has(edgeKey(e))}));
  if(t<1)links.push(...previous.links.filter(e=>!nextEdges.has(edgeKey(e))&&ids.has(e.source)&&ids.has(e.target)).slice(0,Math.max(0,maxEdges-links.length)).map(e=>({...e,_leaving:true,_opacity:1-t})));
  return {...next,nodes,links,_progress:t};
}

export function lineagePredecessors(previous,next){
  if(previous.representation!=='community_aggregate'||next.representation!=='community_aggregate')return new Map();
  const previousNodes=new Set(previous.nodes.map(node=>node.id));
  const nextNodes=new Set(next.nodes.map(node=>node.id));
  const predecessors=new Map();
  for(const community of previous.communities||[]){
    const source=previous.month+':'+community.id;
    if(!previousNodes.has(source))continue;
    for(const successor of community.successors||[]){
      if(successor.month&&successor.month!==next.month)continue;
      const target=next.month+':'+successor.id;
      if(!nextNodes.has(target))continue;
      if(!predecessors.has(target))predecessors.set(target,[]);
      predecessors.get(target).push(source);
    }
  }
  return predecessors;
}

export function lineageCommunityPredecessors(previous,next){
  const targets=new Set((next.communities||[]).map(community=>community.id));
  const predecessors=new Map();
  for(const community of previous.communities||[]){
    for(const successor of community.successors||[]){
      if(successor.month&&successor.month!==next.month||!targets.has(successor.id))continue;
      if(!predecessors.has(successor.id))predecessors.set(successor.id,[]);
      predecessors.get(successor.id).push(community.id);
    }
  }
  return predecessors;
}
