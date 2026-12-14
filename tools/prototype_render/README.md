# Prototype render

Screenshots of a claude.ai design-canvas prototype, taken locally before it is published, so its layout can be
checked at desktop and phone width without opening the canvas.

- `support.js`: a stand-in for the canvas runtime. It renders a `.dc.html` page (`<x-dc>`, `<helmet>`, `sc-if`,
  `sc-for`, `{{…}}` holes, `on…` event attributes, the page's `Component extends DCLogic`). Throwaway quality: it is
  not the canvas's own runtime, so small differences from the canvas are possible; the pages are plain HTML with
  inline styles, so layout matches.
- `shoot.js`: opens a page in Playwright's Chromium and writes four full-page screenshots (desktop 1280 px and phone
  390 px, light and dark), hiding the prototype's fixed state pill. Exits 1 on a page error.

## Use

Copy the canvas's `.dc.html` files and `support.js` into one folder outside the repository (the pages load
`./support.js`), then run from the repository root:

```
node tools/prototype_render/shoot.js <folder>/Main.dc.html <folder>/shots/main
```

Playwright comes from the source checkout (`the-real-and-final-paragraph82b/frontend/node_modules`, after `npm ci`
there); `PW_PATH` names another installation. Its Chromium must be installed (`npx playwright install chromium`).

Screenshots use made-up prototype data only and stay outside Git.
