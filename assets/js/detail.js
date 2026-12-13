/* Localized individual name details and related names. */
import {state,$,t,icon,escapeHTML,localized,originLabels,card,updateFavoriteUI} from './core.js';
let name=null,initialized=false;
function popularity() {
  if(!name.popularity?.length) return '';
  return name.popularity.map(p=>`${escapeHTML(t('popularity.rank',{rank:p.rank,country:t(`country.${p.country}`),year:p.year}))} <a class="text-link" href="${escapeHTML(p.source)}" target="_blank" rel="noopener noreferrer">${escapeHTML(p.sourceName)} ${icon('arrow-up-right')}</a>${p.note?`<small class="detail-note">${escapeHTML(localized(p.note))}</small>`:''}`).join('<br>');
}
function render() {
  if(!name) return;
  const meaning=localized(name.meaning), description=localized(name.description), etymology=localized(name.etymology), pronunciation=name.pronunciation||'', origin=originLabels(name), popularityContent=popularity();
  $('#detail-meaning').textContent=meaning?`“${meaning}”`:''; $('#detail-meaning').hidden=!meaning;
  $('#detail-description').textContent=description; $('#detail-description-section').hidden=!description;
  $('#detail-etymology').textContent=etymology; $('#detail-etymology-section').hidden=!etymology;
  $('#detail-gender').textContent=t(`gender.${name.gender}`);
  $('#detail-origin').textContent=origin; $('#detail-origin-fact').hidden=!origin;
  $('#detail-pronunciation-value').textContent=pronunciation; $('#detail-pronunciation-heading').hidden=!pronunciation;
  $('#detail-pronunciation-fact-value').textContent=pronunciation; $('#detail-pronunciation-fact').hidden=!pronunciation;
  $('#detail-pronunciation-note').hidden=!pronunciation||name.pronunciationLanguage!=='en';
  $('#detail-popularity').innerHTML=popularityContent; $('#detail-popularity-fact').hidden=!popularityContent;
  let note=$('#detail-meaning-note'); if(!note&&name.meaningNote) {note=document.createElement('p');note.id='detail-meaning-note';note.className='detail-note';$('#detail-meaning').after(note);}
  if(note) {note.textContent=name.meaningNote?localized(name.meaningNote):'';note.hidden=!name.meaningNote;}
  const related=state.names.filter(n=>n.id!==name.id).map(n=>({n,score:n.origin.filter(o=>name.origin.includes(o)).length*3+n.meaningCategories.filter(c=>name.meaningCategories.includes(c)).length+(n.gender===name.gender?2:0)})).sort((a,b)=>b.score-a.score||a.n.name.localeCompare(b.n.name,state.lang)).slice(0,4).map(x=>x.n);
  $('#related-names').innerHTML=related.map(n=>card(n)).join(''); updateFavoriteUI();
}
export function initDetail() {
  if(initialized||document.body.dataset.page!=='detail') return; initialized=true; name=state.names.find(n=>n.id===$('main')?.dataset.nameId); if(!name)return; render(); document.addEventListener('nameora:language',render);
}
