/* Oil + Water: shared behaviour (mobile menu, shop filter, glossary index, forms) */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];

  // mobile menu
  const burger = $('.burger');
  if (burger) {
    burger.addEventListener('click', () => {
      const open = document.body.classList.toggle('menu-open');
      burger.setAttribute('aria-expanded', open);
    });
    $$('.mmenu a').forEach(a => a.addEventListener('click', () => { document.body.classList.remove('menu-open'); burger.setAttribute('aria-expanded', false); }));
    addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('menu-open')) burger.click(); });
  }

  // shop filters
  const chips = $$('[data-filter]');
  if (chips.length) {
    const cards = $$('.card[data-cats]'), count = $('#count');
    const apply = f => {
      let n = 0;
      cards.forEach(c => { const ok = f === 'all' || c.dataset.cats.split(' ').includes(f); c.classList.toggle('hide', !ok); if (ok) n++; });
      chips.forEach(ch => ch.classList.toggle('on', ch.dataset.filter === f));
      if (count) count.textContent = n + (n === 1 ? ' product' : ' products');
      $$('.sub-band, .grid-wrap').forEach(s => { s.hidden = !$$('.card:not(.hide)', s).length; });
    };
    chips.forEach(ch => ch.addEventListener('click', e => { e.preventDefault(); apply(ch.dataset.filter); history.replaceState(null, '', '#' + ch.dataset.filter); }));
    const h = location.hash.slice(1); apply(chips.some(c => c.dataset.filter === h) ? h : 'all');
  }

  // glossary: highlight active letter
  const letters = $$('.az a[href^="#"]');
  if (letters.length) {
    const heads = $$('.gl-letter');
    const io2 = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) letters.forEach(a => a.classList.toggle('on', a.getAttribute('href') === '#' + e.target.id)); }), { rootMargin: '-20% 0px -70% 0px' });
    heads.forEach(h => io2.observe(h));
  }

  // front-end-only forms: show a thank-you, nothing is sent
  $$('form[data-demo]').forEach(f => f.addEventListener('submit', e => { e.preventDefault(); f.classList.add('sent'); const b = $('button', f); if (b && f.classList.contains('signup')) b.textContent = 'You’re on the list'; }));

  const y = $('#yr'); if (y) y.textContent = new Date().getFullYear();
})();
