import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

class Element {
  constructor() { this.children = []; this.value = ''; this.textContent = ''; this.listeners = {}; }
  appendChild(child) { this.children.push(child); return child; }
  replaceChildren(...children) { this.children = children; }
  addEventListener(name, handler) { this.listeners[name] = handler; }
}
const nodes = Object.fromEntries(['v4-company', 'v4-year', 'v4-rows', 'v4-summary'].map(id => [id, new Element()]));
const issuers = Array.from({length: 10}, (_, i) => ({id: String(i), name: 'Synthetic issuer ' + i, ticker: String(i).padStart(6, '0'), market: 'SSE'}));
const observations = [{company: '0', period: '2025A', verification_status: 'verified', reviewer: 'synthetic', reviewed_at: '2025-12-31', source_document: 'synthetic.pdf', source_page: 1}, {company: '1', period: '2025A', verification_status: 'candidate'}];
const context = {document: {getElementById: id => nodes[id], createElement: () => new Element(), createDocumentFragment: () => new Element()}, console,
  fetch: async url => ({ok: true, json: async () => url.includes('target_companies') ? issuers : observations})};
vm.runInNewContext(fs.readFileSync('v4.js', 'utf8'), context);
await new Promise(resolve => setTimeout(resolve, 25));
assert.match(nodes['v4-summary'].textContent, /200 issuer-year slots; 1 with at least one/);
assert.equal(nodes['v4-rows'].children[0].children.length, 200);
assert.match(nodes['v4-rows'].children[0].children.at(-1).children[3].textContent, /Unavailable/);
nodes['v4-company'].value = '0';
nodes['v4-company'].listeners.change();
assert.match(nodes['v4-summary'].textContent, /20 issuer-year slots; 1 with at least one/);
console.log('V4 UI synthetic coverage smoke passed');
