/* Help page: keep the left topic list in step with the section being read on the right.
   The topic whose heading last passed the line just under the sticky header is highlighted,
   and the list scrolls itself (not the page) so the highlighted link is always visible. */
(function () {
  var toc = document.querySelector('.toc');
  if (!toc) return;

  var links = Array.prototype.slice.call(toc.querySelectorAll('a[href^="#"]'));
  var items = [];
  links.forEach(function (a) {
    var id = decodeURIComponent(a.getAttribute('href').slice(1));
    var el = document.getElementById(id);
    if (el) items.push({ id: id, el: el, link: a });
  });
  if (!items.length) return;

  var current = null;
  var ticking = false;

  function headerOffset() {
    // Same line the CSS uses for scroll-margin-top: sticky header + 16px, plus a little slack
    // so a section counts as "current" just before its heading reaches the top.
    var hdr = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--hdr')) || 0;
    return hdr + 16 + 24;
  }

  function keepVisible(link) {
    // Only meaningful while the list is its own scroll box (wide layout).
    if (toc.scrollHeight <= toc.clientHeight + 1) return;
    var t = toc.getBoundingClientRect(), l = link.getBoundingClientRect();
    var pad = 40;
    if (l.top < t.top + pad) toc.scrollTop += l.top - t.top - pad;
    else if (l.bottom > t.bottom - pad) toc.scrollTop += l.bottom - t.bottom + pad;
  }

  function setCurrent(item) {
    if (item === current) return;
    if (current) {
      current.link.classList.remove('active');
      current.link.removeAttribute('aria-current');
    }
    current = item;
    if (item) {
      item.link.classList.add('active');
      item.link.setAttribute('aria-current', 'true');
      keepVisible(item.link);
    }
  }

  function update() {
    ticking = false;
    var line = headerOffset();
    var pick = items[0];
    for (var i = 0; i < items.length; i++) {
      if (items[i].el.getBoundingClientRect().top <= line) pick = items[i];
      else break;
    }
    // At the very bottom the last topics can be too short to ever reach the line.
    var doc = document.documentElement;
    if (window.innerHeight + window.pageYOffset >= doc.scrollHeight - 2) pick = items[items.length - 1];
    setCurrent(pick);
  }

  function schedule() {
    if (!ticking) { ticking = true; requestAnimationFrame(update); }
  }

  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  window.addEventListener('hashchange', schedule);
  window.addEventListener('load', schedule);
  update();
})();
