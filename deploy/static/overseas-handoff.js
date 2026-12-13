(() => {
  const q = new URLSearchParams(location.search);
  const sanitize = input => {
    const sku = String(input || '').trim().toUpperCase();
    return /^[A-Z0-9][A-Z0-9._-]{0,79}$/.test(sku) ? sku : '';
  };
  const lang = /^zh/i.test(document.documentElement.lang) ? 'zh-tw' : 'en';
  const sku = sanitize(q.get('sku'));
  if (sku) {
    for (const a of document.querySelectorAll('[data-quote-handoff]')) {
      const u = new URL(a.href);
      if (u.origin !== 'https://www.wafa.ltd') continue;
      u.searchParams.set('sku', sku);
      a.href = u.href;
    }
  }
  for (const a of document.querySelectorAll('a[data-quote-sku]')) {
    const code = sanitize(a.dataset.quoteSku);
    const u = new URL('https://www.wafa.ltd/' + lang + '/wholesale/quote/');
    if (code) u.searchParams.set('sku', code);
    a.href = u.href;
  }
})();
