/* Speed Focus Mode reviewer handler for Alerte Fatigue (Anki EDN) */

function faSfmOnKeyup() {
  if (typeof pycmd !== "undefined") {
    pycmd("fa_sfm:typeans");
  }
  var typeans = document.getElementById("typeans");
  if (typeans) {
    typeans.removeEventListener("keyup", faSfmOnKeyup);
  }
}

function faSfmBindTypeans() {
  var typeans = document.getElementById("typeans");
  if (typeans) {
    typeans.addEventListener("keyup", faSfmOnKeyup);
  }
}

/* ------------------------------------------------------------------
   Visual Alert: Immersive Call of Duty Low-Health Style Vignette Pulse
   ------------------------------------------------------------------ */

var faSfmAlertTimeout = null;

function faSfmEnsureAlertStyles() {
  var style = document.getElementById("fa-sfm-alert-style");
  if (!style) {
    style = document.createElement("style");
    style.id = "fa-sfm-alert-style";
    document.head.appendChild(style);
  }

  style.textContent = `
    @keyframes faSfmBorderPulse {
      0% {
        opacity: 0;
      }
      45% {
        opacity: 1;
      }
      55% {
        opacity: 1;
      }
      100% {
        opacity: 0;
      }
    }

    #fa-sfm-pulse-overlay {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      pointer-events: none;
      z-index: 99998;
      contain: strict;
      transform: translateZ(0);
      -webkit-transform: translateZ(0);
      backface-visibility: hidden;
      -webkit-backface-visibility: hidden;
      will-change: opacity;
      opacity: 0;
    }

    #fa-sfm-pulse-overlay.fa-sfm-type-question {
      background: radial-gradient(
        ellipse at center,
        rgba(0, 0, 0, 0) 65%,
        rgba(195, 75, 60, 0.12) 85%,
        rgba(195, 75, 60, 0.35) 98%
      );
      box-shadow:
        inset 0 0 0 2.5px rgba(210, 90, 75, 0.65),
        inset 0 0 30px rgba(195, 75, 60, 0.3);
    }

    #fa-sfm-pulse-overlay.fa-sfm-type-answer {
      background: radial-gradient(
        ellipse at center,
        rgba(0, 0, 0, 0) 65%,
        rgba(217, 130, 43, 0.12) 85%,
        rgba(217, 130, 43, 0.35) 98%
      );
      box-shadow:
        inset 0 0 0 2.5px rgba(225, 145, 65, 0.65),
        inset 0 0 30px rgba(217, 130, 43, 0.3);
    }

    #fa-sfm-pulse-overlay.fa-sfm-animating {
      animation: faSfmBorderPulse 3.2s ease-in-out forwards;
    }
  `;
}

function faSfmClearAlertVisual() {
  if (faSfmAlertTimeout) {
    clearTimeout(faSfmAlertTimeout);
    faSfmAlertTimeout = null;
  }
  var overlay = document.getElementById("fa-sfm-pulse-overlay");
  if (overlay) {
    overlay.classList.remove("fa-sfm-animating", "fa-sfm-type-question", "fa-sfm-type-answer");
    overlay.className = "";
  }
}

function faSfmTriggerAlertVisual(htmlMsg, alertType, qtOverlayActive) {
  if (faSfmAlertTimeout) {
    clearTimeout(faSfmAlertTimeout);
    faSfmAlertTimeout = null;
  }
  if (qtOverlayActive) {
    faSfmClearAlertVisual();
    return;
  }
  faSfmEnsureAlertStyles();

  var overlay = document.getElementById("fa-sfm-pulse-overlay");
  if (!overlay) {
    overlay = document.createElement("div");
    overlay.id = "fa-sfm-pulse-overlay";
    document.body.appendChild(overlay);
  }

  var typeClass = (alertType === "answer") ? "fa-sfm-type-answer" : "fa-sfm-type-question";

  // Clean reset of animation state without DOM mutation
  overlay.classList.remove("fa-sfm-animating", "fa-sfm-type-question", "fa-sfm-type-answer");
  overlay.className = typeClass;

  // Double rAF ensures the compositor sees the class change and triggers the animation smoothly
  requestAnimationFrame(function () {
    requestAnimationFrame(function () {
      overlay.classList.add("fa-sfm-animating");
    });
  });

  faSfmAlertTimeout = setTimeout(function () {
    faSfmClearAlertVisual();
  }, 3300);
}

// Expose globally
window.faSfmTriggerAlertVisual = faSfmTriggerAlertVisual;
window.faSfmClearAlertVisual = faSfmClearAlertVisual;

/* ------------------------------------------------------------------
   Hint Mode: Redacted Answer Structure Preview
   ------------------------------------------------------------------ */

