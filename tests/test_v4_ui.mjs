import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
class Element {
  constructor() { this.children = []; this.value = ''; this.textContent = ''; this.listeners = {}; }
  appendChild(child) { this.children.push(child); return child; }
  replaceChildren(...children) { this.children = children; }
  addEventListener(name, handler) { this.listeners[name] = handler; }
}
const issuers = Array.from({length: 10}, (_, i) => ({id: String(i), name: 'Synthetic issuer ' + i, ticker: String(i).padStart(6, '0'), market: 'SSE'}));
const valid = {company: '0', period: '2025A', metric: 'revenue', verification_status: 'verified', reviewer: 'synthetic', reviewed_at: '2025-12-31', source_document: 'synthetic.pdf', source_url: 'https://<scrubbed-url-domain>/synthetic.pdf', source_page: 1};
async function run(observations) {
  const nodes = Object.fromEntries(['v4-company', 'v4-year', 'v4-rows', 'v4-summary'].map(id => [id, new Element()]));
  const context = {document: {getElementById: id => nodes[id], createElement: () => new Element(), createDocumentFragment: () => new Element()}, console,
    fetch: async url => ({ok: true, json: async () => url.includes('target_companies') ? issuers : observations})};
  vm.runInNewContext(fs.readFileSync('v4.js', 'utf8'), context);
  await new Promise(resolve => setTimeout(resolve, 25));
  return nodes;
}
const nodes = await run([valid, {...valid}, {...valid, source_page: 0}, {...valid, source_url: ''}, {...valid, period: '2025Q4'}, {company: '1', period: '2025A', verification_status: 'candidate'}]);
assert.match(nodes['v4-summary'].textContent, /200 issuer-year slots; 1 with at least one/);
assert.equal(nodes['v4-rows'].children[0].children.length, 200);
assert.match(nodes['v4-rows'].children[0].children.at(-1).children[3].textContent, /Unavailable/);
const covered = nodes['v4-rows'].children[0].children.filter(row => row.children[3].textContent.includes('verified observation'));
assert.equal(covered.length, 1);
assert.equal(covered[0].children[3].textContent, '1 verified observation(s)');
nodes['v4-company'].value = '0';nodes['v4-company'].listeners.change();
assert.match(nodes['v4-summary'].textContent, /20 issuer-year slots; 1 with at least one/);
const conflict = await run([valid, {...valid, source_page: 2}, {...valid, source_page: 3}]);
assert.match(conflict['v4-summary'].textContent, /0 with at least one/);
assert.equal(conflict['v4-rows'].children[0].children[19].children[3].textContent, 'Unavailable');
const partial = await run([valid, {...valid, source_page: 2}, {...valid, metric: 'net_income'}]);
assert.match(partial['v4-summary'].textContent, /1 with at least one/);
assert.equal(partial['v4-rows'].children[0].children[19].children[3].textContent, '1 verified observation(s)');
console.log('V4 UI provenance, duplicate and conflict quarantine smoke passed');
