/* The wheel samples uniformly from the filtered database, then animates to that exact segment. */
import {state,$,$$,t,icon,escapeHTML,localized,originLabels,nameURL,shuffle,randomInt,write,toast,updateFavoriteUI} from './core.js';
const COLORS=['#e9eddf','#f6e4d7','#eee8f3','#e4edf2','#f5edda','#e8eddf','#f6e4d7','#eee8f3','#e4edf2','#f5edda','#e8eddf','#f6e4d7'];
const INITIAL=['amelia','oliver','nora','leo','isla','luca','aria','theo','maya','felix','clara','elio'];
let gender='all', filters=new Set(), segments=[], rotation=0, spinning=false, winner=null, initialized=false, exclusionRefreshPending=false;
function pool() { return state.names.filter(n=>(gender==='all'||n.gender===gender)&&[...filters].every(f=>n.categories.includes(f))&&!state.excluded.has(n.id)); }
function sample(names) { return names.length<=12 ? [...names] : shuffle(names).slice(0,12); }
function renderWheel() {
  const svg=$('#name-wheel'); if(!svg) return;
  const names=segments.length?segments:[]; const count=names.length || 8; const step=360/count; const radius=204; const center=220;
  let markup='<circle cx="220" cy="220" r="212" fill="#fff"/>';
  for(let i=0;i<count;i++) {
    const start=(i*step-90-step/2)*Math.PI/180, end=((i+1)*step-90-step/2)*Math.PI/180;
    const x1=center+radius*Math.cos(start), y1=center+radius*Math.sin(start), x2=center+radius*Math.cos(end), y2=center+radius*Math.sin(end);
    const name=names[i]; const angle=i*step; const flip=angle>90&&angle<270?180:0; const size=name?.name.length>11?10:name?.name.length>8?11:13;
    if(count===1) markup+=`<circle class="segment" cx="220" cy="220" r="204" fill="${COLORS[0]}"/>`;
    else markup+=`<path class="segment" data-segment="${i}" d="M220,220 L${x1.toFixed(3)},${y1.toFixed(3)} A204,204 0 ${step>180?1:0} 1 ${x2.toFixed(3)},${y2.toFixed(3)} Z" fill="${COLORS[i%COLORS.length]}"/>`;
    if(name) markup+=`<text data-segment-label="${i}" data-name-id="${name.id}" x="220" y="82" text-anchor="middle" dominant-baseline="middle" style="font-size:${size}px" transform="rotate(${angle} 220 220) rotate(${flip} 220 82)">${escapeHTML(name.name)}</text>`;
  }
  markup+='<circle cx="220" cy="220" r="204" fill="none" stroke="#fff" stroke-width="3"/>';
  svg.innerHTML=markup; svg.style.transform=`rotate(${rotation}deg)`;
  svg.dataset.segmentCount=String(names.length); svg.setAttribute('aria-label',t('wheel.aria'));
}
function updateControls() {
  $$('[data-gender]').forEach(button=>{const active=button.dataset.gender===gender; button.classList.toggle('active',active); button.setAttribute('aria-pressed',String(active)); button.disabled=spinning;});
  $$('[data-filter]').forEach(button=>{const active=filters.has(button.dataset.filter); button.classList.toggle('active',active); button.setAttribute('aria-pressed',String(active)); button.disabled=spinning;});
  $('#spin-wheel').disabled=spinning||pool().length===0;
  $('#spin-wheel span').textContent=t(spinning?'wheel.spinning':winner?'wheel.again':'wheel.spin');
  $('#reset-exclusions').hidden=state.excluded.size===0;
  if(!spinning) $('#wheel-status').textContent=pool().length? (winner?t('wheel.selected',{name:winner.name}):t('wheel.ready',{count:pool().length})) : t('wheel.none');
}
function refresh() { segments=sample(pool()); renderWheel(); updateControls(); }
function popularityHTML(name) {
  if(!name.popularity?.length) return '';
  return name.popularity.map(p=>`<span>${escapeHTML(t('popularity.rank',{rank:p.rank,country:t(`country.${p.country}`),year:p.year}))} <a class="text-link" href="${escapeHTML(p.source)}" target="_blank" rel="noopener noreferrer">${escapeHTML(p.sourceName)} ${icon('arrow-up-right')}</a>${p.note?`<small class="detail-note">${escapeHTML(localized(p.note))}</small>`:''}</span>`).join('<br>');
}
function renderResult() {
  const section=$('#wheel-result'); if(!section || !winner) return;
  const saved=state.favorites.has(winner.id), meaning=localized(winner.meaning), description=localized(winner.description), etymology=localized(winner.etymology), pronunciation=winner.pronunciation||'', origin=originLabels(winner), popularity=popularityHTML(winner);
  const info=[
    `<p><strong>${t('detail.gender')}:</strong> ${escapeHTML(t(`gender.${winner.gender}`))}</p>`,
    origin?`<p><strong>${t('detail.origin')}:</strong> ${escapeHTML(origin)}</p>`:'',
    pronunciation?`<p><strong>${t('detail.pronunciation')}:</strong> ${escapeHTML(pronunciation)}</p>`:'',
    popularity?`<p><strong>${t('detail.popularity')}:</strong> ${popularity}</p>`:'',
    description?`<p>${escapeHTML(description)}</p>`:'',
    etymology?`<p><strong>${t('detail.etymology')}:</strong> ${escapeHTML(etymology)}</p>`:'',
    winner.meaningNote?`<p>${escapeHTML(localized(winner.meaningNote))}</p>`:''
  ].join('');
  section.innerHTML=`<article class="result-card"><div class="result-intro"><p class="eyebrow">${icon('sparkles')}${t('result.eyebrow')}</p><h2>${escapeHTML(winner.name)}</h2>${pronunciation?`<p class="result-pronunciation"><strong>${t('detail.pronunciation')}:</strong> ${escapeHTML(pronunciation)}</p>`:''}${meaning?`<p class="result-meaning">“${escapeHTML(meaning)}”</p>`:''}</div><div class="result-details">${info}<div class="result-actions"><button type="button" class="button button-primary" data-favorite="${winner.id}" aria-pressed="${saved}">${icon('heart')}<span data-favorite-label>${t(saved?'favorites.remove':'favorites.add')}</span></button><button type="button" class="button button-secondary" id="result-spin">${icon('rotate')}${t('result.spinAgain')}</button><button type="button" class="button button-secondary" data-share="${winner.id}">${icon('share')}${t('share.name')}</button><button type="button" class="result-exclude" id="exclude-name">${t('result.exclude')}</button></div><a class="text-link" href="${nameURL(winner)}">${t('detail.view')}${icon('arrow-right')}</a></div></article>`;
  section.hidden=false; updateFavoriteUI();
  $('#result-spin').addEventListener('click',spin); $('#exclude-name').addEventListener('click',excludeWinner);
}
function excludeWinner() {
  if(!winner||spinning) return; const name=winner.name; state.excluded.add(winner.id); write('nameora.excluded',[...state.excluded]); winner=null; $('#wheel-result').hidden=true; toast(t('wheel.excluded',{name})); refresh();
}
function finish(selectedIndex) {
  spinning=false; rotation=((rotation%360)+360)%360; $('#name-wheel').style.transition='none'; $('#name-wheel').style.transform=`rotate(${rotation}deg)`;
  const selected=segments[selectedIndex], refreshPending=exclusionRefreshPending; exclusionRefreshPending=false;
  if(refreshPending&&state.excluded.has(selected.id)) { winner=null; $('#wheel-result').hidden=true; refresh(); return; }
  winner=selected; $('#name-wheel').dataset.selectedId=winner.id; $('#name-wheel').dataset.selectedIndex=String(selectedIndex); $('#name-wheel').dataset.rotation=String(rotation);
  updateControls(); renderResult();
  if(refreshPending) refresh();
  const section=$('#wheel-result'); if(section.getBoundingClientRect().top>innerHeight-120) section.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'nearest'});
}
function spin() {
  if(spinning) return; const available=pool(); if(!available.length) { toast(t('wheel.none')); return; }
  spinning=true; winner=null; $('#wheel-result').hidden=true; updateControls();
  // Uniform sampling without replacement; selecting a uniformly random slot makes every available name equally likely.
  segments=sample(available); const selectedIndex=randomInt(segments.length); const targetAngle=selectedIndex*(360/segments.length); renderWheel();
  const svg=$('#name-wheel'); const current=((rotation%360)+360)%360; const delta=(360-targetAngle-current+360)%360; const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches; const turns=reduced?0:5; const duration=reduced?120:4200;
  rotation+=turns*360+delta; svg.style.transition='none'; svg.style.transform=`rotate(${current}deg)`; void svg.getBoundingClientRect(); svg.style.transition=reduced?'none':`transform ${duration}ms cubic-bezier(.12,.72,.18,1)`; svg.style.transform=`rotate(${rotation}deg)`;
  $('#wheel-status').textContent=t('wheel.spinning'); setTimeout(()=>finish(selectedIndex),duration+80);
}
export function initWheel() {
  if(initialized||!$('#name-wheel')) return; initialized=true;
  segments=INITIAL.map(id=>state.names.find(n=>n.id===id)).filter(Boolean); if(segments.length!==12) segments=sample(pool()); renderWheel(); updateControls();
  $$('[data-gender]').forEach(button=>button.addEventListener('click',()=>{if(spinning)return; gender=button.dataset.gender; winner=null; $('#wheel-result').hidden=true; refresh();}));
  $$('[data-filter]').forEach(button=>button.addEventListener('click',()=>{if(spinning)return; const key=button.dataset.filter; if(filters.has(key)) filters.delete(key); else filters.add(key); winner=null; $('#wheel-result').hidden=true; refresh();}));
  $('#spin-wheel').addEventListener('click',spin);
  $('#reset-exclusions').addEventListener('click',()=>{state.excluded.clear(); write('nameora.excluded',[]); winner=null; $('#wheel-result').hidden=true; refresh(); toast(t('wheel.exclusionsReset'));});
  document.addEventListener('nameora:language',()=>{renderWheel(); updateControls(); if(winner) renderResult();});
  document.addEventListener('nameora:favorites',()=>{if(winner) updateFavoriteUI();});
  document.addEventListener('nameora:exclusions',()=>{if(spinning){exclusionRefreshPending=true;return;} winner=null; $('#wheel-result').hidden=true; refresh();});
}