function faSfmEnsureHintStyles() {
  var style = document.getElementById("fa-sfm-hint-style");
  if (!style) {
    style = document.createElement("style");
    style.id = "fa-sfm-hint-style";
    document.head.appendChild(style);
  }

  style.textContent = `
    @keyframes faSfmHintFadeIn {
      from {
        opacity: 0;
      }
      to {
        opacity: 1;
      }
    }

    #fa-sfm-hint-container {
      margin-top: 14px;
      user-select: none;
      -webkit-user-select: none;
      pointer-events: none;
      animation: faSfmHintFadeIn 180ms ease-out forwards;
    }

    .fa-sfm-hint-divider {
      display: flex;
      align-items: center;
      gap: 10px;
      margin: 10px 0 12px 0;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      opacity: 0.72;
      color: inherit;
    }

    .fa-sfm-hint-divider::before,
    .fa-sfm-hint-divider::after {
      content: "";
      flex: 1;
      height: 1px;
      background-color: rgba(100, 116, 139, 0.28);
    }

    .nightMode .fa-sfm-hint-divider::before,
    .nightMode .fa-sfm-hint-divider::after,
    .night_mode .fa-sfm-hint-divider::before,
    .night_mode .fa-sfm-hint-divider::after {
      background-color: rgba(148, 163, 184, 0.25);
    }

    .fa-sfm-redacted {
      display: inline;
      color: transparent !important;
      -webkit-text-fill-color: transparent !important;
      text-shadow: none !important;
      background-color: rgba(100, 116, 139, 0.28) !important;
      border-radius: 3px;
      padding: 0 2px;
      box-decoration-break: clone;
      -webkit-box-decoration-break: clone;
      user-select: none;
      -webkit-user-select: none;
    }

    .nightMode .fa-sfm-redacted,
    .night_mode .fa-sfm-redacted {
      background-color: rgba(148, 163, 184, 0.26) !important;
    }

    .cloze .fa-sfm-redacted {
      background-color: rgba(59, 130, 246, 0.24) !important;
    }

    .nightMode .cloze .fa-sfm-redacted,
    .night_mode .cloze .fa-sfm-redacted {
      background-color: rgba(137, 180, 250, 0.28) !important;
    }

    .fa-sfm-first-letter {
      display: inline;
      color: inherit;
      font-weight: inherit;
    }

    #fa-sfm-hint-container img,
    #fa-sfm-hint-container svg,
    [data-fa-hint-cloze="1"] img,
    [data-fa-hint-cloze="1"] svg {
      filter: blur(16px) grayscale(0.45) !important;
      opacity: 0.5 !important;
      pointer-events: none !important;
    }

    #fa-sfm-hint-container mjx-container,
    #fa-sfm-hint-container anki-mathjax,
    #fa-sfm-hint-container .MathJax,
    #fa-sfm-hint-container .katex,
    #fa-sfm-hint-container .fa-sfm-math,
    [data-fa-hint-cloze="1"] mjx-container,
    [data-fa-hint-cloze="1"] anki-mathjax,
    [data-fa-hint-cloze="1"] .MathJax,
    [data-fa-hint-cloze="1"] .katex,
    [data-fa-hint-cloze="1"] .fa-sfm-math {
      display: inline-block;
      background-color: rgba(100, 116, 139, 0.28) !important;
      border-radius: 3px !important;
      padding: 1px 4px;
      color: transparent !important;
      -webkit-text-fill-color: transparent !important;
      filter: none !important;
      opacity: 1 !important;
      pointer-events: none !important;
      user-select: none !important;
      -webkit-user-select: none !important;
    }

    #fa-sfm-hint-container anki-mathjax[block="true"],
    #fa-sfm-hint-container mjx-container[display="true"],
    [data-fa-hint-cloze="1"] anki-mathjax[block="true"],
    [data-fa-hint-cloze="1"] mjx-container[display="true"] {
      display: block;
      width: fit-content;
      margin-left: auto;
      margin-right: auto;
    }

    .nightMode #fa-sfm-hint-container mjx-container,
    .nightMode #fa-sfm-hint-container anki-mathjax,
    .nightMode #fa-sfm-hint-container .MathJax,
    .nightMode #fa-sfm-hint-container .katex,
    .nightMode #fa-sfm-hint-container .fa-sfm-math,
    .night_mode #fa-sfm-hint-container mjx-container,
    .night_mode #fa-sfm-hint-container anki-mathjax,
    .night_mode #fa-sfm-hint-container .MathJax,
    .night_mode #fa-sfm-hint-container .katex,
    .night_mode #fa-sfm-hint-container .fa-sfm-math {
      background-color: rgba(148, 163, 184, 0.26) !important;
    }

    [data-fa-hint-cloze="1"] mjx-container,
    [data-fa-hint-cloze="1"] anki-mathjax,
    [data-fa-hint-cloze="1"] .MathJax,
    [data-fa-hint-cloze="1"] .katex,
    [data-fa-hint-cloze="1"] .fa-sfm-math {
      background-color: rgba(59, 130, 246, 0.24) !important;
    }

    .nightMode [data-fa-hint-cloze="1"] mjx-container,
    .nightMode [data-fa-hint-cloze="1"] anki-mathjax,
    .nightMode [data-fa-hint-cloze="1"] .MathJax,
    .nightMode [data-fa-hint-cloze="1"] .katex,
    .nightMode [data-fa-hint-cloze="1"] .fa-sfm-math,
    .night_mode [data-fa-hint-cloze="1"] mjx-container,
    .night_mode [data-fa-hint-cloze="1"] anki-mathjax,
    .night_mode [data-fa-hint-cloze="1"] .MathJax,
    .night_mode [data-fa-hint-cloze="1"] .katex,
    .night_mode [data-fa-hint-cloze="1"] .fa-sfm-math {
      background-color: rgba(137, 180, 250, 0.28) !important;
    }

    #fa-sfm-hint-container mjx-container *,
    #fa-sfm-hint-container anki-mathjax *,
    #fa-sfm-hint-container .MathJax *,
    #fa-sfm-hint-container .katex *,
    #fa-sfm-hint-container .fa-sfm-math *,
    [data-fa-hint-cloze="1"] mjx-container *,
    [data-fa-hint-cloze="1"] anki-mathjax *,
    [data-fa-hint-cloze="1"] .MathJax *,
    [data-fa-hint-cloze="1"] .katex *,
    [data-fa-hint-cloze="1"] .fa-sfm-math * {
      opacity: 0 !important;
      color: transparent !important;
      -webkit-text-fill-color: transparent !important;
    }

    #fa-sfm-hint-container [data-fa-keep-visible="1"] img,
    #fa-sfm-hint-container [data-fa-keep-visible="1"] svg,
    [data-fa-hint-cloze="visible"] img,
    [data-fa-hint-cloze="visible"] svg {
      filter: none !important;
      opacity: 1 !important;
    }

    #fa-sfm-hint-container [data-fa-keep-visible="1"] mjx-container,
    #fa-sfm-hint-container [data-fa-keep-visible="1"] anki-mathjax,
    #fa-sfm-hint-container [data-fa-keep-visible="1"] .MathJax,
    #fa-sfm-hint-container [data-fa-keep-visible="1"] .katex,
    #fa-sfm-hint-container [data-fa-keep-visible="1"] .fa-sfm-math,
    [data-fa-hint-cloze="visible"] mjx-container,
    [data-fa-hint-cloze="visible"] anki-mathjax,
    [data-fa-hint-cloze="visible"] .MathJax,
    [data-fa-hint-cloze="visible"] .katex,
    [data-fa-hint-cloze="visible"] .fa-sfm-math {
      background-color: transparent !important;
      padding: 0;
      color: inherit !important;
      -webkit-text-fill-color: inherit !important;
      filter: none !important;
      opacity: 1 !important;
    }

    #fa-sfm-hint-container [data-fa-keep-visible="1"] mjx-container *,
    #fa-sfm-hint-container [data-fa-keep-visible="1"] anki-mathjax *,
    #fa-sfm-hint-container [data-fa-keep-visible="1"] .MathJax *,
    #fa-sfm-hint-container [data-fa-keep-visible="1"] .katex *,
    #fa-sfm-hint-container [data-fa-keep-visible="1"] .fa-sfm-math *,
    [data-fa-hint-cloze="visible"] mjx-container *,
    [data-fa-hint-cloze="visible"] anki-mathjax *,
    [data-fa-hint-cloze="visible"] .MathJax *,
    [data-fa-hint-cloze="visible"] .katex *,
    [data-fa-hint-cloze="visible"] .fa-sfm-math * {
      opacity: 1 !important;
      color: inherit !important;
      -webkit-text-fill-color: inherit !important;
    }
  `;
}

