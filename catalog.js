
const search=document.querySelector('#search'), available=document.querySelector('#available'), groups=[...document.querySelectorAll('.chapter-group')];
const originalOpen=new Map(groups.map(g=>[g,g.querySelector('details')?.open]));
function filter(){
 const q=search.value.trim().toLowerCase(), only=available.getAttribute('aria-pressed')==='true';
 let count=0;
 groups.forEach(g=>{
  const parent=g.querySelector('.group-link'), parentMatch=(!only||parent.dataset.ready==='true')&&parent.textContent.toLowerCase().includes(q);
  let childCount=0;
  g.querySelectorAll('.row').forEach(r=>{
   const match=(!only||r.dataset.ready==='true')&&r.textContent.toLowerCase().includes(q);
   r.hidden=!match;if(match)childCount++;
  });
  g.hidden=!(parentMatch||childCount);
  count+=childCount+(parentMatch?1:0);
  const details=g.querySelector('details');
  if(details)details.open=q||only?childCount>0:originalOpen.get(g);
 });
 document.querySelector('#empty').hidden=count>0;
 document.querySelector('#results').textContent=(q||only)?`${count} matching section${count===1?'':'s'}`:`251 section pages · 146 available · the rest have no explanation yet`;
}
search.addEventListener('input',filter);
available.addEventListener('click',()=>{available.setAttribute('aria-pressed',available.getAttribute('aria-pressed')!=='true');filter();});
document.querySelector('#reset').addEventListener('click',()=>{search.value='';available.setAttribute('aria-pressed','false');filter();search.focus();});
window.addEventListener('beforeprint',()=>document.querySelectorAll('details').forEach(d=>d.open=true));
window.addEventListener('afterprint',filter);
