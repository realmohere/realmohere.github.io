/* Keep the reader's place when the phone or tablet is rotated.
 * Turning the screen re-flows every section (and changes the length of the growth sequence), so the
 * same scroll offset would land somewhere else entirely. We remember which paragraph or heading is at
 * the top of the screen and bring it back after the new layout has settled. Inside the growth sequence
 * assets/plant.js keeps the place itself (as growth progress), so we leave that part alone. */
(function () {
  if (!document.querySelector || !window.addEventListener) return;
  var BLOCKS = 'p, li, h1, h2, h3, figure, dt, dd, .stat, .pcard, .d-sec, .timeline > li';
  var grow = document.getElementById('grow');
  var anchor = null, anchorFrac = 0, anchorOff = 0, readY = 0, width = window.innerWidth, ts = 0, tr = 0;

  function navH() { var top = document.querySelector('.top'); return top ? top.getBoundingClientRect().bottom : 0; }
  function remember() {
    if (window.innerWidth !== width) return;   // a rotation is under way: keep the place from before it
    var y = navH() + 8, x = Math.round(window.innerWidth / 2), el = null;
    for (var i = 0; i < 6 && !el; i++, y += 24) {
      var hit = document.elementFromPoint(x, y);
      if (!hit || hit === document.documentElement || hit === document.body) continue;
      if (grow && grow.contains(hit) || hit.closest && hit.closest('.top, .to-top')) { anchor = null; return; }
      el = hit.closest ? hit.closest(BLOCKS) : null;
      if (!el) { // a margin or gap: take the nearest block below this point
        var sec = hit.closest ? hit.closest('section, main, article') : null;
        if (sec) [].some.call(sec.querySelectorAll(BLOCKS), function (b) { return b.getBoundingClientRect().bottom > y && (el = b); });
      }
    }
    if (window.scrollY < 4) el = null;   // at the very top: stay at the top
    // where the reading line falls inside that block, as a share of its height, so long paragraphs keep their place too
    readY = navH() + 8; anchor = el;
    // (or, for a block that starts below the line, its distance from the line)
    if (el) { var r = el.getBoundingClientRect(); anchorOff = r.top - readY; anchorFrac = anchorOff < 0 && r.height ? Math.min(1, -anchorOff / r.height) : -1; }
  }
  function restore() {
    width = window.innerWidth;
    if (anchor && document.contains(anchor)) {
      var r = anchor.getBoundingClientRect();
      var want = anchorFrac >= 0 ? readY - anchorFrac * r.height : readY + anchorOff;
      window.scrollTo(0, Math.max(0, Math.round(window.scrollY + r.top - want)));
    }
    remember();
  }
  window.addEventListener('scroll', function () { clearTimeout(ts); ts = setTimeout(remember, 120); }, { passive: true });
  window.addEventListener('resize', function () {
    if (window.innerWidth === width) return;   // only width changes (rotation, window resize), not phone toolbars
    clearTimeout(ts); clearTimeout(tr);
    tr = setTimeout(restore, 260);   // after plant.js has rebuilt the growth sequence (140 ms)
  });
  if (document.readyState === 'complete') remember(); else window.addEventListener('load', remember);
})();
