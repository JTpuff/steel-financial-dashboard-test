import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
class Element {constructor(){this.children=[];this.value='';this.textContent='';this.listeners={};this.style={};this.className='';this.attributes={};}appendChild(x){this.children.push(x);return x;}replaceChildren(){this.children=[];this.textContent='';}addEventListener(k,v){this.listeners[k]=v;}setAttribute(k,v){this.attributes[k]=v;}}
const base={company:'0',period:'2024A',metric:'revenue',value:100,unit:'CNY',verification_status:'verified',reviewer:'reviewer',reviewed_at:'2025-01-01',source_document:'annual.pdf',source_url:'https://<scrubbed-url-domain>/annual.pdf',source_page:1};
async function run(facts){const nodes={'v4-trends':new Element(),'v4-company':new Element(),'v4-metric-select':new Element()};nodes['v4-metric-select'].value='revenue';const context={document:{getElementById:id=>nodes[id],createElement:()=>new Element()},fetch:async()=>({ok:true,json:async()=>facts}),console};vm.runInNewContext(fs.readFileSync('v4_trends.js','utf8'),context);await new Promise(r=>setTimeout(r,25));return nodes;}
const nodes=await run([base,{...base,period:'2025A',value:-50}]);
assert.match(nodes['v4-trends'].textContent,/Select one company/);
nodes['v4-company'].value='0';nodes['v4-company'].listeners.change();
assert.equal(nodes['v4-trends'].children[1].children.length,2);
assert.equal(nodes['v4-trends'].children[1].children[1].children[1].children[0].style.width,'50.00%');
assert.match(nodes['v4-trends'].children[1].children[1].children[2].textContent,/negative/);
const conflict=await run([base,{...base,value:110},{...base,value:120}]);conflict['v4-company'].value='0';conflict['v4-company'].listeners.change();assert.match(conflict['v4-trends'].textContent,/No verified annual trend/);
const mixed=await run([base,{...base,period:'2025A',unit:'USD'}]);mixed['v4-company'].value='0';mixed['v4-company'].listeners.change();assert.match(mixed['v4-trends'].textContent,/different units/);
console.log('V4 trend chart provenance, negative, conflict and unit tests passed');
