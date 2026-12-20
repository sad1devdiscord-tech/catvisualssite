(() => {
  const host=document.createElement('div');
  host.style.cssText='container-type:inline-size;width:100%;min-width:0;position:relative';
  document.querySelector('#click-gui').after(host);
  const root=host.attachShadow({mode:'open'});
  const font=new FontFace('CVPreview','url(/cvui/ui.ttf)');
  document.fonts.add(font);
  font.load().catch(()=>{});
  const palettes=[
    ['Glacier',3235485,596017,8243199,12244727],['Lagoon',1798508,337445,5894610,11068638],
    ['Iris',6901923,1773877,12821503,14141686],['Rose',9192041,3346727,16752060,16106709],
    ['Ember',9920824,2561551,16760179,16242619],['Carbon',5398641,1316896,14017791,12963290]
  ];
  const hex=n=>'#'+n.toString(16).padStart(6,'0');
  root.innerHTML=`
<style>
*{box-sizing:border-box}
[hidden]{display:none!important}
.frame{font:400 max(1.254705cqw,12px)/1 CVPreview,system-ui,sans-serif;--ink:#f4f6ff;--pane:color-mix(in srgb,var(--body) 24%,var(--deep) 76%);--edge:color-mix(in srgb,var(--accent) 26%,transparent);--wash:color-mix(in srgb,var(--accent) 14%,transparent);color:var(--ink);display:grid;grid-template-columns:min(11.6em,25.4%) 1fr;height:35em;text-align:left;background:linear-gradient(155deg,color-mix(in srgb,var(--pane) 94%,transparent),color-mix(in srgb,var(--deep) 92%,transparent));border-radius:1.5em;box-shadow:inset 0 0 0 1px var(--edge),inset 0 2px 2px #ffffff38,0 1em 2em #07051255;backdrop-filter:blur(20px);overflow:hidden;position:relative}
.frame:after{content:'';position:absolute;inset:auto 1.5em .1em;height:.1em;background:var(--accent);opacity:.55}
.frame.light{--ink:#17243a;--pane:#eef6ff;--muted:#40526a!important;background:linear-gradient(145deg,#edf7ffeb,#c9ddf9ee)}
button,input,select{font:inherit;color:inherit;border:0;background:none;min-width:0;padding:0}
button,select,input[type=checkbox]{cursor:pointer}
button{border-radius:.6em;transition:background .18s}
button:hover:enabled,button[aria-pressed=true]{background:var(--edge)}
button:disabled{cursor:default;color:var(--muted)}
aside,main{min-width:0;min-height:0;position:relative}
aside{border-right:1px solid var(--edge);padding:3.9em .8em 0;display:flex;flex-direction:column;gap:.3em}
.brand{position:absolute;top:.7em;left:.6em;display:flex;align-items:center;gap:.8em;height:1.6em;white-space:nowrap}
.brand img{width:1.2em;margin-left:-.4em}
#close{background:#fc678c26;width:2em;height:2em;font-size:.8em;color:#ffadbe}
#close:hover{background:#fc678c72}
nav{display:grid;gap:.3em}
nav button{display:flex;align-items:center;gap:.67em;padding-left:1em;font-size:.9em;height:3.111em;position:relative;border-radius:.89em}
nav button:before{content:'';background:currentColor;width:.666em;height:.666em;border-radius:50%}
nav button[aria-pressed=true]{background:var(--wash);box-shadow:inset 0 0 0 .11em var(--edge)}
nav button[aria-pressed=true]:before,nav button[aria-pressed=true]:after{background:var(--accent)}
nav button[aria-pressed=true]:after{content:'';position:absolute;left:.22em;width:.22em;height:1.78em;border-radius:1em}
.profile{position:absolute;bottom:.8em;left:.8em;right:.8em;height:3.6em;padding:.7em .8em;background:var(--wash);border-radius:.6em}
small{font-size:.8em;color:var(--muted)}
.profile small{font-size:.75em;display:block;margin-top:.5em}
main{padding:0 .9em .8em;display:flex;flex-direction:column}
header{height:3.1em;display:flex;align-items:center;gap:.9em;flex:none}
b{font-size:1.1em;font-weight:400}
#gear{position:absolute;right:.8em;top:.7em;width:2.2em;height:2.1em;background:var(--wash);display:grid;place-items:center}
#gear img{width:1.2em;filter:brightness(0) invert(1)}
.light #gear img{filter:brightness(.2)}
#gear:hover,#gear[aria-pressed=true]{background:var(--edge)}
.search,.row{display:flex;align-items:center;gap:.7em;background:linear-gradient(165deg,#ffffff0e,#0001),var(--wash);border-radius:.65em;box-shadow:inset 0 0 0 1px #ffffff14,inset 0 1px #ffffff16;padding:0 .8em}
.search{height:2.1em;margin-bottom:.6em;flex:none;background:#0002}
.search svg{width:1em}
input::placeholder{color:var(--muted)}
input[type=search]{width:100%;font-size:.9em}
section{overflow:auto;scrollbar-width:thin;scrollbar-color:var(--accent) transparent}
#modules{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.6em .9em}
.row{height:2.85em;padding-right:.9em;cursor:pointer}
.row span{margin-right:auto;font-size:.95em}
.row:hover{background:var(--edge)}
.row i{font-style:normal;color:var(--muted);letter-spacing:.1em;font-size:.85em}
input[type=checkbox]{appearance:none;width:2.5em;height:1.3em;background:#8795a84f;padding:.15em;margin:0;border-radius:1em;transition:.2s}
input[type=checkbox]:before{display:block;content:'';width:1em;height:1em;background:#f5f8ff;border-radius:50%;transition:.22s}
input:checked{background:var(--accent)}
input:checked:before{transform:translateX(1.2em)}
#settings{padding:.8em .2em 0}
.tabs,.tools,.setting{display:flex;align-items:center;gap:.5em}
.tabs{margin-bottom:.9em}
.tabs button,.tools button,.setting button,.tools input,.setting input{background:var(--wash);font-size:.8em;height:2.5em;padding:0 .8em}
.tabs button{width:10.25em;height:2.625em}
.tabs button+button{width:8.25em}
button[aria-pressed=true]{box-shadow:inset 0 0 0 1px var(--accent)}
.colors{display:grid;grid-template-columns:repeat(3,1fr);gap:.5em;margin-bottom:.8em}
.colors button{height:3.25em;font-size:.8em;display:flex;align-items:center;gap:.65em;padding:0 .9em;color:#f6fbff;background:linear-gradient(130deg,var(--sample),#10192c);border-radius:.875em;box-shadow:inset 0 0 0 1px var(--chip)}
.colors button[aria-pressed=true]{box-shadow:inset 0 0 0 .15em var(--chip)}
.colors button:before{content:'';border-radius:50%;width:1em;height:1em;background:#162138;box-shadow:inset 0 0 0 .25em var(--chip)}
.setting{min-height:2.3em;flex-wrap:wrap}
.setting span,.tools span{margin-right:auto;font-size:.85em}
.tools{flex-wrap:wrap;margin-bottom:.8em}
.tools input{flex:1;border-radius:.5em}
#reopen{padding:1em 2em;background:#452c20;color:#fff4ea}
:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
@container(max-width:550px){
.frame{display:flex;flex-direction:column;height:39em}
aside{padding:0 .6em;border:0;margin-top:3.3em}
.brand{top:-2.6em}
nav{display:flex;overflow:auto;scrollbar-width:none}
nav button{padding:0 .85em;flex:none}
.profile{display:none}
main{position:static;flex:1}
#modules{grid-template-columns:1fr}
.colors{grid-template-columns:repeat(2,1fr)}
.setting{margin-top:.65em}.setting span{width:100%}
}
@media(prefers-reduced-motion:no-preference){.frame,section,.row,#appearance,#files{animation:enter .32s cubic-bezier(.2,.8,.2,1) backwards}@keyframes enter{from{opacity:0;transform:translateY(2.4em)}}}
@media(prefers-reduced-motion:reduce){*,*:before{transition:none!important}}
</style>
<button id="reopen" hidden>Открыть Click GUI</button>
<div class="frame"><aside>
<div class="brand"><button id="close" aria-label="Закрыть">x</button>Cat Visuals<img src="/clickgui_cat.png" alt=""></div>
<nav><button aria-pressed="true">Visuals</button>
${['Effects','World','Cosmetics','Utilities'].map(n=>'<button disabled>'+n+'</button>').join('')}</nav>
<div class="profile">Tester<small>Cat Visuals</small></div></aside>
<main><header><b>Visuals</b><small></small></header>
<button id="gear" aria-label="Настройки" aria-pressed="false"><img src="/cvui/settings.png" alt=""></button>
<label class="search"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="8" cy="8" r="6"/><path d="M13 13l5 5"/></svg><input type="search" placeholder="Поиск" aria-label="Поиск"></label>
<section id="modules"></section>
<section hidden id="settings">
<div class="tabs"><button aria-pressed="true">Оформление</button><button>Конфиги</button></div>
<div id="appearance"><div class="colors"></div>
<div class="setting" id="theme"><span>Режим</span></div>
<div class="setting" id="scale"><span>Масштаб</span></div>
<div class="setting" id="sound"><span>Звуки</span></div>
<label class="setting">Открыть Click GUI<input type="text" size="13" readonly value="ShiftRight"></label></div>
<div id="files" hidden><div class="tools"><input type="text" placeholder="Название конфига" maxlength="24" size="15"><button>Создать</button><button disabled title="Доступно в игре">В папку</button><button>Обновить</button></div>
<div id="configs"></div><small role="status">Только в этом предпросмотре</small></div>
</section></main></div>`;
  const $=s=>root.querySelector(s);
  const modules=$('#modules'), settings=$('#settings');
  for(const name of ['Animations','Aspect Ratio','Block Overlay','Custom Hand','ItemPhysics','Scope Overlay']){
    const label=document.createElement('label');
    label.className='row';
    label.innerHTML='<span>'+name+'</span><i>•••</i>';
    const toggle=document.createElement('input');
    toggle.type='checkbox';
    toggle.checked=!['Aspect Ratio','Scope Overlay'].includes(name);
    label.append(toggle);
    modules.append(label);
  }
  function filter(){
    let count=0;
    for(const row of modules.children){
      row.hidden=!row.firstChild.textContent.toLowerCase().includes($('.search input').value.trim().toLowerCase());
      if(!row.hidden) count++;
    }
    $('header small').textContent=count?count+' мод.':'Нет совпадений';
  }
  filter();
  $('.search input').oninput=filter;
  function show(open){
    modules.hidden=$('.search').hidden=$('header').hidden=open;
    settings.hidden=!open;
    $('#gear').setAttribute('aria-pressed',String(open));
    $('nav button').setAttribute('aria-pressed',String(!open));
  }
  $('#gear').onclick=()=>show(settings.hidden);
  $('nav button').onclick=()=>show(false);
  function close(value){
    $('.frame').hidden=value;
    $('#reopen').hidden=!value;
    if(!value)show(false);
  }
  $('#close').onclick=()=>close(true);
  $('#reopen').onclick=()=>close(false);
  function group(selector,items,initial,change){
    const container=$(selector);
    const buttons=items.map((name,i)=>{
      const button=document.createElement('button');
      button.textContent=name;
      if(selector==='.colors'){
        button.style.setProperty('--sample',hex(palettes[i][1]));
        button.style.setProperty('--chip',hex(palettes[i][3]));
      }
      container.append(button);
      button.onclick=()=>select(i);
      return button;
    });
    function select(i){
      buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
      container.dataset.index=i;
      change(i);
    }
    select(initial);
    return select;
  }
  const selectors=['.colors','#theme','#scale','#sound'];
  let sound=0;
  const picks=[
    group('.colors',palettes.map(p=>p[0]),palettes.findIndex(p=>p[0]==='Ember'),i=>{
      ['body','deep','accent','muted'].forEach((v,j)=>$('.frame').style.setProperty('--'+v,hex(palettes[i][j+1])));
    }),
    group('#theme',['Тёмный','Светлый'],0,i=>$('.frame').classList.toggle('light',!!i)),
    group('#scale',['Авто','1x','2x','3x'],3,i=>{
      host.style.maxWidth=['100%','797px','940px','100%'][i];host.style.margin='auto';
    }),
    group('#sound',['Выкл','Первый','Второй','Третий','Celestial'],0,i=>sound=i)
  ];
  modules.onchange=e=>{
    if(!sound)return;
    const on=e.target.checked;
    const file=sound===4?'celestial_'+(on?'on':'off'):'module_'+(on?'enable':'disable')+(sound===1?'':sound-1);
    const audio=new Audio('/cvui/'+file+'.ogg');audio.volume=.35;audio.play().catch(()=>{});
  };
  root.querySelectorAll('.tabs button').forEach((b,i)=>b.onclick=()=>{
    $('#appearance').hidden=!!i;$('#files').hidden=!i;
    root.querySelectorAll('.tabs button').forEach((btn,j)=>btn.setAttribute('aria-pressed',String(i===j)));
  });
  const key=$('[readonly]');
  key.onkeydown=e=>{
    if(e.key==='Tab')return;
    e.preventDefault();e.stopPropagation();
    if(e.key!=='Escape')key.value=e.code;
    key.blur();
  };
  root.addEventListener('keydown',e=>{
    if(e.key==='Escape')show(false);
    else if(e.code===key.value&&!e.repeat&&!e.target.matches('input'))close(!$('.frame').hidden);
  });
  const fields=[...modules.querySelectorAll('input'),key];
  $('#files .tools button:last-child').onclick=()=>{$('[role=status]').textContent='Список обновлён'};
  const names=new Set();
  $('#files button').onclick=()=>{
    const input=$('[maxlength]'),name=input.value.trim();
    if(!name||names.has(name)){$('[role=status]').textContent='Укажи новое имя';return}
    names.add(name);
    const row=document.createElement('div');
    row.className='tools';row.style.overflowWrap='anywhere';row.append(document.createElement('span'));row.firstChild.textContent=name;
    let data,opts;
    const save=()=>{opts=selectors.map(s=>Number($(s).dataset.index));data=fields.map(f=>f.type==='checkbox'?f.checked:f.value)};
    save();
    for(const title of ['Save','Load']){
      const button=document.createElement('button');button.textContent=title;
      button.onclick=()=>{
        if(title==='Save')save();
        else{
          fields.forEach((f,i)=>f[f.type==='checkbox'?'checked':'value']=data[i]);
          picks.forEach((pick,i)=>pick(opts[i]));
        }
        $('[role=status]').textContent=title==='Save'?'Сохранено в демо':'Загружено в демо';
      };
      row.append(button);
    }
    $('#configs').prepend(row);input.value='';$('[role=status]').textContent='Создано до обновления страницы';
  };
})();
