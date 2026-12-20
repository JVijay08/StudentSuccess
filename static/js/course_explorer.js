document.getElementById('catalog-scope')?.addEventListener('change', event => {
  const form=event.target.form;
  ['subject','course_type','rigor','workload','career'].forEach(name => {if(form.elements[name])form.elements[name].value='';});
});

function revealCollegeEntry() {
  if (location.hash !== '#college-entry') return;
  const entry = document.getElementById('college-entry');
  entry.open = true;
  entry.scrollIntoView();
}
window.addEventListener('hashchange', revealCollegeEntry);
document.querySelector('a[href="#college-entry"]')?.addEventListener('click', () => {
  document.getElementById('college-entry').open = true;
});
revealCollegeEntry();

const collegeEntry = document.getElementById('college-entry');
if (collegeEntry?.open && !location.hash) collegeEntry.scrollIntoView();
