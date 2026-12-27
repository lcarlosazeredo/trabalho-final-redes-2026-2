'use strict';
const $ = id => document.getElementById(id);
const all = sel => [...document.querySelectorAll(sel)];
const repo='https://github.com/lcarlosazeredo/trabalho-final-redes-2026-2/tree/9c7f77d63248a425e42107d4457d5198e1ce960f/';
const icons={
  git:'<path fill="currentColor" stroke="none" d="M12 .6A11.6 11.6 0 0 0 8.33 23.2c.58.1.79-.25.79-.56v-2.16c-3.24.7-3.92-1.37-3.92-1.37-.53-1.34-1.29-1.7-1.29-1.7-1.05-.72.08-.7.08-.7 1.16.09 1.78 1.2 1.78 1.2 1.03 1.79 2.71 1.27 3.38.97.1-.75.4-1.26.74-1.55-2.58-.3-5.29-1.29-5.29-5.74 0-1.27.45-2.31 1.2-3.12-.12-.3-.52-1.48.12-3.08 0 0 .98-.31 3.2 1.19A11 11 0 0 1 12 6.18c.99 0 1.97.13 2.9.39 2.22-1.5 3.19-1.19 3.19-1.19.64 1.6.24 2.78.11 3.08.75.81 1.2 1.85 1.2 3.12 0 4.46-2.71 5.44-5.3 5.73.42.36.79 1.07.79 2.16v3.17c0 .31.21.66.8.55A11.6 11.6 0 0 0 12 .6Z"/>',
  external:'M6 18 18 6M6 6h12v12',down:'M12 4v16m-7-7 7 7 7-7',file:'M5 2h9l5 5v15H5zM14 2v6h5M9 12h6m-6 4h5',
  menu:'M3 6h18M3 12h18M3 18h18',pause:'<path fill="currentColor" d="M6 4h3v16H6zM15 4h3v16h-3z"/>',
  play:'<path fill="currentColor" d="M6 4v16l14-8z"/>',chev:'M5 9l7 7 7-7',trace:'M3 3v18h18M6 16l6-7v7l8-12M17 4h3v3',
  expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',close:'M5 5l14 14M19 5 5 19',
  layers:'m2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
  wave:'M2 12h5l3-9 4 18 3-9h5',chart:'M3 3v18h18M6 5l6 7 4-1 5 6',
  download:'M12 2v14l-6-6m6 6 6-6M4 16v5h16v-5',book:'M12 6C8 3 4 4 2 4v15q6-2 10 1 4-3 10-1V4q-6-1-10 2v14',
  prev:'M5 5v14M19 5v14L8 12z',next:'M19 5v14M5 5v14l11-7z',reset:'M3 5v6h6M3 11a9 9 0 1 1 2 7'
};
function icon(k){
  const p=icons[k];
  return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(p.startsWith('<')?p:'<path d="'+p+'"/>')+'</svg>';
}
all('i[data-icon]').forEach(n=>n.innerHTML=icon(n.dataset.icon));
function setBtn(id,k,title){const b=$(id);b.firstElementChild.innerHTML=icon(k);b.title=title;b.setAttribute('aria-label',title)}
const motion=$('topology');
function animate(on){if(on)motion.unpauseAnimations();else motion.pauseAnimations();setBtn('motion',on?'pause':'play',on?'Pausar ilustração':'Animar ilustração')}
animate(!matchMedia('(prefers-reduced-motion: reduce)').matches);
$('motion').onclick=()=>animate(motion.animationsPaused());
function menu(on){$('menu').classList.toggle('open',on);$('navToggle').setAttribute('aria-expanded',on)}
$('navToggle').onclick=()=>menu(!$('menu').classList.contains('open'));
$('menu').onclick=()=>menu(false);
function nav(){
  const active=['projeto','ambientes','experimentos'].find(id=>$(id).getBoundingClientRect().top<=110)||'inicio';
  const last=window.scrollY+innerHeight>=document.body.offsetHeight-8;
  all('nav a').forEach(a=>a.classList.toggle('selected',a.hash==='#'+(last?'projeto':active)));
}
addEventListener('scroll',nav,{passive:true});
const purple='#5846df', orange='#e96928', teal='#008477', ink='#242e51',gray='#8390ae';
const fmt=(v,n=2)=>v.toFixed(n).replace('.',',');
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
const legend=(...items)=>'<div class="legend">'+items.map(([c,l,d])=>`<span><b style="--col:${c}" class="${d?'dash':''}"></b>${l}</span>`).join('')+'</div>';
const readings=(...items)=>'<div class="readings">'+items.map(([k,v,c])=>`<div><small>${k}</small><b style="--col:${c||ink}">${v}</b></div>`).join('')+'</div>';
const group=(attr,label,opts,sel)=>`<div class="seg" role="group" aria-label="${label}">${opts.map(([k,v])=>`<button data-${attr}="${k}" aria-pressed="${k===sel}">${v}</button>`).join('')}</div>`;
const chart=(id,title,keys,extra='')=>`<div class="chartbox"><h3>${title}</h3>${keys}<div class="chart" id="${id}"></div>${extra}</div>`;
function button(id,ico,s,cls='icon'){return `<button class="${cls}" id="${id}" title="${s}" aria-label="${s}"><i>${icon(ico)}</i></button>`;}
const names={
 chiu:['Parte 4 · AIMD','Trajetória de Chiu–Jain','Cada ponto representa as janelas dos dois fluxos. Acompanhe a disputa pelo mesmo enlace de 10 Mb/s.'],
 buffer:['Parte 2 · Latência','O custo de uma fila maior','Compare duas filas no mesmo enlace de 1,5 Mb/s, com RTT de propagação de 20 ms.'],
 decomp:['Parte 4 · Geometria da informação','Justiça e eficiência','Observe como a desigualdade entre os fluxos e a utilização da capacidade contribuem para a divergência total.'],
 mathis:['Parte 5 · Perda aleatória','Lei de Mathis','Como a janela média de um fluxo Reno responde quando a probabilidade de perda aumenta cem vezes?']
};
// Uma repetição por ambiente. O tempo da Parte 4 é comum aos dois painéis.
const repPorAmbiente={WSL2:4,UML:4};
let tab='chiu',env='WSL2',t=3343,speed=1,playing=false,runner,lastTick,expanded=false,mode='rtt',which='both',point=0,theory=true,fit=true;
let series,values,maxW,rows,bufferT=4200,axisMap={},lastFocus;
const cap=100+1e7*.04/12000;
function series4(rep){
  series=dados[env].p4[rep]; const {lo,hi,a,b}=series;
  values=[];maxW=140;
  let i=0,j=0;
  for(let k=lo;k<=hi;k++){
    while(i<a.length-1&&a[i+1][0]<=k)i++;
    while(j<b.length-1&&b[j+1][0]<=k)j++;
    const x=a[i][1],y=b[j][1],rho=(x+y)/cap;
    const u=x===y?0:Math.log((x+y)**2/(4*x*y)),v=Math.max(0,2*(rho-Math.log(rho)-1));
    values.push([k,x,y,u,v,u+v]);
    maxW=Math.max(maxW,x,y);
  }
  maxW=Math.ceil(maxW/20)*20;
}
function bindGroup(key,fn){
 all('[data-'+key+']').forEach(b=>b.onclick=()=>fn(b.dataset[key]));
}
bindGroup('tab',x=>{stop();tab=x;setup()});
bindGroup('env',x=>{stop();env=x;setup()});
$('rep').onchange=e=>{stop();repPorAmbiente[env]=Number(e.target.value);setup()};
function setExpanded(v){
 expanded=v;
 if(v){lastFocus=document.activeElement;menu(false)}
 document.body.classList.toggle('expanded',v);$('lab').classList.toggle('expanded',v);
 setBtn('expand',v?'close':'expand',v?'Fechar ampliação':'Ampliar painel');
 for(const n of all('header,.intro,.tabs,#ambientes,#projeto,footer,.skip')) n.inert=v;
 if(v){$('lab').scrollTop=0;$('expand').focus()}else lastFocus?.focus({preventScroll:true});
 draw();
}
$('expand').onclick=()=>setExpanded(!expanded);
document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(expanded)setExpanded(false);menu(false)}});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
let rAF;addEventListener('resize',()=>{cancelAnimationFrame(rAF);rAF=requestAnimationFrame(draw)});
function setup(){
 const rep=repPorAmbiente[env];
 axisMap={};const two=tab==='chiu'||tab==='decomp';
 for(const b of all('[data-tab]'))b.setAttribute('aria-pressed',b.dataset.tab===tab);
 for(const b of all('[data-env]'))b.setAttribute('aria-pressed',b.dataset.env===env);
 $('chooseRep').hidden=!two;
 $('rep').innerHTML=Object.keys(dados[env].p4).map(k=>`<option value="${k}">Repetição ${k}</option>`).join('');
 $('rep').value=rep;
 [$('part').textContent,$('labtitle').textContent,$('lead').textContent]=names[tab];
 const body=$('labbody');body.classList.toggle('wide',!two);$('method').open=false;
 const root=env==='UML'?'uml/ig_starter/dados/':'dados/';
 const part=two?4:tab==='buffer'?2:5;
 const path=root+'p'+part+'/'+(env==='UML'?'':'lcarlos/')+(two?'reno-n2-B100/rep'+rep:part===5&&env==='WSL2'?'reno-n1-B2000-ZW27xaxx/':'');
 $('files').href=repo+path;
 const signals=legend([purple,'Fluxo 1'],[orange,'Fluxo 2']);
 if(two){
   series4(rep);
   const left=tab==='chiu'?chart('phase','Espaço de alocações',legend([purple,'Trajetória'],[teal,'Justiça',1],[orange,'Eficiência',1])):chart('divergence','Divergência ao longo do tempo',legend([purple,'Injustiça U'],[orange,'Ineficiência I'],[teal,'Total D']));
   body.innerHTML=left+chart('signal','Janelas de congestionamento',signals,'<div id="live"></div>');
   $('tools').innerHTML=`<div class="playback">${button('play','play','Reproduzir','play')}${button('reset','reset','Voltar ao início')}${button('previous','prev','Pico anterior')}${button('next','next','Próximo pico')}<input type="range" id="clock" aria-label="Instante em segundos" min="${series.lo}" max="${series.hi}" step="1" value="${t}"><time id="timestamp"></time><label class="select"><select id="speed" aria-label="Velocidade">${[.25,.5,1,2,4,8].map(i=>`<option value="${i}">${String(i).replace('.',',')}×</option>`).join('')}</select><i>${icon('chev')}</i></label></div>`;
   $('clock').oninput=e=>seek(+e.target.value);
   $('play').onclick=()=>playing?stop():play();
   $('reset').onclick=()=>seek(series.lo);
   $('previous').onclick=()=>seek(series.peaks.filter(x=>x<t).at(-1)??series.lo);
   $('next').onclick=()=>seek(series.peaks.find(x=>x>t)??series.hi);
   $('speed').value=speed;$('speed').onchange=e=>{speed=+e.target.value};
   $('source').textContent=`${env} · Repetição ${rep} · RTT de 40 ms · Fila de 100 pacotes`;
   $('explain').innerHTML=(tab==='chiu'?
    '<p>A reta verde marca janelas iguais. A reta laranja corresponde à soma de 133,33 pacotes, a capacidade estimada pelo produto banda–atraso mais o buffer. O cruzamento indica a alocação ideal de 66,67 pacotes por fluxo. A linha roxa percorre os estados medidos até o instante escolhido.</p>':
    '<p>Com RTTs iguais, U = ln[(x₁ + x₂)² / (4x₁x₂)] e I = 2(ρ − ln ρ − 1), onde ρ = (x₁ + x₂) / 133,33. A divergência de Itakura–Saito até a alocação ideal é D = U + I. A escala vertical é linear para mostrar os zeros.</p>')+
    '<p>Arraste a barra ou clique no gráfico temporal. Os botões de salto localizam o início de quedas de pelo menos 20% em até 250 ms, agrupadas em 300 ms. São atalhos de navegação. A seleção dos ciclos do relatório também leva em conta o limiar do TCP e os filtros de qualidade.</p>'+
    '<p>Após o segundo fluxo começar, alinhamos as amostras em uma grade de 10 ms, mantendo o último valor observado. No WSL2, a rep1 ficou como piloto por falta de CPU registrada. A taxa de 10 Mb/s é compartilhada pelos dois fluxos.</p>'+
    (series.gaps.length?'<p>Há intervalos acima de 100 ms nesta rodada. Durante a lacuna o gráfico mantém a última leitura de cada fluxo.</p>':'');
 }else if(tab==='buffer')setupBuffer();
 else setupMathis();
 draw();
}
function stop(){
 playing=false;cancelAnimationFrame(runner);if($('play'))setBtn('play','play','Reproduzir');
}
function seek(k){stop();t=clamp(Math.round(k),series.lo,series.hi);update()}
function play(){
 const buffer=tab==='buffer';
 const slider=$(buffer?'buffslider':'clock');
 const hi=+slider.max;
 let tick=+slider.value;
 function render(k){
  if(buffer)buffCursor(k);
  else{t=k;update()}
 }
 if(tick>=hi){tick=+slider.min;render(tick)}
 playing=true;setBtn('play','pause','Pausar');lastTick=performance.now();
 function step(now){
  if(!playing)return;
  tick+=Math.min(150,now-lastTick)*speed/10;lastTick=now;
  const val=Math.min(hi,Math.floor(tick));
  if(val!==(buffer?bufferT:t))render(val);
  if(val>=hi)stop();else runner=requestAnimationFrame(step);
 }
 runner=requestAnimationFrame(step);
}

