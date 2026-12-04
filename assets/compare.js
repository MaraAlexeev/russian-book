(() => {
  const data = window.bookNouns, root = document.getElementById('worktable');
  const keys = Object.keys(data).sort((a,b)=>a.localeCompare(b,'ru'));
  const cases = ['Nominative','Genitive','Dative','Accusative','Instrumental','Prepositional'];
  const params = new URLSearchParams(location.search);
  const pick = (side, fallback) => keys.includes(params.get(side)) ? params.get(side) : fallback;
  const initial = [pick('left','рука'),pick('right','зима')];
  const esc = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
  root.innerHTML = '<div class="pair">'+initial.map((k,i)=>'<label>'+['First noun','Second noun'][i]+'<select>'+keys.map(id=>'<option value="'+id+'" '+(k===id?'selected':'')+'>'+data[id].forms[0]+' · '+esc(data[id].sg)+'</option>').join('')+'</select></label>').join('')+'</div><div class="switches"><button id="practice" aria-pressed="false">Hide accents</button><button id="again" hidden>Start over</button><span id="progress" role="status"></span></div><div id="tables"></div>';
  const selects = [...root.querySelectorAll('select')], practice=root.querySelector('#practice'), again=root.querySelector('#again');
  const revealed = new Set();
  let hidden = false;
  function word(v,id,label) {
    if (!hidden || id.endsWith('-0')) return '<span lang="ru">'+v+'</span>';
    const open = revealed.has(id);
    const shown = open?v:v.replaceAll('́','').replaceAll('ё','е');
    return '<button class="guess" data-cell="'+id+'" aria-label="'+esc(label)+' · '+shown+' · '+(open?'hide':'reveal')+'" aria-pressed="'+open+'"><span lang="ru" '+(open?'':'data-plain')+'>'+shown+'</span></button>';
  }
  function render(focus) {
    practice.textContent = hidden?'Show all accents':'Hide accents';
    practice.setAttribute('aria-pressed',String(hidden));
    again.hidden=!hidden;
    root.querySelector('#progress').textContent=hidden?revealed.size+' of 22 revealed. The dictionary forms stay visible.':'';
    const items=selects.map(s=>data[s.value]);
    const history=n=>'https://en.wiktionary.org/w/index.php?title='+encodeURIComponent(n)+'&action=history';
    const cards=items.map((d,i)=>{
      const n=d.forms[0].replaceAll('́','');
      const rows=cases.map((c,j)=>'<tr><th scope="row">'+c+'</th>'+[0,6].map(off=>'<td>'+word(d.forms[j+off],i+'-'+(j+off),d.sg+', '+c+(off?' plural':' singular'))+'</td>').join('')+'</tr>').join('');
      return '<section class="noun"><h2>'+esc(d.sg)+'</h2><table><caption class="visually-hidden">'+esc(d.sg)+' in all six cases</caption><thead><tr><th>Case</th><th>One</th><th>Several</th></tr></thead><tbody>'+rows+'</tbody></table><p><b>Plural meaning</b> · '+esc(d.pl)+'</p>'+(hidden?'':'<p>'+esc(d.note)+'</p>')+'<small><a href="https://en.wiktionary.org/wiki/'+encodeURIComponent(n)+'#Russian">Wiktionary</a> · <a href="'+history(n)+'">Contributors</a></small></section>';
    });
    root.querySelector('#tables').innerHTML=cards.join('');
    window.markStress?.(root.querySelector('#tables'));
    if(focus)root.querySelector('[data-cell="'+focus+'"]')?.focus({preventScroll:true});
  }
  selects.forEach(s=>s.onchange=()=>{
    revealed.clear();
    const u=new URL(location.href);
    ['left','right'].forEach((k,i)=>u.searchParams.set(k,selects[i].value));
    history.replaceState(null,'',u);
    render();
  });
  practice.onclick=()=>{hidden=!hidden;revealed.clear();render()};
  again.onclick=()=>{revealed.clear();render()};
  root.addEventListener('click',event=>{
    const id=event.target.closest('[data-cell]')?.dataset.cell;
    if(!id)return;
    if(revealed.has(id))revealed.delete(id);else revealed.add(id);
    render(id);
  });
  render();
})();