function faSfmRedactSubtree(rootNode, opts) {
  if (!rootNode) return;
  var showFirstLetter = Boolean(opts && opts.showFirstLetter);

  var inlineTags = {
    SPAN: true, MARK: true, FONT: true, B: true, STRONG: true,
    I: true, EM: true, U: true, SMALL: true, SUB: true, SUP: true,
    KBD: true, CODE: true
  };

  var elements = rootNode.querySelectorAll ? rootNode.querySelectorAll("*") : [];
  for (var i = 0; i < elements.length; i++) {
    var el = elements[i];
    if (el.closest && el.closest('[data-fa-keep-visible="1"]')) {
      continue;
    }
    if (inlineTags[el.tagName]) {
      el.style.backgroundColor = "";
      el.style.background = "";
      el.style.border = "";
      el.style.borderColor = "";
      el.style.boxShadow = "";
      el.style.outline = "";
      el.style.textDecoration = "";
    }
  }

  var skipTags = {
    STYLE: true, SCRIPT: true, NOSCRIPT: true, SVG: true, MATH: true,
    "MJX-CONTAINER": true, "ANKI-MATHJAX": true
  };
  var mathSkipTags = {
    SVG: true, MATH: true, "MJX-CONTAINER": true, "ANKI-MATHJAX": true
  };
  var blockTags = {
    DIV: true, P: true, LI: true, TD: true, TH: true, TR: true,
    H1: true, H2: true, H3: true, H4: true, H5: true, H6: true,
    DT: true, DD: true, BLOCKQUOTE: true, PRE: true, SECTION: true,
    ARTICLE: true, HEADER: true, FOOTER: true, FIGCAPTION: true
  };

  var lineRegex = /^(\s*(?:[•◦▪▸►–—→]|-(?=\s)|\d+[.)]\s+)\s*)?([\s\S]*?)(\s*)$/;
  var mathRegex = /(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\[latex\][\s\S]+?\[\/latex\]|\[\$\][\s\S]+?\[\/\$\]|\[\$\$\][\s\S]+?\[\/\$\$\])/gi;
  var state = { atLineStart: true };

  function appendRedactedPlainText(frag, text) {
    if (!text) return false;
    var didChange = false;
    var parts = text.split(/(\r?\n)/);

    for (var p = 0; p < parts.length; p++) {
      var part = parts[p];
      if (!part) continue;
      if (part === "\n" || part === "\r\n") {
        frag.appendChild(document.createTextNode(part));
        state.atLineStart = true;
        continue;
      }

      var leading = "";
      var body = "";
      var trailing = "";
      if (state.atLineStart) {
        var m = lineRegex.exec(part);
        leading = (m && m[1]) || "";
        body = (m && m[2]) || "";
        trailing = (m && m[3]) || "";
      } else {
        var mMid = /^(\s*)([\s\S]*?)(\s*)$/.exec(part);
        leading = (mMid && mMid[1]) || "";
        body = (mMid && mMid[2]) || "";
        trailing = (mMid && mMid[3]) || "";
      }

      if (leading) {
        frag.appendChild(document.createTextNode(leading));
      }
      if (body) {
        if (showFirstLetter && state.atLineStart) {
          var chars = Array.from(body);
          var firstChar = chars[0] || "";
          var rest = chars.slice(1).join("");
          if (firstChar) {
            var firstSpan = document.createElement("span");
            firstSpan.className = "fa-sfm-first-letter";
            firstSpan.appendChild(document.createTextNode(firstChar));
            frag.appendChild(firstSpan);
          }
          if (rest) {
            var restSpan = document.createElement("span");
            restSpan.className = "fa-sfm-redacted";
            restSpan.appendChild(document.createTextNode(rest.replace(/\S/g, "n")));
            frag.appendChild(restSpan);
          }
          state.atLineStart = false;
          didChange = true;
        } else {
          var span = document.createElement("span");
          span.className = "fa-sfm-redacted";
          span.appendChild(document.createTextNode(body.replace(/\S/g, "n")));
          frag.appendChild(span);
          state.atLineStart = false;
          didChange = true;
        }
      }
      if (trailing) {
        frag.appendChild(document.createTextNode(trailing));
      }
    }
    return didChange;
  }

  function walk(node) {
    if (!node) return;
    if (node.nodeType === 1) {
      if (skipTags[node.tagName]) {
        if (mathSkipTags[node.tagName]) {
          state.atLineStart = false;
        }
        return;
      }
      if (
        node.classList &&
        (node.classList.contains("MathJax") ||
          node.classList.contains("katex") ||
          node.classList.contains("fa-sfm-math"))
      ) {
        state.atLineStart = false;
        return;
      }
      if (node.tagName === "IMG" && node.classList && node.classList.contains("latex")) {
        if (node.parentNode) {
          var latexWrap = document.createElement("span");
          latexWrap.className = "fa-sfm-math";
          node.parentNode.replaceChild(latexWrap, node);
          latexWrap.appendChild(node);
        }
        state.atLineStart = false;
        return;
      }
      if (node.getAttribute && node.getAttribute("data-fa-keep-visible") === "1") return;
      if (node.tagName === "BR" || node.tagName === "HR") {
        state.atLineStart = true;
        return;
      }
      var isBlock = Boolean(blockTags[node.tagName]);
      if (isBlock) state.atLineStart = true;

      var children = Array.prototype.slice.call(node.childNodes);
      for (var c = 0; c < children.length; c++) {
        walk(children[c]);
      }

      if (isBlock) state.atLineStart = true;
      return;
    }

    if (node.nodeType === 3) {
      if (!node.nodeValue || node.nodeValue.trim().length === 0) {
        if (node.nodeValue && node.nodeValue.indexOf("\n") !== -1) {
          state.atLineStart = true;
        }
        return;
      }
      var text = node.nodeValue;
      var frag = document.createDocumentFragment();
      var changed = false;

      mathRegex.lastIndex = 0;
      var lastIdx = 0;
      var mm;
      while ((mm = mathRegex.exec(text)) !== null) {
        if (mm.index > lastIdx) {
          if (appendRedactedPlainText(frag, text.slice(lastIdx, mm.index))) {
            changed = true;
          }
        }
        var mathSpan = document.createElement("span");
        mathSpan.className = "fa-sfm-math";
        mathSpan.appendChild(document.createTextNode(mm[0]));
        frag.appendChild(mathSpan);
        state.atLineStart = false;
        changed = true;
        lastIdx = mathRegex.lastIndex;
      }
      if (lastIdx < text.length) {
        if (appendRedactedPlainText(frag, text.slice(lastIdx))) {
          changed = true;
        }
      }

      if (changed && node.parentNode) {
        node.parentNode.replaceChild(frag, node);
      }
    }
  }

  walk(rootNode);
}

