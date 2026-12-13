/* Calendar-based, optional seasonal touches. Decorations never intercept input. */
import {state,$,icon} from './core.js';
function easter(year) {
  const a=year%19,b=Math.floor(year/100),c=year%100,d=Math.floor(b/4),e=b%4,f=Math.floor((b+8)/25),g=Math.floor((b-f+1)/3),h=(19*a+b-d-g+15)%30,i=Math.floor(c/4),k=c%4,l=(32+2*e+2*i-h-k)%7,m=Math.floor((a+11*h+22*l)/451),month=Math.floor((h+l-7*m+114)/31),day=(h+l-7*m+114)%31+1;
  return new Date(year,month-1,day);
}
function currentSeason(date=new Date()) {
  const month=date.getMonth()+1,day=date.getDate();
  if((month===12&&day>=27)||(month===1&&day<=5)) return 'newyear';
  if(month===12&&day<=26) return 'christmas';
  if(month===2&&day>=7&&day<=14) return 'valentine';
  if(month===10&&day>=20) return 'halloween';
  const e=easter(date.getFullYear()),start=new Date(e); start.setDate(start.getDate()-14); const end=new Date(e); end.setDate(end.getDate()+2);
  if(date>=start&&date<=end) return 'easter';
  return null;
}
function render() {
  const target=$('#seasonal-decorations'); if(!target)return;
  const season=currentSeason(); if(!state.seasonal||!season) {target.innerHTML='';delete target.dataset.season;return;}
  const icons={christmas:['snowflake','sparkles','snowflake'],valentine:['heart','sparkles','heart'],easter:['flower','leaf','flower'],halloween:['pumpkin','leaf','sparkles'],newyear:['sparkles','star','sparkles']}[season];
  target.innerHTML=icons.map((name,i)=>icon(name,`seasonal-decoration s${i+1}`)).join(''); target.dataset.season=season;
}
export function initSeasonal() { render(); document.addEventListener('nameora:seasonal',render); }