// SVGs em coordenadas locais. Os valores exportados mantêm a resolução original.
function line(x,y,u,v,c,w=1,d=''){
 return `<line x1="${x}" y1="${y}" x2="${u}" y2="${v}" stroke="${c}" stroke-width="${w}" stroke-dasharray="${d}"/>`;
}
function dot(x,y,c,r=5){
 return `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" stroke="white" stroke-width="1.7"/>`;
}
function path(d,c,w=2,style=''){return `<path d="${d}" stroke="${c}" fill="none" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${style}/>`}
function txt(x,y,s,anchor='middle',a=''){return `<text x="${x}" y="${y}" text-anchor="${anchor}" ${a}>${s}</text>`}
function graph(id,xs,ys,xname,yname,xlab=String,ylab=String,logs=false,square=false){
 const el=$(id),W=Math.max(210,el.clientWidth),H=square?Math.min(W,expanded?555:398):id==='signal'?(expanded?437:298):id==='divergence'?(expanded?536:390):(expanded?480:330);
 const pad=square?Math.max(0,(W-H-2)/2):0;
 const L=48+pad,R=W-16-pad,T=24,B=H-38;
 const sc=logs?Math.log:x=>x;
 const scale=(ticks,a,b)=>v=>a+(sc(v)-sc(ticks[0]))/(sc(ticks.at(-1))-sc(ticks[0]))*(b-a);
 const X=scale(xs,L,R),Y=scale(ys,B,T);
 let base=txt(L,12,yname,'start')+txt((L+R)/2,H-1,xname);
 for(const a of xs){const x=X(a);base+=line(x,T,x,B,'#e9ebf2')+txt(x,B+17,xlab(a))}
 for(const b of ys){const y=Y(b);base+=line(L,y,R,y,'#e9ebf2')+txt(L-9,y+4,ylab(b),'end')}
 base+=line(L,T,L,B,'#bdc4d5')+line(L,B,R,B,'#bdc4d5');
 const axis={X,Y,L,R,T,B,W,H,base,show(content,action,hover=false){
  el.innerHTML=`<svg role="img" aria-label="${yname} em função de ${xname}" viewBox="0 0 ${W} ${H}">${base}${content}<g id="${id}Overlay"></g></svg>`;
  const select=e=>{const bx=el.getBoundingClientRect();const frac=clamp(((e.clientX-bx.left)*W/bx.width-L)/(R-L),0,1);
    const v=sc(xs[0])+frac*(sc(xs.at(-1))-sc(xs[0]));action(logs?Math.exp(v):v,e.clientY-bx.top)};
  el.onclick=select;el.onpointermove=e=>{if((hover&&e.pointerType==='mouse')||e.buttons===1&&e.pointerType==='mouse')select(e)};
 }};
 axisMap[id]=axis;return axis;
}
function trace(g,data,i,c,step=false,w=2){
 let x0=-1,y0=-1,d='';
 for(const item of data){
  const x=g.X(item[0]),y=g.Y(item[i]);
  if(step&&y===y0)continue;
  if(x0<0)d='M'+x.toFixed(2)+' '+y.toFixed(2);
  else d+=(step?'H':'L')+x.toFixed(2)+(step?'V':' ')+y.toFixed(2);
  x0=x;y0=y;
 }
 if(step)d+='H'+g.R;
 return path(d,c,w);
}
const ticks=(n,m)=>Array.from({length:Math.floor(n/m)+1},(_,i)=>i*m).concat(n%m?[n]:[]);
function draw(){
 if(!series)return;
 if(tab==='buffer'){drawBuffer();return}
 if(tab==='mathis'){drawMathis();return}
 const {lo,hi}=series;
 const timeTicks=[lo,5000,9000,13000,hi];
 const g=graph('signal',timeTicks,ticks(maxW,maxW%40===0?40:20),'Tempo (s)','Janela (pacotes)',v=>fmt(v/100,0));
 g.show(trace(g,series.a,1,purple,true,1.75)+trace(g,series.b,1,orange,true,1.6),seek);
 if(tab==='chiu'){
  const x=ticks(maxW,maxW%40===0?40:20);
  const p=graph('phase',x,x,'Fluxo 1 (pacotes)','Fluxo 2 (pacotes)',String,String,false,true);
  const {X,Y,L,R,T,B}=p;
  let d=line(L,B,R,T,teal,1.75,'6 5')+line(L,Y(cap),X(cap),B,orange,1.75,'6 5');
  const x0=X(cap/2),y0=Y(cap/2);
  d+=`<path d="M${x0} ${y0-7}l7 7 -7 7 -7 -7Z" fill="${ink}" stroke="white" stroke-width="1.5"/>`+txt(x0+9,y0-11,'Ótimo','start');
  p.moves=[];let prev='';
  for(const [k,x,y] of values){
    const key=x+','+y;
    if(prev!==key){p.moves.push([k,(prev?'L':'M')+X(x).toFixed(2)+' '+Y(y).toFixed(2)]);prev=key}
  }
  p.show(d,(v,y)=>{
    let best=Infinity,k=t;
    for(const [time,a,b] of values){
      const delta=(X(v)-X(a))**2+(Y(b)-y)**2;
      if(delta<best){k=time;best=delta}
    }
    seek(k);
  });
 }else{
  const ymax=Math.max(...values.map(v=>v[5]));
  const limit=Math.ceil(ymax*2)/2;
  const d=graph('divergence',timeTicks,Array.from({length:6},(_,i)=>i*limit/5),'Tempo (s)','Divergência',v=>fmt(v/100,0),v=>fmt(v,1));
  d.show(trace(d,values,5,teal,true,1.65)+trace(d,values,4,orange,true,1.35)+trace(d,values,3,purple,true,1.5),seek);
 }
 update();
}
function cursor(g,x,spots){
 const {X,Y,T,B,L,R}=g,px=X(x);
 return line(px,T,px,B,'#404862',1.2,'4 3')+spots.map(([y,c])=>dot(px,Y(y),c,4.7)).join('');
}
function update(){
 // Os dois fluxos nem sempre começam a ser observados no mesmo instante.
 // Preserve t ao trocar de rodada, mesmo fora da faixa disponível.
 const {lo,hi}=series,[k,x,y,u,v,d]=values[clamp(t,lo,hi)-lo];
 $('clock').value=k;
 $('clock').setAttribute('aria-valuetext',fmt(k/100)+' segundos');
 $('timestamp').innerHTML=fmt(k/100)+' s<span> / '+fmt(hi/100,0)+' s</span>';
 $('previous').disabled=k<=lo;$('next').disabled=k>=hi;
 $('signalOverlay').innerHTML=cursor(axisMap.signal,k,[[x,purple],[y,orange]]);
 if(tab==='chiu'){
   const g=axisMap.phase,{X,Y}=g;
   let route='';
   for(const [time,cmd] of g.moves){if(time>k)break;route+=cmd}
   $('phaseOverlay').innerHTML=path(route,purple,2,'opacity=".78"')+dot(X(values[0][1]),Y(values[0][2]),ink,4)+`<circle cx="${X(x)}" cy="${Y(y)}" r="13" fill="#6551ed" fill-opacity=".2"/>`+dot(X(x),Y(y),purple,6.2);
   $('live').innerHTML=readings(['Fluxo 1 (pac.)',x,purple],['Fluxo 2 (pac.)',y,orange],['Injustiça U',fmt(u,5)]);
 }else{
   $('divergenceOverlay').innerHTML=cursor(axisMap.divergence,k,[[d,teal],[v,orange],[u,purple]]);
   $('live').innerHTML=readings(['Injustiça U',fmt(u,5),purple],['Ineficiência I',fmt(v,5),orange],['Total D',fmt(d,5),teal]);
 }
 const gap=series.gaps.some(([a,b])=>a<k/100&&b>k/100);
 const phase=x===y?'As duas janelas são iguais.':`O fluxo ${x>y?1:2} tem ${Math.abs(x-y)} pacote${Math.abs(x-y)>1?'s':''} a mais na janela.`;
 const note=tab==='chiu'?`${phase} Somadas, as janelas chegam a ${x+y} pacotes. O modelo prevê 133,33 com a fila cheia.`:
 `D = U + I. ${x===y?'A injustiça é zero e a divergência vem toda da ineficiência.':`A ${u>v?'injustiça':'ineficiência'} representa ${fmt(100*Math.max(u,v)/d,1)}% da divergência neste instante.`}`;
 if(k!==t){
  $('story').innerHTML=`<strong>${fmt(t/100)} s fora da faixa desta repetição.</strong> Mostrando a amostra mais próxima, em ${fmt(k/100)} s.`;
  return;
 }
 $('story').innerHTML=gap?'<strong>Lacuna de coleta.</strong> Os valores exibidos repetem a última leitura disponível.':'<strong>'+fmt(t/100)+' s &nbsp;·&nbsp; </strong>'+note;
}

