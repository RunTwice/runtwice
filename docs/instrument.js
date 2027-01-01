/* RunTwice Verification Instrument — lightweight progressive enhancement */
(() => {
  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = window.matchMedia && window.matchMedia('(pointer: fine)').matches;

  function themeColor(name, fallback) {
    const val = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return val || fallback;
  }

  /* 1. Sliding inverted ink highlight on nav cells and [01][02][03] manifesto bar */
  function initMovingInk(container) {
    const items = Array.from(container.querySelectorAll('[data-ink-item]'));
    if (!items.length) return null;
    const bar = document.createElement('div');
    bar.className = 'rt-moving-ink';
    bar.setAttribute('aria-hidden', 'true');
    container.prepend(bar);

    let activeEl = container.querySelector('[aria-current="true"]') || null;

    function clearCovered() {
      items.forEach((it) => it.classList.remove('is-ink-covered'));
    }

    function place(el) {
      clearCovered();
      if (!el || getComputedStyle(bar).display === 'none') {
        bar.classList.remove('is-visible');
        return;
      }
      const cr = container.getBoundingClientRect();
      const ir = el.getBoundingClientRect();
      if (!cr.width || !ir.width) {
        bar.classList.remove('is-visible');
        return;
      }
      const left = Math.max(0, ir.left - cr.left);
      const right = Math.max(0, cr.right - ir.right);
      const top = Math.max(0, ir.top - cr.top);
      const bottom = Math.max(0, cr.bottom - ir.bottom);
      bar.style.clipPath = `inset(${top}px ${right}px ${bottom}px ${left}px)`;
      bar.classList.add('is-visible');
      el.classList.add('is-ink-covered');
    }

    items.forEach((item) => {
      item.addEventListener('pointerenter', () => place(item));
      item.addEventListener('focus', () => {
        if (item.matches(':focus-visible')) place(item);
      });
    });
    container.addEventListener('pointerleave', () => place(activeEl));
    container.addEventListener('focusout', () => {
      setTimeout(() => {
        if (!container.contains(document.activeElement)) place(activeEl);
      }, 0);
    });
    window.addEventListener('resize', () => place(activeEl), { passive: true });
    if (activeEl) requestAnimationFrame(() => place(activeEl));

    return {
      setActive(el) {
        if (activeEl === el) return;
        if (activeEl) activeEl.removeAttribute('aria-current');
        activeEl = el;
        if (activeEl) activeEl.setAttribute('aria-current', 'true');
        place(activeEl);
      }
    };
  }

  document.querySelectorAll('[data-moving-ink]').forEach((el) => {
    if (!el.matches('.rt-manifesto-bar')) initMovingInk(el);
  });

  const manifestoBar = document.querySelector('.rt-manifesto-bar[data-moving-ink]');
  const manifestoInk = manifestoBar ? initMovingInk(manifestoBar) : null;

  /* 2. Dual-layer X-Ray scanline plates (scroll-synced + interactive drag) */
  const plates = Array.from(document.querySelectorAll('.rt-xray')).map((el) => {
    const stage = el.querySelector('.rt-xray-stage');
    const rule = el.querySelector('.rt-scan-rule');
    const pctLabel = el.querySelector('.rt-xray-pct');
    const noiseCanvas = el.querySelector('.rt-xray-noise');
    const ctx = noiseCanvas ? noiseCanvas.getContext('2d') : null;
    return {
      el,
      stage,
      rule,
      pctLabel,
      noiseCanvas,
      ctx,
      scan: 52,
      target: 52,
      manual: false,
      dragging: false,
      visible: false
    };
  });

  const GLYPHS = '01+=#<>/:;|_-';

  function setPlateScan(plate, value) {
    const clamped = Math.max(4, Math.min(96, value));
    plate.scan = clamped;
    plate.el.style.setProperty('--scan', `${clamped.toFixed(1)}%`);
    const rounded = Math.round(clamped);
    if (plate.pctLabel) plate.pctLabel.textContent = `${rounded}%`;
    if (plate.rule) plate.rule.setAttribute('data-readout', `SCAN ${rounded}%`);
  }

  function resizeNoise(plate) {
    if (!plate.noiseCanvas || !plate.stage) return;
    const rect = plate.stage.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(1, Math.round(rect.width));
    const h = Math.max(1, Math.round(rect.height));
    if (plate.noiseCanvas.width !== w * dpr || plate.noiseCanvas.height !== h * dpr) {
      plate.noiseCanvas.width = w * dpr;
      plate.noiseCanvas.height = h * dpr;
    }
  }

  let noiseTimer = 0;
  function drawNoiseBand(plate, now) {
    if (!plate.ctx || !plate.visible || reducedMotion) return;
    resizeNoise(plate);
    const ctx = plate.ctx;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = plate.noiseCanvas.width / dpr;
    const h = plate.noiseCanvas.height / dpr;
    const scanY = (plate.scan / 100) * h;

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const accent = themeColor('--rt-accent', '#006b5b');
    const signal = themeColor('--rt-fail-dark', '#fb923c');
    ctx.font = '600 9px ui-monospace, SFMono-Regular, Consolas, monospace';

    const seed = Math.floor(now / 95);
    const stepX = 18;
    for (let x = 8; x < w - 12; x += stepX) {
      const hash = Math.abs(Math.sin(x * 12.9898 + seed * 78.233) * 43758.5453) % 1;
      if (hash < 0.56) continue;
      const offsetY = (hash > 0.8 ? 11 : -4);
      const ch = GLYPHS[Math.floor(hash * GLYPHS.length) % GLYPHS.length];
      ctx.fillStyle = hash > 0.86 ? signal : accent;
      ctx.globalAlpha = 0.24 + (hash - 0.5) * 0.6;
      ctx.fillText(ch, x, scanY + offsetY);
    }
    ctx.globalAlpha = 1;
  }

  function pointerToPct(plate, clientY) {
    const rect = plate.stage.getBoundingClientRect();
    if (!rect.height) return plate.scan;
    return ((clientY - rect.top) / rect.height) * 100;
  }

  plates.forEach((plate) => {
    setPlateScan(plate, plate.scan);
    if (!plate.stage) return;

    plate.el.addEventListener('pointerdown', (e) => {
      plate.dragging = true;
      plate.manual = true;
      plate.el.setPointerCapture && plate.el.setPointerCapture(e.pointerId);
      setPlateScan(plate, pointerToPct(plate, e.clientY));
    });
    plate.el.addEventListener('pointermove', (e) => {
      if (plate.dragging) {
        setPlateScan(plate, pointerToPct(plate, e.clientY));
      } else if (finePointer && e.buttons === 0) {
        plate.manual = true;
        plate.target = pointerToPct(plate, e.clientY);
      }
    });
    plate.el.addEventListener('pointerup', () => {
      plate.dragging = false;
    });
    plate.el.addEventListener('pointercancel', () => {
      plate.dragging = false;
    });
    plate.el.addEventListener('pointerleave', () => {
      if (!plate.dragging) plate.manual = false;
    });
  });

  if ('IntersectionObserver' in window && plates.length) {
    const obs = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        const plate = plates.find((p) => p.el === entry.target);
        if (plate) plate.visible = entry.isIntersecting;
      });
    }, { threshold: 0.05 });
    plates.forEach((p) => obs.observe(p.el));
  } else {
    plates.forEach((p) => { p.visible = true; });
  }

  const spreads = Array.from(document.querySelectorAll('.rt-spread'));
  function updateActiveManifesto() {
    if (!manifestoBar || !manifestoInk || !spreads.length) return;
    const mid = window.innerHeight * 0.42;
    let best = spreads[0];
    let bestDist = Infinity;
    spreads.forEach((s) => {
      const r = s.getBoundingClientRect();
      const d = Math.abs((r.top + r.bottom) * 0.5 - mid);
      if (d < bestDist) {
        bestDist = d;
        best = s;
      }
    });
    const tab = manifestoBar.querySelector(`[data-spread-target="${best.id}"]`);
    if (tab) manifestoInk.setActive(tab);
  }

  function tick(now) {
    const vh = window.innerHeight || 800;
    plates.forEach((plate) => {
      if (!plate.visible) return;
      if (!plate.manual && !reducedMotion) {
        const rect = plate.stage.getBoundingClientRect();
        const center = rect.top + rect.height * 0.5;
        const progress = 1 - Math.max(0, Math.min(1, (center - vh * 0.14) / (vh * 0.72)));
        plate.target = 16 + progress * 68;
      }
      if (Math.abs(plate.target - plate.scan) > 0.15 && !plate.dragging) {
        setPlateScan(plate, plate.scan + (plate.target - plate.scan) * 0.14);
      }
    });
    if (!reducedMotion && now - noiseTimer > 75) {
      noiseTimer = now;
      plates.forEach((plate) => drawNoiseBand(plate, now));
    }
    requestAnimationFrame(tick);
  }

  if (plates.length) {
    updateActiveManifesto();
    window.addEventListener('scroll', updateActiveManifesto, { passive: true });
    requestAnimationFrame(tick);
  }

  /* 3. Interactive footer ASCII glyph imprint ("RUNTWICE") */
  const imprint = document.querySelector('canvas[data-rt-imprint]');
  if (imprint && imprint.getContext) {
    const ctx = imprint.getContext('2d');
    const glyphs = [];
    let w = 0;
    let h = 0;
    let dpr = 1;
    let pointerX = -999;
    let pointerY = -999;
    let rafId = 0;
    const label = imprint.dataset.rtImprint || 'RUNTWICE';
    const CHARS = 'RTW10+=';

    function buildImprint() {
      const rect = imprint.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = Math.round(rect.width);
      h = Math.round(rect.height);
      imprint.width = w * dpr;
      imprint.height = h * dpr;

      const off = document.createElement('canvas');
      off.width = w;
      off.height = h;
      const octx = off.getContext('2d');
      const fontSize = Math.max(40, Math.min(h * 0.86, w / (label.length * 0.72)));
      octx.fillStyle = '#000';
      octx.font = `800 ${fontSize}px system-ui, -apple-system, sans-serif`;
      octx.textAlign = 'center';
      octx.textBaseline = 'middle';
      octx.fillText(label, w / 2, h / 2 + 2);

      const img = octx.getImageData(0, 0, w, h).data;
      const step = w < 640 ? 5 : 6;
      glyphs.length = 0;
      for (let y = 0; y < h; y += step) {
        for (let x = 0; x < w; x += step) {
          const alpha = img[(y * w + x) * 4 + 3];
          if (alpha > 110) {
            glyphs.push({
              ox: x,
              oy: y,
              x,
              y,
              vx: 0,
              vy: 0,
              ch: CHARS[(x + y) % CHARS.length],
              accent: ((x * 7 + y * 13) % 19) === 0
            });
          }
        }
      }
      renderImprint();
    }

    function renderImprint() {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      const ink = themeColor('--rt-ink', '#0f172a');
      const accent = themeColor('--rt-accent', '#006b5b');
      const size = w < 640 ? 5 : 6;
      ctx.font = `700 ${size}px ui-monospace, SFMono-Regular, Consolas, monospace`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      for (let i = 0; i < glyphs.length; i++) {
        const g = glyphs[i];
        ctx.fillStyle = g.accent ? accent : ink;
        ctx.globalAlpha = g.accent ? 0.92 : 0.72;
        ctx.fillText(g.ch, g.x, g.y);
      }
      ctx.globalAlpha = 1;
    }

    function stepImprint() {
      let moving = false;
      const radius = 64;
      for (let i = 0; i < glyphs.length; i++) {
        const g = glyphs[i];
        const dx = g.x - pointerX;
        const dy = g.y - pointerY;
        const dist = Math.hypot(dx, dy);
        if (dist < radius && dist > 0.01) {
          const force = (1 - dist / radius) * 2.8;
          g.vx += (dx / dist) * force;
          g.vy += (dy / dist) * force;
          moving = true;
        }
        g.vx += (g.ox - g.x) * 0.12;
        g.vy += (g.oy - g.y) * 0.12;
        g.vx *= 0.8;
        g.vy *= 0.8;
        g.x += g.vx;
        g.y += g.vy;
        if (Math.abs(g.x - g.ox) > 0.08 || Math.abs(g.y - g.oy) > 0.08 || Math.abs(g.vx) > 0.08 || Math.abs(g.vy) > 0.08) {
          moving = true;
        }
      }
      renderImprint();
      rafId = moving ? requestAnimationFrame(stepImprint) : 0;
    }

    function kickImprint() {
      if (!reducedMotion && !rafId) rafId = requestAnimationFrame(stepImprint);
    }

    imprint.addEventListener('pointermove', (e) => {
      const r = imprint.getBoundingClientRect();
      pointerX = e.clientX - r.left;
      pointerY = e.clientY - r.top;
      kickImprint();
    });
    imprint.addEventListener('pointerleave', () => {
      pointerX = -999;
      pointerY = -999;
      kickImprint();
    });
    window.addEventListener('resize', buildImprint, { passive: true });
    if (window.matchMedia) {
      window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', renderImprint);
    }
    buildImprint();
  }
})();
