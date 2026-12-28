'use strict';

const account = window.archiveAccount;
const jsonOptions = body => ({headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});

async function privateRequest(path, options={}){
  const headers = new Headers(options.headers);
  if(options.body) headers.set('X-Archive-CSRF',account.csrf);
  const response = await fetch(path,{...options,headers,method:options.body?'POST':'GET'});
  if(response.status===401){
    location.reload();
    throw new Error('Your session expired.');
  }
  if(!response.ok){
    const body=await response.json().catch(()=>({}));
    throw new Error(body.error||'The archive could not complete that action.');
  }
  return response.json();
}

function hostedNote(context){
  const labels={confirm:'Confirm',correct:'Correct',add:'Add something',answer:'Answer a question',photo:'Contribute a photo or document'};
  show(`${heading('Share with the owner')}<p class="hint">${esc(contextLabel(context))}</p>
    <p class="hint">The owner reviews this privately. Your note does not change the archive.</p>
    <form class="form" id="hosted-note" data-context="${esc(context)}">
      ${select('Type of note','hosted-kind',Object.entries(labels),context.startsWith('question:')?'answer':'correct').replace('<select','<select name="kind"')}
      <label>What is right, or what should change?<textarea name="message" required maxlength="4000"></textarea></label>
      <label>Why? What did you see or who told you?<textarea name="reason" maxlength="4000"></textarea></label>
      <label>Optional attachments (up to two files, 5 MB each)<input type="file" name="attachment" multiple accept=".jpg,.jpeg,.png,.webp,.pdf"></label>
      <button class="primary" type="submit">Send to owner</button><p role="status"></p>
    </form>`);
}

function loading(id,text){
  return `<div id="${id}" data-view="${current}" role="status">${esc(text)}</div>`;
}

async function populateInbox(){
  try{
    const items=await privateRequest('/api/inbox');
    const container=main.querySelector('#hosted-inbox');
    if(!container) return;
    const selected=items.filter(item=>item.status===state.review);
    container.innerHTML=selected.map(item=>`<article class="paper">
      <p class="eyebrow">${esc(item.kind)} · ${esc(item.author)} · ${esc(item.created)}</p>
      <h3>${esc(contextLabel(item.context))}</h3><p>${esc(item.message)}</p>
      ${item.reason?`<p class="hint"><b>Reason</b> ${esc(item.reason)}</p>`:''}
      <div class="row hint">${item.attachments.map(file=>`<a href="/api/inbox/${item.id}/attachment/${file.position}">Download attachment ${file.position+1}</a>`).join('')}</div>
      ${item.reviewed_at?`<p class="credits">Last reviewed by ${esc(item.reviewed_by)} · ${esc(item.reviewed_at)}</p>`:''}
      <div class="row">${item.status!=='reviewed'?button('Mark reviewed','hosted-status',`${item.id}:reviewed`):''}
      ${item.status!=='resolved'?button('Mark resolved','hosted-status',`${item.id}:resolved`):''}
      ${item.status!=='new'?button('Reopen','hosted-status',`${item.id}:new`):''}</div>
    </article>`).join('')||blank('No notes in this view.');
  }catch(error){
    const container=main.querySelector('#hosted-inbox');
    if(container) container.textContent=error.message;
  }
}

function hostedInbox(){
  if(account.role!=='owner') return `<div class="wrap">${intro('Family archive','Owner inbox','Owner access is required.')}</div>`;
  queueMicrotask(populateInbox);
  return `<div class="wrap">${intro('Private review','Owner inbox','Review family submissions without changing the approved case.')}`
    + `<div class="toolbar">${[['new','New'],['reviewed','Reviewed'],['resolved','Resolved']].map(([id,name])=>
       button(name,'review-mode',id,active(state.review===id))).join('')}</div>${loading('hosted-inbox','Loading notes…')}</div>`;
}

