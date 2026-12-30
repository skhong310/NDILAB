// Home: selected-publications rail arrows (no dependencies)
(function () {
  var rail = document.querySelector('.rail');
  if (!rail) return;
  function step(dir) {
    var card = rail.querySelector('.hl');
    var w = card ? card.getBoundingClientRect().width + 20 : rail.clientWidth * 0.8;
    rail.scrollBy({ left: dir * w, behavior: 'smooth' });
  }
  var pv = document.querySelector('.arrows .pv'), nx = document.querySelector('.arrows .nx');
  if (pv) pv.addEventListener('click', function () { step(-1); });
  if (nx) nx.addEventListener('click', function () { step(1); });
  rail.addEventListener('keydown', function (ev) {
    if (ev.key === 'ArrowRight') { ev.preventDefault(); step(1); }
    if (ev.key === 'ArrowLeft') { ev.preventDefault(); step(-1); }
  });
})();
