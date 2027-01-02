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
  function updateSampleDay() {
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
