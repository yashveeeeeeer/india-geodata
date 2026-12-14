(() => {
  'use strict';
  const map = document.getElementById('storm-map');
  const season = document.getElementById('season');
  const storm = document.getElementById('storm');
  const info = document.getElementById('storm-info');
  const url = new URL('../../cyclones/tracks.json', document.currentScript.src);
  function add(tag, attrs, text) {
    const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    if (text) element.textContent = text;
    map.appendChild(element);
  }
  function line(text, tag = 'p') {
    const item = document.createElement(tag);
    item.textContent = text;
    info.appendChild(item);
  }
  const title = t => (t.name === 'UNNAMED' ? 'Unnamed' : t.name) + ' · ' + t.start;
  function show({ tracks, rings }) {
    const years = [...new Set(tracks.map(t => t.year))].sort((a,b) => b-a);
    for (const year of years) season.add(new Option(year, year));
    function visible() {
      return tracks.filter(t => !season.value || String(t.year) === season.value);
    }
    function populate() {
      storm.length = 1;
      for (const t of visible().reverse()) storm.add(new Option(title(t), t.id));
    }
    function render() {
      const list = visible();
      const chosen = list.find(t => t.id === storm.value);
      const coords = chosen ? chosen.path : list.flatMap(t => t.path);
      const lons = coords.map(p => p[0]);
      const left = Math.min(58, ...lons) - 2;
      const right = Math.max(102, ...lons) + 2;
      const scale = Math.min(12.8, 590 / ((right-left)*.94));
      const x = lon => 310 + (lon-(left+right)/2)*scale*.94;
      const y = lat => 250 + (19.5-lat)*scale;
      const path = positions => 'M' + positions.map(p => x(p[0]).toFixed(2) + ',' + y(p[1]).toFixed(2)).join('L');
      map.replaceChildren();
      for (let lat=0; lat<40; lat+=10) {
        add('line',{x1:0,x2:620,y1:y(lat),y2:y(lat),stroke:'#d9e8ee'});
        add('text',{x:8,y:y(lat)-5,fill:'#49657a','font-size':12},lat+'°N');
      }
      add('path',{d:rings.map(r => path(r)+'Z').join(''), fill:'#fffdf7',stroke:'#718d99','stroke-width':1});
      add('text',{x:x(78),y:y(24),fill:'#486676','font-size':14,'text-anchor':'middle'},'INDIA');
      for (const t of [...list.filter(a => a !== chosen), ...(chosen ? [chosen] : [])]) {
        const current = t === chosen;
        const color = current ? '#bf4212' : '#257399';
        const opacity = current ? 1 : chosen ? .13 : list.length > 30 ? .28 : .8;
        if (t.path.length > 1) add('path',{d:path(t.path),fill:'none',stroke:color,opacity,'stroke-width':current ? 3 : 1.4});
        if (current || t.path.length === 1) {
          add('circle',{cx:x(t.path[0][0]),cy:y(t.path[0][1]),r:current?5:3,fill:current?'#762e12':color,stroke:'white'});
        }
      }
      info.replaceChildren();
      const systems = list.length === 1 ? '1 system' : list.length+' systems';
      if (chosen) {
        line(chosen.name === 'UNNAMED' ? chosen.id : chosen.name,'strong');
        const dates = chosen.start === chosen.end ? chosen.start : chosen.start+' to '+chosen.end;
        line(dates+' (UTC)');
        line(chosen.peak ? 'Peak reported WMO wind of '+chosen.peak+' knots.' : 'No WMO wind value recorded.');
        if (chosen.inside === 1) line('1 recorded position inside the outline.');
        else if (chosen.inside) line(chosen.inside+' recorded positions inside the outline.');
        else line('Crosses between recorded positions only.');
        line(chosen.districts.length ? 'District intersections ('+chosen.districts.length+')' : 'No district intersection recorded.','strong');
        line(chosen.districts.join(', '));
      } else {
        line(systems,'strong');
        line(list.filter(t => t.inside).length+' with at least one position inside the outline.');
        line('Choose a storm to see recorded winds and district intersections.');
      }
      map.setAttribute('aria-label',chosen ? title(chosen)+' track' : 'Storm tracks for '+systems);
      info.scrollTop = 0;
    }
    season.onchange = () => { populate(); render(); };
    storm.onchange = render;
    populate();
    storm.value = '2019116N02090';
    render();
  }
  fetch(url).then(response => response.json()).then(show).catch(() => {
    info.textContent = 'Map unavailable. The downloadable files are listed below.';
  });
})();
