(() => {
  let timer;
  window.addEventListener("pageshow",e=>{if(e.persisted)location.reload()});
  function bind(bar){
    const buttons=bar.querySelectorAll('button[aria-controls]');
    function display(active){
      clearTimeout(timer);
      for(const button of buttons){
        const open=button===active;
        button.setAttribute('aria-expanded',String(open));
        bar.querySelector('#'+button.getAttribute('aria-controls')).hidden=!open;
      }
    }
    for(const button of buttons){
      button.onclick=()=>display(button.getAttribute('aria-expanded')==='true'?null:button);
    }
    const bell=bar.querySelector('.cvbell');
    if(bell){
      const pop=bar.querySelector('#cv-notices');
      bell.onpointerenter=e=>{if(e.pointerType==='mouse')display(bell)};
      bell.onclick=e=>display(e.detail&&matchMedia('(hover:hover)').matches?bell:pop.hidden?bell:null);
      pop.onpointerenter=()=>clearTimeout(timer);
      pop.onfocusin=()=>clearTimeout(timer);
      bell.onpointerleave=pop.onpointerleave=e=>{
        if(e.pointerType==='mouse'&&!pop.hidden)timer=setTimeout(()=>{if(!pop.contains(document.activeElement))display(null)},300);
      };
    }
    document.addEventListener('pointerdown',e=>{if(!e.target.closest(".cvnotice,.cvprofile"))display(null)});
    document.addEventListener('focusin',e=>{if(!e.target.closest(".cvnotice,.cvprofile"))display(null)});
    document.addEventListener("keydown",e=>{
      if(e.key==='Escape'){
        bar.querySelector('[aria-expanded=true]')?.focus();
        display(null);
      }
    });
  }
  const bar=document.querySelector('.cvbar');
  if(!bar.hasAttribute('data-static'))return bind(bar);
  fetch('/cgi-bin/auth.cgi/api/site-bar',{cache:'no-store',credentials:'same-origin'}).then(async response=>{
    if(!response.ok)return;
    const template=document.createElement('template');
    template.innerHTML=await response.text();
    const header=template.content.querySelector('header.cvbar');
    if(header){bar.replaceWith(header);bind(header)}
  }).catch(()=>{});
})();
