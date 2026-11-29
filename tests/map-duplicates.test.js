const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const source = fs.readFileSync(require('node:path').join(__dirname,'../docs/assets/js/maps.js'),'utf8');
const fn = source.slice(source.indexOf('  function applyRows('), source.indexOf('  function reportMatch('));
function app() {
  const features = [{id:'9',properties:{name:'Uttar Pradesh'}},{id:'10',properties:{name:'Bihar'}}];
  const compact = v => String(v).toLowerCase().replace(/[^a-z0-9]/g,'');
  const ctx = { current:{level:'states',features},region:{state:'India'},lastRows:null,valueColOverride:-1,
    d3:{max:(rows,f)=>Math.max(...rows.map(f))},toNumber:v=>v==null||v===''?NaN:Number(String(v).replace('%','')),
    isEmptyToken:v=>v==null||v==='',compact,HEADER_WORDS:/^(state|name|value|code)$/,
    matchName:name=>features.find(f=>compact(f.properties.name)===compact(name)||compact(name)==='up'&&f.id==='9'),
    buildIndex:()=>({byCode:Object.fromEntries(features.map(f=>[f.id,f]))}),digitsOnly:v=>/^\d+$/.test(v),
    valueHeaders:{},showPickers:()=>{},values:{states:{'9':99}},pendingFixes:[],assumed:[],lastMatchKind:'exact',
    suggestFeatures:()=>[],autoSuffix:false,ui:{suffix:{value:''}},setStatus:msg=>ctx.status=msg,
    reportMatch:()=>{},buildTable:()=>{},render:()=>{},save:()=>ctx.saves++ ,saves:0 };
  vm.createContext(ctx);vm.runInContext(fn,ctx);return ctx;
}
test('repeated names, aliases, codes and empty rows cannot overwrite an existing map', () => {
  for (const rows of [
    [['state','value'],['Uttar Pradesh',10],['Uttar Pradesh',20],['Bihar',5]],
    [['state','value'],['Uttar Pradesh',10],['UP',20]],
    [['state','code','value'],['Uttar Pradesh',9,10],['Other name',9,20]],
    [['state','value'],['Unknown',10],['Unknown',20]],
    [['state','value'],['Uttar Pradesh',10],['Uttar Pradesh','']]
  ]) {
    const ctx=app();ctx.applyRows(rows);
    assert.match(ctx.status,/Data not applied.*Repeated regions/);
    assert.deepEqual(ctx.values.states,{'9':99});assert.equal(ctx.saves,0);
  }
});
test('unique regions replace old values once and retain zeros', () => {
  const ctx=app();ctx.applyRows([['state','value'],['Uttar Pradesh',0],['Bihar',5]]);
  assert.equal(ctx.values.states['9'],0);assert.equal(ctx.values.states['10'],5);
  assert.equal(ctx.lastMatch.matched,2);assert.equal(ctx.saves,1);
});
