// Keep the actual Russian spelling and combining accent intact for copy and search.
window.markStress = function(scope) {
  const walk=document.createTreeWalker(scope,NodeFilter.SHOW_TEXT);
  const nodes=[];
  while(walk.nextNode()) {
    const n=walk.currentNode;
    if(/[а-яё]/iu.test(n.data) && !n.parentElement.closest('script,style,code,pre,select,.ru-word,[data-plain],.anchorjs-link'))nodes.push(n);
  }
  for(const n of nodes) {
    const f=document.createDocumentFragment();
    let end=0;
    for(const m of n.data.matchAll(/[а-яё\u0301]+/giu)){
      f.append(n.data.slice(end,m.index));
      const span=document.createElement('span');
      span.lang='ru';span.className='ru-word';
      const word=m[0], vowels=word.match(/[аеёиоуыэюя]/giu)||[];
      let at=word.search(/[ё]|[аеёиоуыэюя]\u0301/iu);
      if(at<0 && vowels.length===1 && ((word.length>2 && !/^(без|что|для|под|над|при)$/iu.test(word)) || scope.id==='tables' || n.parentElement.closest('.noun td')))at=word.search(/[аеёиоуыэюя]/iu);
      if(at>=0) {
        const size=word[at+1]==='\u0301'?2:1;
        const v=document.createElement('span');v.className='accent';v.textContent=word.slice(at,at+size);
        span.append(word.slice(0,at),v,word.slice(at+size));
      }else span.textContent=word;
      f.append(span);
      end=m.index+word.length;
    }
    f.append(n.data.slice(end));n.replaceWith(f);
  }
};
document.querySelectorAll('main').forEach(window.markStress);
document.querySelectorAll('main table').forEach(t=>{
  if(t.closest('#worktable'))return;
  const parent=t.parentNode, box=document.createElement('div');
  box.className='scroll-table';box.tabIndex=0;box.setAttribute('role','region');
  box.setAttribute('aria-label','Example table. Scroll horizontally if needed.');
  parent.insertBefore(box,t);box.append(t);
});