const savedLabel=(kind,item)=>kind==='person'?people.get(item)?.name:
  kind==='source'?sources.get(item)?.title:data.stories.find(story=>story.id===item)?.title;

async function populateSaved(){
  try{
    const items=await privateRequest('/api/saved');
    const container=main.querySelector('#hosted-saved');
    if(!container) return;
    container.innerHTML=items.map(({kind,item})=>{
      const label=savedLabel(kind,item);
      return `<article class="paper"><div class="row">
        ${label?button(esc(label),kind,item):'<span>Item no longer in this edition</span>'}
        ${button('Remove','hosted-remove',`${kind}:${item}`)}
      </div></article>`;
    }).join('')||blank('No saved people, stories or records yet.');
  }catch(error){
    const container=main.querySelector('#hosted-saved');
    if(container) container.textContent=error.message;
  }
}

function hostedSaved(){
  queueMicrotask(populateSaved);
  return `<div class="wrap">${intro('Your collection','Saved','Saved items are private to your account.')}`
    + `${loading('hosted-saved','Loading saved items…')}</div>`;
}

function hostedControls(){
  const foot=document.querySelector('.foot');
  foot.innerHTML=`<span>${esc(data.edition)} · ${esc(account.username)}</span><div class="row"><a href="#saved">Saved</a>
    ${account.role==='owner'?'<a href="#review">Owner inbox</a>':''}
    <button type="button" data-hosted-signout>Sign out</button></div>`;
}

function hostedSave(kind,id){
  return button('Save','hosted-save',`${kind}:${id}`,`aria-label="Save ${esc(savedLabel(kind,id)||kind)}"`);
}

document.addEventListener('click',async event=>{
  const target=event.target.closest('[data-hosted-signout], [data-action^="hosted-"]');
  if(!target) return;
  target.disabled=true;
  try{
    const [left,right]=String(target.dataset.value||'').split(':');
    if(target.hasAttribute('data-hosted-signout')){
      await privateRequest('/api/logout',jsonOptions({}));
      location.assign('/');
    }
    if(target.dataset.action==='hosted-start'){
      await privateRequest('/api/preference',jsonOptions({person:left}));
      state.root=left;
      state.open=new Set([left]);
      state.cousin=left;
      target.textContent='Starting person saved';
      announce('Your starting person was saved.');
    }
    if(target.dataset.action==='hosted-status'){
      await privateRequest(`/api/inbox/${Number(left)}/status`,jsonOptions({status:right}));
      await populateInbox();
      announce('Note status updated.');
    }
    if(['hosted-save','hosted-remove'].includes(target.dataset.action)){
      const keep=target.dataset.action==='hosted-save';
      await privateRequest('/api/saved',jsonOptions({kind:left,item:right,keep}));
      if(keep){target.textContent='Saved';target.setAttribute('aria-label',`Saved ${savedLabel(left,right)||left}`);}
      else await populateSaved();
      announce(keep?'Saved to your collection.':'Removed from your collection.');
    }
  }catch(error){
    announce(error.message);
    target.textContent='Try again';
  }finally{
    target.disabled=false;
  }
});

document.addEventListener('submit',async event=>{
  if(event.target.id!=='hosted-note') return;
  event.preventDefault();
  const form=event.target;
  const submit=form.querySelector('button[type=submit]');
  const status=form.querySelector('[role=status]');
  const fields=new FormData(form);
  fields.set('context',form.dataset.context);
  if(fields.get('kind')==='correct'&&!fields.get('reason').trim()){
    status.textContent='Tell the owner why you think this should change.';
    return;
  }
  submit.disabled=true;
  status.textContent='Sending…';
  try{
    await privateRequest('/api/notes',{body:fields});
    show(heading('Sent to the owner')+'<p>Your submission is in the private review inbox.</p>');
    announce('Sent to the owner.');
  }catch(error){
    status.textContent=error.message;
  }finally{
    submit.disabled=false;
  }
});
