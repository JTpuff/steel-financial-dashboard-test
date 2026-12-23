import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
class Element { constructor(){this.children=[];this.value='';this.textContent='';this.listeners={};} appendChild(x){this.children.push(x);return x;} replaceChildren(){this.children=[];this.textContent='';} addEventListener(k,v){this.listeners[k]=v;} }
const nodes={'v4-metrics':new Element(),'v4-metric-select':new Element()};
const companies=Array.from({length:10},(_,i)=>({id:String(i),name:'Issuer '+i}));
const fact={company:'0',period:'2025A',metric:'revenue',value:123,unit:'CNY',verification_status:'verified',reviewer:'reviewer',reviewed_at:'2025-12-31',source_document:'report.pdf',source_url:'https://<scrubbed-url-domain>/report.pdf',source_page:1};
const context={document:{getElementById:id=>nodes[id],createElement:()=>new Element()},window:{location:{href:'https://<scrubbed-url-domain>'}},URL,console,fetch:async url=>({ok:true,json:async()=>url.includes('companies')?companies:[fact,{...fact,company:'1',verification_status:'candidate'}]})};
vm.runInNewContext(fs.readFileSync('v4_metrics.js','utf8'),context);
await new Promise(r=>setTimeout(r,25));
assert.equal(nodes['v4-metrics'].children.length,1);
assert.equal(nodes['v4-metrics'].children[0].children[1].children.length,1);
nodes['v4-metric-select'].value='net_income';nodes['v4-metric-select'].listeners.change();
assert.match(nodes['v4-metrics'].textContent,/No verified net income/);
console.log('V4 metric comparison synthetic smoke passed');
