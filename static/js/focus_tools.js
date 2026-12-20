(() => {
  const root=document.querySelector('[data-focus-user]');
  if(!root || !window.HTMLDialogElement || typeof HTMLDialogElement.prototype.showModal!=='function')return;
  root.hidden=false;document.querySelectorAll('[data-five-start],[data-focus-open]').forEach(b=>b.hidden=false);
  const focus=document.getElementById('focus-dialog'), park=document.getElementById('park-dialog');
  const key='studentsuccess-focus-'+root.dataset.focusUser, notesKey=key+'-notes';
  const status=document.getElementById('focus-status'), resume=document.getElementById('resume-focus');
  const pause=document.getElementById('focus-pause'), input=document.getElementById('park-text');
  let state=null, notes=[], previousFocus=null, previousPark=null;
  function read(k){try{return JSON.parse(sessionStorage.getItem(k));}catch{return null;}}
  function save(k,v){try{sessionStorage.setItem(k,JSON.stringify(v));return true;}catch{return false;}}
  const review = document.getElementById('focus-review');
  const picker = document.getElementById('focus-picker');
  const candidates = [...(document.getElementById('focus-candidates')?.content.children || [])];
  const candidate = id => candidates.find(item => item.dataset.id === String(id));
  if (picker) {
    picker.hidden = false;
    const form = picker.querySelector('form');
    const levels = ['low', 'medium', 'high'];
    function suggest() {
      const minutes = Number(form.elements.focus_minutes.value);
      const allowed = levels.indexOf(form.elements.energy.value);
      const matches = candidates.filter(item => levels.indexOf(item.dataset.level) <= allowed);
      const fit = matches.find(item => Number(item.dataset.minutes) <= minutes);
      const choice = fit || matches[0];
      form.querySelector('button').disabled = !choice;
      form.querySelector('[role=status]').textContent = choice ?
        (fit ? 'Fits your time ? ' : 'Try a partial session ? ') + choice.textContent :
        'No task matches that energy level. Try a higher level or take a break.';
      if (choice) form.action = choice.dataset.start;
    }
    form.addEventListener('change', suggest);
    suggest();
  }
  const saved=read(key);
  if(saved && typeof saved.title==='string' && Number.isFinite(saved.end) && Number.isFinite(saved.remaining) && saved.remaining>=0 && saved.remaining<=3600000 && candidate(saved.id) && Date.now()-saved.end<86400000)state=saved;
  const stored=read(notesKey);if(Array.isArray(stored))notes=stored.filter(n=>typeof n==='string'&&n.length<=300).slice(0,20);
  function remaining(){return state ? (state.paused?state.remaining:Math.max(0,state.end-Date.now())):0;}
  function render(){
    resume.hidden=!state;if(!state)return;
    document.getElementById('focus-heading').textContent=state.title;
    const target = candidate(state.id);
    review.hidden = !target?.dataset.complete;
    if (!review.hidden) review.querySelector('form').action = target.dataset.complete;
    document.getElementById('focus-length').textContent = (state.minutes || 5) + ' minute session';
    const left=Math.ceil(remaining()/1000);
    document.getElementById('focus-time').textContent=String(Math.floor(left/60)).padStart(2,'0')+':'+String(left%60).padStart(2,'0');
    document.getElementById('focus-more').textContent=left===0?'Start 5 more minutes':'Restart 5 minutes';
    pause.disabled=left===0;pause.textContent=state.paused?'Resume':'Pause';
    const message=left===0?(state.minutes > 5 ? 'Session complete. Take a break or continue.' : 'Five minutes done. Stop here or choose another five.'):state.paused?'Paused. Resume when you are ready.':'One small start is enough.';
    if(status.textContent!==message)status.textContent=message;
  }
  function open(){previousFocus=document.activeElement;render();if(!focus.open)focus.showModal();}
  function start(title,id,minutes=5){
    review.open = false;
    const duration = minutes * 60000;
    state={title,id,minutes,end:Date.now()+duration,remaining:duration,paused:false};
    save(key,state);open();
  }
  document.querySelectorAll('#focus-picker form, .start-next-task').forEach(form => {
    form.addEventListener('submit', event => {
      if (state && (form.closest('#focus-picker') || event.submitter?.hasAttribute('data-five-start')) &&
          !confirm('Replace your current timer? Unsaved focus minutes will be lost.')) event.preventDefault();
    });
  });
  review.addEventListener('toggle', () => {
    if (!review.open || !state || review.hidden) return;
    if (!state.paused && remaining() > 0) pause.click();
    const elapsed = (state.previous || 0) + (state.minutes || 5) * 60000 - remaining();
    review.querySelector('input[type=number]').value = Math.round(elapsed / 60000) || '';
  });
  review.querySelector('form').addEventListener('submit', () => {
    try {sessionStorage.removeItem(key);} catch (_) {}
  });
  document.querySelectorAll('[data-focus-open]').forEach(b=>b.addEventListener('click',()=>{if(state){open();return;}start(b.dataset.taskTitle,b.dataset.taskId);}));
  resume.addEventListener('click',open);
  document.querySelector('[data-focus-close]').addEventListener('click',()=>focus.close());
  focus.addEventListener('close',()=>{render();previousFocus?.focus();});
  pause.addEventListener('click',()=>{if(state.paused)review.open=false;state.remaining=remaining();state.paused=!state.paused;if(!state.paused)state.end=Date.now()+state.remaining;save(key,state);render();});
  document.getElementById('focus-more').addEventListener('click',()=>{if(!state)return;
    review.open=false;
    state.previous=(state.previous || 0)+(state.minutes || 5)*60000-remaining();
    state.minutes=5;state.end=Date.now()+300000;state.remaining=300000;state.paused=false;save(key,state);render();});
  document.getElementById('focus-end').addEventListener('click',()=>{state=null;try{sessionStorage.removeItem(key);}catch{}focus.close();render();});
  function draftThought(text){
    if(!text.trim()){input.focus();return;}
    try{sessionStorage.setItem(key+'-task-draft',text.trim());window.location.assign('/tasks#task-form');}
    catch(_){document.getElementById('park-status').textContent='Browser storage is unavailable. Copy your thought and add a task manually.';}
  }
  document.getElementById('park-to-task').addEventListener('click',()=>draftThought(input.value));
  renderNotes();
  function renderNotes(){
    document.getElementById('park-count').textContent = notes.length
      ? notes.length + (notes.length === 1 ? ' parked thought' : ' parked thoughts')
      : 'Set distractions aside for later.';
    const list=document.getElementById('park-list');list.replaceChildren();
    notes.forEach((text,i)=>{const li=document.createElement('li'),span=document.createElement('span'),button=document.createElement('button');span.textContent=text;button.type='button';button.className='secondary';button.textContent='Remove';button.setAttribute('aria-label','Remove thought '+(i+1));button.addEventListener('click',()=>{notes.splice(i,1);save(notesKey,notes);renderNotes();input.focus();});const draft=document.createElement('button');draft.type='button';draft.className='secondary';draft.textContent='Review as a task';draft.setAttribute('aria-label','Review thought '+(i+1)+' as a task');draft.addEventListener('click',()=>draftThought(text));li.append(span,draft,button);list.append(li);});
    document.getElementById('park-clear').hidden=notes.length===0;
  }
  document.querySelectorAll('[data-park-open]').forEach(b=>b.addEventListener('click',()=>{previousPark=document.activeElement;renderNotes();park.showModal();input.focus();}));
  document.getElementById('park-close').addEventListener('click',()=>park.close());
  park.addEventListener('close',()=>previousPark?.focus());
  document.getElementById('park-form').addEventListener('submit',event=>{event.preventDefault();const text=input.value.trim();if(!text)return;const msg=document.getElementById('park-status');if(notes.length>=20){msg.textContent='Remove a thought before adding another (20 maximum).';return;}notes.push(text);msg.textContent=save(notesKey,notes)?'Saved in this tab.':'Saved for this page only; browser storage is unavailable.';input.value='';renderNotes();input.focus();});
  document.getElementById('park-clear').addEventListener('click',()=>{notes=[];save(notesKey,notes);renderNotes();document.getElementById('park-status').textContent='Thoughts cleared.';input.focus();});
  setInterval(render,1000);document.addEventListener('visibilitychange',render);render();
  const initial=JSON.parse(document.getElementById('focus-initial').textContent);
  if(initial && typeof initial.title==='string')start(initial.title,String(initial.task_id),initial.minutes);
})();
