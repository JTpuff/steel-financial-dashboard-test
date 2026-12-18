import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const source=fs.readFileSync(new URL('../app.js',import.meta.url),'utf8').replace(/start\(\)\.catch\([\s\S]*?\);\s*$/, '');
const sandbox={console,document:{querySelector:()=>({value:""})}};vm.createContext(sandbox);
vm.runInContext(source+`
DATA.companies=[{id:'a',name:'A',entity_scope:'Issuer Group',report_currency:'USD'},{id:'b',name:'B',entity_scope:'Other Group',report_currency:'CNY'}];
DATA.dashboard={records:[{company:'a',metric:'revenue',value:100,period:'2024A',currency:'USD',unit:'USD million',scope:'Issuer Group',reporting_basis:'GAAP',verification_status:'validated'},{company:'a',metric:'cost_of_sales',value:60,period:'2024A',currency:'USD',unit:'USD million',scope:'Issuer Group',reporting_basis:'GAAP',verification_status:'validated'}]};
DATA.model_reference={records:[{company:'a',metric:'ebitda',value:45,period:'2024A',currency:'USD',unit:'USD million',scope:'Issuer Group',reporting_basis:'model reference',verification_status:'model_reference_only'}]};
DATA.fx={cny_per_usd:null,cny_per_other:{}};
globalThis.check={gross:derive('a','gross_profit','2024A'),notModel:derive('a','ebitda','2024A'),missingNFD:derive('a','nfd','2024A'),price:convert(10,'HKD','USD')};
state.model=true;check.model=derive('a','ebitda','2024A');
`,sandbox);
assert.equal(sandbox.check.gross.value,40);
assert.equal(sandbox.check.notModel,null);
assert.equal(sandbox.check.missingNFD,null);
assert.equal(sandbox.check.price,null);
assert.equal(sandbox.check.model.value,45);
console.log('Frontend data derivation and missing-data smoke tests passed');
