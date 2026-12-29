document.addEventListener('DOMContentLoaded', () => {
  function pills(labels, label, change) {
    const group = document.createElement('div');
    group.className = 'experience-pills'; group.setAttribute('role', 'group'); group.setAttribute('aria-label', label);
    labels.forEach((name, index) => {
      const button = document.createElement('button'); button.type = 'button'; button.textContent = name;
      button.setAttribute('aria-pressed', String(index === 0));
      button.addEventListener('click', () => {
        group.querySelectorAll('button').forEach(item => item.setAttribute('aria-pressed', String(item === button)));
        change(name, index);
      }); group.append(button);
    }); return group;
  }

  const faq = document.querySelector('.faq-section');
  if (faq) {
    const entries = [...faq.querySelectorAll(':scope > details')];
    const categories = ['Getting started', 'Accounts', 'Courses', 'Accessibility'];
    let selected = 'All';
    const label = document.createElement('label'); label.textContent = 'Search questions';
    const search = document.createElement('input'); search.type = 'search'; search.placeholder = 'Accounts, courses, accessibility…'; label.append(search);
    const status = document.createElement('p'); status.setAttribute('role', 'status');
    const filter = () => {
      let count = 0;
      entries.forEach((entry, index) => {
        entry.hidden = (selected !== 'All' && categories[index] !== selected) || !entry.textContent.toLowerCase().includes(search.value.trim().toLowerCase());
        if (!entry.hidden) count++;
      }); status.textContent = count ? `${count} questions shown` : 'No matching questions. Try another search or category.';
    };
    const controls = pills(['All', ...categories], 'Question categories', name => {selected = name; filter();});
    faq.querySelector('h2').after(label, controls, status); search.addEventListener('input', filter); filter();
  }

  const charts = document.querySelector('.timing-charts');
  if (charts) {
    const sections = [...charts.children];
    const select = (_, index) => sections.forEach((section, i) => {section.hidden = i !== index;});
    const controls = pills(['Start delays', 'Task duration'], 'Timing charts', select);
    charts.before(controls); charts.classList.add('experience-tabbed'); select('', 0);
  }
  const exit = document.querySelector('.tutorial-exit');
  const tutorialActions = document.querySelector('.tutorial-actions');
  if (exit && tutorialActions) tutorialActions.append(exit);
  const colors = ['#376fa5', '#32765d', '#86609a', '#9b6429', '#a44d68'];
  document.querySelectorAll('[data-task-subject]').forEach(card => {
    const subject = card.dataset.taskSubject;
    if (!subject) return;
    let hash = 0; for (const letter of subject.toLowerCase()) hash = (hash * 31 + letter.charCodeAt(0)) >>> 0;
    card.style.setProperty('--course-color', colors[hash % colors.length]);
  });

  const settings = document.getElementById('workspace-settings');
  if (settings) {
    const sections = [...settings.querySelectorAll(':scope > details')];
    const account = document.getElementById('account-privacy');
    const layout = document.createElement('div'); layout.className = 'settings-sections-layout';
    const content = document.createElement('div'); content.className = 'settings-sections-content';
    settings.before(layout);
    const category = section => {
      const heading = section.querySelector('summary').textContent.toLowerCase();
      return heading.includes('appearance') ? 'Appearance' : /task|focus|reminder/.test(heading) ? 'Tasks' : 'General';
    };
    const controls = pills(['All', 'General', 'Appearance', 'Tasks', 'Account'], 'Settings sections', name => {
      const input = document.querySelector('[data-settings-search] input'); if (input) {input.value = ''; input.dispatchEvent(new Event('input'));}
      sections.forEach(section => {section.hidden = name !== 'All' && category(section) !== name; if (!section.hidden && name !== 'All') section.open = !section.classList.contains('regional-options');});
      if (account) account.hidden = name !== 'All' && name !== 'Account';
      // Search listeners may reset selection; reflect the chosen section last.
      controls.querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(button.textContent === name)));
    });
    controls.classList.add('settings-navigation'); layout.append(controls, content); content.append(settings); if (account) content.append(account);
    const theme = settings.querySelector('[name=theme]');
    if (theme) {
      const options = [...theme.options];
      const choices = pills(options.map(option => option.textContent), 'Theme', (_, index) => {
        theme.selectedIndex = index; theme.dispatchEvent(new Event('change', {bubbles: true}));
      });
      choices.querySelectorAll('button').forEach((button, index) => button.setAttribute('aria-pressed', String(index === theme.selectedIndex)));
      const label = theme.closest('label'); label.after(choices); label.hidden = true;
    }
    document.querySelector('[data-settings-search] input')?.addEventListener('input', () => {
      controls.querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(button.textContent === 'All')));
      if (account) account.hidden = false;
    });
    const revealHash = () => {
      const id = decodeURIComponent(location.hash.slice(1)); if (!id) return;
      const target = document.getElementById(id); if (!target || !content.contains(target)) return;
      controls.querySelector('button').click();
      for (let node = target; node && node !== content; node = node.parentElement) if (node.tagName === 'DETAILS') node.open = true;
      target.scrollIntoView();
    };
    settings.addEventListener('invalid', event => {
      controls.querySelector('button').click();
      for (let node = event.target.parentElement; node && node !== settings; node = node.parentElement) if (node.tagName === 'DETAILS') node.open = true;
    }, true);
    controls.querySelectorAll('button')[1].click();
    window.addEventListener('hashchange', revealHash); revealHash();
  }

  const categorySelect = document.getElementById('update-category');
  if (categorySelect) {
    const options = [...categorySelect.options];
    const controls = pills(options.map(option => option.textContent), 'Release categories', (_, index) => {
      categorySelect.selectedIndex = index; categorySelect.dispatchEvent(new Event('change'));
    }); categorySelect.after(controls); categorySelect.hidden = true;
  }

  const subscription = document.querySelector('.calendar-subscription .calendar-setup');
  if (subscription) {
    const section = document.createElement('section'); section.className = 'calendar-steps';
    const heading = document.createElement('h3'); heading.textContent = 'Connect your calendar';
    const body = document.createElement('ol');
    const instructions = {
      'Google Calendar': ['With calendar export enabled in your account, create and copy your private link.', 'On a computer, open Other calendars → + → From URL.', 'Paste your link and add the calendar.'],
      'Apple Calendar': ['With calendar export enabled in your account, create and copy your private link.', 'Choose the calendar app’s subscription option (on Mac: File → New Calendar Subscription).', 'Paste the link, then review and save the subscription.'],
      'Outlook': ['With calendar export enabled in your account, create and copy your private link.', 'In Outlook on the web, choose Add calendar → Subscribe from web.', 'Paste the link, name the calendar, then import it.']
    };
    const render = name => {body.replaceChildren(); instructions[name].forEach(text => {const li = document.createElement('li'); li.textContent = text; body.append(li);});};
    section.append(heading, pills(Object.keys(instructions), 'Calendar app', render), body);
    const note = document.createElement('p'); note.textContent = 'Menus vary by device and version.'; section.append(note);
    const help = document.createElement('p'); help.textContent = 'Official setup help: ';
    [['Google', 'https://support.google.com/calendar/answer/37100'], ['Apple', 'https://support.apple.com/guide/calendar/icl1022/mac'], ['Outlook', 'https://support.microsoft.com/en-us/outlook/add-a-calendar-in-outlook-com-or-outlook-on-the-web']].forEach(([name, url]) => {
      const link = document.createElement('a'); link.href = url; link.textContent = name; help.append(link, ' ');
    }); section.append(help);
    subscription.querySelector('ol').replaceWith(section); render('Google Calendar');
  }

  const sheet = document.querySelector('.legal-sheet');
  if (sheet && ['/privacy', '/terms-of-service'].includes(location.pathname)) {
    const headings = [...sheet.querySelectorAll(':scope > h2')];
    headings.forEach((heading, index) => {
      heading.id ||= 'notice-section-' + index;
      const details = document.createElement('details'); details.className = 'legal-disclosure'; details.open = true;
      const summary = document.createElement('summary'); heading.before(details); summary.append(heading); details.append(summary);
      while (details.nextElementSibling && details.nextElementSibling.tagName !== 'H2') details.append(details.nextElementSibling);
    });
    const controls = pills(['Expand all', 'Collapse sections'], 'Policy sections', (_, index) => sheet.querySelectorAll('.legal-disclosure').forEach(details => {details.open = index === 0;}));
    sheet.prepend(controls);
    const reveal = () => {const target = document.getElementById(decodeURIComponent(location.hash.slice(1))); const details = target?.closest('.legal-disclosure'); if (details) {details.open = true; target.scrollIntoView();}};
    document.getElementById('notice-contents')?.addEventListener('click', event => {const link = event.target.closest('a'); if (link) {const target = document.getElementById(link.hash.slice(1)); if (target?.closest('details')) target.closest('details').open = true;}});
    window.addEventListener('hashchange', reveal); reveal();
    let printState;
    window.addEventListener('beforeprint', () => {printState = [...sheet.querySelectorAll('details')].map(item => [item, item.open]); printState.forEach(([item]) => {item.open = true;});});
    window.addEventListener('afterprint', () => printState?.forEach(([item, open]) => {item.open = open;}));
  }

  if (sheet && location.pathname === '/cookies') {
    const list = sheet.querySelector('dl');
    if (list) [...list.querySelectorAll('dt')].forEach(title => {
      const description = title.nextElementSibling;
      const card = document.createElement('div'); card.className = 'storage-card'; title.before(card); card.append(title, description);
    });
    if (list) {
      const cards = [...list.children];
      const groups = ['Essential cookies', 'Local planner', 'Preferences', 'Tab activity', 'Tab activity'];
      list.before(pills(['All storage', 'Essential cookies', 'Local planner', 'Preferences', 'Tab activity'], 'Storage categories', name => {
        cards.forEach((card, index) => {card.hidden = name !== 'All storage' && groups[index] !== name;});
      }));
    }
    const prefs = document.createElement('section'); prefs.className = 'storage-card';
    const heading = document.createElement('h2'); heading.textContent = 'Reset guide preferences';
    const text = document.createElement('p'); text.textContent = 'Reset the browser-only planner guide. Signed-in welcome cards stay dismissed; reopen them with Page guide or Quick Guide. Your plan, account, and focus notes are kept.';
    const button = document.createElement('button'); button.type = 'button'; button.textContent = 'Reset guide preferences';
    const status = document.createElement('p'); status.setAttribute('role', 'status');
    button.addEventListener('click', () => {
      if (!window.confirm('Reset the welcome and planner-guide preferences on this browser? Your plan is kept.')) return;
      try {['studentsuccess.planner-guide.v1', 'studentsuccess.welcome.v1'].forEach(key => localStorage.removeItem(key)); status.textContent = 'Guide preferences reset.';}
      catch (_) {status.textContent = 'Browser storage is unavailable; preferences could not be reset.';}
    }); prefs.append(heading, text, button, status); sheet.append(prefs);
    const inspection = sheet.querySelector('[data-storage-inspector]');
    if (inspection && navigator.storage?.estimate) navigator.storage.estimate().then(({usage, quota}) => {
      if (!Number.isFinite(usage) || !Number.isFinite(quota) || quota <= 0) return;
      const meter = document.createElement('progress'); meter.max = quota; meter.value = usage; meter.setAttribute('aria-label', 'Estimated origin storage usage');
      const info = document.createElement('p'); info.textContent = `Browser estimate for this origin: ${(usage / 1048576).toFixed(1)} MB of ${(quota / 1048576).toFixed(0)} MB. This is not an exact localStorage meter; the browser may exclude or pad data and can change the allowance.`;
      inspection.append(meter, info);
    }).catch(() => {});
  }

  const deletion = document.querySelector('.deletion-steps');
  if (deletion) {
    const preparation = document.createElement('details'); preparation.className = 'deletion-preparation';
    const summary = document.createElement('summary'); summary.textContent = 'Prepare before deleting'; preparation.append(summary);
    ['I saved an export if I want a copy.', 'I understand account deletion cannot be undone through the app.', 'I know browser plans, downloaded files, and calendar copies are separate.'].forEach(text => {
      const label = document.createElement('label'); const input = document.createElement('input'); input.type = 'checkbox'; label.append(input, text); preparation.append(label);
    });
    const progress = document.createElement('p'); progress.setAttribute('role', 'status');
    const update = () => {progress.textContent = `${preparation.querySelectorAll('input:checked').length} of 3 preparation checks marked. This checklist does not delete anything; use Settings to delete your account.`;};
    preparation.addEventListener('change', update); preparation.append(progress); update(); deletion.before(preparation);
  }
});
