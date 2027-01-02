(() => {
  const form = document.getElementById('landing-task-form');
  if (!form) return;
  const list = document.getElementById('landing-sample-list');
  const empty = document.getElementById('landing-sample-empty');
  let tasks = [
    {title:'Finish biology lab questions',course:'Biology',minutes:30,due:'today'},
    {title:'Review chemistry notes',course:'Chemistry',minutes:20,due:'tomorrow'}
  ];
  const dueLabel = {today:'Today', tomorrow:'Tomorrow', week:'Later this week'};
  const priority = Object.keys(dueLabel);
  function updateSampleDay() {
    const rows = Array.from(list.children);
    const ranked = tasks.map((task,index) => ({task,row:rows[index]}));
    ranked.sort((a,b) => priority.indexOf(a.task.due) - priority.indexOf(b.task.due)
      || a.task.minutes - b.task.minutes);
    tasks = ranked.map(item => item.task);
    for (const {row} of ranked) {
      row.querySelector('.next-label')?.remove();
      list.append(row);
    }
    if (ranked.length) {
      const badge = document.createElement('small');
      badge.className = 'next-label';
      badge.textContent = 'Up next ? ';
      ranked[0].row.prepend(badge);
      list.scrollTop = 0;
    }
    document.getElementById('landing-sample-result').dataset.count = String(tasks.length);
    document.getElementById('landing-sample-empty').hidden = tasks.length > 0;
    document.getElementById('tryout-title').textContent = tasks.length
      ? `${tasks.length} task${tasks.length === 1 ? '' : 's'} in your sample day`
      : 'Try adding a task';
  }
  updateSampleDay();
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const data = new FormData(form);
    tasks.push({title:String(data.get('title')).trim(),course:String(data.get('course')).trim(),minutes:Number(data.get('minutes')),due:String(data.get('due'))});
    const task = tasks[tasks.length - 1];
    const row = document.createElement('li');
    const title = document.createElement('strong');
    title.textContent = task.title;
    const details = document.createElement('span');
    details.textContent = `${task.course ? task.course + ' / ' : ''}${task.minutes} min / ${dueLabel[task.due]}`;
    row.append(title, details);
    list.append(row);
    empty.hidden = true;
    form.reset();
    document.getElementById('sample-task-title').focus();
    updateSampleDay();
  });
})();

