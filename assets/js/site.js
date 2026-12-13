/* Nameora application entry point. */
import {initState,initializeHeader,loadTranslations,state,$,toast,t,write,prefix,updateFavoriteUI,applyTranslations} from './core.js';
import {initWheel} from './wheel.js';
import {initCatalogue} from './catalogue.js';
import {initDetail} from './detail.js';
import {initSeasonal} from './seasonal.js';
initState(); initializeHeader(); initSeasonal();
const namePage=!['about','privacy'].includes(document.body.dataset.page);
let translationsLoaded=false, initializationFinished=false, namesLoaded=false, namesLoading=false;
function showTranslationError(error) {
  console.error('Nameora translation error:',error);
  if($('#translation-load-error')) return;
  const panel=document.createElement('section'); panel.id='translation-load-error'; panel.className='empty-state'; panel.setAttribute('role','alert');
  const heading=document.createElement('h2'); heading.textContent='Language files could not be loaded.';
  const message=document.createElement('p'); message.textContent='The page is still available in its original language. Please try again.';
  const retry=document.createElement('button'); retry.type='button'; retry.className='button button-secondary'; retry.textContent='Try again';
  panel.append(heading,message,retry); $('#main')?.prepend(panel);
  retry.addEventListener('click',async()=>{
    retry.disabled=true;
    try {
      const result=await loadTranslations(state.lang);
      if(result.status==='stale') { retry.disabled=false; return; }
      panel.remove();
      if(result.fallback) toast(t('language.fallback'));
      if(namePage) await loadNames();
      else { updateFavoriteUI(); document.documentElement.dataset.ready='true'; }
    } catch(retryError) {
      console.error('Nameora translation retry failed:',retryError);
      retry.disabled=false;
    }
  });
}
function updateNameCounts() {
  const counts=state.names.reduce((result,name)=>{result[name.gender]=(result[name.gender]||0)+1;return result;},{});
  document.querySelectorAll('[data-name-count]').forEach(el=>{el.textContent=t('search.results',{count:counts[el.dataset.nameCount]||0});});
  const total=document.querySelector('.trust-item strong'); if(total) total.textContent=state.names.length;
}
document.addEventListener('nameora:language',()=>{
  translationsLoaded=true;
  updateNameCounts();
  $('#translation-load-error')?.remove();
  const dataError=$('#data-load-error');
  if(dataError) { dataError.querySelector('h2').textContent=t('error'); dataError.querySelector('button').textContent=t('retry'); }
  if(initializationFinished&&namePage&&!namesLoaded) loadNames();
});
document.addEventListener('nameora:language-error',event=>{
  if(!translationsLoaded) showTranslationError(event.detail);
});
try {
  const result=await loadTranslations(state.lang); translationsLoaded=result.status!=='stale';
  if(result.fallback) toast(t('language.fallback'));
} catch(e) { showTranslationError(e); }
initializationFinished=true;
$('#seasonal-toggle')?.setAttribute('aria-checked',String(state.seasonal));
$('#seasonal-toggle')?.addEventListener('click',()=>{
  state.seasonal=!state.seasonal; write('nameora.seasonal',state.seasonal);
  $('#seasonal-toggle').setAttribute('aria-checked',String(state.seasonal));
  toast(t(state.seasonal?'seasonal.on':'seasonal.off'));
  document.dispatchEvent(new CustomEvent('nameora:seasonal'));
});
async function loadNames() {
  if(namesLoading||namesLoaded) return;
  namesLoading=true;
  try {
    const response=await fetch(`${prefix}data/names/names.json`); if(!response.ok) throw new Error(`HTTP ${response.status}`);
    const names=await response.json(); if(!Array.isArray(names)||names.length<300) throw new Error('Invalid name database');
    state.names=names; updateNameCounts(); applyTranslations(); updateFavoriteUI();
    document.dispatchEvent(new CustomEvent('nameora:data'));
    if(document.body.dataset.page==='home') initWheel();
    initCatalogue();
    initDetail();
    $('#data-load-error')?.remove();
    namesLoaded=true;
    document.documentElement.dataset.ready='true';
  } catch(e) {
    console.error('Nameora data error:',e);
    $('#data-load-error')?.remove();
    const panel=document.createElement('section'); panel.id='data-load-error'; panel.className='empty-state'; panel.setAttribute('role','alert');
    const heading=document.createElement('h2'); heading.textContent=t('error');
    const retry=document.createElement('button'); retry.type='button'; retry.className='button button-secondary'; retry.textContent=t('retry');
    panel.append(heading,retry);
    const target=$('#home-names')||$('#catalogue-names');
    if(target) target.replaceChildren(panel); else $('#main')?.prepend(panel);
    retry.addEventListener('click',loadNames);
    $('#wheel-status') && ($('#wheel-status').textContent=t('error')); $('#spin-wheel') && ($('#spin-wheel').disabled=true);
    document.documentElement.dataset.ready='true';
  } finally { namesLoading=false; }
}
if(namePage&&translationsLoaded) await loadNames();
else if(!namePage&&translationsLoaded) { updateFavoriteUI(); document.documentElement.dataset.ready='true'; }
else document.documentElement.dataset.ready='true';
