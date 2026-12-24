// Chapter progress, kept in this browser only. Storage can be unavailable, so every use is guarded.
(function () {
  var KEY = 'test-first-fastapi.done';
  function load() { try { var list = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(list) ? list : []; } catch (e) { return []; } }
  function save(list) { try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* progress is a convenience */ } }
  function paint() {
    var done = load();
    document.querySelectorAll('[data-chapter]').forEach(function (el) {
      if (el.id === 'mark-complete') return;
      var completed = done.indexOf(el.getAttribute('data-chapter')) !== -1;
      el.classList.toggle('done', completed);
      if (el.matches('a')) {
        if (!el.dataset.baseLabel) el.dataset.baseLabel = el.getAttribute('aria-label') || el.textContent.trim();
        el.setAttribute('aria-label', el.dataset.baseLabel + (completed ? ', completed' : ''));
      }
    });
    var count = document.getElementById('done-count');
    if (count) {
      var available = document.querySelectorAll('.route a[data-chapter].done');
      count.textContent = String(available.length);
    }
    var button = document.getElementById('mark-complete');
    if (button) {
      var isDone = done.indexOf(button.getAttribute('data-chapter')) !== -1;
      button.classList.toggle('done', isDone);
      button.setAttribute('aria-pressed', isDone ? 'true' : 'false');
      button.querySelector('span').textContent = isDone ? 'Completed. Select to undo' : 'Mark chapter as complete';
    }
  }
  var button = document.getElementById('mark-complete');
  if (button) button.addEventListener('click', function () {
    var id = button.getAttribute('data-chapter'), done = load(), at = done.indexOf(id);
    if (at === -1) done.push(id); else done.splice(at, 1);
    save(done); paint();
  });
  paint();
})();

(function () {
  var picker = document.getElementById('appearance');
  var preference = window.matchMedia('(prefers-color-scheme: dark)');
  try { picker.value = localStorage.getItem('flagpost.appearance') || 'system'; } catch (e) {}
  function apply() {
    document.documentElement.dataset.theme = picker.value === 'system'
      ? (preference.matches ? 'dark' : 'light') : picker.value;
  }
  picker.addEventListener('change', function () {
    try { localStorage.setItem('flagpost.appearance', picker.value); } catch (e) {}
    apply();
  });
  preference.addEventListener('change', apply);
  apply();
})();
