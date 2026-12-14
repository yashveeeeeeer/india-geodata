const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname,'..');
const data = JSON.parse(fs.readFileSync(path.join(root,'docs/_data/grouped_downloads.json'),'utf8'));
function picker(name='admin-districts',hash='') {
  const nodes={},events={};
  const element=()=>({value:'',hidden:true,textContent:'',children:[],events:{},dataset:{baseurl:'/india-geodata'},
    replaceChildren(){this.children=[];this.value='';},appendChild(child){this.children.push(child);if(this.children.length===1)this.value=child.value;},
    addEventListener(name,fn){this.events[name]=fn;},change(value){this.value=value;this.events.change();}});
  const document={getElementById(id){return nodes[id]||(nodes[id]=element());},createElement:element};
  document.getElementById('groupedData').textContent=JSON.stringify(data.filter(item=>item.name===name));
  const location={hash};
  vm.runInNewContext(fs.readFileSync(path.join(root,'docs/assets/js/grouped-downloads.js'),'utf8'),{
    document,location,URLSearchParams,window:{addEventListener(name,fn){events[name]=fn;}},
    history:{replaceState(a,b,value){location.hash=value;}}});
  return {nodes,location};
}
test('all combinations stay within their dataset and preserve the original download and shared link',()=>{
  for(const item of data) for(const file of item.files){
    const {nodes,location}=picker(item.name);
    for(const field of ['Layer','Region','Edition','Format']) nodes['grouped'+field].change(file[field.toLowerCase()]);
    const expected=file.url.startsWith('/')?'/india-geodata'+file.url:file.url;
    assert.equal(nodes.groupedDownload.href,expected);
    assert.equal(nodes.groupedCoverage.textContent,file.note);
    assert.equal(picker(item.name,location.hash).nodes.groupedDownload.href,expected);
    assert.equal(nodes.groupedCollection,undefined);
  }
});
test('roads default to existing roads, with layer-specific coverage; malformed links recover',()=>{
  const {nodes}=picker('infra-rural-roads');
  assert.equal(nodes.groupedLayer.value,'Existing road network');
  assert.equal(nodes.groupedRegion.children.length,29);
  nodes.groupedRegion.change('Karnataka');
  assert.match(nodes.groupedDownload.href,/\/infra\/rural-roads-large\/Karnataka\.zip$/);
  nodes.groupedLayer.change('Proposed roads');
  assert.equal(nodes.groupedRegion.children.length,29);
  assert.match(nodes.groupedCoverage.textContent,/29 states and union territories/);
  assert.equal(picker('admin-districts','#collection=infra-rural-roads&layer=missing').nodes.groupedDownload.href,
    '/india-geodata/downloads/files/districts-census-2001.zip');
});

test('old download links redirect to the matching dataset and retain every saved choice',()=>{
  function redirect(hash) {
    const location={hash,replace(url){this.destination=url;}};
    vm.runInNewContext(fs.readFileSync(path.join(root,'docs/assets/js/download-redirect.js'),'utf8'),{
      document:{getElementById(){return {dataset:{baseurl:'/india-geodata'}};}},location,URLSearchParams});
    return location.destination;
  }
  const routes={'admin-districts':'districts','infra-rural-roads':'rural-roads','infra-pmgsy-roads':'pmgsy-roads'};
  for(const item of data) {
    assert.equal(redirect('#'+item.name),'/india-geodata/downloads/'+routes[item.name]+'/#'+item.name);
    for(const file of item.files) {
      const hash='#'+new URLSearchParams({collection:item.name,...Object.fromEntries(['layer','region','edition','format'].map(key=>[key,file[key]]))});
      const target=redirect(hash);
      assert.equal(target,'/india-geodata/downloads/'+routes[item.name]+'/'+hash);
      assert.equal(picker(item.name,hash).nodes.groupedDownload.href,file.url.startsWith('/')?'/india-geodata'+file.url:file.url);
    }
  }
  for(const hash of ['', '#unknown', '#__proto__']) assert.equal(redirect(hash),'/india-geodata/');
});
