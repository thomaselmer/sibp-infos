// Local stand-in for the canvas runtime: renders a .dc.html page (x-dc, helmet, sc-if, sc-for, {{holes}}, DCLogic).
// Throwaway, for screenshots only; behaviour may differ from the real canvas runtime.
(function () {
  class DCLogic {
    constructor(props) { this.props = props || {}; }
    setState(u) {
      const next = typeof u === 'function' ? u(this.state) : u;
      this.state = { ...this.state, ...next };
      schedule();
    }
  }
  window.DCLogic = DCLogic;
  let comp = null, tpl = null, root = null, pending = false;
  function schedule() { if (pending) return; pending = true; Promise.resolve().then(() => { pending = false; render(); }); }
  const HOLE = /\{\{\s*([\w.$]+)\s*\}\}/g;
  function get(scope, path) {
    const parts = path.split('.'); let v = scope[parts[0]];
    for (let i = 1; i < parts.length && v != null; i++) v = v[parts[i]];
    return v;
  }
  function single(str) { const m = /^\s*\{\{\s*([\w.$]+)\s*\}\}\s*$/.exec(str); return m ? m[1] : null; }
  function interp(str, scope) { return str.replace(HOLE, (_, p) => { const v = get(scope, p); return v == null ? '' : String(v); }); }
  function build(node, scope, out) {
    if (node.nodeType === 3) { out.appendChild(document.createTextNode(interp(node.nodeValue, scope))); return; }
    if (node.nodeType !== 1) return;
    const tag = node.tagName.toLowerCase();
    if (tag === 'sc-if') {
      const p = single(node.getAttribute('value') || ''); if (p && get(scope, p)) node.childNodes.forEach((c) => build(c, scope, out));
      return;
    }
    if (tag === 'sc-for') {
      const p = single(node.getAttribute('list') || ''); const as = node.getAttribute('as') || 'item';
      const list = (p && get(scope, p)) || [];
      list.forEach((item, i) => { const s = Object.create(scope); s[as] = item; s.index = i; node.childNodes.forEach((c) => build(c, s, out)); });
      return;
    }
    const el = node.namespaceURI === 'http://www.w3.org/2000/svg' ? document.createElementNS(node.namespaceURI, tag) : document.createElement(tag);
    for (const a of node.attributes) {
      if (a.name.startsWith('hint-')) continue;
      const p = single(a.value);
      if (/^on[a-z]/i.test(a.name) && p) {
        const fn = get(scope, p); if (typeof fn === 'function') el.addEventListener(a.name.slice(2).toLowerCase(), fn);
        continue;
      }
      if (p) {
        const v = get(scope, p);
        if (v === false || v == null) { if (a.name.startsWith('aria-')) el.setAttribute(a.name, 'false'); continue; }
        el.setAttribute(a.name, v === true ? (a.name.startsWith('aria-') ? 'true' : '') : String(v));
      } else el.setAttribute(a.name, interp(a.value, scope));
    }
    node.childNodes.forEach((c) => build(c, scope, el));
    out.appendChild(el);
  }
  function render() {
    const vals = comp.renderVals();
    const frag = document.createDocumentFragment();
    tpl.childNodes.forEach((c) => build(c, vals, frag));
    root.replaceChildren(frag);
    if (window.__shot) for (const el of root.querySelectorAll('div')) if (el.style.position === 'fixed' && /Prototyp/.test(el.textContent.slice(0, 40))) el.style.display = 'none';
  }
  document.addEventListener('DOMContentLoaded', () => {
    const x = document.querySelector('x-dc'); const helmet = x.querySelector('helmet');
    if (helmet) { [...helmet.childNodes].forEach((n) => document.head.appendChild(n)); helmet.remove(); }
    const script = document.querySelector('script[data-dc-script]');
    const Component = new Function('DCLogic', script.textContent.replace(/export\s+default\s+class/, 'class') + '\nreturn Component;')(DCLogic);
    tpl = document.createElement('div'); [...x.childNodes].forEach((n) => tpl.appendChild(n));
    root = x; comp = new Component({});
    render();
    if (comp.componentDidMount) comp.componentDidMount();
    window.__dc = comp;
  });
})();