function faSfmNormText(el) {
  return ((el && el.textContent) || "").replace(/\s+/g, " ").trim();
}

function faSfmCreateHintContainer(bannerLabel, showDivider) {
  var container = document.createElement("div");
  container.id = "fa-sfm-hint-container";
  if (showDivider !== false) {
    var divider = document.createElement("div");
    divider.className = "fa-sfm-hint-divider";
    divider.textContent = bannerLabel || "Indice — Structure du verso";
    container.appendChild(divider);
  }
  return container;
}

function faSfmClearRedactedHint() {
  var existing = document.getElementById("fa-sfm-hint-container");
  if (existing && existing.parentNode) {
    existing.parentNode.removeChild(existing);
  }
  var qa = document.getElementById("qa");
  if (qa) {
    var clozes = qa.querySelectorAll("[data-fa-hint-cloze]");
    for (var i = 0; i < clozes.length; i++) {
      if (clozes[i].dataset && clozes[i].dataset.faOrigHtml !== undefined) {
        clozes[i].innerHTML = clozes[i].dataset.faOrigHtml;
        delete clozes[i].dataset.faOrigHtml;
      }
      clozes[i].removeAttribute("data-fa-hint-cloze");
    }
    if (qa.dataset) {
      delete qa.dataset.faHintShown;
    }
  }
}

