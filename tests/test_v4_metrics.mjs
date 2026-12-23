import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
class Element { constructor(){this.children=[];this.value='';this.textContent='';this.listeners={};} appendChild(x){this.children.push(x);return x;} replaceChildren(){this.children=[];this.textContent='';} addEventListener(k,v){this.listeners[k]=v;} }
const companies=Array.from({length:10},(_,i)=>({id:String(i),name:'Issuer '+i}));
const fact={company:'0',period:'2025A',metric:'revenue',value:123,unit:'CNY',verification_status:'verified',reviewer:'reviewer',reviewed_at:'2025-12-31',source_document:'report.pdf',source_url:'https://<scrubbed-url-domain>/report.pdf',source_page:1};
async function run(facts) {
  const nodes={'v4-metrics':new Element(),'v4-metric-select':new Element()};
  const context={document:{getElementById:id=>nodes[id],createElement:()=>new Element()},window:{location:{href:'https://<scrubbed-url-domain>'}},URL,console,fetch:async url=>({ok:true,json:async()=>url.includes('companies')?companies:facts})};
  vm.runInNewContext(fs.readFileSync('v4_metrics.js','utf8'),context);
  await new Promise(r=>setTimeout(r,25));
  return nodes;
}
const good=await run([fact,{...fact,company:'1',verification_status:'candidate'}]);
assert.equal(good['v4-metrics'].children.length,1);
assert.equal(good['v4-metrics'].children[0].children[1].children.length,1);
good['v4-metric-select'].value='net_income';good['v4-metric-select'].listeners.change();
assert.match(good['v4-metrics'].textContent,/No verified net income/);
const conflict=await run([fact,{...fact,value:124},{...fact,value:125}]);
assert.equal(conflict['v4-metrics'].children.length,0);
assert.match(conflict['v4-metrics'].textContent,/No verified revenue/);
console.log('V4 metric comparison and duplicate quarantine smoke passed');
