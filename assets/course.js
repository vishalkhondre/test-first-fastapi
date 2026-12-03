// Chapter progress, kept in this browser only. Storage can be unavailable, so every use is guarded.
(function () {
  var KEY = 'test-first-fastapi.done';
  function load() { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) { return []; } }
  function save(list) { try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* progress is a convenience */ } }
  function paint() {
    var done = load();
    document.querySelectorAll('[data-chapter]').forEach(function (el) {
      if (el.id !== 'mark-complete') el.classList.toggle('done', done.indexOf(el.getAttribute('data-chapter')) !== -1);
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
