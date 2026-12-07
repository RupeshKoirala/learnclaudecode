// Progress, theme, quizzes, copy buttons, lesson filter. No dependencies.
(function () {
  'use strict';
  var KEY = 'lcc-done';

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; }
  }
  function save(list) {
    try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* private mode: progress is not kept */ }
  }

  // Theme toggle: follows the system until the reader picks one.
  var themeBtn = document.getElementById('theme');
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var root = document.documentElement;
      var dark = root.dataset.theme ? root.dataset.theme === 'dark'
        : window.matchMedia('(prefers-color-scheme: dark)').matches;
      root.dataset.theme = dark ? 'light' : 'dark';
      try { localStorage.setItem('lcc-theme', root.dataset.theme); } catch (e) { /* not kept */ }
    });
  }

  // Progress ticks in menus and on the home page.
  function paint() {
    var done = load();
    document.querySelectorAll('[data-slug]').forEach(function (el) {
      el.classList.toggle('done', done.indexOf(el.dataset.slug) !== -1);
    });
    var btn = document.getElementById('done');
    if (btn) {
      var isDone = done.indexOf(btn.dataset.slug) !== -1;
      btn.textContent = isDone ? 'Completed ✓ (click to undo)' : btn.textContent.replace(/^Completed.*$/, 'Mark complete');
      btn.setAttribute('aria-pressed', String(isDone));
    }
    var progress = document.getElementById('progress');
    if (progress) {
      var rows = document.querySelectorAll('.rows a[data-slug]');
      var count = document.querySelectorAll('.rows a.done').length;
      progress.textContent = count ? count + ' of ' + rows.length + ' completed on this device.' : '';
      var resume = document.getElementById('resume');
      var next = Array.prototype.find.call(rows, function (a) { return !a.classList.contains('done'); });
      if (resume && count && next) {
        resume.href = next.getAttribute('href');
        resume.textContent = 'Continue: ' + next.querySelector('strong').textContent;
      }
    }
  }
  var doneBtn = document.getElementById('done');
  if (doneBtn) {
    doneBtn.addEventListener('click', function () {
      var slug = doneBtn.dataset.slug;
      var done = load();
      save(done.indexOf(slug) === -1 ? done.concat(slug) : done.filter(function (s) { return s !== slug; }));
      paint();
    });
  }
  paint();

  // Quizzes: answer, see the verdict and the reason, keep a running score.
  document.querySelectorAll('.quiz').forEach(function (quiz) {
    var sets = quiz.querySelectorAll('fieldset');
    quiz.addEventListener('change', function (event) {
      var set = event.target.closest('fieldset');
      if (!set) { return; }
      var right = event.target.value === set.dataset.answer;
      set.dataset.state = right ? 'right' : 'wrong';
      set.querySelector('.verdict').textContent = right ? 'Correct.' : 'Not quite.';
      set.querySelector('.why').hidden = false;
      var answered = quiz.querySelectorAll('fieldset[data-state]').length;
      var correct = quiz.querySelectorAll('fieldset[data-state="right"]').length;
      quiz.querySelector('.score').textContent = correct + ' of ' + sets.length + ' correct' +
        (answered < sets.length ? ' so far.' : '.');
    });
  });

  // Copy buttons on code blocks.
  if (navigator.clipboard) {
    document.querySelectorAll('.hl').forEach(function (block) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'copy';
      btn.textContent = 'Copy';
      btn.addEventListener('click', function () {
        navigator.clipboard.writeText(block.querySelector('pre').textContent).then(function () {
          btn.textContent = 'Copied';
          setTimeout(function () { btn.textContent = 'Copy'; }, 1500);
        }, function () { btn.textContent = 'Copy failed'; });
      });
      block.appendChild(btn);
    });
  }

  // Home page filter; the query is kept in the URL so a filtered view can be shared.
  var filter = document.getElementById('filter');
  if (filter) {
    var apply = function () {
      var q = filter.value.trim().toLowerCase();
      document.querySelectorAll('.rows li').forEach(function (li) {
        li.hidden = q !== '' && li.textContent.toLowerCase().indexOf(q) === -1;
      });
      document.querySelectorAll('.module').forEach(function (m) {
        var list = m.querySelector('.rows');
        if (list) { m.hidden = !list.querySelector('li:not([hidden])'); }
      });
      history.replaceState(null, '', q ? '?q=' + encodeURIComponent(q) : location.pathname);
    };
    filter.value = new URLSearchParams(location.search).get('q') || '';
    filter.addEventListener('input', apply);
    if (filter.value) { apply(); }
  }
})();
