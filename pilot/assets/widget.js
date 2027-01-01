// Derive the entire mount (including any reverse-proxy prefix) from the embed.
(() => {
  const script = document.currentScript;
  const url = new URL('assets/', script.src);
  if (script.dataset.businessId) url.searchParams.set('business_id', script.dataset.businessId);

  function mount() {
    const container = document.createElement('div');
    const root = container.attachShadow({ mode: 'open' });
    root.innerHTML = `
      <style>
        :host { all: initial; position: fixed; bottom: 18px; right: 18px; z-index: 2147483646; }
        iframe { display: block; width: min(382px, calc(100vw - 36px));
          height: min(584px, calc(100vh - 102px)); height: min(584px, calc(100dvh - 102px));
          border: 0; border-radius: 20px; background: white;
          box-shadow: 0 10px 50px #13271e24, 0 0 0 1px #163c2720; }
        iframe[hidden] { display: none; }
        button { display: block; margin: 12px 0 0 auto; padding: 0 20px; height: 50px;
          border: 0; border-radius: 28px; background: #114738; color: white;
          font: 600 15px system-ui; cursor: pointer; box-shadow: 0 4px 18px #112a2026; }
        button:hover { background: #236250; }
      </style>
      <iframe id="panel" hidden title="KBot customer support" referrerpolicy="no-referrer"></iframe>
      <button type="button" aria-controls="panel" aria-expanded="false">Ask KBot</button>`;
    const panel = root.querySelector('iframe');
    const button = root.querySelector('button');
    function show(open) {
      if (open && !panel.hasAttribute('src')) panel.src = url.href;
      panel.hidden = !open;
      button.textContent = open ? 'Close chat' : 'Ask KBot';
      button.setAttribute('aria-expanded', String(open));
      if (!open) button.focus();
    }
    button.addEventListener('click', () => show(panel.hidden));
    document.body.append(container);
    if (script.hasAttribute('data-open') && matchMedia('(min-width: 850px)').matches) show(true);
  }
  if (document.body) mount();
  else document.addEventListener('DOMContentLoaded', mount, { once: true });
})();
