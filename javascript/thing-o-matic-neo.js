/* Thing-o-Matic skin for Forge Neo: browser-tab title and icon, and line icons in place of the
   emoji on small tool buttons. Pairs with user.css. A button's own text is never changed, so
   anything that reads it keeps working. To turn the skin off: docs/thing-o-matic-neo-theme.md. */
(function () {
  "use strict";

  const STOCK_TITLE = "Stable Diffusion";
  const TITLE = "Forge Neo";
  const FAVICON = "data:image/svg+xml," + encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#10233a"/>' +
    '<path d="M10 52V34a22 22 0 0 1 44 0v18z" fill="#c9321f"/><path d="M20 52V37a12 12 0 0 1 24 0v15z" fill="#0b1b2e"/>' +
    '<path d="M32 27c1 6 8 8 8 16a8 8 0 0 1-16 0c0-4 3-5 4-9 2 1 3 3 3 5 2-3 2-7 1-12z" fill="#ffb27a"/></svg>');

  function brand() {
    // Forge adds "[45%]" in front of its own name while it works; swap the name, keep the progress
    if (document.title.includes(STOCK_TITLE)) document.title = document.title.replace(STOCK_TITLE, TITLE);
    let links = document.querySelectorAll("link[rel~='icon']");
    if (!links.length) {
      const link = document.createElement("link");
      link.rel = "icon";
      document.head.appendChild(link);
      links = [link];
    }
    links.forEach((l) => {
      if (l.getAttribute("href") === FAVICON) return;
      l.type = "image/svg+xml";
      l.setAttribute("href", FAVICON);
    });
  }

  const TRASH = '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5"/>';
  const ICONS = {
    "🔄": '<path d="M20 11a8 8 0 0 0-14.5-3.5L4 9M4 4v5h5M4 13a8 8 0 0 0 14.5 3.5L20 15M20 20v-5h-5"/>',
    "↙": '<path d="M18 6 7 17M7 8v9h9"/>',
    "🗑": TRASH,
    "📋": '<rect x="5" y="5" width="14" height="16" rx="2"/><path d="M9 5V3h6v2M9 11h6M9 15h6"/>',
    "🌀": '<path d="M12 12a2 2 0 1 1 2 2 5 5 0 1 1 3-5 8 8 0 1 1-6-5"/>',
    "🖌": '<path d="M20 4 10.5 13.5M9 13a4 4 0 0 0-4 4c0 1.5-1 2.5-2 3 4 1 9 0 9-4a3 3 0 0 0-3-3z"/>',
    "📝": '<path d="M4 20h4L19 9l-4-4L4 16zM13 7l4 4"/>',
    "⇅": '<path d="M8 20V4M4 8l4-4 4 4M16 4v16M12 16l4 4 4-4"/>',
    "🎲": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8.5 8.500h.01M15.5 8.500h.01M12 12h.01M8.5 15.500h.01M15.5 15.500h.01" stroke-width="2.6"/>',
    "♻": '<path d="M4 12a8 8 0 0 1 13.7-5.600L20 9M20 4v5h-5M12 8v4l3 2"/>',
    "🆕": '<path d="M12 5v14M5 12h14"/>',
    "➕": '<path d="M12 5v14M5 12h14"/>',
    "➖": '<path d="M5 12h14"/>',
    "❌": '<path d="M6 6l12 12M18 6 6 18"/>',
    "📂": '<path d="M3 19V5h6l2 3h9v3M3 19l3-8h16l-3 8z"/>',
    "↩": '<path d="M9 14 4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3"/>',
    "↪": '<path d="m15 14 5-5-5-5M20 9H10a6 6 0 0 0 0 12h3"/>',
    "🔗": '<path d="M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1"/>',
    "🔓": '<path d="M9 15a4 4 0 0 1-5-6l3-3M15 9a4 4 0 0 1 5 6l-3 3M8 3v3M16 21v-3"/>',
    "🪄": '<path d="M4 20 15 9M17 3v4M15 5h4M20 10v3M18.5 11.500h3M9 4v3M7.5 5.500h3"/>',
    "🧼": '<path d="M9 20h11M5 16l9-11 6 5-8 10H8z"/>',
    "⤴": '<path d="M5 19h6a5 5 0 0 0 5-5V5M11 10l5-5 5 5"/>',
    "💥": '<path d="M13 3 5 14h6l-1 7 8-11h-6z"/>',
    "📒": '<path d="M5 4h13v16H5zM9 4v16"/>',
    "💾": '<path d="M4 4h13l3 3v13H4zM8 4v5h7V4M8 20v-6h8v6"/>',
    "🗃": '<path d="M3 4h18v5H3zM5 9v11h14V9M10 13h4"/>',
    "🖼": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m4 18 5-6 4 4 3-3 5 5M15.5 8.500h.01"/>',
    "🎨": '<path d="M12 3a9 9 0 1 0 0 18c2 0 2-2 1-3s0-3 2-3h3a3 3 0 0 0 3-3c0-5-4-9-9-9zM7.5 12h.01M9.5 7.500h.01M14.5 7.500h.01"/>',
    "📐": '<path d="M4 4v16h16zM8 13v3h3"/>',
    "✨": '<path d="M11 4c1 5 2 6 7 7-5 1-6 2-7 7-1-5-2-6-7-7 5-1 6-2 7-7zM19 3v4M17 5h4"/>',
    "🧹": '<path d="M20 4 12 12M8 11l5 5M8 11c-2 1-4 4-5 8 4 1 8 0 10-3M7 16l-1 3"/>',
    "⏏": '<path d="m5 14 7-8 7 8zM5 18h14"/>',
  };
  const VARIATION = /\uFE0F/g; // some emoji carry an invisible "draw in colour" mark

  const sheet = document.createElement("style");
  const keys = Object.keys(ICONS);
  sheet.textContent = keys.map((k, i) => {
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#000" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">' + ICONS[k] + "</svg>";
    return '[data-tom-icon="' + i + '"]{--tom-icon:url("data:image/svg+xml,' + encodeURIComponent(svg) + '")}';
  }).join("\n");
  document.head.appendChild(sheet);

  function icons() {
    document.querySelectorAll(".gradio-button.tool, .gradio-button.so-seed-btn, .forge-btn").forEach((b) => {
      const i = keys.indexOf(b.textContent.trim().replace(VARIATION, ""));
      if (i < 0) {
        if (b.dataset.tomIcon) delete b.dataset.tomIcon;
        return;
      }
      if (b.dataset.tomIcon !== String(i)) b.dataset.tomIcon = i;
      if (b.title && !b.getAttribute("aria-label")) b.setAttribute("aria-label", b.title);
    });
  }

  brand();
  onUiLoaded(() => { brand(); setTimeout(icons, 0); }); // after extensions have added their own buttons
  onAfterUiUpdate(() => { brand(); icons(); }); // buttons can appear later
})();
