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
.frame:before{z-index:2;content:'';position:absolute;top:1px;left:var(--glint,50%);transform:translateX(-50%);width:22%;height:2px;background:linear-gradient(90deg,transparent,#ffffff82,transparent);transition:left .16s;pointer-events:none}
#modules{align-items:start}
.row button{font-size:.76em;letter-spacing:.1em;color:var(--muted);padding:.7em}
.sliders{background:var(--wash);padding:.5em .9em;border-radius:.65em}
.sliders label{font-size:.9em;display:flex;align-items:center;gap:.45em;min-height:2.5em}
.sliders :is(input,select){margin-left:auto;max-width:45%;accent-color:var(--accent)}
.sliders option{color:#222}.sliders output{min-width:2.6em}
.tabs button:last-child{width:9.75em}
#fitting{display:grid;grid-template-columns:34% 1fr;gap:.6em}
#fitting button,#fitting a{display:grid;place-items:center;background:var(--wash);font-size:.8em;color:inherit;text-decoration:none;border-radius:.65em;min-height:2em}
#fitting button:is(:hover,[aria-pressed=true]),#fitting a:hover{background:var(--edge)}
#doll{display:grid;gap:.25em;padding:.35em;background:#0002;border-radius:1em;grid-template-rows:auto auto 1fr auto}
#doll,#rack{min-width:0;height:28.2em}
#rack{display:grid;gap:.4em;grid-template-rows:1.7em minmax(0,1fr) 1.8em}
#parts,#finish{display:flex;gap:.3em}
#parts button,#finish button{flex:1}
#tiles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.4em;grid-template-rows:repeat(2,minmax(0,1fr))}
#tiles button{min-height:0;grid-template-rows:minmax(0,1fr) 1.3em 1.3em;padding:.35em}
#tiles small{font-size:1em;color:var(--accent)}
#fitting canvas{width:100%;height:100%;min-width:0;min-height:0;object-fit:contain;touch-action:none;cursor:grab}
#fitting canvas:active{cursor:grabbing}
#fit-note{grid-column:1/-1}
@container(max-width:550px){
.tabs{padding-right:0;gap:.3em}.tabs button{padding:0 .2em}
#fitting{grid-template-columns:1fr}
#doll{grid-template-columns:1fr 42%;grid-template-rows:repeat(3,1fr);height:12em}
#avatar{grid-area:1/1/4/2}
#rack{height:24em}
}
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
<div class="tabs"><button aria-pressed="true">Оформление</button><button>Конфиги</button><button>Косметика</button></div>
<div id="appearance"><div class="colors"></div>
<div class="setting" id="theme"><span>Режим</span></div>
<div class="setting" id="scale"><span>Масштаб</span></div>
<div class="setting" id="sound"><span>Звуки</span></div>
<label class="setting">Открыть Click GUI<input type="text" size="13" readonly value="ShiftRight"></label></div>
<div id="files" hidden><div class="tools"><input type="text" placeholder="Название конфига" maxlength="24" size="15"><button>Создать</button><button disabled title="Доступно в игре">В папку</button><button>Обновить</button></div>
<div id="configs"></div><small role="status">Только в этом предпросмотре</small></div>
<div id="fitting" hidden>
<div id="doll"><a href="/cgi-bin/auth.cgi/community/cosmetics" target="_blank" rel="noopener">Магазин</a><button id="refresh">Обновить</button>
<canvas id="avatar" width="420" height="420" aria-label="Примерка на персонаже"></canvas><button id="clear">Снять всё</button></div>
<div id="rack"><div id="parts"></div><div id="tiles"></div><div id="finish"></div></div>
<small id="fit-note">Примерка · Нажмите, чтобы надеть. Потяните, чтобы повернуть.</small></div>
</section></main></div>`;
  const $=s=>root.querySelector(s);
  const modules=$('#modules'), settings=$('#settings');
  const controls={
    'Animations':[['Мод','Никакой|Smooth|Self|Self 2|Down|Forward|Touch|BlockHit|Pander|Curt|Ручки'],['Сила',3,0,10,1],['Скорость',7,0,10,1],['Угол',90,0,360,5]],
    'Aspect Ratio':[['Соотношение',1.78,.5,3,.01]],
    'Block Overlay':[],
    'Custom Hand':['Левая','Правая'].flatMap(hand=>['X','Y','Z'].map(axis=>[hand+' рука по '+axis,0,-2,2,.1])),
    ItemPhysics:[['Скорость вращения',1,.1,3,.1],['Наклон на земле',90,55,90,1]],
    'Scope Overlay':[['Размер',.38,.25,.48,.01]],
    ShaderESP:[['Режим','Tint|Pulse|Spectrum|Health'],['Цвет темы',true],['Цвет','#86d8ff'],['Насыщенность',.65,.1,1,.05],['Дальность',32,4,96,1],['Скорость',1,.2,3,.1]]
  };
  for(const [name,options] of Object.entries(controls)){
    const card=document.createElement('div');
    card.dataset.name=name;
    card.innerHTML='<div class="row"><span>'+name+'</span><button aria-expanded="false" aria-label="Настройки '+name+'">•••</button><input type="checkbox" aria-label="'+name+'"></div><div class="sliders" hidden></div>';
    const [row,panel]=card.children,button=row.querySelector('button'),toggle=row.lastChild;
    toggle.checked=!['Aspect Ratio','Scope Overlay','ShaderESP'].includes(name);
    button.hidden=!options.length;
    button.onclick=()=>{
      const opening=panel.hidden;
      for(const open of modules.querySelectorAll('.sliders:not([hidden])')){
        open.hidden=true;open.previousSibling.querySelector('button').setAttribute('aria-expanded','false');
      }
      panel.hidden=!opening;button.setAttribute('aria-expanded',String(opening));
      if(opening)panel.scrollIntoView({block:'nearest'});
    };
    row.onclick=e=>{if(e.target===row||e.target===row.firstChild)toggle.click()};
    row.oncontextmenu=e=>{e.preventDefault();if(options.length)button.click()};
    const inputs=options.map(([title,value,min,max,step])=>{
      const label=document.createElement('label');
      label.textContent=title;
      const choice=typeof value==='string'&&value.includes('|');
      const control=document.createElement(choice?'select':'input');
      if(choice)value.split('|').forEach(v=>control.add(new Option(v,v)));
      else if(value===true){control.type='checkbox';control.checked=true}
      else if(typeof value==='string'){control.type='color';control.value=value}
      else Object.assign(control,{type:'range',min,max,step,value});
      label.append(control);
      if(control.type==='range')label.append(document.createElement('output'));
      panel.append(label);
      return control;
    });
    function update(){
      for(const field of inputs)if(field.type==='range')field.nextSibling.value=field.value;
      const mode=inputs[0]?.value;
      if(name==='Animations'){
        inputs[1].parentNode.hidden=['Pander','BlockHit','Forward','Curt','Никакой'].includes(mode);
        inputs[3].parentNode.hidden=!mode.startsWith('Self');
      }
      if(name==='ShaderESP'){
        inputs[1].parentNode.hidden=!['Tint','Pulse'].includes(mode);
        inputs[2].parentNode.hidden=inputs[1].parentNode.hidden||inputs[1].checked;
        inputs[5].parentNode.hidden=!['Pulse','Spectrum'].includes(mode);
      }
    }
    panel.oninput=update;update();
    modules.append(card);
  }
  $('.frame').onpointermove=e=>{
    const b=$('.frame').getBoundingClientRect();
    $('.frame').style.setProperty('--glint',13+74*(e.clientX-b.left)/b.width+'%');
  };
  function filter(){
    let count=0;
    for(const row of modules.children){
      row.hidden=!row.dataset.name.toLowerCase().includes($('.search input').value.trim().toLowerCase());
      if(!row.hidden) count++;
    }
    $('header small').textContent=count?count+' мод.':'Нет совпадений';
  }
  filter();
  $('.search input').oninput=filter;
  function show(open){
    modules.hidden=$('.search').hidden=$('header').hidden=open;
    settings.hidden=!open;if(open)startPaint();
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
    if(!sound||!e.target.closest('.row'))return;
    const on=e.target.checked;
    const file=sound===4?'celestial_'+(on?'on':'off'):'module_'+(on?'enable':'disable')+(sound===1?'':sound-1);
    const audio=new Audio('/cvui/'+file+'.ogg');audio.volume=.35;audio.play().catch(()=>{});
  };
  // Orthographic cuboid renderer. Units match WardrobeRenderer's skin pixels.
  function draw(canvas,group,id,angles,accent,time,wear){
    const c=canvas.getContext('2d'),faces=[],stack=[];
    const INK=0x202039,EDGE=0x484565,GOLD=0xffbf63,ICE=0xecf6ff,PINK=0xff99bd,SIDES=[-1,1];
    let mat=new DOMMatrix().rotate(angles[0],angles[1],angles[2]);
    const m={push(){stack.push(mat);mat=DOMMatrix.fromMatrix(mat)},pop(){mat=stack.pop()}};
    const move=(x,y,z)=>mat.translateSelf(x,y,z),turn=a=>mat.rotateSelf(a),yaw=a=>mat.rotateSelf(0,a,0);
    function box(x,y,z,w,h,d,color){
      const pts=[];
      for(let i=0;i<8;i++){
        const a=x+(i&1?w:-w)/2,b=y+(i&2?h:-h)/2,k=z+(i&4?d:-d)/2;
        pts.push([mat.m11*a+mat.m21*b+mat.m31*k+mat.m41,mat.m12*a+mat.m22*b+mat.m32*k+mat.m42,mat.m13*a+mat.m23*b+mat.m33*k+mat.m43]);
      }
      for(const [a,b,k,l] of [[0,1,3,2],[4,6,7,5],[0,2,6,4],[1,5,7,3],[0,4,5,1],[2,3,7,6]]){
        const p=pts[a],q=pts[b],r=pts[k],s=pts[l];
        const area=(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);
        if(area<=0)continue;
        const light=.72+.28*Math.min(1,area/(Math.hypot(...q.map((v,i)=>v-p[i]))*Math.hypot(...s.map((v,i)=>v-p[i]))||1))+(a===0&&b===4?.15:0);
        faces.push([(p[2]+r[2])/2,p,q,r,s,'rgb('+[16,8,0].map(n=>Math.round((color>>n&255)*light)).join(',')+')']);
      }
    }
        function accessory(id) {
            if (id == 1) {
                box(0.0, -8.65, 0.0, 9.7, 0.5, 1.6, INK);
                for (const side of SIDES) {
                    box(side * 4.65, -6.0, 0.0, 0.5, 5.6, 1.5, INK);
                    box(side * 4.95, -3.45, 0.0, 1.45, 3.55, 3.2, EDGE);
                    box(side * 5.72, -3.45, 0.0, 0.28, 2.7, 2.45, accent);
                    box(side * 5.91, -3.45, 0.0, 0.18, 1.8, 1.55, INK);
                }
            }
            if (id == 2) {
                const frame = accent;
                box(0.0, -3.45, -4.76, 1.4, 0.3, 0.25, frame);
                for (const side of SIDES) {
                    box(side * 2.15, -3.5, -4.75, 3.25, 1.98, 0.3, frame);
                    box(side * 2.15, -3.5, -4.94, 2.87, 1.57, 0.17, INK);
                    box(side * 2.15 - 0.78, -3.9, -5.04, 0.66, 0.22, 0.12, ICE);
                    box(side * 4.05, -4.15, -4.75, 0.91, 0.38, 0.3, frame);
                    box(side * 4.55, -4.15, -2.45, 0.34, 0.38, 4.9, frame);
                }
            }
            if (id == 3) {
                box(0.0, 0.27, 0.0, 9.3, 1.65, 6.8, accent);
                box(0.0, -0.48, 0.0, 9.5, 0.52, 7.0, ICE);
                m.push();
                move(3.35, 0.48, 3.6);
                turn(13 + 9 * Math.sin(time * .12));
                box(0.0, 3.0, 0.0, 1.9, 6.0, 0.48, accent);
                box(0.0, 5.35, 0.0, 2.0, 0.48, 0.56, ICE);
                m.pop();
            }
            if (id == 4) {
                const z = -2.75;
                for (const side of SIDES) {
                    box(side * 1.1, 1.35, z, 1.5, 1.25, 0.6, accent);
                    box(side * 1.85, 1.35, z, 0.55, 1.95, 0.6, accent);
                }
                box(0.0, 1.35, z - 0.2, 1.0, 1.15, 0.8, INK);
            }
        }

        function hat(style){
            if(style==4){
                box(0,-8,0,9.5,2,9.5,INK); box(0,-9.6,0,8,1.3,8,accent);
                box(0,-7.3,-6,9,.5,4,accent); box(0,-8,-4.9,2,1,.4,ICE);
            } else if(style==5){
                box(0,-8.7,0,13,.65,12,EDGE);
                for(let i=0;i<6;i++)box(i*i*.09,-9.5-i,0,8-i*1.25,1.1,8-i*1.25,i==1?accent:INK);
                box(0,-10.5,-3.6,1.4,1.4,.4,GOLD);
            } else if(style==6){
                move(0,-11+.4*Math.sin(time*.1),0);
                for(let i=0;i<20;i++){
                    yaw(18);
                    box(0,0,5,1.65,.48,.65,i%5==0?ICE:accent);
                }
            } else if(style==1){
                for(let i=0;i<4;i++){
                    m.push(); yaw(i*90);
                    box(0,-8,-4.72,10,1.35,.63,GOLD);
                    box(0,-8,-5.08,8,.35,.18,INK);
                    for(let j=-1;j<=1;j++){
                        box(j*4,-9,-4.7,1,2,.7,GOLD);
                        box(j*4,-10,-4.7,.78,.78,.78,accent);
                    }
                    move(0,-8,-5.25); turn(45); box(0,0,0,1.1,1.1,.4,accent);
                    m.pop();
                }
            } else if(style==2){
                box(0,-8.6,0,11,.65,10,INK);
                box(0,-11,0,7,5,7,INK);
                box(0,-13.5,0,7.5,.5,7.5,EDGE);
                box(0,-9.6,0,7.2,1.25,7.2,accent);
                box(2,-9.6,-3.7,1.4,1.4,.4,GOLD);
                box(2,-9.6,-4,.8,.8,.3,INK);
            } else if(style==3){
                for(const side of SIDES){
                    m.push(); move(side*3,-8,-1); turn(side*14);
                    for(let i=0;i<4;i++) box(0,-i-.4,0,3.8-.8*i,1,2-.22*i,INK);
                    box(0,-1,-1,2,.9,.3,accent); box(0,-2,-.9,1,1,.3,accent);
                    m.pop();
                }
            }
        }
        function pet(style){
            if(style==0)return;
            m.push(); move(-9,-2+Math.sin(time*.12)*.65,-1);
            turn(5*Math.sin(time*.09));
            if(style==6){
                box(0,0,0,4,3.4,5,GOLD);
                for(const side of SIDES){
                    box(0,0,side,4.1,3.5,.8,INK);
                    box(side,0,-2.55,.65,.85,.2,INK);
                    m.push(); move(side,-1.7,0); turn(side*(25*Math.sin(time*.65)-20));
                    box(side*1.4,0,0,3,.3,1.8,ICE); m.pop();
                }
                m.pop();return;
            }
            let fur=style==4?ICE:style==5?0xff428979:style==1?EDGE:style==2?0xffef8441:accent;
            box(0,1,0,3.5,3,3,fur);
            box(0,1,-1.48,2,2,.3,ICE);
            box(0,-1,-.35,4.6,3.6,4,fur);
            for(const side of SIDES){
                if(style==4){
                    box(side,-4,0,1.35,3.8,1,ICE);box(side,-4,-.54,.6,2.7,.2,PINK);
                } else if(style==5){
                    box(side*1.5,-3.4,0,.8,2,.8,GOLD);
                    m.push();move(side*1.6,0,1);turn(side*(Math.sin(time*.26)*20-35));
                    box(side*1.25,0,0,2.5,2,.5,accent);box(side*2.7,-.5,0,1,2.8,.55,fur);m.pop();
                } else if(style!=3){
                    box(side*1.5,-3,0,1.5,1.6,1.5,fur);
                    box(side*1.5,-3.1,-.8,.75,.9,.3,PINK);
                    box(side*1.7,-3.9,0,.9,.55,1,style==2?INK:fur);
                } else {
                    m.push(); move(side*2,0,0);turn(side*(30+20*Math.sin(time*.32)));
                    box(side,0,0,2,1.2,.6,ICE);m.pop();
                }
                box(side,-1.2,-2.4,.65,time%76<3?.16:1,.3,INK);
                box(side*1.5,-.45,-2.4,.7,.24,.2,PINK);
                box(side,2.4,-.5,1.1,.8,1.6,ICE);
            }
            box(0,-.48,-2.55,.5,.4,.4,style==3?ICE:PINK);
            if(style!=3){
                move(0,1,1.7);turn(45+20*Math.sin(time*.18));
                box(0,-1,0,1.2,3,1.3,fur);box(0,-3,0,1.2,1,1.3,ICE);
            }
            m.pop();
        }
        function back(style){
            if(style==4){
                m.push();move(0,6,5);turn(27);
                box(0,0,0,4,11,3,EDGE);
                for(const side of SIDES)box(0,side*5,0,4.3,.9,3.3,GOLD);
                for(let i=-1;i<=1;i++){
                    box(i,-7,0,.4,5,.4,ICE);box(i,-9+i*.6,0,.9,2,1,accent);
                }
                m.pop();
            } else if(style==5){
                box(0,5,4,7,7,3,EDGE);
                for(const side of SIDES){
                    box(side*3,5,5,3.5,9,4,INK);box(side*3,3,5,3.7,2,4.2,accent);
                    box(side*3,10,5,3,.9,3,ICE);box(side*3,11,5,2,2+Math.sin(time*.6),2,accent);
                }
            } else if(style==6){
                for(let i=0;i<6;i++){
                    box(0,i*2,4,12-i,2,1.6,GOLD);box(0,i*2,5,11-i,2,.6,INK);
                }
                m.push();move(0,4,5.6);turn(45);
                box(0,0,0,5,5,.7,accent);box(0,0,.5,2,2,.6,ICE);m.pop();
            }
            if(style==3){
                box(0,6,4,8,9,3,INK);
                box(0,6,5.6,7.6,8.6,1,EDGE);
                box(0,4,6.3,8,3,1,accent);
                box(0,8,6.4,6,3,1,INK);
                for(const side of SIDES){
                    box(side*2,5.6,7,1,4,.5,INK);
                    box(side*2,6,7.4,1.1,1,.4,GOLD);
                    box(side*4.4,8,4,1.2,3.5,3,EDGE);
                }
            }
            for(const side of SIDES){
                m.push();
                if(style==1){
                    move(side*1.5,3,3.7);
                    yaw(-side*(26+13*Math.sin(time*.105)));
                    for(let row=0;row<3;row++){
                        for(let i=0;i<8;i++){
                            m.push();
                            move(side*(1.1+i*1.55),1-i*.95+row*.35,row*.69);
                            turn(-side*(12+i*4+row*6));
                            let length=9-i*.38-row*2.15;
                            let color=row==0?EDGE:row==1?accent:ICE;
                            box(0,length/2,0,2.1,length,.76,color);
                            box(0,length+.45,0,1.25,1,.65,color);
                            box(0,length+1.18,0,.6,.55,.5,accent);
                            m.pop();
                        }
                    }
                    turn(-side*36);box(side*7,0,2,14,1.1,1,ICE);
                    box(side*2,0,2.6,2,2,.8,accent);
                } else if(style==2){
                    move(0,5,side==1?4:5.6); turn(side*40);
                    box(0,2,0,1.25,15,1,INK);
                    box(.48,2,.5,.22,15,.22,accent);
                    box(0,9.5,0,1.35,.8,1.1,GOLD);
                    box(0,-5,0,1.4,1,1.1,GOLD);
                    box(0,-6,0,4,.5,2,GOLD);
                    box(0,-8.8,0,1,5,1,INK);
                    for(let i=0;i<6;i++)box(0,-7-i*.72,0,1.13,.32,1.13,accent);
                    box(0,-11.4,0,1.2,.6,1.2,GOLD);
                }
                m.pop();
            }
        }
        if(wear){
      move(0,-9,0);
      box(0,-4,0,8,8,8,0x35384b);
      for(const side of SIDES){
        box(side*1.9,-4,-4.65,1.1,.85,.25,accent);
        box(side*6,6,0,3.8,11.8,4,0x44475a);
        box(side*6,9,0,3.9,.8,4.1,accent);
        box(side*2,18,0,3.9,12,4,0x242338);
        box(side*2,23,0,4,2,4.1,0x50516a);
      }
      box(0,6,0,8,12,4,INK);box(0,6,-2.05,.5,12,.2,accent);
      m.push();hat(wear[0]);m.pop();pet(wear[1]);back(wear[2]);
      for(let n=1;n<=4;n++)if(wear[n+2])accessory(n);
    }else if(group===0){move(0,10,0);hat(id)}
    else if(group===1){move(9,2-Math.sin(time*.12)*.65,1);pet(id)}
    else if(group===3){move(0,[0,4,3.5,-2,-1.35][id],id===2?4:id===4?2.75:0);accessory(id)}
    else{move(0,id===1?0:-5,-5);back(id)}
    const scale=canvas.width/(wear?42:group===3?(id===4?6:15):group===0?18:group===1?13:id===1?44:28);
    c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,canvas.width,canvas.height);
    c.setTransform(scale,0,0,scale,canvas.width/2,canvas.height/2);
    c.lineWidth=.5/scale;
    for(const [,p,q,r,s,color] of faces.sort((a,b)=>b[0]-a[0])){
      c.beginPath();c.moveTo(p[0],p[1]);for(const v of [q,r,s])c.lineTo(v[0],v[1]);
      c.closePath();c.fillStyle=c.strokeStyle=color;c.fill();c.stroke();
    }
  }
  const shop='/cgi-bin/auth.cgi/community/cosmetics';
  const catalog=[
    ['Корона Цилиндр Ушки Кепка Чародей Нимб','crown top_hat cat_ears cap wizard halo',[79,65,50,59,89,69]],
    ['Кот Лиса Дух Заяц Дракон Пчела','cat fox spirit bunny dragon bee',[79,89,69,75,99,79]],
    ['Крылья Катаны Рюкзак Колчан Ракета Щит','wings katanas backpack quiver rocket shield',[120,99,69,89,79,65]],
    ['Наушники Очки Шарф Бабочка','headphones glasses scarf bow_tie',[89,69,99,59]]
  ];
  const wear=Array(7).fill(0),avatar=[-8,20,0],owned=new Set(),tiles=$('#tiles');
  const resetAngle=g=>[-15.47,g===2?153.55:-26.36,0];
  const angles=catalog.map((_,g)=>Array.from({length:6},()=>resetAngle(g)));
  let category=0,finish=0;
  function rotate(canvas,angle,initial){
    let drag;
    canvas.oncontextmenu=e=>e.preventDefault();
    canvas.onpointerdown=e=>{
      canvas.setPointerCapture(e.pointerId);
      drag={x:e.clientX,y:e.clientY,start:angle.slice(),right:e.button===2};
    };
    canvas.onpointermove=e=>{
      if(!drag)return;
      const x=e.clientX-drag.x,y=e.clientY-drag.y;
      if(Math.abs(x)+Math.abs(y)>3)drag.moved=true;
      if(drag.right)angle[2]=drag.start[2]+x;
      else{angle[1]=drag.start[1]+x;angle[0]=drag.start[0]-y}
    };
    canvas.onpointerup=()=>{
      if(drag?.right&&!drag.moved)angle.splice(0,3,...initial);
      if(drag?.moved)canvas.addEventListener('click',e=>e.stopPropagation(),{once:true});
      drag=null;
    };
    canvas.onpointercancel=()=>drag=null;
  }
  rotate($('#avatar'),avatar,avatar.slice());
  function list(){
    tiles.replaceChildren();
    tiles.style.gridTemplateColumns=category===3?'repeat(2,minmax(0,1fr))':'';
    const selected=i=>category===3?Boolean(wear[i+3]):wear[category]===i+1;
    const [names,ids,prices]=catalog[category];
    names.split(' ').forEach((name,i)=>{
      const tile=document.createElement('button');
      tile.innerHTML='<canvas width="256" height="256"></canvas>'+name+'<small>'+
        (owned.has(ids.split(' ')[i])?'Куплено':prices[i]+' р.')+'</small>';
      tile.setAttribute('aria-pressed',String(selected(i)));
      rotate(tile.firstChild,angles[category][i],resetAngle(category));
      tile.onclick=()=>{
        if(category===3)wear[i+3]=!wear[i+3];
        else wear[category]=selected(i)?0:i+1;
        avatar[1]=category===2?160:20;
        [...tiles.children].forEach((b,j)=>b.setAttribute('aria-pressed',String(selected(j))));
      };
      tiles.append(tile);
    });
  }
  group('#parts',['Шляпы','Питомцы','Спина','Аксессуары'],0,i=>{category=i;list()});
  group('#finish',['Тема','Лёд','Сакура','Янтарь'],0,i=>finish=i);
  $('#clear').onclick=()=>{wear.fill(0);list()};
  $('#refresh').onclick=async()=>{
    const note=$('#fit-note');
    note.textContent='Обновление коллекции…';
    try{
      const response=await fetch(shop,{cache:'no-store'});
      const doc=new DOMParser().parseFromString(await response.text(),'text/html');
      if(!response.ok||!doc.querySelector('.wardrobe-grid'))throw Error();
      owned.clear();
      for(const img of doc.querySelectorAll('.wardrobe-grid article:has(.collected) img')){
        owned.add(img.getAttribute('src').split('/').pop().split('.')[0]);
      }
      note.textContent='В коллекции '+owned.size+' из '+catalog.reduce((sum,c)=>sum+c[2].length,0)+' · Примерка на сайте';
    }catch{owned.clear();note.textContent='Чтобы увидеть покупки, войдите на сайт.'}
    list();
  };
  const still=matchMedia('(prefers-reduced-motion: reduce)');
  let last=0,raf,visible=true;
  if('IntersectionObserver' in window){
    new IntersectionObserver(([entry])=>{
      visible=entry.isIntersecting;
      if(visible)startPaint();
      else cancelAnimationFrame(raf);
    }).observe(host);
  }
  function paint(now){
    if(!visible||settings.hidden||$('#fitting').hidden||$('.frame').hidden)return;
    raf=requestAnimationFrame(paint);
    if(now-last<45)return;
    last=now;
    const accent=[palettes[Number($('.colors').dataset.index)][3],0x81eaff,0xff99bd,0xffbf63][finish];
    const time=still.matches?0:now/50;
    [...tiles.children].forEach((b,i)=>draw(b.firstChild,category,i+1,angles[category][i],accent,time));
    draw($('#avatar'),0,0,avatar,accent,time,wear);
  }
  function startPaint(){cancelAnimationFrame(raf);raf=requestAnimationFrame(paint)}
  root.querySelectorAll('.tabs button').forEach((b,i)=>b.onclick=()=>{
    $('#appearance').hidden=!!i;$('#files').hidden=i!==1;$('#fitting').hidden=i!==2;startPaint();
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
  const fields=[...modules.querySelectorAll('input,select'),key];
  $('#files .tools button:last-child').onclick=()=>{$('[role=status]').textContent='Список обновлён'};
  const names=new Set();
  $('#files button').onclick=()=>{
    const input=$('[maxlength]'),name=input.value.trim();
    if(!name||names.has(name)){$('[role=status]').textContent='Укажи новое имя';return}
    names.add(name);
    const row=document.createElement('div');
    row.className='tools';row.style.overflowWrap='anywhere';row.append(document.createElement('span'));row.dataset.name=name;
    let data,opts;
    const save=()=>{opts=selectors.map(s=>Number($(s).dataset.index));data=fields.map(f=>f.type==='checkbox'?f.checked:f.value)};
    save();
    for(const title of ['Save','Load']){
      const button=document.createElement('button');button.textContent=title;
      button.onclick=()=>{
        if(title==='Save')save();
        else{
          fields.forEach((f,i)=>f[f.type==='checkbox'?'checked':'value']=data[i]);
          picks.forEach((pick,i)=>pick(opts[i]));modules.querySelectorAll('.sliders').forEach(p=>p.oninput());
        }
        $('[role=status]').textContent=title==='Save'?'Сохранено в демо':'Загружено в демо';
      };
      row.append(button);
    }
    $('#configs').prepend(row);input.value='';$('[role=status]').textContent='Создано до обновления страницы';
  };
})();
