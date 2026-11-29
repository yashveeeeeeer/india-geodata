const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname,'..');
const data = JSON.parse(fs.readFileSync(path.join(root,'docs/_data/grouped_downloads.json'),'utf8'));
function picker(hash='') {
  const nodes={},events={};
  const element=()=>({value:'',hidden:true,textContent:'',children:[],events:{},dataset:{baseurl:'/india-geodata'},
    replaceChildren(){this.children=[];this.value='';},appendChild(child){this.children.push(child);if(this.children.length===1)this.value=child.value;},
    addEventListener(name,fn){this.events[name]=fn;},change(value){this.value=value;this.events.change();}});
  const document={getElementById(id){return nodes[id]||(nodes[id]=element());},createElement:element};
  document.getElementById('groupedData').textContent=JSON.stringify(data);
  const location={hash};
  vm.runInNewContext(fs.readFileSync(path.join(root,'docs/assets/js/grouped-downloads.js'),'utf8'),{
    document,location,URLSearchParams,window:{addEventListener(name,fn){events[name]=fn;}},
    history:{replaceState(a,b,value){location.hash=value;}}});
  return {nodes,location};
}
test('all layer, region, edition and format combinations resolve to the original file',()=>{
  const {nodes,location}=picker();
  for(const item of data) for(const file of item.files){
    nodes.groupedCollection.change(item.name);
    for(const field of ['Layer','Region','Edition','Format']) nodes['grouped'+field].change(file[field.toLowerCase()]);
    const expected=file.url.startsWith('/')?'/india-geodata'+file.url:file.url;
    assert.equal(nodes.groupedDownload.href,expected);
    assert.equal(nodes.groupedCoverage.textContent,file.note);
    assert.equal(picker(location.hash).nodes.groupedDownload.href,expected);
  }
});
test('roads default to existing roads, with layer-specific coverage; malformed links recover',()=>{
  const {nodes}=picker('#infra-rural-roads');
  assert.equal(nodes.groupedLayer.value,'Existing road network');
  assert.equal(nodes.groupedRegion.children.length,24);
  nodes.groupedLayer.change('Proposed roads');
  assert.equal(nodes.groupedRegion.children.length,29);
  assert.match(nodes.groupedCoverage.textContent,/29 states and union territories/);
  assert.equal(picker('#collection=missing&layer=missing').nodes.groupedHeading.textContent,'Districts');
});
