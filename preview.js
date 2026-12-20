(() => {
  const host=document.createElement('div');
  host.className='click-gui';
  host.style.cssText='display:block;width:100%;min-width:0;height:auto;max-height:none;min-height:0;padding:0;box-sizing:border-box;overflow:hidden';
  document.querySelector('#click-gui').after(host);
  const root=host.attachShadow({mode:'open'});
  root.innerHTML=`
<style>
*{box-sizing:border-box}
.frame{--ink:#fff2e5;--dim:#d5bba8;--line:#ffd7b729;--panel:#ffdec509;--accent:#ffba7d;display:grid;grid-template-columns:max(22%,165px) minmax(0,1fr);height:490px;color:var(--ink);font:500 14px/1.4 Inter,system-ui,sans-serif;text-align:left;background:#1a100b59}
.light{--ink:#362115;--dim:#78513b;--panel:#ffffff80;--line:#6b3a232b;--accent:#a9541e;background:#fff0df}
aside,main{min-width:0;display:flex;flex-direction:column;padding:16px;gap:10px}
aside{background:var(--panel);border-right:1px solid var(--line);padding:14px}
header,button,label,.row,.brand{display:flex;gap:10px;align-items:center}
header{height:40px;font-size:1.42em}
.brand{font-size:1.1em;font-weight:750;margin:4px 6px 14px}
img{filter:grayscale(1) sepia(1) saturate(2) hue-rotate(339deg)}
button,input,select{font:inherit;color:inherit;background:transparent;border:0;min-width:0}
button,select,input[type=checkbox]{cursor:pointer}
button{padding:10px;border-radius:10px;transition:background .18s}
button:hover:not(:disabled),button[aria-pressed=true]{background:var(--line)}
button:disabled{opacity:.48;cursor:default}
aside button:before{content:'';background:currentColor;width:7px;height:7px;border-radius:100%}
aside button[aria-pressed=true]{box-shadow:inset 3px 0 var(--accent);color:var(--accent)}
small{color:var(--dim);font-size:12px}
.profile,.row,.search,select,input[type=text]{padding:12px;border-radius:11px;background:var(--panel);border:1px solid var(--line)}
.profile{margin-top:auto}
main{padding:18px;overflow:hidden}
header button{margin-left:auto}
.row{justify-content:space-between;margin-bottom:8px;min-height:52px}
.row:hover{border-color:var(--accent)}
input[type=checkbox]{appearance:none;width:36px;height:21px;border-radius:20px;background:#99887972;padding:3px;transition:.2s}
input[type=checkbox]:before{display:block;content:'';width:15px;height:15px;background:white;border-radius:50%;transition:.22s}
input:checked{background:var(--accent);box-shadow:0 0 14px #eb8b404d}
input:checked:before{transform:translateX(15px)}
input[type=search]{width:100%}
select{padding:6px}option{color:#301909}
section{overflow:auto;scrollbar-color:var(--accent) transparent;padding-right:6px}
[hidden]{display:none!important}
:focus-visible{outline:2px solid var(--accent)}
@media(prefers-reduced-motion:no-preference){section{animation:appear .32s ease-out}@keyframes appear{from{opacity:0;transform:translateY(9px)}}}
@media(max-width:760px){.frame{display:flex;flex-direction:column;height:530px}aside{flex-direction:row;overflow:auto;padding:6px;flex-shrink:0;gap:0}.brand,.profile{display:none}main{padding:12px;flex:1}header{font-size:17px}.row{flex-wrap:wrap;padding:9px}aside button{font-size:12px}}
@media(prefers-reduced-motion:reduce){*,*:before{transition:none!important}}
</style>
<div class="frame"><aside>
<div class="brand"><img width="28" src="/clickgui_cat.png" alt="">CatVisuals</div>
<button aria-pressed="true">Visuals</button>
${['Effects','World','Cosmetics','Utilities'].map(n=>'<button disabled>'+n+'</button>').join('')}
<div class="profile">CatVisuals<br><small>Предпросмотр</small></div></aside>
<main><header><b>Visuals</b><small></small>
<button aria-label="Настройки" title="Настройки" aria-pressed="false"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M3 6h4m4 0h10M3 12h10m4 0h4M3 18h4m4 0h10"/><circle cx="9" cy="6" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="9" cy="18" r="2"/></svg></button></header>
<label class="search"><svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="8" cy="8" r="6"/><path d="M13 13l5 5"/></svg><input type="search" placeholder="Поиск" aria-label="Поиск"></label>
<section id="modules"></section>
<section hidden id="settings">
<h3>Оформление</h3>
<label class="row">Режим<select id="theme"><option>Тёмный</option><option>Светлый</option></select></label>
<label class="row">Масштаб<select id="scale"><option>2x</option><option selected>3x</option><option>4x</option></select></label>
<label class="row">Звуки<input id="sound" type="checkbox"></label>
<label class="row">Открыть Click GUI<input type="text" size="10" readonly value="ShiftRight" title="Нажми клавишу"></label>
<h3>Конфиги</h3><div class="row"><input type="text" placeholder="Название конфига" maxlength="24" size="15"><button>Создать</button></div>
<small role="status">Только в этом предпросмотре</small><div id="configs"></div>
</section></main></div>`;
  const $=s=>root.querySelector(s);
  const modules=$('#modules'), settings=$('#settings');
  for(const name of ['Animations','Aspect Ratio','Block Overlay','Custom Hand','ItemPhysics','Scope Overlay']){
    const label=document.createElement('label');
    label.className='row';
    label.textContent=name;
    const toggle=document.createElement('input');
    toggle.type='checkbox';
    toggle.checked=!['Aspect Ratio','Scope Overlay'].includes(name);
    label.append(toggle);
    modules.append(label);
  }
  function filter(){
    let count=0;
    for(const row of modules.children){
      row.hidden=!row.textContent.toLowerCase().includes($('.search input').value.trim().toLowerCase());
      if(!row.hidden) count++;
    }
    $('header small').textContent=count?count+' modules':'Нет совпадений';
  }
  filter();
  $('.search input').oninput=filter;
  function show(open){
    modules.hidden=$('.search').hidden=$('header small').hidden=open;
    settings.hidden=!open;
    $('header b').textContent=open?'Настройки':'Visuals';
    $('header button').setAttribute('aria-pressed',String(open));
    $('aside button').setAttribute('aria-pressed',String(!open));
  }
  $('header button').onclick=()=>show(settings.hidden);
  $('aside button').onclick=()=>show(false);
  $('#theme').onchange=()=>$('.frame').classList.toggle('light',$('#theme').selectedIndex===1);
  $('#scale').onchange=()=>$('.frame').style.fontSize=[12,14,16][$('#scale').selectedIndex]+'px';
  const key=$('[readonly]');
  key.onkeydown=e=>{
    if(e.key==='Tab')return;
    e.preventDefault();
    if(e.key!=='Escape')key.value=e.code;
    key.blur();
  };
  root.addEventListener('keydown',e=>{
    if(e.target.matches('input,select')||e.repeat)return;
    if(e.code===key.value||e.key==='Escape')show(e.key!=='Escape'&&settings.hidden);
  });
  let audio;
  root.addEventListener('change',e=>{
    if(!$('#sound').checked||!window.AudioContext)return;
    audio??=new AudioContext();
    const tone=audio.createOscillator(),gain=audio.createGain();
    tone.frequency.value=e.target.checked?640:440;
    gain.gain.value=.035;
    gain.gain.exponentialRampToValueAtTime(.0001,audio.currentTime+.07);
    tone.connect(gain).connect(audio.destination);tone.start();tone.stop(audio.currentTime+.08);
  });
  const fields=[...root.querySelectorAll('input[type=checkbox],select,[readonly]')];
  const names=new Set();
  $('#settings button').onclick=()=>{
    const input=$('[maxlength]'),name=input.value.trim();
    if(!name||names.has(name)){$('[role=status]').textContent='Укажи новое имя';return}
    names.add(name);
    const row=document.createElement('div');
    row.className='row';row.style.overflowWrap='anywhere';row.textContent=name;
    let data;
    const save=()=>{data=fields.map(f=>f.type==='checkbox'?f.checked:f.value)};
    save();
    for(const title of ['Save','Load']){
      const button=document.createElement('button');button.textContent=title;
      button.onclick=()=>{
        if(title==='Save')save();
        else{
          fields.forEach((f,i)=>f[f.type==='checkbox'?'checked':'value']=data[i]);
          $('#theme').onchange();$('#scale').onchange();
        }
        $('[role=status]').textContent=title==='Save'?'Сохранено в демо':'Загружено в демо';
      };
      row.append(button);
    }
    $('#configs').prepend(row);input.value='';$('[role=status]').textContent='Создано до обновления страницы';
  };
})();
