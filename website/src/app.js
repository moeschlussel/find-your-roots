'use strict';

const worldLand = 'WORLD_MAP_PATH';

const hosted = Boolean(window.archiveAccount);
const canContribute = !hosted || window.archiveAccount.role !== 'reader';
const saveItem = (kind,id) => hosted ? hostedSave(kind,id) : '';
const data = JSON.parse(document.querySelector('#archive-data').textContent);
const main = document.querySelector('main');
const dialog = document.querySelector('#dialog');
const dialogBody = document.querySelector('#dialog-body');
const people = new Map(data.people.map(person => [person.id, person]));
const starting = hosted&&people.has(window.archiveAccount.preferred)?window.archiveAccount.preferred:data.root;
const sources = new Map(data.sources.map(source => [source.id, source]));
const places = new Map(data.places.map(place => [place.id, place]));
const nav = [
  ['tree','Tree'], ['directory','People'], ['cousins','Cousins'], ['time','Time'],
  ['atlas','Atlas'], ['stories','Stories'], ['archive','Archive'],
  ['whiteboard','Whiteboard'], ['questions','Questions'], ['tour','Tour'],
];
const viewNames = new Map([...nav, ['profile','Profile'], ['review','Correction review']]);
if(hosted) viewNames.set('saved','Saved items');
const state = {
  root:starting, mode:'Branches', open:new Set([starting]), zoom:1, proposed:true,
  profileTab:'Story', search:'', archiveSearch:'', kind:'All', cousin:starting,
  degree:2, removed:false, place:'', year:null, notes:[], review:'new',
  generation:4, atlasView:'Routes', atlasZoom:1, dateLimit:null, tourStep:0,
};
const years = data.people.flatMap(p => [p.birth,p.death]).filter(Number.isInteger);
const first = years.length ? Math.min(...years) : null;
const last = years.length ? Math.max(...years) : null;
const routeYears = data.routes.map(r => r.year).filter(Number.isInteger);
const minRoute = routeYears.length ? Math.min(...routeYears) : null;
const maxRoute = routeYears.length ? Math.max(...routeYears) : null;
let current = 'tree';
let argument = '';
let focusReturn = null;

