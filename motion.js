(() => {
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  if (reduced.matches) return;
  const panels = '.card,.plan-card,.click-gui,.profile-panel,.balance-panel,.small-panel,.form-panel,#faq details';
  const targets = document.querySelectorAll(panels + ',.hero h1,.hero-description,.section h2,.page-heading,.admin-sidebar,.admin-content,.legal-page h1,.legal-page h2');
  const observer = new IntersectionObserver(entries => {
    let order = 0;
    for (const {target, isIntersecting} of entries) {
      if (!isIntersecting) continue;
      observer.unobserve(target);
      if (target.contains(document.activeElement)) continue;
      target.style.setProperty('--cv-delay', Math.min(order++, 3)*60+'ms');
      target.classList.add('cv-enter');
      setTimeout(() => target.classList.remove('cv-enter'), 880);
    }
  });
  const fine = matchMedia('(hover:hover) and (pointer:fine)');
  for (const el of targets) {
    if (el.parentElement.closest(panels)) continue;
    observer.observe(el);
    if (!el.matches(panels)) continue;
    el.classList.add('cv-depth');
    let frame;
    function reset() {
      cancelAnimationFrame(frame);
      el.removeAttribute('data-lit');
    }
    el.addEventListener('pointermove', e => {
      if (!fine.matches || reduced.matches || e.pointerType === 'touch' || e.buttons ||
          el.matches(':focus-within') || e.target.closest('input,textarea,select')) return reset();
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const b = el.getBoundingClientRect();
        const x = (e.clientX-b.left)/b.width, y = (e.clientY-b.top)/b.height;
        const angle = Math.min(7, 2400/Math.max(b.width,b.height));
        el.style.setProperty('--cv-x', (.5-y)*angle+'deg');
        el.style.setProperty('--cv-y', (x-.5)*angle+'deg');
        el.style.setProperty('--cv-point', x*100+'% '+y*100+'%');
        el.setAttribute('data-lit','');
      });
    });
    for (const event of ['pointerleave','pointercancel','focusin']) el.addEventListener(event,reset);
  }
})();
