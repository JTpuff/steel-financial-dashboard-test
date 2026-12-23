import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
class Element { constructor(){this.children=[];this.value='';this.textContent='';this.listeners={};} appendChild(x){this.children.push(x);return x;} replaceChildren(){this.children=[];this.textContent='';} addEventListener(k,v){this.listeners[k]=v;} }
const companies=Array.from({length:10},(_,i)=>({id:String(i),name:'Issuer '+i}));
const fact={company:'0',period:'2025A',metric:'revenue',value:123,unit:'CNY',verification_status:'verified',reviewer:'reviewer',reviewed_at:'2025-12-31',source_document:'report.pdf',source_url:'https://<scrubbed-url-domain>/report.pdf',source_page:1};
async function run(facts) {
  const nodes={'v4-metrics':new Element(),'v4-metric-select':new Element(),'v4-company':new Element(),'v4-year':new Element()};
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
const filtered=await run([fact,{...fact,company:'1',value:456},{...fact,period:'2024A',value:789}]);
const body=()=>filtered['v4-metrics'].children[0]?.children[1];
assert.equal(body().children.length,3);
filtered['v4-company'].value='0';filtered['v4-company'].listeners.change();
assert.equal(body().children.length,2);
filtered['v4-year'].value='2025';filtered['v4-year'].listeners.change();
assert.equal(body().children.length,1);
assert.equal(body().children[0].children[2].textContent,'123');
filtered['v4-company'].value='1';filtered['v4-company'].listeners.change();
assert.match(filtered['v4-metrics'].textContent,/No verified revenue/);
filtered['v4-year'].value='';filtered['v4-year'].listeners.change();
assert.equal(body().children.length,1);
assert.equal(body().children[0].children[2].textContent,'456');
console.log('V4 metric comparison, filters and duplicate quarantine smoke passed');
