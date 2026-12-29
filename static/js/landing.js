(() => {
  const form = document.getElementById('landing-task-form');
  if (!form) return;
  const list = document.getElementById('landing-sample-list');
  const empty = document.getElementById('landing-sample-empty');
  let tasks = [];
  const dueLabel = {today:'Today', tomorrow:'Tomorrow', week:'Later this week'};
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
    document.getElementById('landing-sample-result').dataset.count = String(tasks.length);
    document.getElementById('tryout-title').textContent = `${tasks.length} task${tasks.length === 1 ? '' : 's'} in your sample day`;
  });
})();