function faSfmApplyEdnTagColoring(qa, container, hintCfg) {
  if (!qa || !container || !hintCfg || hintCfg.preserve_tag_coloring === false) return;

  function findLiveFrontEl(selector) {
    var els = qa.querySelectorAll(selector);
    for (var i = 0; i < els.length; i++) {
      if (!els[i].closest || !els[i].closest("#fa-sfm-hint-container")) {
        return els[i];
      }
    }
    return null;
  }

  var liveSection = findLiveFrontEl(".section");
  var liveBar = findLiveFrontEl(".bar");

  var prefixes = Array.isArray(hintCfg.rank_class_prefixes) && hintCfg.rank_class_prefixes.length > 0
    ? hintCfg.rank_class_prefixes
    : ["edn-rang-"];

  var rankClasses = [];
  if (liveBar && liveBar.classList) {
    for (var c = 0; c < liveBar.classList.length; c++) {
      var cls = liveBar.classList[c];
      for (var p = 0; p < prefixes.length; p++) {
        if (cls.indexOf(prefixes[p]) === 0) {
          rankClasses.push(cls);
          break;
        }
      }
    }
  }

  // Fallback: detect Rang::A/B/C from #tagsData when edn_card_prefs.showRankBadge is true
  if (rankClasses.length === 0) {
    var prefs = window.edn_card_prefs || window.edn_prefs || {};
    if (prefs.showRankBadge === true) {
      var tagsEl = document.getElementById("tagsData");
      var tagsTxt = tagsEl ? (tagsEl.textContent || tagsEl.innerHTML || "") : "";
      var rang = tagsTxt.indexOf("Rang::A") !== -1 ? "A"
        : tagsTxt.indexOf("Rang::B") !== -1 ? "B"
        : tagsTxt.indexOf("Rang::C") !== -1 ? "C" : "";
      if (rang) {
        rankClasses.push("edn-rang-" + rang);
      }
    }
  }

  if (rankClasses.length > 0) {
    var targetBars = container.querySelectorAll(".bar, .barHider");
    for (var tb = 0; tb < targetBars.length; tb++) {
      for (var rc = 0; rc < rankClasses.length; rc++) {
        targetBars[tb].classList.add(rankClasses[rc]);
      }
    }
  }

  var secStyleProps = Array.isArray(hintCfg.sync_section_styles) ? hintCfg.sync_section_styles : ["borderColor", "borderImage"];
  if (liveSection && liveSection.style && secStyleProps.length > 0) {
    var targetSections = container.querySelectorAll(".section");
    for (var ts = 0; ts < targetSections.length; ts++) {
      for (var sp = 0; sp < secStyleProps.length; sp++) {
        var prop = secStyleProps[sp];
        var val = liveSection.style[prop];
        if (val) {
          targetSections[ts].style[prop] = val;
        }
      }
    }
  }

  var barStyleProps = Array.isArray(hintCfg.sync_bar_styles) ? hintCfg.sync_bar_styles : ["borderColor", "borderImage"];
  if (liveBar && liveBar.style && barStyleProps.length > 0) {
    var targetHintBars = container.querySelectorAll(".bar");
    for (var hb = 0; hb < targetHintBars.length; hb++) {
      for (var bp = 0; bp < barStyleProps.length; bp++) {
        var bProp = barStyleProps[bp];
        var bVal = liveBar.style[bProp];
        if (bVal) {
          targetHintBars[hb].style[bProp] = bVal;
        }
      }
    }
  }
}

var FA_SFM_MEDIA_SEL = "img, svg, canvas, anki-mathjax, mjx-container, math, .MathJax, .katex, .fa-sfm-math";

function faSfmTypesetMath(nodes) {
  if (!nodes || nodes.length === 0) return;
  try {
    if (window.MathJax && typeof window.MathJax.typesetPromise === "function") {
      window.MathJax.typesetPromise(nodes).catch(function () {});
    } else if (window.MathJax && window.MathJax.Hub && typeof window.MathJax.Hub.Queue === "function") {
      for (var i = 0; i < nodes.length; i++) {
        window.MathJax.Hub.Queue(["Typeset", window.MathJax.Hub, nodes[i]]);
      }
    }
  } catch (e) {}
}

