const uml = async className => {

  // Custom element to encapsulate Mermaid content.
  class MermaidDiv extends HTMLElement {

    /**
    * Creates a special Mermaid div shadow DOM.
    * Works around issues of shared IDs.
    * @return {void}
    */
    constructor() {
      super()

      // Create the Shadow DOM and attach style
      const shadow = this.attachShadow({mode: "open"})
      const style = document.createElement("style")
      style.textContent = `
      :host {
        display: block;
        line-height: initial;
        font-size: 16px;
      }
      div.diagram {
        margin: 0;
        overflow: visible;
      }

      /* Mermaid text/readability defaults inside shadow DOM */
      .mermaid .label,
      .mermaid .nodeLabel,
      .mermaid .edgeLabel,
      .mermaid text {
        fill: #1f2937;
        color: #1f2937;
      }

      /* Dark mode fixes for Mermaid labels/backgrounds */
      :host-context([data-md-color-scheme="slate"]) .mermaid .label,
      :host-context([data-md-color-scheme="slate"]) .mermaid .nodeLabel,
      :host-context([data-md-color-scheme="slate"]) .mermaid .edgeLabel,
      :host-context([data-md-color-scheme="slate"]) .mermaid text {
        fill: #ffffff !important;
        color: #ffffff !important;
      }

      :host-context([data-md-color-scheme="slate"]) .mermaid .labelBkg,
      :host-context([data-md-color-scheme="slate"]) .mermaid .edgeLabel rect {
        fill: #2b2b2b !important;
        stroke: rgba(255, 255, 255, 0.28) !important;
      }

      :host-context([data-md-color-scheme="slate"]) .mermaid .label-container,
      :host-context([data-md-color-scheme="slate"]) .mermaid .label-container rect,
      :host-context([data-md-color-scheme="slate"]) .mermaid .nodeLabel > rect,
      :host-context([data-md-color-scheme="slate"]) .mermaid .edgeLabel > rect,
      :host-context([data-md-color-scheme="slate"]) .mermaid g.label > rect {
        fill: #2b2b2b !important;
        stroke: rgba(255, 255, 255, 0.28) !important;
      }

      :host-context([data-md-color-scheme="slate"]) .mermaid foreignObject,
      :host-context([data-md-color-scheme="slate"]) .mermaid foreignObject div,
      :host-context([data-md-color-scheme="slate"]) .mermaid foreignObject span,
      :host-context([data-md-color-scheme="slate"]) .mermaid .nodeLabel p {
        background: #2b2b2b !important;
        background-color: #2b2b2b !important;
        color: #ffffff !important;
      }

      :host-context([data-md-color-scheme="slate"]) .mermaid .label,
      :host-context([data-md-color-scheme="slate"]) .mermaid .label *,
      :host-context([data-md-color-scheme="slate"]) .mermaid .nodeLabel,
      :host-context([data-md-color-scheme="slate"]) .mermaid .nodeLabel *,
      :host-context([data-md-color-scheme="slate"]) .mermaid .edgeLabel,
      :host-context([data-md-color-scheme="slate"]) .mermaid .edgeLabel * {
        color: #ffffff !important;
        fill: #ffffff !important;
      }`
      shadow.appendChild(style)
    }
  }

  if (typeof customElements.get("diagram-div") === "undefined") {
    customElements.define("diagram-div", MermaidDiv)
  }

  const getFromCode = parent => {
    // Handles <pre><code> text extraction.
    let text = ""
    for (let j = 0; j < parent.childNodes.length; j++) {
      const subEl = parent.childNodes[j]
      if (subEl.tagName.toLowerCase() === "code") {
        for (let k = 0; k < subEl.childNodes.length; k++) {
          const child = subEl.childNodes[k]
          const whitespace = /^\s*$/
          if (child.nodeName === "#text" && !(whitespace.test(child.nodeValue))) {
            text = child.nodeValue
            break
          }
        }
      }
    }
    return text
  }

  const applyDiagramColors = (container, darkMode) => {
    const textColor = darkMode ? "#ffffff" : "#1f2937"
    const labelFill = darkMode ? "#2b2b2b" : "#f3f4f6"
    const labelStroke = darkMode ? "rgba(255, 255, 255, 0.28)" : "rgba(31, 41, 55, 0.25)"

    container.querySelectorAll(".label, .nodeLabel, .edgeLabel, text").forEach(node => {
      node.style.fill = textColor
      node.style.color = textColor
    })

    container.querySelectorAll(
      ".labelBkg, .edgeLabel rect, .label-container, .label-container rect, .nodeLabel > rect, .edgeLabel > rect, g.label > rect"
    ).forEach(node => {
      node.style.fill = labelFill
      node.style.stroke = labelStroke
    })

    container.querySelectorAll("foreignObject, foreignObject div, foreignObject span, .nodeLabel p").forEach(node => {
      node.style.background = labelFill
      node.style.backgroundColor = labelFill
      node.style.color = textColor
    })
  }

  // Provide a default config in case one is not specified
  const defaultConfig = {
    startOnLoad: false,
    theme: "base",
    flowchart: {
      htmlLabels: false
    },
    er: {
      useMaxWidth: false
    },
    sequence: {
      useMaxWidth: false,
      noteFontWeight: "14px",
      actorFontSize: "14px",
      messageFontSize: "16px"
    }
  }

  // Load up the config
  mermaid.mermaidAPI.globalReset()
  const config = (typeof mermaidConfig === "undefined") ? defaultConfig : mermaidConfig
  const isDark = document.documentElement.getAttribute("data-md-color-scheme") === "slate"
  const mergedConfig = {
    ...config,
    // Use Mermaid base theme so themeVariables are consistently applied.
    theme: "base",
    securityLevel: "loose",
    flowchart: {
      ...(config.flowchart || {}),
      // Force html labels so inline <img> tags are preserved.
      htmlLabels: true
    },
    themeVariables: {
      ...(config.themeVariables || {}),
      darkMode: isDark,
      primaryTextColor: isDark ? "#ffffff" : "#1f2937",
      secondaryTextColor: isDark ? "#ffffff" : "#1f2937",
      tertiaryTextColor: isDark ? "#ffffff" : "#1f2937",
      lineColor: isDark ? "#d1d5db" : "#4b5563",
      edgeLabelBackground: isDark ? "#2b2b2b" : "#f3f4f6",
      fontFamily: "Arial"
    },
    // Force label colors inside Mermaid's own rendered SVG styles.
    themeCSS: `
      .label, .nodeLabel, .edgeLabel, text, tspan {
        fill: ${isDark ? "#ffffff" : "#1f2937"} !important;
        color: ${isDark ? "#ffffff" : "#1f2937"} !important;
      }
      .labelBkg, .edgeLabel > rect, .edgeLabel rect,
      .label-container, .label-container rect,
      .nodeLabel > rect, g.label > rect {
        fill: ${isDark ? "#2b2b2b" : "#f3f4f6"} !important;
        stroke: ${isDark ? "rgba(255, 255, 255, 0.28)" : "rgba(31, 41, 55, 0.25)"} !important;
      }
      foreignObject, foreignObject div, foreignObject span, .nodeLabel p {
        background: ${isDark ? "#2b2b2b" : "#f3f4f6"} !important;
        background-color: ${isDark ? "#2b2b2b" : "#f3f4f6"} !important;
        color: ${isDark ? "#ffffff" : "#1f2937"} !important;
      }
    `
  }
  mermaid.initialize(mergedConfig)

  // Find all of our Mermaid sources and render them.
  const blocks = document.querySelectorAll(`pre.${className}, diagram-div`)
  const surrogate = document.querySelector("html body")
  for (let i = 0; i < blocks.length; i++) {
    const block = blocks[i]
    const parentEl = (block.tagName.toLowerCase() === "diagram-div") ?
      block.shadowRoot.querySelector(`pre.${className}`) :
      block

    // Create a temporary element with the typeset and size we desire.
    // Insert it at the end of our parent to render the SVG.
    const temp = document.createElement("div")
    temp.style.visibility = "hidden"
    temp.style.display = "display"
    temp.style.padding = "0"
    temp.style.margin = "0"
    temp.style.lineHeight = "initial"
    temp.style.fontSize = "16px"
    surrogate.appendChild(temp)

    try {
      const res = await mermaid.render(`_diagram_${i}`, getFromCode(parentEl), temp)
      const content = res.svg
      const fn = res.bindFunctions
      const el = document.createElement("div")
      el.className = className
      el.innerHTML = content
      applyDiagramColors(el, isDark)
      if (fn) {
        fn(el)
      }

      // Insert the render where we want it and remove the original text source.
      // Mermaid will clean up the temporary element.
      const shadow = document.createElement("diagram-div")
      shadow.shadowRoot.appendChild(el)
      block.parentNode.insertBefore(shadow, block)
      parentEl.style.display = "none"
      shadow.shadowRoot.appendChild(parentEl)
      if (parentEl !== block) {
        block.parentNode.removeChild(block)
      }
    } catch (err) {} // eslint-disable-line no-empty

    if (surrogate.contains(temp)) {
      surrogate.removeChild(temp)
    }
  }
}

// This should be run on document load
document.addEventListener("DOMContentLoaded", () => {uml("mermaid")})
