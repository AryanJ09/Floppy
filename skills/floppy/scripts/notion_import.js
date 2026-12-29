// Run in a Notion database page before "Merge with CSV". Choose file normally opens a picker that Claude cannot use.
// This keeps the picker closed and shows the file field on the page instead, labelled "Floppy CSV file input",
// so Claude's file upload tool can attach the CSV. It changes nothing in Notion and is gone after a reload.
(() => {
  if (window.__floppyHook) return 'already on';
  window.__floppyHook = true;
  const show = el => {
    el.setAttribute('aria-label', 'Floppy CSV file input');
    el.style.cssText = 'display:block;position:fixed;top:4px;left:300px;z-index:2147483647';
    if (!el.isConnected) document.body.appendChild(el);
  };
  const proto = HTMLInputElement.prototype;
  for (const name of ['click', 'showPicker']) {
    const original = proto[name];
    proto[name] = function () { return this.type === 'file' ? show(this) : original.call(this); };
  }
  document.addEventListener('click', e => {
    if (e.target.type === 'file') { e.preventDefault(); show(e.target); }
  }, true);
  return 'on';
})();
