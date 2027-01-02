(() => {
  const input = document.getElementById('guide-search');
  const topics = [...document.querySelectorAll('[data-guide-topic]')];
  const buttons = [...document.querySelectorAll('[data-guide-key]')];
  if (!input || !topics.length) return;
  let selected = topics[0].dataset.guideTopic;
  const show = () => {
    const query = input.value.trim().toLocaleLowerCase();
    const matches = topics.filter(topic => !query || topic.textContent.toLocaleLowerCase().includes(query));
    if (query && !matches.some(topic => topic.dataset.guideTopic === selected)) selected = matches[0]?.dataset.guideTopic || '';
    topics.forEach(topic => { topic.hidden = topic.dataset.guideTopic !== selected || !matches.includes(topic); });
    buttons.forEach(button => {
      const match = matches.some(topic => topic.dataset.guideTopic === button.dataset.guideKey);
      button.hidden = !match;
      if (query && match) button.closest('details').open = true;
      if (button.dataset.guideKey === selected) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    });
    document.querySelectorAll('.guide-topics details').forEach(group => {
      group.hidden = !group.querySelector('button:not([hidden])');
    });
    const noMatch = document.getElementById('guide-no-match');
    if (noMatch) noMatch.hidden = matches.length > 0;
  };
  buttons.forEach(button => button.addEventListener('click', () => { selected = button.dataset.guideKey; show(); }));
  input.addEventListener('input', show);
  const noMatch = document.createElement('p');
  noMatch.id = 'guide-no-match'; noMatch.setAttribute('role', 'status');
  noMatch.textContent = 'No guide matches that search.'; noMatch.hidden = true;
  topics[0].before(noMatch);
  show();
})();
