(() => {
  const contents = document.querySelector('#notice-contents');
  if (contents) {
    const links = [...contents.querySelectorAll('a')];
    const headings = links.map(link => document.getElementById(link.hash.slice(1)));
    const jump = document.createElement('select');
    jump.setAttribute('aria-label', 'Jump to section');
    links.forEach(link => jump.add(new Option(link.textContent, link.hash)));
    jump.onchange = () => {
      const heading = headings[jump.selectedIndex];
      heading.closest('details')?.setAttribute('open','');
      heading.tabIndex = -1;
      heading.focus();
      location.hash = heading.id;
    };
    contents.prepend(jump);
    const mobile = matchMedia('(max-width:1099px)');
    const refresh = () => {
      jump.hidden = !mobile.matches;
      const index = Math.max(0, headings.findLastIndex(h => h.getClientRects().length && h.getBoundingClientRect().top <= 120));
      links.forEach((link,i) => {
        if (i === index) link.setAttribute('aria-current','location');
        else link.removeAttribute('aria-current');
      });
      if (document.activeElement !== jump) jump.selectedIndex = index;
    };
    mobile.addEventListener('change',refresh);
    window.addEventListener('scroll',refresh,{passive:true});
    refresh();
  }
  const search = document.querySelector('[data-task-search]');
  if (search) {
    const reset = document.createElement('button');
    reset.type = 'button';
    reset.className = 'secondary';
    reset.textContent = 'Clear filters';
    reset.onclick = () => {
      search.querySelectorAll('input,select').forEach(field => {
        field.value = '';
        field.dispatchEvent(new Event('input',{bubbles:true}));
        field.dispatchEvent(new Event('change',{bubbles:true}));
      });
    };
    search.append(reset);
  }
  const settings = document.querySelector('#workspace-settings');
  if (settings) {
    const pills = document.createElement('nav');
    pills.className = 'settings-nav';
    pills.setAttribute('aria-label','Settings categories');
    settings.querySelectorAll('details.settings-group').forEach(group => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'secondary';
      button.textContent = group.querySelector('summary').textContent.trim();
      button.onclick = () => {
        const input = document.querySelector('[data-settings-search] input');
        if (input) {
          input.value = '';
          input.dispatchEvent(new Event('input'));
        }
        for (const pill of pills.children) {
          pill.setAttribute('aria-pressed', String(pill === button));
        }
        group.open = true;
        group.querySelector('summary').focus();
        group.scrollIntoView({block:'center'});
      };
      pills.append(button);
    });
    settings.before(pills);
  }
})();