const esc = value => String(value ?? '').replace(/[&<>"']/g, char =>
  ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[char]);
const initials = p => p.name.trim().split(/\s+/).slice(0,2).map(part => part[0] || '').join('');
const dates = p => [p.birth || '?',p.death || '?'].join('–');
const button = (label,action,value='', attrs='') => action==='note'&&!canContribute?'': `<button type="button" data-action="${action}" data-value="${esc(value)}" ${attrs}>${label}</button>`;
const active = enabled => `aria-pressed="${Boolean(enabled)}"`;
const status = certainty => `<span class="tag ${certainty==='proposed'?'proposed':''}">${certainty==='proposed'?'Proposed':'Documented'}</span>`;
const face = (p,large=false) => `<span class="portrait${large?' large':''}" aria-hidden="true">${esc(initials(p))}</span>`;
const blank = message => `<p class="blank">${esc(message)}</p>`;
const select = (label,id,options,value) =>
  `<label>${label}<select id="${id}">${options.map(([i,n]) => `<option value="${esc(i)}"${String(i)===String(value)?' selected':''}>${esc(n)}</option>`).join('')}</select></label>`;
const peopleOptions = () => [...data.people].sort((a,b)=>a.name.localeCompare(b.name)).map(p=>[p.id,p.name]);
const intro = (label,title,text,action='') => `<div class="lead"><div><p class="eyebrow">${esc(label)}</p><h1>${esc(title)}</h1>${text?`<p>${esc(text)}</p>`:''}</div>${action}</div>`;
const section = (title,content,id='') => `<section class="section"${id?` id="section-${id}"`:''}><h2>${esc(title)}</h2>${content}</section>`;
const personCards = (ids,detail='') => ids.map(id => {
  const p = people.get(id);
  return button(`${face(p)}<span><b>${esc(p.name)}</b><small>${dates(p)}${detail?` · ${esc(detail)}`:''}</small></span>`,'person',id,'class="personcard"');
}).join('');
function originalLinks(source){
  return [['url','Open source'],['collectionUrl','Browse collection']]
    .filter(([key])=>/^https?:\/\//i.test(source[key]||''))
    .map(([key,label])=>`<a class="jump" href="${esc(source[key])}" target="_blank" rel="noopener noreferrer" aria-label="${label} · ${esc(source.title)}">${label} ↗</a>`).join(' ');
}
const sourceButtons = ids => `<div class="row">${[...new Set(ids)].map(id=>button(esc(sources.get(id).title),'source',id)+originalLinks(sources.get(id))).join('')}</div>`;
const bloodLink = link => !link.role||link.role==='parent'||link.role==='biological';
const parentsOf = (id,allow=false) => data.relations.filter(r=>r.child===id&&(allow||r.certainty==='documented'));
const childLinks = (id,allow=false) => data.relations.filter(r=>r.parent===id&&(allow||r.certainty==='documented'));
function go(view,id=''){
  const hash = `#${view}${id?`/${encodeURIComponent(id)}`:''}`;
  if(location.hash===hash) render(false);
  else location.hash=hash;
}
function show(content){
  if(!dialog.open) focusReturn = document.activeElement;
  dialogBody.innerHTML=content;
  if(!dialog.open) dialog.showModal();
  (dialogBody.querySelector('input, textarea') || dialogBody.querySelector('button'))?.focus();
}
function heading(title){
  return `<div class="dialog-heading"><h2 id="dialog-title">${esc(title)}</h2>${button('Close','close')}</div>`;
}
dialog.setAttribute('aria-labelledby','dialog-title');
dialog.addEventListener('close',()=>{ if(focusReturn?.isConnected) focusReturn.focus(); });
const announce = text => { document.querySelector('#announce').textContent=text; };
function title(){
  document.title=`${viewNames.get(current)} · ${data.title}`;
  document.querySelector('#brand').textContent=data.title;
  if(hosted) hostedControls();
  else document.querySelector('#edition').textContent=data.edition;
  document.querySelector('#nav').innerHTML=nav.map(([id,label])=>
    `<a href="#${id}"${current===id?' aria-current="page"':''}>${label}</a>`).join('');
}
function render(move=true){
  if(move){
    const [view='',value=''] = location.hash.slice(1).split('/');
    if(view==='main') return;
    current=viewNames.has(view)?view:'tree';
    try{argument=decodeURIComponent(value);}catch{argument='';}
  }
  title();
  const views={tree,directory,cousins,time,atlas,stories,archive,whiteboard,questions,profile,review,tour,saved:hosted?hostedSaved:undefined};
  main.innerHTML=views[current]();
  const canvas=main.querySelector('.canvas');
  if(canvas) canvas.scrollLeft=(canvas.scrollWidth-canvas.clientWidth)/2;
  if(move){
    document.querySelector('#nav [aria-current=page]')?.scrollIntoView({block:'nearest',inline:'nearest'});
    window.scrollTo(0,0);
    main.focus({preventScroll:true});
  }
}
function refresh(target){
  const action=target?.dataset.action;
  const value=target?.dataset.value;
  const id=target?.id;
  render(false);
  if(id) document.getElementById(id)?.focus({preventScroll:true});
  else if(action) [...main.querySelectorAll('[data-action]')].find(e=>e.dataset.action===action&&e.dataset.value===value)?.focus({preventScroll:true});
}
function chartNode(id,x,y,isRoot=false){
  const p=people.get(id);
  return `<g role="button" tabindex="0" data-action="person" data-value="${id}" aria-label="${esc(p.name)}" transform="translate(${x} ${y})">
    <circle class="face" r="${isRoot?27:20}"></circle><text text-anchor="middle" y="4">${esc(initials(p))}</text>
    <text text-anchor="middle" y="${isRoot?46:36}">${esc(p.name)}</text><text class="date" text-anchor="middle" y="${isRoot?62:51}">${dates(p)}</text>
  </g>`;
}
function chartEdge(x1,y1,x2,y2,certainty){
  const mid=(y1+y2)/2;
  return `<path class="edge ${certainty==='proposed'?'proposed':''}" d="M${x1} ${y1} V${mid} H${x2} V${y2}"/>`;
}
function branchChart(){
  const nodes=[], edges=[];
  const root=state.root;
  const direct=parentsOf(root,state.proposed);
  const grand=direct.flatMap((relation,index)=>parentsOf(relation.parent,state.proposed).map(link=>({link,index})));
  let top=grand.length?72:60;
  if(grand.length){
    const coords=grand.map(({link,index},i)=>{
      const x=130+(500*(i+.5)/grand.length);
      edges.push(chartEdge(x,top+55,380+(index-(direct.length-1)/2)*190,145,link.certainty));
      return chartNode(link.parent,x,top);
    });
    nodes.push(...coords);
  }
  direct.forEach((link,index)=>{
    const x=380+(index-(direct.length-1)/2)*190;
    const y=grand.length?165:top;
    nodes.push(chartNode(link.parent,x,y));
    edges.push(chartEdge(x,y+55,380,224,link.certainty));
  });
  const depthRows=[];
  let layer=[{id:root,x:380,y:250}];
  for(let depth=0;depth<4;depth++){
    const next=layer.flatMap(n=>state.open.has(n.id)?childLinks(n.id,state.proposed).map(link=>({link,n})):[]);
    if(!next.length) break;
    const width=Math.max(760,next.length*120+80);
    layer=next.map(({link,n},index)=>{
      const x=(index+.5)*width/next.length+(760-width)/2, y=344+depth*91;
      edges.push(chartEdge(n.x,n.y+(depth===0?65:54),x,y-20,link.certainty));
      return {id:link.child,x,y};
    });
    depthRows.push(layer);
  }
  const width=Math.max(760,...depthRows.map(row=>row.length*120+80));
  const height=depthRows.length?depthRows.at(-1)[0].y+70:345;
  const chart=`<svg class="chart" role="group" aria-label="Interactive family branch" viewBox="${(760-width)/2} 0 ${width} ${height}" style="min-width:${Math.round(width*.74*state.zoom)}px;width:${state.zoom*100}%">
    ${edges.join('')}${nodes.join('')}${chartNode(root,380,250,true)}
    ${depthRows.flat().map(({id,x,y})=>chartNode(id,x,y)).join('')}
  </svg>`;
  const trail=[root,...depthRows.flat().map(n=>n.id)];
  const expand=[...new Set(trail)].filter(id=>childLinks(id,state.proposed).length);
  return chart+(expand.length?`<div class="skytools"><div class="stack">${expand.map(id=>button(
    `${state.open.has(id)?'−':'+'} ${esc(people.get(id).name)}`,'expand',id,active(state.open.has(id)))).join('')}</div></div>`:'');
}
function descendantChart(){
  const nodes=[],edges=[];
  const levels=[[{id:state.root,parent:0,certainty:'documented'}]];
  for(let depth=1;depth<state.generation;depth++){
    const row=levels[depth-1].flatMap((entry,parent)=>childLinks(entry.id,state.proposed)
      .map(link=>({id:link.child,parent,certainty:link.certainty})));
    if(!row.length) break;
    if(row.length>250) return blank('This generation contains more than 250 paths. Select a closer starting relative or reduce the generation limit.');
    levels.push(row);
  }
  const width=Math.max(760,...levels.map(row=>row.length*125));
  const position=(level,index)=>[(index+.5)*width/levels[level].length,64+level*110];
  levels.forEach((row,level)=>row.forEach((p,i)=>{
    const [x,y]=position(level,i);
    nodes.push(chartNode(p.id,x,y,level===0));
    if(level){
      const [fromX,fromY]=position(level-1,p.parent);
      edges.push(chartEdge(fromX,fromY+(level===1?65:54),x,y-20,p.certainty));
    }
  }));
  return `<svg class="chart" role="group" aria-label="Descendant tree" viewBox="0 0 ${width} ${Math.max(315,levels.length*110+30)}" style="min-width:${Math.round(width*.74)}px;width:${state.zoom*100}%">${edges.join('')}${nodes.join('')}</svg>`;
}
function bigTree(){
  const root=state.root,nodes=[],edges=[];
  const visited=new Set([root]);
  const rows=[[{id:root,parent:0,certainty:'documented'}]];
  for(let depth=1;depth<state.generation;depth++){
    const row=rows[depth-1].flatMap((entry,parent)=>[
      ...parentsOf(entry.id,state.proposed).map(link=>({id:link.parent,parent,certainty:link.certainty})),
      ...childLinks(entry.id,state.proposed).map(link=>({id:link.child,parent,certainty:link.certainty})),
    ]).filter(entry=>{
      if(visited.has(entry.id)) return false;
      visited.add(entry.id);
      return true;
    });
    if(!row.length) break;
    if(row.length>250) return blank('Select a closer relative or lower the generation limit.');
    rows.push(row);
  }
  const width=Math.max(760,...rows.map(row=>row.length*125));
  const point=(depth,index)=>[(index+.5)*width/rows[depth].length,65+110*depth];
  rows.forEach((row,depth)=>row.forEach((entry,i)=>{
    const [x,y]=point(depth,i);
    nodes.push(chartNode(entry.id,x,y,depth===0));
    if(depth){
      const [fromX,fromY]=point(depth-1,entry.parent);
      edges.push(chartEdge(fromX,fromY+(depth===1?65:54),x,y-20,entry.certainty));
    }
  }));
  return `<svg class="chart" role="group" aria-label="Connected family tree by distance from the starting person" viewBox="0 0 ${width} ${Math.max(315,rows.length*110+30)}" style="min-width:${Math.round(width*.74)}px;width:${state.zoom*100}%">${edges.join('')}${nodes.join('')}</svg>`;
}
function constellation(circle){
  const nodes=[],edges=[],root=state.root;
  const seen=new Set([root]);
  const genealogy=[...parentsOf(root,state.proposed).map(r=>[r.parent,r]),...childLinks(root,state.proposed).map(r=>[r.child,r])];
  const direct=genealogy.filter(([id])=>{if(seen.has(id))return false;seen.add(id);return true;});
  nodes.push(chartNode(root,380,215,true));
  direct.forEach(([id,link],index)=>{
    const angle=-Math.PI/2+index*2*Math.PI/direct.length;
    const radius=circle?168:index%2?152:178;
    const x=380+Math.cos(angle)*(radius*1.55),y=215+Math.sin(angle)*radius;
    edges.push(`<path class="edge ${link.certainty==='proposed'?'proposed':''}" d="M380 215 L${x} ${y}"/>`);
    nodes.push(chartNode(id,x,y));
  });
  return `<svg class="chart" role="group" aria-label="${circle?'Circle tree':'Sky tree'}" viewBox="0 0 760 465" style="width:${state.zoom*100}%">
    ${circle?'<ellipse cx="380" cy="215" rx="260" ry="168" fill="none" stroke="#8ea4c080"/>':''}${edges.join('')}${nodes.join('')}</svg>`;
}
function pedigreeChart(fan){
  const levels=[];
  let row=[{id:state.root,slot:0,edge:null}];
  for(let depth=0;depth<state.generation&&row.length;depth++){
    levels.push(row);
    row=row.flatMap(({id,slot})=>parentsOf(id,!fan&&state.proposed).slice(0,2).map((link,i)=>({
      id:link.parent,slot:slot*2+i,edge:{link,slot},
    })));
  }
  const maxDepth=levels.length-1;
  const wide=maxDepth>3;
  const center=wide?Math.max(380,(2**maxDepth)*34):380;
  const base=wide?maxDepth*106+64:320;
  const width=fan?center*2:Math.max(760,210+maxDepth*178);
  const height=fan?base+90:Math.max(410,...levels.map(row=>row.length*67+50));
  const yRadius=wide?100:86;
  const xRadius=wide?(center-65)/maxDepth:85;
  function point(depth,slot){
    const slots=2**depth;
    const peers=levels[depth];
    if(!fan) return [100+depth*178,height/2+(peers.findIndex(n=>n.slot===slot)-(peers.length-1)/2)*64];
    if(depth===0) return [center,base];
    const angle=Math.PI+(slot+.5)*Math.PI/slots;
    return [center+Math.cos(angle)*depth*xRadius,base+Math.sin(angle)*depth*yRadius];
  }
  const bands=fan?levels.slice(1).map((_,index)=>{
    const rx=(index+1)*xRadius,ry=(index+1)*yRadius;
    return `<path d="M${center-rx} ${base} A${rx} ${ry} 0 0 1 ${center+rx} ${base}" stroke="#8ea4c04a" fill="none"/>`;
  }).join(''):'';
  const edges=levels.flatMap((entries,depth)=>entries.filter(n=>n.edge).map(({slot,edge})=>{
    const [x,y]=point(depth,slot),[a,b]=point(depth-1,edge.slot);
    return `<path class="edge ${edge.link.certainty==='proposed'?'proposed':''}" d="M${a} ${b} L${x} ${y}"/>`;
  })).join('');
  return `<svg class="chart" role="group" aria-label="${fan?'Ancestor fan':'Pedigree chart'}" viewBox="0 0 ${width} ${height}" style="min-width:${Math.round(width*.74)}px;width:${state.zoom*100}%">
    ${bands}${edges}${levels.flatMap((entries,depth)=>entries.map(({id,slot})=>chartNode(id,...point(depth,slot),depth===0))).join('')}
  </svg>`;
}
function tree(){
  const root=people.get(state.root);
  const open=data.questions[0];
  const charts={Branches:branchChart,Pedigree:()=>pedigreeChart(false),Fan:()=>pedigreeChart(true),Descendants:descendantChart,'Big tree':bigTree,Sky:()=>constellation(false),Circle:()=>constellation(true)};
  const art=charts[state.mode]();
  const pick=select('','tree-root',peopleOptions(),state.root).replace('<select','<select aria-label="Tree starting person"');
  return `<div class="wrap">${intro('Family explorer','The family tree','Choose a starting person, explore a branch, and select any relative to see their evidence.')}`
    + `<div class="treegrid"><section class="sky" aria-label="Tree workspace"><div class="skytools">
    <div class="stack">${Object.keys(charts).map(mode=>button(mode,'mode',mode,active(mode===state.mode))).join('')}</div>
    ${pick}${['Pedigree','Fan','Descendants','Big tree'].includes(state.mode)?select('','tree-generation',Array.from({length:6},(_,index)=>[index+2,`${index+2} generations`]),state.generation).replace('<select','<select aria-label="Generations"'):''}</div><div class="canvas">${art}</div><div class="skytools">
    <div class="stack">${button('−','zoom','out','aria-label="Zoom out"')}${button('+','zoom','in','aria-label="Zoom in"')}${button('Fit','zoom','fit')}</div>
    ${state.mode==='Fan'?'<span>Documented ancestors only</span>':button(state.proposed?'Hide proposed links':'Show proposed links','proposed','',active(state.proposed))}
    </div><div class="legend"><span><i class="line"></i>Documented relationship</span><span><i class="line dash"></i>Proposed connection</span></div></section>
    <aside class="treeaside"><article class="paper"><p class="eyebrow">Starting person</p><div class="row section">${face(root,true)}<div><h2>${esc(root.name)}</h2><small>${dates(root)} · ${esc(root.birthplace)}</small></div></div><p>${esc(root.summary)}</p>${button('View profile preview →','person',root.id,'class="jump"')}</article>
    <article class="paper"><p class="eyebrow">Research Whiteboard</p><h3>${open?esc(open.title):'Open research'}</h3><p>${open?esc(open.text):'Reviewed questions can be added to this case.'}</p><a class="jump" href="#whiteboard">See the evidence →</a></article></aside></div></div>`;
}
function preview(id){
  const p=people.get(id);
  const items=data.sources.filter(item=>item.people.includes(id));
  const storyCount=data.stories.filter(story=>story.people.includes(id)).length;
  const count=(value,label)=>`${value} ${label}${value===1?'':'s'}`;
  show(`${heading(p.name)}<div class="row">${face(p,true)}<span>${dates(p)}<br><small>${esc(p.birthplace)}</small></span></div>
    <p class="hint">${esc(p.summary)}</p><p class="credits">${count(items.length,'archive item')} · ${storyCount} ${storyCount===1?'story':'stories'}</p>
    <div class="row">${button('View full profile →','profile',id,'class="primary"')}${button('Start tree here','reroot',id)}${button('Cousins','person-cousins',id)}${saveItem('person',id)}</div>`);
}
function relationCards(id){
  const links=[...parentsOf(id,true),...childLinks(id,true)];
  const partners=(data.partnerships||[]).filter(pair=>pair.people.includes(id));
  return links.map(r=>`<article class="paper">${status(r.certainty)}<p class="hint">${r.child===id?'Parent':'Child'}${r.role&&r.role!=='parent'?` · ${esc(r.role)}`:''}</p>
    ${personCards([r.child===id?r.parent:r.child])}<p class="hint">${esc(r.note)}</p>${sourceButtons([r.source])}</article>`).join('')
    + partners.map(pair=>`<article class="paper">${status(pair.certainty)}<p class="hint">${esc(pair.role||'Partner')}</p>
    ${personCards(pair.people.filter(person=>person!==id))}<p class="hint">${esc(pair.note)}</p>${sourceButtons([pair.source])}</article>`).join('')
    || blank('No family connections have been reviewed.');
}
function artwork(source){
  if(hosted&&source.asset&&source.assetType==='image') return `<div class="artifact"><img src="/api/media/${esc(source.asset)}" alt="${esc(source.alt||source.title)}"></div>`;
  if(source.image) return `<div class="artifact"><img src="${esc(source.image)}" alt="${esc(source.alt||source.title)}"></div>`;
  if(source.art==='quay') return `<div class="artifact photo"><svg viewBox="0 0 300 120" role="img" aria-label="Fictional illustration of the quay"><rect width="300" height="120" fill="#d7b98b"/><circle cx="232" cy="30" r="16" fill="#f2dab0"/><path d="M0 75 55 31 87 64 115 39 161 75 183 53 241 84 300 71V120H0Z" fill="#77624d"/><path d="M0 89 Q93 71 155 89 T300 91 V120 H0Z" fill="#586971"/><path d="m113 89 62 0 -10 11 -41 0z" fill="#302c28"/><path d="M143 87V68l18 19z" fill="#f0dfba"/><path d="M0 106H102m78-1h84m-30 8h66" stroke="#d5c19f" fill="none"/></svg><span>Fictional illustration</span></div>`;
  if(!data.fictional) return '';
  return `<div class="artifact ${source.kind==='Gravestone'?'stone':''}"><small>FICTIONAL TRANSCRIPTION</small><b>${esc(source.title)}</b><span>${esc(source.date)}</span></div>`;
}
function recordCard(source){
  return `<article class="paper">${artwork(source)}<p class="eyebrow">${esc(source.kind)} · ${esc(source.date)}</p><h3>${esc(source.title)}</h3><p>${esc(source.credit)} · ${esc(source.locator)}</p>${originalLinks(source)} ${button('Open item →','source',source.id,'class="jump"')}</article>`;
}
function storyCard(story){
  return `<article class="paper"><p class="eyebrow">${esc(story.year)}</p><h2>${esc(story.title)}</h2><p>${esc(story.text)}</p><div class="hint">${sourceButtons(story.sources)}</div>${saveItem('story',story.id)}<div class="cardlist">${personCards(story.people)}</div></article>`;
}
function profile(){
  const p=people.get(argument);
  if(!p) return `<div class="wrap">${intro('People','Profile unavailable','Choose a person from the directory.')}<a href="#directory">Open People</a></div>`;
  const photos=data.sources.filter(s=>s.kind==='Photo'&&s.people.includes(p.id));
  const records=data.sources.filter(s=>s.kind!=='Photo'&&s.people.includes(p.id));
  const events=data.events.filter(e=>e.people.includes(p.id));
  const relatedStories=data.stories.filter(s=>s.people.includes(p.id));
  const place=places.get(p.place);
  const tabs=['Story','Family','Life events','Photos','Records'];
  const content={
    Story:`<p>${esc(p.summary)}</p>${section('Sourced stories',relatedStories.length?`<div class="grid">${relatedStories.map(storyCard).join('')}</div>`:blank('No reviewed story yet.'))}
      ${section('Gravestone & burial',records.some(s=>s.kind==='Gravestone')?`<div class="grid">${records.filter(s=>s.kind==='Gravestone').map(recordCard).join('')}</div>`:blank('No burial record in this edition.'))}`,
    Family:`<div class="grid">${relationCards(p.id)}</div>`,
    'Life events':eventCards(events)+(place?button(`Open ${esc(place.name)} in Atlas`,'place',place.id):''),
    Photos:photos.length?`<div class="grid">${photos.map(recordCard).join('')}</div>`:blank('No approved photos in this edition.'),
    Records:records.length?`<div class="grid">${records.map(recordCard).join('')}</div>`:blank('No records in this edition.'),
  };
  return `<div class="wrap profile"><div class="row"><a href="#directory">← People</a>${button('Show on tree','reroot',p.id)}${button('Draft a correction','note',`person:${p.id}`)}${saveItem('person',p.id)}${hosted?button('Use as my starting person','hosted-start',p.id):''}</div><div class="profilehead">${face(p,true)}
    <div><h1>${esc(p.name)}</h1><p>${dates(p)} · ${esc(p.birthplace)}</p></div></div><div class="tabs" role="group" aria-label="Profile sections">${tabs.map(tab=>button(tab,'profile-tab',tab,active(tab===state.profileTab))).join('')}</div>${content[state.profileTab]}</div>`;
}
function matching(text,query){
  return text.normalize('NFD').replace(/\p{Diacritic}/gu,'').toLocaleLowerCase().includes(
    query.trim().normalize('NFD').replace(/\p{Diacritic}/gu,'').toLocaleLowerCase());
}
function directoryResults(){
  const ids=data.people.filter(p=>matching([p.name,p.birthplace,p.birth,p.death,...(p.aliases||[])].join(' '),state.search))
    .sort((a,b)=>a.name.localeCompare(b.name)).map(p=>p.id);
  return personCards(ids)||blank('No matching people. Try a shorter name, place or year.');
}
function directory(){
  return `<div class="wrap">${intro('Directory','People','Search by name, variant, place or year.')}`
    +`<div class="toolbar"><label>Search people<input type="search" id="people-search" value="${esc(state.search)}" placeholder="Name, place or year"></label></div><div id="people-results" class="grid">${directoryResults()}</div></div>`;
}
function lineDistances(id){
  const distances=new Map();
  const queue=[[id,[id]]];
  for(let index=0;index<queue.length;index++){
    const [person,path]=queue[index];
    if(distances.has(person)) continue;
    distances.set(person,path);
    for(const link of parentsOf(person).filter(bloodLink)) queue.push([link.parent,[...path,link.parent]]);
  }
  return distances;
}
function cousinMatch(root, candidate){
  const a=lineDistances(root), b=lineDistances(candidate);
  if(a.has(candidate)||b.has(root)) return null;
  const common=[...a].filter(([id])=>b.has(id)).map(([id,path])=>({id,left:path.length-1,right:b.get(id).length-1}));
  common.sort((first,second)=>(first.left+first.right)-(second.left+second.right));
  const top=common[0];
  if(!top||Math.min(top.left,top.right)<2) return null;
  return {degree:Math.min(top.left,top.right)-1,removed:Math.abs(top.left-top.right),ancestor:top.id,left:a.get(top.id),right:b.get(top.id)};
}
function cousins(){
  const matches=data.people.filter(p=>p.id!==state.cousin).map(p=>[p,cousinMatch(state.cousin,p.id)])
    .filter(([,link])=>link&&link.degree<=state.degree&&(state.removed||!link.removed));
  return `<div class="wrap">${intro('Relationships','Cousins','Find relatives who share an ancestor through documented parent links.')}
    <div class="toolbar">${select('Starting person','cousin-root',peopleOptions(),state.cousin)}
    ${select('Through degree','degree',[[1,'First cousins'],[2,'Second cousins'],[3,'Third cousins'],[4,'Fourth cousins']],state.degree)}
    ${button('Include once or more removed','removed','',active(state.removed))}</div>
    <div class="grid">${matches.map(([p,l])=>`<article class="paper">${personCards([p.id],`Degree ${l.degree}${l.removed?`, ${l.removed} removed`:''}`)}<p class="hint">Shared ancestor</p>${personCards([l.ancestor])}<details class="hint"><summary>Show relationship paths</summary><p>${l.left.map(id=>esc(people.get(id).name)).join(' → ')}</p><p>${l.right.map(id=>esc(people.get(id).name)).join(' → ')}</p></details></article>`).join('')||blank('No documented cousins match these filters. Proposed links are kept in Family and Whiteboard.')}</div></div>`;
}
function eventCards(events){
  return events.length?`<div class="grid">${[...events].sort((a,b)=>a.year-b.year).map(e=>`<article class="paper"><p class="eyebrow">${esc(e.year)}</p><h3>${esc(e.title)}</h3>
    <div class="cardlist">${personCards(e.people)}</div><div class="hint row">${e.source?sourceButtons([e.source]):''}${e.place?button(esc(places.get(e.place).name),'place',e.place):''}</div></article>`).join('')}</div>`:blank('No dated events in this edition.');
}
function time(){
  const scale=Math.max(1,last-first);
  const rows=[...data.people].filter(p=>p.birth&&p.death).sort((a,b)=>a.birth-b.birth).map(p=>
    `<div class="barrow">${button(esc(p.name),'person',p.id)}<div class="track" aria-label="${esc(p.name)} ${dates(p)}" title="${dates(p)}"><span class="barfill" style="left:${(p.birth-first)/scale*100}%;width:${Math.max(.5,(p.death-p.birth)/scale*100)}%"></span></div></div>`).join('');
  return `<div class="wrap">${intro('Timeline','Lifetimes','Read lifespans alongside events with records and places.')}
   ${rows?`<section class="paper"><h2>${first}–${last}</h2>${rows}</section>`:blank('No complete lifespans recorded.')}
   ${first!==null&&first!==last?`<div class="toolbar section"><label>Events through <output id="time-year">${state.dateLimit??last}</output><input type="range" id="date-limit" min="${first}" max="${last}" value="${state.dateLimit??last}" aria-label="Events through year"></label></div>`:''}
   ${section('What happened',eventCards(data.events.filter(e=>state.dateLimit===null||e.year<=state.dateLimit)))}</div>`;
}
function atlas(){
  const year=state.year??maxRoute;
  const routes=data.routes.filter(r=>r.year==null||year==null||r.year<=year);
  const selected=places.get(state.place);
  const atlasMode=`<div class="toolbar">${(worldLand?['Routes','World','Cities']:['Routes','Cities']).map(mode=>button(mode,'atlas-mode',mode,active(mode===state.atlasView))).join('')}</div>`;
  if(state.atlasView==='Cities') return `<div class="wrap">${intro('Migration & places','Atlas','Browse people, events and evidence by locality.')}${atlasMode}<div class="grid">${data.places.map(p=>{
    const atPlace=data.people.filter(person=>person.place===p.id).map(person=>person.id);
    const events=data.events.filter(event=>event.place===p.id);
    return `<article class="paper"><h2>${esc(p.name)}</h2><p>${esc(p.text)}</p><div class="cardlist">${personCards(atPlace)}</div>
      ${events.map(event=>`<p class="hint">${esc(event.year)} · ${esc(event.title)}</p>${event.source?sourceButtons([event.source]):''}`).join('')}
      ${button('Show on map','place-map',p.id,'class="jump"')}</article>`;
  }).join('')||blank('No reviewed cities in this edition.')}</div></div>`;
  if(state.atlasView==='World'){
    const coordinates=place=>[(place.longitude+180)*5/3,(90-place.latitude)*5/3];
    const points=data.places.filter(place=>Number.isFinite(place.latitude)&&Number.isFinite(place.longitude));
    const ids=new Set(points.map(place=>place.id));
    const mapped=routes.filter(route=>ids.has(route.fromId)&&ids.has(route.toId));
    const paths=mapped.map(route=>{
      const [x,y]=coordinates(places.get(route.fromId));
      let [a,b]=coordinates(places.get(route.toId));
      if(a-x>300) a-=600;
      if(x-a>300) a+=600;
      const style=route.certainty==='proposed'?'stroke="#9d6329" stroke-dasharray="6 5"':'stroke="#246966"';
      return [-600,0,600].map(offset=>`<path d="M${x+offset} ${y} L${a+offset} ${b}" ${style} stroke-width="1.5" fill="none"/>`).join('');
    }).join('');
    return `<div class="wrap">${intro('Migration & places','Atlas','Explore records and migration on the world map.')}${atlasMode}
      <div class="toolbar">${button('Zoom in','atlas-zoom','plus')}${button('Zoom out','atlas-zoom','minus')}${button('Fit map','atlas-zoom','fit')}</div>
      <div class="routebox map-pan"><svg role="group" aria-label="Geographic world map" viewBox="0 0 600 300" style="width:${state.atlasZoom*100}%">
        <rect width="600" height="300" fill="#e3eeeb"/><path d="${worldLand}" fill="#c5cec0" stroke="#bac7b9" stroke-width=".35"/>
        ${paths}${points.map(place=>{
          const [x,y]=coordinates(place);
          return `<g role="button" tabindex="0" data-action="place" data-value="${place.id}" aria-label="${esc(place.name)}">
            <circle cx="${x}" cy="${y}" r="${place.id===state.place?5:3}" fill="#214b45"/></g>`;
        }).join('')}</svg></div>
      <p class="credits">Base map: Natural Earth. Routes and pins are case evidence or labeled proposals.</p>
      <div class="toolbar">${points.map(place=>button(esc(place.name),'place',place.id,active(place.id===state.place))).join('')}</div>
      ${selected?`<article class="paper"><h2>${esc(selected.name)}</h2><p>${esc(selected.text)}</p><div class="grid">${personCards(data.people.filter(p=>p.place===selected.id).map(p=>p.id))}</div></article>`:''}
      ${section('Mapped journeys',mapped.length?`<div class="grid">${mapped.map(r=>`<article class="paper">${status(r.certainty)}<h3>${esc(r.title)}</h3><p>${esc(r.year)}</p>${sourceButtons([r.source])}</article>`).join('')}</div>`:blank('No routes join two geocoded places.'))}</div>`;
  }
  const path=routes.map(r=>{
    const a=places.get(r.fromId),b=places.get(r.toId);
    return `<path d="M${a.x*6} ${a.y*3} Q${(a.x+b.x)*3} ${(a.y+b.y)*1.5-38} ${b.x*6} ${b.y*3}" stroke="${r.certainty==='proposed'?'#9f652c':'#286c66'}" stroke-width="2.4" ${r.certainty==='proposed'?'stroke-dasharray="6 5"':''} fill="none"/>`;
  }).join('');
  return `<div class="wrap">${intro('Migration & places','Atlas','Follow recorded journeys and separate proposed routes. The map uses schematic positions.')}
    ${atlasMode}${maxRoute!==null?`<div class="toolbar"><label>Routes through <output id="atlas-year">${year}</output><input type="range" id="route-year" min="${minRoute}" max="${maxRoute}" value="${year}" aria-label="Routes through year"></label></div>`:''}
    ${data.places.length?`<div class="routebox"><svg viewBox="0 0 600 300" role="group" aria-label="Schematic migration map">
    <path d="M0 40 Q125 5 199 93T344 101Q484 25 600 88 V0H0ZM0 238 Q140 183 235 248T406 221Q531 168 600 236V300H0Z" fill="#d8ded0"/>
    <path d="M0 178Q116 152 191 178T345 168Q450 128 600 151" fill="none" stroke="#bdced0" stroke-width="11"/>${path}
    ${data.places.map(p=>`<g role="button" tabindex="0" data-action="place" data-value="${p.id}" aria-label="${esc(p.name)}"><circle cx="${p.x*6}" cy="${p.y*3}" r="${p.id===state.place?8:5}" fill="#285552"/><text x="${p.x*6}" y="${p.y*3-12}" text-anchor="middle">${esc(p.name)}</text></g>`).join('')}</svg></div>`:blank('No reviewed places in this edition.')}
    <div class="toolbar section">${data.places.map(p=>button(esc(p.name),'place',p.id,active(p.id===state.place))).join('')}</div>
    ${selected?`<article class="paper"><h2>${esc(selected.name)}</h2><p>${esc(selected.text)}</p><div class="grid">${personCards(data.people.filter(p=>p.place===selected.id).map(p=>p.id))}</div></article>`:''}
    ${section('Migration routes',routes.length?`<div class="grid">${routes.map(r=>`<article class="paper">${status(r.certainty)}<h3>${esc(r.title)}</h3><p>${esc(r.year)}</p><div class="cardlist">${personCards(r.people)}</div><div class="hint">${sourceButtons([r.source])}</div></article>`).join('')}</div>`:blank('No recorded routes in this range.'))}</div>`;
}
function tour(){
  const steps=data.tour||data.stories.map(story=>({title:story.title,text:story.text,people:story.people,sources:story.sources}));
  const step=steps[state.tourStep];
  return `<div class="wrap">${intro('Guided visit','Archive tour','Walk through selected stories, people and original evidence.')}`
    + (step?`<article class="paper"><p class="eyebrow">Stop ${state.tourStep+1} of ${steps.length}</p><h2>${esc(step.title)}</h2>
      <p>${esc(step.text)}</p>${hosted&&step.media?`<video class="tour-video" controls preload="metadata" src="/api/media/${esc(step.media)}" aria-label="${esc(step.title)}"></video>`:''}<div class="hint">${sourceButtons(step.sources||[])}</div><div class="cardlist">${personCards(step.people||[])}</div>
      <div class="toolbar section">${state.tourStep>0?button('Previous','tour-step','back'):''}
      ${state.tourStep+1<steps.length?button('Next stop','tour-step','next','class="primary"'):button('Restart tour','tour-step','start')}</div>
      </article>`:blank('No guided tour has been approved for this edition.'))+`</div>`;
}
function stories(){
  return `<div class="wrap">${intro('Family stories','Stories','Read the accounts alongside the people and records that support them.')}
    ${data.stories.length?`<div class="grid">${data.stories.map(storyCard).join('')}</div>`:blank('No reviewed stories in this edition.')}</div>`;
}
function archiveResults(){
  const list=data.sources.filter(s=>(state.kind==='All'||s.kind===state.kind)&&matching([s.title,s.date,s.locator,s.excerpt,s.credit].join(' '),state.archiveSearch));
  return list.map(recordCard).join('')||blank('No matching archive items.');
}
function archive(){
  const kinds=['All',...new Set(data.sources.map(s=>s.kind))];
  return `<div class="wrap">${intro('Sources & artifacts','Archive','Read citations, transcriptions, illustrations and linked profiles.')}
    <div class="toolbar"><label>Search archive<input type="search" id="archive-search" value="${esc(state.archiveSearch)}" placeholder="Title, year or reference"></label>
    ${select('Record type','source-kind',kinds.map(k=>[k,k]),state.kind)}</div><div class="grid" id="archive-results">${archiveResults()}</div></div>`;
}
function sourceMarks(id){
  const source=sources.get(id);
  const marks=source.marks||[];
  if(!marks.length) return '';
  const image=source.image||(hosted&&source.assetType==='image'?`/api/media/${source.asset}`:'');
  const pins=image?marks.map((mark,index)=>Number.isFinite(mark.x)&&Number.isFinite(mark.y)?
    `<button type="button" class="scan-pin" aria-label="View annotation ${index+1}" data-action="scan-mark" data-value="${index}" style="left:${mark.x}%;top:${mark.y}%">${index+1}</button>`:'').join(''):'';
  return `<section class="section"><h3>Record annotations</h3>${pins?`<div class="scan"><img src="${esc(image)}" alt="${esc(source.alt||source.title)}">${pins}</div>`:''}${marks.map((mark,index)=>`<details class="hint" id="scan-mark-${index}">
    <summary>${esc(mark.label)}</summary><p>${esc(mark.text)}</p>
    ${mark.people?.length?`<div class="cardlist">${personCards(mark.people)}</div>`:''}
    </details>`).join('')}</section>`;
}
function sourceView(id){
  const s=sources.get(id);
  show(`${heading(s.title)}${artwork(s)}${sourceMarks(id)}<p><b>${esc(s.kind)} · ${esc(s.date)}</b></p><p>${esc(s.excerpt)}</p><p class="credits">${esc(s.credit)} · ${esc(s.locator)}</p>${originalLinks(s)}
    <div class="cardlist">${personCards(s.people)}</div><div class="hint">${button('Draft a correction','note',`source:${id}`)}${saveItem('source',id)}${hosted&&s.asset?` <a href="/api/media/${esc(s.asset)}">Open private file</a>`:''}</div>`);
}
function questionCards(){
  return data.questions.length?`<div class="grid">${data.questions.map(q=>`<article class="paper"><span class="tag open">Open</span><h3>${esc(q.title)}</h3><p>${esc(q.text)}</p>
    <div class="hint">${sourceButtons(q.sources)}</div><div class="cardlist">${personCards(q.people)}</div>${button('Draft an answer','note',`question:${q.id}`,'class="jump"')}</article>`).join('')}</div>`:blank('No open questions in this edition.');
}
function questions(){
  return `<div class="wrap">${intro('Work in progress','Open questions','Start with the clues that could make the biggest difference.')}${questionCards()}</div>`;
}
function whiteboard(){
  const leads=data.relations.filter(r=>r.certainty==='proposed');
  return `<div class="wrap">${intro('Family research','Whiteboard','Findings, open links and the records that could settle them.')}
  <div class="index">${[['findings','Latest findings'],['links','Proposed links'],['records','Key records'],['branches','Other branches'],['cousins','Cousins'],['open','Open questions'],['library','Research notes']].map(([id,label])=>button(label,'section',id)).join('')}</div>
  ${section('Latest findings',data.stories.length?`<div class="grid">${data.stories.slice(-2).map(storyCard).join('')}</div>`:blank('No findings published in this edition.'),'findings')}
  ${section('Proposed links',leads.length?`<div class="grid">${leads.map(r=>`<article class="paper">${status(r.certainty)}<h3>${esc(people.get(r.parent).name)} → ${esc(people.get(r.child).name)}</h3><p>${esc(r.note)}</p><div class="hint">${sourceButtons([r.source])}</div><div class="cardlist">${personCards([r.parent,r.child])}</div></article>`).join('')}</div>`:blank('No proposed links in this edition.'),'links')}
  ${section('Key records',`<div class="grid">${data.sources.slice(0,3).map(recordCard).join('')}</div>`,'records')}
  ${section('Other branches',`<div class="grid">${personCards(data.people.filter(p=>p.id!==state.root&&parentsOf(p.id).length===0).map(p=>p.id))||blank('No additional starting branches.')}</div>`,'branches')}
  ${section('Cousins','<a href="#cousins">Browse documented cousin paths →</a>','cousins')}
  ${section('Open questions',questionCards(),'open')}
  ${section('Research notes','<a href="#archive">Browse source credits and exact record locators →</a>','library')}</div>`;
}
function contextLabel(context){
  const [type,id]=context.split(':');
  const entry=type==='person'?people.get(id):type==='source'?sources.get(id):data.questions.find(q=>q.id===id);
  return entry?.name||entry?.title||'Archive';
}
function note(context){
  if(!canContribute) return;
  if(hosted){hostedNote(context);return;}
  show(`${heading('Draft a correction')}<p class="hint">${esc(contextLabel(context))}</p>
    <p class="hint">This preview queues a draft in this tab. Export it to keep a copy. Closing or reloading the tab clears the queue.</p>
    <form class="form" id="note-form" data-context="${esc(context)}"><label>What should be checked?<textarea name="message" required maxlength="4000"></textarea></label>
    <button class="primary" type="submit">Add to local review queue</button></form>`);
}
function review(){
  if(hosted) return hostedInbox();
  const list=state.notes.filter(n=>n.status===state.review);
  return `<div class="wrap">${intro('Local session','Correction review','Review drafts in this tab, then export selected notes. This preview has no owner sign-in or shared inbox.')}
  <div class="toolbar">${['new','done'].map(s=>button(s==='new'?'New':'Reviewed','review-mode',s,active(state.review===s))).join('')}
    ${state.notes.length?button('Export local notes','export'):''}</div><div class="cardlist">
    ${list.map(n=>`<article class="paper"><h3>${esc(contextLabel(n.context))}</h3><p>${esc(n.text)}</p>${button(n.status==='new'?'Mark reviewed':'Reopen','note-status',n.id,'class="jump"')}</article>`).join('')||blank('No drafts in this view.')}</div></div>`;
}
function globalResults(query){
  if(!query.trim()) return blank('Enter a name, place, story or archive item.');
  const matches=data.people.filter(p=>matching([p.name,p.birthplace,...(p.aliases||[])].join(' '),query)).slice(0,8);
  const items=data.sources.filter(s=>matching(s.title,query)).slice(0,6);
  const towns=data.places.filter(p=>matching(p.name,query));
  const foundStories=data.stories.filter(s=>matching(s.title,query)).slice(0,5);
  return `${personCards(matches.map(p=>p.id))}${items.map(s=>button(esc(s.title),'source',s.id)).join('')}
    ${towns.map(t=>button(esc(t.name),'place',t.id)).join('')}${foundStories.map(s=>button(esc(s.title),'story',s.id)).join('')}`
    .trim()||blank('No results. Try a different spelling.');
}
function search(){
  show(`${heading('Search the archive')}<label class="form">Search<input id="global-search" type="search" placeholder="Names, places, stories and sources"></label>
    <div id="global-results" class="cardlist searchResults">${globalResults('')}</div>`);
}
function exportNotes(){
  const payload=JSON.stringify({edition:data.edition,notes:state.notes},null,2);
  const url=URL.createObjectURL(new Blob([payload],{type:'application/json'}));
  const link=document.createElement('a');
  link.href=url;
  link.download='correction-drafts.json';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
const actions={
  'tour-step':(direction,el)=>{state.tourStep=direction==='start'?0:state.tourStep+(direction==='next'?1:-1);refresh(el);},
  'atlas-zoom':(direction,el)=>{state.atlasZoom=direction==='fit'?1:Math.max(1,Math.min(3,state.atlasZoom+(direction==='plus'?.5:-.5)));refresh(el);},
  'atlas-mode':(mode,el)=>{state.atlasView=mode;refresh(el);},
  'place-map':id=>{state.atlasView='Routes';state.place=id;render(false);},
  search,close:()=>dialog.close(),person:preview,source:sourceView,note,
  profile:id=>{state.profileTab='Story';if(dialog.open) dialog.close();go('profile',id);},
  reroot:id=>{state.root=id;state.open=new Set([id]);state.zoom=1;if(dialog.open) dialog.close();go('tree');},
  'person-cousins':id=>{state.cousin=id;if(dialog.open) dialog.close();go('cousins');},
  'profile-tab':(tab,el)=>{state.profileTab=tab;refresh(el);},
  mode:(mode,el)=>{state.mode=mode;state.zoom=1;refresh(el);},
  expand:(id,el)=>{state.open.has(id)?state.open.delete(id):state.open.add(id);refresh(el);},
  proposed:(_,el)=>{state.proposed=!state.proposed;refresh(el);},
  removed:(_,el)=>{state.removed=!state.removed;refresh(el);},
  zoom:(direction,el)=>{state.zoom=direction==='fit'?1:Math.max(.75,Math.min(2,state.zoom+(direction==='in'?.25:-.25)));refresh(el);},
  place:(id,el)=>{state.place=id;if(dialog.open) dialog.close();if(current==='atlas') refresh(el);else go('atlas');},
  story:id=>{const story=data.stories.find(entry=>entry.id===id);show(heading(story.title)+storyCard(story));},
  'scan-mark':id=>{const mark=document.getElementById(`scan-mark-${id}`);if(mark){mark.open=true;mark.querySelector('summary').focus();}},
  section:id=>document.getElementById(`section-${id}`)?.scrollIntoView({block:'start'}),
  'review-mode':(mode,el)=>{state.review=mode;refresh(el);},
  'note-status':id=>{const n=state.notes.find(entry=>String(entry.id)===id);n.status=n.status==='new'?'done':'new';render(false);announce('Local review status updated.');},
  export:exportNotes,
};
document.addEventListener('click',event=>{
  const element=event.target.closest('[data-action]');
  if(element) actions[element.dataset.action]?.(element.dataset.value,element);
});
document.addEventListener('keydown',event=>{
  if(!['Enter',' '].includes(event.key)||!event.target.matches('svg g[data-action]')) return;
  event.preventDefault();
  actions[event.target.dataset.action]?.(event.target.dataset.value,event.target);
});
document.addEventListener('input',event=>{
  const {id,value}=event.target;
  if(id==='people-search'){
    state.search=value;
    document.querySelector('#people-results').innerHTML=directoryResults();
  }
  if(id==='archive-search'){
    state.archiveSearch=value;
    document.querySelector('#archive-results').innerHTML=archiveResults();
  }
  if(id==='global-search') document.querySelector('#global-results').innerHTML=globalResults(value);
  if(id==='route-year') document.querySelector('#atlas-year').textContent=value;
  if(id==='date-limit') document.querySelector('#time-year').textContent=value;
});
document.addEventListener('change',event=>{
  const {id,value}=event.target;
  const callback={
    'tree-root':()=>{state.root=value;state.open=new Set([value]);state.zoom=1;},
    'cousin-root':()=>{state.cousin=value;},degree:()=>{state.degree=Number(value);},
    'source-kind':()=>{state.kind=value;},'route-year':()=>{state.year=Number(value);},
    'date-limit':()=>{state.dateLimit=Number(value);},'tree-generation':()=>{state.generation=Number(value);},
  }[id];
  if(callback){callback();refresh(event.target);}
});
document.addEventListener('submit',event=>{
  if(event.target.id!=='note-form') return;
  event.preventDefault();
  const text=new FormData(event.target).get('message').trim();
  if(!text) return;
  state.notes.push({id:state.notes.length+1,context:event.target.dataset.context,text,status:'new'});
  state.review='new';
  dialog.close();
  go('review');
  announce('Draft added to local review.');
});
let pan=null;
document.addEventListener('pointerdown',event=>{
  if(event.pointerType!=='mouse'||event.button!==0) return;
  const surface=event.target.closest('.canvas,.map-pan');
  if(surface&&surface.scrollWidth>surface.clientWidth) pan={surface,x:event.clientX,position:surface.scrollLeft,moved:false};
});
document.addEventListener('pointermove',event=>{
  if(!pan) return;
  const delta=event.clientX-pan.x;
  if(Math.abs(delta)>5) pan.moved=true;
  if(pan.moved) pan.surface.scrollLeft=pan.position-delta;
});
window.addEventListener('pointerup',()=>{
  if(!pan) return;
  if(pan.moved){
    const surface=pan.surface;
    surface.addEventListener('click',event=>event.stopPropagation(),{once:true,capture:true,signal:AbortSignal.timeout(150)});
  }
  pan=null;
});
window.addEventListener('pointercancel',()=>{pan=null;});
window.addEventListener('hashchange',()=>render());
render();