function faSfmRemoveEmptyWrappers(startNode, stopRoot) {
  var cur = startNode;
  while (cur && cur !== stopRoot) {
    var parent = cur.parentNode;
    var hasText = faSfmNormText(cur).length > 0;
    var hasMedia = cur.querySelector ? Boolean(cur.querySelector(FA_SFM_MEDIA_SEL)) : false;
    if (!hasText && !hasMedia) {
      if (parent) {
        parent.removeChild(cur);
      }
      cur = parent;
    } else {
      break;
    }
  }
}

function faSfmApplyFieldFiltering(rootNode, resolveFieldMode) {
  if (!rootNode || !rootNode.querySelectorAll) return false;
  var fieldEls = Array.prototype.slice.call(rootNode.querySelectorAll("[data-fa-field]"));
  if (fieldEls.length === 0) return false;

  for (var i = 0; i < fieldEls.length; i++) {
    var el = fieldEls[i];
    if (!el.parentNode) continue;
    var fname = el.getAttribute("data-fa-field") || "";
    var isCloze = Boolean(el.querySelector && el.querySelector(".cloze"));
    var mode = resolveFieldMode(fname, el, isCloze);
    if (mode === "hidden") {
      var parent = el.parentNode;
      parent.removeChild(el);
      faSfmRemoveEmptyWrappers(parent, rootNode);
    } else if (mode === "visible") {
      el.setAttribute("data-fa-keep-visible", "1");
    }
  }
  return true;
}