// Parte 2. Os traços e as médias por configuração são exibidos separadamente.
function setupBuffer(){
 const p=dados[env].p2;
 $('labbody').innerHTML=chart('buff',mode==='rtt'?'Tempo de ida e volta':'Janela de congestionamento',legend(...qvals().map(q=>[q===20?purple:orange,q+' pacotes · rep'+p[q].rep])),'<div id="buffread"></div>')+
 `<div class="data"><h3>Médias por configuração</h3><table><thead><tr><th>Buffer</th><th>RTT</th><th>Vazão útil</th></tr></thead><tbody>${[20,100].map(q=>`<tr><th>${q} pacotes</th><td>${fmt(p[q].mean)} ms</td><td>${fmt(p[q].rate,4)} Mb/s</td></tr>`).join('')}</tbody></table><p>As médias usam ${p[20].n} rodadas por tamanho de fila. O gráfico mostra uma repetição de cada configuração.</p><p>Com a fila cheia, cada pacote adicional de 1.500 bytes acrescenta cerca de 8 ms de espera nesse enlace.</p></div>`;
 $('tools').innerHTML='<div class="controls">'+group('variable','Métrica',[['rtt','RTT'],['w','Janela']],mode)+group('filter','Buffer',[['both','Ambos'],['20','20 pacotes'],['100','100 pacotes']],which)+'</div>';
 $('tools').insertAdjacentHTML('beforeend',`<div class="playback">
  ${button('play','play',playing?'Pausar':'Reproduzir','play')}${button('reset','reset','Voltar ao início')}
  ${button('previous','prev','Recuar 5 segundos')}${button('next','next','Avançar 5 segundos')}
  <input type="range" id="buffslider" aria-label="Tempo em segundos" min="2000" max="19900" step="1">
  <time id="timestamp"></time>
  <label class="select"><select id="speed" aria-label="Velocidade">${[.25,.5,1,2,4,8].map(i=>`<option value="${i}">${String(i).replace('.',',')}×</option>`).join('')}</select><i>${icon('chev')}</i></label>
 </div>`);
 if(playing)setBtn('play','pause','Pausar');
 $('play').onclick=()=>playing?stop():play();
 const slider=$('buffslider');
 const seekBuffer=k=>{stop();buffCursor(clamp(k,+slider.min,+slider.max))};
 $('reset').onclick=()=>seekBuffer(+slider.min);
 // O tempo da barra é medido em centésimos de segundo.
 $('previous').onclick=()=>seekBuffer(bufferT-500);
 $('next').onclick=()=>seekBuffer(bufferT+500);
 $('speed').value=speed;$('speed').onchange=e=>{speed=+e.target.value};
 bindGroup('variable',v=>{mode=v;setupBuffer();drawBuffer()});bindGroup('filter',v=>{which=v;setupBuffer();drawBuffer()});
 slider.oninput=()=>seekBuffer(+slider.value);
 $('story').innerHTML=`<strong>RTT ${fmt(p[100].mean/p[20].mean,2)} vezes maior.</strong> Com cinco vezes mais espaço na fila, a vazão útil mudou só ${fmt(Math.abs(100*(p[100].rate/p[20].rate-1)),2)}%. Os pacotes esperaram mais para atravessar o mesmo gargalo.`;
 $('explain').innerHTML='<p>O RTT mede o tempo de ida e volta de um pacote de teste. A janela limita quantos pacotes podem estar em trânsito. Quando a fila cresce, o RTT sobe mesmo que o caminho físico permaneça igual. Esse atraso causado por uma fila excessiva é o bufferbloat.</p><p>Os traços vão de 20 a 199 s. As setas recuam ou avançam 5 s e pausam a reprodução. O cursor usa a última resposta de ping disponível e a janela segue a grade de 10 ms. As médias da tabela seguem o recorte comum do relatório. Na série de 100 pacotes do WSL2, as repetições 1 e 2 foram excluídas por anomalias de relógio.</p>';
 $('source').textContent=env+' · 1 fluxo · 1,5 Mb/s · RTT base de 20 ms';
}
function qvals(){return [20,100].filter(q=>which==='both'||which===String(q))}
function drawBuffer(){
 const p=dados[env].p2;const rtt=mode==='rtt';
 const data=qvals().map(q=>p[q][mode]);
 const max=Math.max(...data.map(a=>Math.max(...a.map(v=>v[1]))));
 const step=rtt?(max>300?200:50):(max>40?20:5);
 const g=graph('buff',[2000,6500,11000,15500,19900],ticks(Math.ceil(max/step)*step,step),'Tempo (s)',rtt?'RTT (ms)':'Janela (pacotes)',v=>String(v/100));
 g.show(qvals().map(q=>trace(g,p[q][mode],1,q===20?purple:orange,!rtt,1.65)).join(''),v=>{if(!playing)buffCursor(Math.round(v))},true);
 buffCursor(bufferT);
}
function at(list,k){
 let a=0,b=list.length;
 while(a<b){let mid=(a+b)>>1;if(list[mid][0]<=k)a=mid+1;else b=mid}
 return a?list[a-1][1]:null;
}
function buffCursor(k){
 const slider=$('buffslider');
 $('previous').disabled=k<=+slider.min;
 $('next').disabled=k>=+slider.max;
 $('timestamp').innerHTML=fmt(k/100)+' s<span> / 199 s</span>';
 bufferT=k;slider.value=k;slider.setAttribute('aria-valuetext',fmt(k/100)+' segundos');
 const spots=[],shown=[['Instante',fmt(k/100)+' s']];
 for(const q of qvals()){
  const v=at(dados[env].p2[q][mode],k),c=q===20?purple:orange;
  if(v!==null)spots.push([v,c]);
  shown.push([q+' pacotes',v===null?'—':mode==='rtt'?fmt(v,1)+' ms':v+' pac.',c]);
 }
 $('buffOverlay').innerHTML=cursor(axisMap.buff,k,spots);$('buffread').innerHTML=readings(...shown);
}
function setupMathis(){
 const {p5,slope}=dados[env];
 $('labbody').innerHTML=chart('loss','Janela média × perda',legend([purple,'Média e IC de 95%'],[orange,'Mathis',1],[teal,'Ajuste']))+
 `<div class="data"><h3>Comparação em pacotes</h3><table><thead><tr><th>Perda</th><th>Medida</th><th>Mathis</th></tr></thead><tbody>${p5.map(({p,w},i)=>`<tr id="pt${i}"><th><button data-pick="${i}">${fmt(p*100,2)}%</button></th><td>${fmt(w)}</td><td>${fmt(1.22/Math.sqrt(p))}</td></tr>`).join('')}</tbody></table><p id="mathread"></p></div>`;
 $('tools').innerHTML=`<div class="controls"><strong>α = ${fmt(-1/slope,4)}</strong><label><input type="checkbox" id="theory" ${theory?'checked':''}> Lei de Mathis</label><label><input type="checkbox" id="fit" ${fit?'checked':''}> Ajuste experimental</label></div>`;
 for(const key of ['theory','fit'])$(key).oninput=()=>{theory=$('theory').checked;fit=$('fit').checked;drawMathis()};
 bindGroup('pick',k=>selectPoint(+k));
 $('story').innerHTML=`<strong>100 vezes mais perda.</strong> A janela caiu de ${fmt(p5[0].w)} para ${fmt(p5[3].w)} pacotes, uma redução por um fator de ${fmt(p5[0].w/p5[3].w)}. A lei de Mathis prevê um fator de 10.`;
 $('explain').innerHTML='<p>Os dois eixos são logarítmicos. A previsão é W = 1,22 / √p, com p em fração. A reta ajustada aos quatro pontos usa ln W = a + b ln p e α = −1/b. Na teoria, b = −0,5 e α = 2.</p><p>Retiramos os 20 s iniciais. Cada barra representa o intervalo de confiança de 95% da média usando a distribuição t de Student entre repetições. Para comparar os ambientes, ajustamos quatro médias em ambos. O ajuste alternativo com as 12 rodadas individuais do UML, citado no relatório, dá α = 1,9841. Para o UML, usamos os valores arredondados publicados na tabela por rodada.</p>';
 $('source').textContent=env+' · '+p5[0].values.length+' repetições por ponto · RTT de 100 ms · 50 Mb/s';
}
function drawMathis(){
 const {p5,slope,inter}=dados[env],xs=p5.map(r=>r.p);
 const g=graph('loss',xs,[6,10,20,40,60,110],'Probabilidade de perda por pacote','Janela média (pacotes)',x=>['2×10⁻⁴','10⁻³','5×10⁻³','2×10⁻²'][xs.indexOf(x)],String,true);
 const {X,Y}=g;
 let d='';
 if(fit)d+=line(X(xs[0]),Y(Math.exp(inter)*xs[0]**slope),X(xs[3]),Y(Math.exp(inter)*xs[3]**slope),teal,2.4);
 if(theory)d+=line(X(xs[0]),Y(1.22/Math.sqrt(xs[0])),X(xs[3]),Y(1.22/Math.sqrt(xs[3])),orange,2.2,'7 5');
 for(const {p,w,half} of p5){
  let x=X(p),a=Y(w-half),b=Y(w+half);
  d+=line(x,a,x,b,purple,2)+line(x-6,a,x+6,a,purple,2)+line(x-6,b,x+6,b,purple,2)+dot(x,Y(w),purple,5.5);
 }
 g.show(d,p=>selectPoint(xs.reduce((b,a,i)=>Math.abs(Math.log(a/p))<Math.abs(Math.log(xs[b]/p))?i:b,0)),true);
 selectPoint(point);
}
function selectPoint(i){
 point=i;
 const {w,p,half}=dados[env].p5[i],{X,Y}=axisMap.loss;
 $('lossOverlay').innerHTML=`<circle cx="${X(p)}" cy="${Y(w)}" r="11" stroke="${purple}" fill="none" stroke-width="1.5"/>`;
 for(let j=0;j<4;j++)$('pt'+j).classList.toggle('active',j===i);
 $('mathread').innerHTML=`Para <strong>${fmt(p*100,2)}%</strong> de perda, o IC de 95% vai de ${fmt(w-half)} a ${fmt(w+half)} pacotes. O erro relativo frente à previsão é de ${fmt(100*Math.abs(w*Math.sqrt(p)/1.22-1))}%.`;
}
$('download').onclick=()=>{
 let csv=[];
 if(tab==='chiu'||tab==='decomp')csv=[['tempo_s','janela1_pacotes','janela2_pacotes','U','I','D_IS'],...values.map(([k,...v])=>[k/100,...v])];
 else if(tab==='mathis')csv=[['p','media','IC95_inf','IC95_sup','Mathis','ajuste'],...dados[env].p5.map(({p,w,half})=>[p,w,w-half,w+half,1.22/Math.sqrt(p),Math.exp(dados[env].inter)*p**dados[env].slope])];
 else{
  csv=[['buffer_pacotes','repeticao','tempo_s',mode==='rtt'?'rtt_ms':'janela_pacotes']];
  for(const q of qvals()){let p=dados[env].p2[q];for(const [k,w] of p[mode])csv.push([q,p.rep,k/100,w])}
 }
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([csv.map(r=>r.join(',')).join('\n')+'\n'],{type:'text/csv;charset=utf-8'}));
 a.download='reno-'+env+'-'+tab+(tab==='mathis'?'':tab==='buffer'?'-'+mode+'-'+which:'-rep'+repPorAmbiente[env])+'.csv';
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
};
setup();nav();
