/* Search stays on this device: no query URLs, requests, or saved task text. */
(() => {
  const search = document.querySelector('[data-task-search]');
  if (!search) return;
  const cards = [...document.querySelectorAll('#task-queue [data-task-search-text]')];
  const input = search.querySelector('[data-task-query]');
  const status = search.querySelector('[data-task-search-status]');
  search.hidden = false;
  const course = search.querySelector('[data-task-course]');
  if (course) {
    [...new Set(cards.map(card => card.dataset.taskSubject))].filter(Boolean).sort().forEach(subject => {
      const option = document.createElement('option');
      option.value = subject; option.textContent = subject; course.append(option);
    });
  }
  const filter = () => {
    const query = input.value.trim().toLocaleLowerCase();
    let count = 0;
    cards.forEach(card => {
      card.hidden = !card.dataset.taskSearchText.toLocaleLowerCase().includes(query) || Boolean(course?.value && card.dataset.taskSubject !== course.value);
      if (!card.hidden) count++;
    });
    status.textContent = (query || course?.value) ? `${count} matching task${count === 1 ? '' : 's'}. ${count ? '' : 'Try another title or course.'}` : '';
  };
  input.addEventListener('input', filter);
  course?.addEventListener('change', filter);
})();

(() => {const form=document.getElementById('task-form');const saved=form?.elements.saved_course;const custom=form?.elements.subject;if(!saved||!custom)return;const update=()=>{custom.disabled=Boolean(saved.value);custom.closest('label').hidden=Boolean(saved.value);};saved.addEventListener('change',update);update();})();

(() => {
  const form=document.getElementById('task-form');
  if(!form)return;
  const rule=form.elements.recurrence_rule;
  const shortcuts=form.querySelector('.due-shortcuts');
  if(shortcuts){
    shortcuts.hidden=false;
    shortcuts.addEventListener('click',event=>{
      const button=event.target.closest('[data-due-offset]');
      if(!button)return;
      const day=new Date(shortcuts.dataset.plannerToday+'T12:00:00Z');
      day.setUTCDate(day.getUTCDate()+Number(button.dataset.dueOffset));
      form.elements.due_at.value=day.toISOString().slice(0,10);
      form.elements.due_at.dispatchEvent(new Event('change',{bubbles:true}));
    });
  }
  const update=()=>{
    const repeating=Boolean(rule.value);
    form.querySelector('[data-repeat-options]').hidden=!repeating;
    form.elements.repeat_start.disabled=!repeating;
    form.querySelector('[data-due-label]').textContent=repeating?'Repeat through (inclusive)':'Due date';
    form.querySelector('button[type=submit]').textContent=repeating?'Add repeating tasks':'Add task';
    form.querySelector('[data-repeat-preview]').textContent=repeating ? `Each occurrence is due at ${form.elements.due_time.value || '23:59'}, from ${form.elements.repeat_start.value || 'today'} through ${form.elements.due_at.value || 'your chosen end date'}.` : '';
  };
  ['recurrence_rule','repeat_start','due_at','due_time'].forEach(name=>form.elements[name].addEventListener('change',update));
  update();
})();

(() => {
  const tip = document.getElementById('estimate-tip');
  if (!tip) return;
  const data = JSON.parse(document.getElementById('estimate-history').textContent);
  const form = document.getElementById('task-form');
  const {estimated_minutes: minutes, subject, saved_course: course} = form.elements;
  let suggested;
  function refresh() {
    const key = (course?.value || subject.value).trim().replace(/\s+/g, ' ').toLowerCase();
    const sample = Object.hasOwn(data, key) && data[key];
    tip.hidden = true;
    if (!sample || !minutes.value || !minutes.validity.valid) return;
    suggested = Math.round(Number(minutes.value) * sample.ratio);
    if (suggested < 1 || suggested > Number(minutes.max) || Math.abs(suggested - Number(minutes.value)) < 5) return;
    tip.querySelector('span').textContent = 'Across ' + sample.count + ' recent tasks in this subject, your median recorded time was ' + sample.ratio.toFixed(2) + '? the estimate. Budget ' + suggested + ' minutes?';
    tip.hidden = false;
  }
  [minutes, subject, course].forEach(field => field?.addEventListener('input', refresh));
  tip.querySelector('button').addEventListener('click', () => {
    minutes.value = suggested;
    minutes.dispatchEvent(new Event('change', {bubbles:true}));
    tip.hidden = true;
    minutes.focus();
  });
  refresh();
})();
