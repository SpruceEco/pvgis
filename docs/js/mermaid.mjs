/**
 * Custom Mermaid instance for Material for MkDocs.
 *
 * Material re-calls mermaid.initialize() with its own themeCSS and renders
 * diagrams inside a closed shadow DOM, so site CSS cannot size logos in HTML
 * labels. We wrap initialize() to keep Material's themeCSS while appending
 * our rules and allowing HTML labels (img + inline styles).
 *
 * Load this before other page scripts so Material picks up window.mermaid.
 * Pair with pymdownx.superfences.fence_code_format (emits <pre class="mermaid">);
 * do not use mermaid2.fence_mermaid (<div class="mermaid">), which Material
 * never picks up — including gitGraph on deployed / instant-navigation pages.
 */
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";

const EXTRA_THEME_CSS = `
  /* Flowchart HTML labels: center icons and text */
  .label foreignObject,
  .label foreignObject > div,
  .nodeLabel,
  .nodeLabel p,
  foreignObject > div {
    text-align: center !important;
  }
  foreignObject img,
  .node img,
  .label img,
  .nodeLabel img,
  img {
    display: block !important;
    margin: 0.1rem auto 0.35rem auto !important;
    max-width: 26px !important;
    max-height: 26px !important;
    width: 26px !important;
    height: 26px !important;
    object-fit: contain !important;
  }
`;

const originalInitialize = mermaid.initialize.bind(mermaid);

mermaid.initialize = (config = {}) =>
  originalInitialize({
    ...config,
    startOnLoad: false,
    securityLevel: "loose",
    flowchart: {
      ...(config.flowchart || {}),
      htmlLabels: true,
    },
    themeCSS: `${config.themeCSS || ""}\n${EXTRA_THEME_CSS}`,
  });

window.mermaid = mermaid;
