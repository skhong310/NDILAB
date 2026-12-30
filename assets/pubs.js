// Publications: tabs, year filter, search (no dependencies)
(function () {
  var tabs = document.querySelectorAll('.tabs [role=tab]');
  var search = document.querySelector('.search');
  var state = { tab: 'journal', year: '', q: '' };

  function apply() {
    document.querySelectorAll('.panel').forEach(function (p) {
      var on = p.id === 'p-' + state.tab;
      p.hidden = !on;
      if (!on) return;
      var shown = 0, yearsWithHits = {};
      p.querySelectorAll('li.it').forEach(function (li) {
        var ok = (!state.year || li.dataset.year === state.year) &&
                 (!state.q || li.dataset.q.indexOf(state.q) !== -1);
        li.hidden = !ok;
        if (ok) { shown++; yearsWithHits[li.dataset.year] = 1; }
      });
      p.querySelectorAll('li.yr').forEach(function (h) {
        h.hidden = h.dataset.year ? !yearsWithHits[h.dataset.year] : false;
      });
      p.querySelector('.empty').hidden = shown > 0;
      p.querySelectorAll('.years button').forEach(function (b) {
        b.setAttribute('aria-pressed', String(b.dataset.y === state.year));
      });
    });
  }

  tabs.forEach(function (t) {
    t.addEventListener('click', function () {
      tabs.forEach(function (x) { x.setAttribute('aria-selected', String(x === t)); });
      state.tab = t.dataset.t; state.year = '';
      history.replaceState(null, '', '#' + state.tab);
      apply();
    });
  });
  document.querySelectorAll('.years button').forEach(function (b) {
    b.addEventListener('click', function () { state.year = b.dataset.y; apply(); });
  });
  search.addEventListener('input', function () { state.q = search.value.trim().toLowerCase(); apply(); });

  var h = location.hash.slice(1);
  if (h) { var t = document.querySelector('[data-t="' + h + '"]'); if (t) t.click(); }
})();
