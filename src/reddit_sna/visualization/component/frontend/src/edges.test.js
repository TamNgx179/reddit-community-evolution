import test from 'node:test';
import assert from 'node:assert/strict';
import {edgeStyle,incident,userNodeSize} from './edges.js';

test('incident focus accepts immutable IDs and renderer object endpoints',()=>{
  const edge={source:{id:'a'},target:{id:'b'},weight:4},before=JSON.stringify(edge);
  assert.equal(incident(edge,'a'),true);assert.equal(incident(edge,'c'),false);
  const active=edgeStyle(edge,'a',4,10),dim=edgeStyle(edge,'c',4,10);
  assert.ok(active.width>dim.width);assert.ok(active.canvasWidth>dim.canvasWidth);
  assert.match(active.color,/242,207,109/);assert.equal(JSON.stringify(edge),before);
});

test('density reduces clutter and weight stays visible without dropping edges',()=>{
  const light={source:'a',target:'b',weight:1},heavy={...light,weight:100};
  const a=edgeStyle(light,null,2,100),b=edgeStyle(heavy,null,2,100);
  assert.ok(b.width>a.width);assert.notEqual(edgeStyle(heavy,null,10,100).color,b.color);
  assert.equal(heavy.weight,100);assert.ok(edgeStyle(light,null,100,100).width>0);
});

test('dense member views keep spheres readable without hiding their edges',()=>{
  assert.equal(userNodeSize(20),1.8);assert.ok(userNodeSize(500)<userNodeSize(100));
  assert.ok(userNodeSize(500)>=.65);assert.equal(userNodeSize(0),1.8);
});
