import test from 'node:test';
import assert from 'node:assert/strict';
import {bounds,interpolate,displayFrame,lineagePredecessors,lineageCommunityPredecessors,blendColor,playbackTiming,zoomAt,project2D} from './motion.js';

const node=(id,x)=>({id,position:[x,2,3]});
test('fit bounds center the current frame, including off-origin graphs',()=>{
  assert.deepEqual(bounds([node('a',100),node('b',200)]),{x:150,y:2,z:3,radius:50});
  assert.equal(bounds([]).radius,100);
});
test('interpolation reaches exact frozen target without mutating either input',()=>{
  const a={nodes:[node('keep',0),node('old',20)],links:[]};
  const b={nodes:[node('keep',10),node('new',40)],links:[]};
  const source=JSON.stringify([a,b]);
  const half=interpolate(a,b,.5);assert.equal(half.nodes[0].position[0],5);
  assert.equal(half.nodes.find(n=>n.id==='new')._scale,.5);
  const end=interpolate(a,b,2);assert.equal(end.nodes.length,2);
  assert.deepEqual(end.nodes.map(n=>n.position),b.nodes.map(n=>n.position));
  assert.equal(JSON.stringify([a,b]),source);
});
test('month-local IDs are not treated as persistent and budgets stay bounded',()=>{
  const a={nodes:[node('2016-01:c0',0)],links:[]};
  const b={nodes:[node('2016-02:c0',100)],links:[]};
  const v=interpolate(a,b,.25,1);assert.equal(v.nodes.length,1);assert.equal(v.nodes[0]._scale,.25);
  assert.equal(v.nodes[0].position[0],100);
  const large={nodes:Array.from({length:700},(_,i)=>node('n'+i,i)),links:[]};
  assert.equal(interpolate(a,large,.5).nodes.length,500);
});

test('aggregate successor mapping connects month-local IDs, including merges and splits',()=>{
  const previous={month:'2016-01',representation:'community_aggregate',
    nodes:[node('2016-01:c0',0),node('2016-01:c1',1)],communities:[
      {id:'c0',successors:[{id:'c2',month:'2016-02'},{id:'c3',month:'2016-02'}]},
      {id:'c1',successors:[{id:'c2',month:'2016-02'}]}
    ]};
  const next={month:'2016-02',representation:'community_aggregate',
    nodes:[node('2016-02:c2',2),node('2016-02:c3',3)]};
  const predecessors=lineagePredecessors(previous,next);
  assert.deepEqual(predecessors.get('2016-02:c2'),['2016-01:c0','2016-01:c1']);
  assert.deepEqual(predecessors.get('2016-02:c3'),['2016-01:c0']);
});

test('community lineage maps predecessor colors for selected graph members',()=>{
  const previous={month:'2016-01',communities:[
    {id:'c0',successors:[{id:'c2',month:'2016-02'},{id:'c3',month:'2016-02'}]},
    {id:'c1',successors:[{id:'c2',month:'2016-02'}]}
  ]};
  const next={month:'2016-02',communities:[{id:'c2'},{id:'c3'}]};
  const predecessors=lineageCommunityPredecessors(previous,next);
  assert.deepEqual(predecessors.get('c2'),['c0','c1']);
  assert.deepEqual(predecessors.get('c3'),['c0']);
});

test('event colors blend continuously between month endpoints',()=>{
  assert.equal(blendColor('#000000','#ffffff',0),'#000000');
  assert.equal(blendColor('#000000','#ffffff',0.5),'#808080');
  assert.equal(blendColor('#000000','#ffffff',1),'#ffffff');
});

test('member context is visibly separate and does not replace tracker evidence',()=>{
  const frame={nodes:[],links:[],scope_counts:{nodes:0},focus_groups:[],member_context:{nodes:[node('a',3)],links:[],scope_counts:{nodes:1},sampled:false}};
  const before=JSON.stringify(frame),shown=displayFrame(frame);
  assert.equal(shown.context_only,true);assert.equal(shown.nodes.length,1);
  assert.equal(frame.nodes.length,0);assert.equal(JSON.stringify(frame),before);
  assert.equal(displayFrame({nodes:[]}).context_only,undefined);
});

test('readable timing reserves a dwell and removed edges survive during the transition',()=>{
  const timing=playbackTiming('normal');assert.equal(timing.duration,1800);assert.ok(timing.interval>timing.duration+900);
  assert.ok(playbackTiming('slow').duration>timing.duration);
  const a={nodes:[node('a',0),node('b',10)],links:[{source:'a',target:'b'}]};
  const b={nodes:[node('a',0),node('b',10)],links:[]};
  assert.equal(interpolate(a,b,.5).links[0]._leaving,true);
  assert.equal(interpolate(a,b,1).links.length,0);
});

test('2D zoom is bounded and keeps the point under the pointer fixed',()=>{
  const center={x:0,y:0,radius:100},position=[20,10,0],view={scale:1,x:12,y:-9};
  const before=project2D(position,center,640,480,view);
  const zoomed=zoomAt(view,2,before.x-320,before.y-240);
  assert.deepEqual(project2D(position,center,640,480,zoomed),before);
  assert.equal(zoomAt(view,100).scale,8);assert.equal(zoomAt(view,.001).scale,.2);
  assert.deepEqual(view,{scale:1,x:12,y:-9});
});