function faSfmShowRedactedHint(answerHtml, bannerLabel, ednConfig, hintOptions) {
  var qa = document.getElementById("qa");
  if (!qa) return;
  if ((qa.dataset && qa.dataset.faHintShown === "1") || document.getElementById("fa-sfm-hint-container")) {
    return;
  }

  var edn = ednConfig || window.faSfmEdnConfig || {};
  var ednEnabled = edn.enabled !== false;
  var hintCfg = (ednEnabled && edn.hint_mode) ? edn.hint_mode : {};

  var opts = hintOptions || {};
  var fieldModes = opts.fields || {};
  var frontFields = Array.isArray(opts.frontFields) ? opts.frontFields : [];
  var showFirstLetter = Boolean(opts.showFirstLetter);
  var showDivider = opts.showDivider !== false;
  var redactOpts = { showFirstLetter: showFirstLetter };

  var defaultOptional = [
    "#mnemonicsMegaContainer",
    "#erreursFaitesMegaContainer",
    "#infoSupplementairesMegaContainer",
    "#cartesLieesMegaContainer",
    "#tagsMegaContainer",
    "#sourcesMegaContainer",
    "#commentsMegaContainer"
  ];
  var optionalList = (ednEnabled && Array.isArray(hintCfg.optional_containers))
    ? hintCfg.optional_containers
    : (ednEnabled ? defaultOptional : []);
  var optionalSel = optionalList.join(", ");

  function resolveFieldMode(fieldName, el, isClozeField) {
    if (fieldName && Object.prototype.hasOwnProperty.call(fieldModes, fieldName)) {
      var explicit = fieldModes[fieldName];
      if (explicit === "visible" || explicit === "redacted" || explicit === "hidden") {
        return explicit;
      }
    }
    if (isClozeField) return "redacted";
    if (fieldName && frontFields.indexOf(fieldName) !== -1) return "hidden";
    if (optionalSel && el && el.closest && el.closest(optionalSel)) return "hidden";
    return "redacted";
  }

  function hasExplicitActiveField(node) {
    if (!node || !node.querySelectorAll) return false;
    var els = node.querySelectorAll("[data-fa-field]");
    for (var idx = 0; idx < els.length; idx++) {
      var fn = els[idx].getAttribute("data-fa-field") || "";
      if (Object.prototype.hasOwnProperty.call(fieldModes, fn)) {
        var m = fieldModes[fn];
        if (m === "visible" || m === "redacted") return true;
      }
    }
    return false;
  }

  faSfmEnsureHintStyles();

  var temp = document.createElement("div");
  temp.innerHTML = answerHtml || "";

  // Remove hidden utility / metadata elements
  var hiddenNodes = temp.querySelectorAll("script, style, #flagsData, #tagsData, #errorsData, .barHider");
  for (var i = 0; i < hiddenNodes.length; i++) {
    if (hiddenNodes[i].parentNode) {
      hiddenNodes[i].parentNode.removeChild(hiddenNodes[i]);
    }
  }
  var allEls = Array.prototype.slice.call(temp.querySelectorAll("*"));
  for (var j = 0; j < allEls.length; j++) {
    var curEl = allEls[j];
    if (curEl.style && curEl.style.display === "none") {
      var keepDisplay = false;
      var innerFields = curEl.querySelectorAll ? curEl.querySelectorAll("[data-fa-field]") : [];
      for (var inf = 0; inf < innerFields.length; inf++) {
        var infName = innerFields[inf].getAttribute("data-fa-field") || "";
        var infMode = resolveFieldMode(infName, innerFields[inf], false);
        if (infMode === "visible" || infMode === "redacted") {
          keepDisplay = true;
          break;
        }
      }
      if (keepDisplay) {
        curEl.style.display = "";
      } else if (curEl.parentNode) {
        curEl.parentNode.removeChild(curEl);
      }
    }
  }

  var liveClozes = qa.querySelectorAll(".cloze");
  var tempClozes = temp.querySelectorAll(".cloze");
  var answerHr = temp.querySelector("#answer");
  var hasFieldMarkers = Boolean(temp.querySelector("[data-fa-field]"));

  // Case 1: Cloze deletion cards
  if (liveClozes.length > 0 && tempClozes.length > 0) {
    var count = Math.min(liveClozes.length, tempClozes.length);
    var typesetTargets = [];
    for (var c = 0; c < count; c++) {
      if (liveClozes[c].dataset && liveClozes[c].dataset.faOrigHtml === undefined) {
        liveClozes[c].dataset.faOrigHtml = liveClozes[c].innerHTML;
      }
      var fEl = tempClozes[c].closest ? tempClozes[c].closest("[data-fa-field]") : null;
      var clozeFieldName = fEl ? (fEl.getAttribute("data-fa-field") || "") : "";
      var clozeMode = resolveFieldMode(clozeFieldName, fEl, true);

      if (clozeMode === "hidden") {
        continue;
      }
      var clozeClone = tempClozes[c].cloneNode(true);
      if (clozeMode === "visible") {
        liveClozes[c].innerHTML = "";
        while (clozeClone.firstChild) {
          liveClozes[c].appendChild(clozeClone.firstChild);
        }
        liveClozes[c].setAttribute("data-fa-hint-cloze", "visible");
        typesetTargets.push(liveClozes[c]);
      } else {
        faSfmRedactSubtree(clozeClone, redactOpts);
        liveClozes[c].innerHTML = "";
        while (clozeClone.firstChild) {
          liveClozes[c].appendChild(clozeClone.firstChild);
        }
        liveClozes[c].setAttribute("data-fa-hint-cloze", "1");
        typesetTargets.push(liveClozes[c]);
      }
    }

    var extraBody = null;
    if (answerHr && answerHr.parentNode) {
      var extraFrag = document.createDocumentFragment();
      var sib = answerHr.nextSibling;
      while (sib) {
        var nextSib = sib.nextSibling;
        if (sib.nodeType === 1 || (sib.nodeType === 3 && sib.nodeValue.trim())) {
          extraFrag.appendChild(sib);
        }
        sib = nextSib;
      }
      if (faSfmNormText(extraFrag).length > 0) {
        extraBody = document.createElement("div");
        extraBody.appendChild(extraFrag);
        if (hasFieldMarkers) {
          faSfmApplyFieldFiltering(extraBody, resolveFieldMode);
        }
        faSfmRedactSubtree(extraBody, redactOpts);
      }
    } else if (hasFieldMarkers) {
      // Remove cloze elements/sections so only extra fields (e.g. Mnemonics) remain
      var clozeNodes = Array.prototype.slice.call(temp.querySelectorAll(".cloze"));
      for (var cn = 0; cn < clozeNodes.length; cn++) {
        var cSec = clozeNodes[cn].closest ? (clozeNodes[cn].closest(".section") || clozeNodes[cn]) : clozeNodes[cn];
        if (cSec && cSec.parentNode) {
          cSec.parentNode.removeChild(cSec);
        }
      }
      faSfmApplyFieldFiltering(temp, resolveFieldMode);
      if (faSfmNormText(temp).length > 0 || temp.querySelector(FA_SFM_MEDIA_SEL)) {
        extraBody = document.createElement("div");
        while (temp.firstChild) {
          extraBody.appendChild(temp.firstChild);
        }
        faSfmRedactSubtree(extraBody, redactOpts);
      }
    }

    if (showDivider || (extraBody && (faSfmNormText(extraBody).length > 0 || extraBody.querySelector(FA_SFM_MEDIA_SEL)))) {
      var clozeContainer = faSfmCreateHintContainer(bannerLabel, showDivider);
      if (extraBody && (faSfmNormText(extraBody).length > 0 || extraBody.querySelector(FA_SFM_MEDIA_SEL))) {
        clozeContainer.appendChild(extraBody);
      }
      qa.appendChild(clozeContainer);
      if (ednEnabled) {
        faSfmApplyEdnTagColoring(qa, clozeContainer, hintCfg);
      }
      typesetTargets.push(clozeContainer);
    }
    faSfmTypesetMath(typesetTargets);
    qa.dataset.faHintShown = "1";
    return;
  }

  // Case 2: Standard Anki <hr id="answer"> separator
  if (answerHr && answerHr.parentNode) {
    var ansFrag = document.createDocumentFragment();
    var cur = answerHr.nextSibling;
    while (cur) {
      var nextNode = cur.nextSibling;
      ansFrag.appendChild(cur);
      cur = nextNode;
    }
    var ansBody = document.createElement("div");
    ansBody.appendChild(ansFrag);
    if (hasFieldMarkers) {
      faSfmApplyFieldFiltering(ansBody, resolveFieldMode);
    }
    faSfmRedactSubtree(ansBody, redactOpts);

    if (showDivider || faSfmNormText(ansBody).length > 0 || ansBody.querySelector(FA_SFM_MEDIA_SEL)) {
      var hrContainer = faSfmCreateHintContainer(bannerLabel, showDivider);
      hrContainer.appendChild(ansBody);
      qa.appendChild(hrContainer);
      if (ednEnabled) {
        faSfmApplyEdnTagColoring(qa, hrContainer, hintCfg);
      }
      faSfmTypesetMath([hrContainer]);
    }
    qa.dataset.faHintShown = "1";
    return;
  }

  // Case 3: EDN / generic structured cards without #answer
  if (hasFieldMarkers) {
    faSfmApplyFieldFiltering(temp, resolveFieldMode);
  } else {
    var optionalNodes = optionalSel ? temp.querySelectorAll(optionalSel) : [];
    if (optionalNodes.length > 0) {
      var cloneWithoutOpt = temp.cloneNode(true);
      var cloneOpts = cloneWithoutOpt.querySelectorAll(optionalSel);
      for (var o = 0; o < cloneOpts.length; o++) {
        if (cloneOpts[o].parentNode) {
          cloneOpts[o].parentNode.removeChild(cloneOpts[o]);
        }
      }
      if (faSfmNormText(cloneWithoutOpt).length > 0) {
        for (var r = 0; r < optionalNodes.length; r++) {
          if (optionalNodes[r].parentNode) {
            optionalNodes[r].parentNode.removeChild(optionalNodes[r]);
          }
        }
      }
    }
  }

  var utilityIds = {};
  var utilList = Array.isArray(hintCfg.utility_ids) ? hintCfg.utility_ids : ["flagsData", "tagsData", "errorsData"];
  for (var ui = 0; ui < utilList.length; ui++) {
    utilityIds[utilList[ui]] = true;
  }
  var frontIds = { recto: true };
  var qaIdEls = qa.querySelectorAll(".items[id], .section[id], [id$='MegaContainer']");
  for (var fi = 0; fi < qaIdEls.length; fi++) {
    var fid = qaIdEls[fi].id;
    if (fid && !utilityIds[fid]) {
      frontIds[fid] = true;
    }
  }

  var frontTexts = {};
  var qaNorm = faSfmNormText(qa);
  if (qaNorm) frontTexts[qaNorm] = true;
  var qaSections = qa.querySelectorAll(".section");
  for (var s = 0; s < qaSections.length; s++) {
    var secNorm = faSfmNormText(qaSections[s]);
    if (secNorm) frontTexts[secNorm] = true;
  }
  var qaItems = qa.querySelectorAll(".items");
  for (var qi = 0; qi < qaItems.length; qi++) {
    var itemNorm = faSfmNormText(qaItems[qi]);
    if (itemNorm) frontTexts[itemNorm] = true;
  }

  function isFrontDuplicate(node) {
    if (!node || node.nodeType !== 1) return false;
    if (hasFieldMarkers && hasExplicitActiveField(node)) return false;
    if (node.id && frontIds[node.id]) return true;
    if (node.classList && node.classList.contains("recto")) return true;
    if (node.querySelector && node.querySelector("#recto, .recto")) return true;
    var descWithId = node.querySelectorAll ? node.querySelectorAll("[id]") : [];
    for (var d = 0; d < descWithId.length; d++) {
      if (frontIds[descWithId[d].id]) return true;
    }
    var nText = faSfmNormText(node);
    if (nText && frontTexts[nText]) return true;
    var descItems = node.querySelectorAll ? node.querySelectorAll(".items") : [];
    for (var di = 0; di < descItems.length; di++) {
      var diText = faSfmNormText(descItems[di]);
      if (diText && frontTexts[diText]) return true;
    }
    return false;
  }

  var bodyDiv = document.createElement("div");
  var children = Array.prototype.slice.call(temp.childNodes);
  for (var k = 0; k < children.length; k++) {
    var child = children[k];
    if (child.nodeType === 1 && child.tagName === "HR") {
      continue;
    }
    if (child.nodeType === 3 && !child.nodeValue.trim()) {
      continue;
    }
    if (isFrontDuplicate(child)) {
      continue;
    }
    bodyDiv.appendChild(child);
  }

  if (bodyDiv.childNodes.length === 0 && !hasFieldMarkers) {
    for (var m = 0; m < children.length; m++) {
      bodyDiv.appendChild(children[m]);
    }
  }

  faSfmRedactSubtree(bodyDiv, redactOpts);
  if (showDivider || faSfmNormText(bodyDiv).length > 0 || bodyDiv.querySelector(FA_SFM_MEDIA_SEL)) {
    var genericContainer = faSfmCreateHintContainer(bannerLabel, showDivider);
    genericContainer.appendChild(bodyDiv);
    qa.appendChild(genericContainer);
    if (ednEnabled) {
      faSfmApplyEdnTagColoring(qa, genericContainer, hintCfg);
    }
    faSfmTypesetMath([genericContainer]);
  }
  qa.dataset.faHintShown = "1";
}

window.faSfmShowRedactedHint = faSfmShowRedactedHint;
window.faSfmClearRedactedHint = faSfmClearRedactedHint;

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", function () {
    setTimeout(faSfmBindTypeans, 150);
  });
} else {
  setTimeout(faSfmBindTypeans, 150);
}
