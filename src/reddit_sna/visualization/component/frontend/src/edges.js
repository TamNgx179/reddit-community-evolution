// Style only: all measured edges remain present. Density affects background
// contrast, while focus reveals incident links without changing graph geometry.
export const endpoint=value=>typeof value==='object'?value.id:value;
export const incident=(edge,id)=>endpoint(edge.source)===id||endpoint(edge.target)===id;
export const userNodeSize=count=>Math.max(.65,1.8*Math.sqrt(80/Math.max(80,count)));

export function edgeStyle(edge,focus,density,maxWeight){
  const strength=Math.sqrt(Math.min(1,Math.max(0,edge.weight||1)/Math.max(1,maxWeight)));
  const highlighted=focus!=null&&incident(edge,focus);
  const alpha=focus!=null?(highlighted?.95:.025):Math.max(.16,.42-Math.max(0,density-2)*.025)*(.5+.5*strength);
  const color=edge._leaving?'231,140,140':highlighted||edge._entering?'242,207,109':'168,200,204';
  return {color:`rgba(${color},${alpha*(edge._opacity??1)})`,
    width:highlighted?.45:focus!=null?0:.08+.24*strength,
    canvasWidth:highlighted?2.2:.45+.6*strength};
}
