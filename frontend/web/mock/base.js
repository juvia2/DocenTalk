// 시안 공통: 헤더 유리판·밝은 구간 반전, 맨 위로, 떠오르기, 칩, 낙관 좋아요
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (matchMedia('(hover: none)').matches) document.body.classList.add('touch');

  const hdr = $('#hdr'), lightSecs = $$('[data-tone="light"]'), totop = $('#totop');
  const onScroll = () => {
    hdr.classList.toggle('scrolled', scrollY > 24);
    hdr.classList.toggle('light', lightSecs.some(el => { const r = el.getBoundingClientRect(); return r.top <= 64 && r.bottom > 64; }));
    if (totop) totop.classList.toggle('show', scrollY > innerHeight * 1.5);
  };
  addEventListener('scroll', onScroll, { passive: true }); onScroll();
  if (totop) totop.addEventListener('click', () => scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' }));

  const io = new IntersectionObserver((es, o) => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); o.unobserve(e.target); } }), { threshold: .12 });
  $$('.rv').forEach(el => reduce ? el.classList.add('in') : io.observe(el));

  $$('[data-chips]').forEach(g => g.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    $$('button', g).forEach(x => x.setAttribute('aria-pressed', x === b));
  }));
  $$('.seal').forEach(b => b.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true'); }));
})();
