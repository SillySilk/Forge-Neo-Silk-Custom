# Thing-o-Matic skin for Forge Neo

The painted family look shared with the Dashboard and the other apps: night blue, sunset accents,
one red button, and a painting of a furnace pouring colour into a canvas. It replaced the
black-and-gold speakeasy skin on 2026-12-22. The rules behind the look are in `C:\AI\Apps\DESIGN.md`.

No Python is changed and no controls are moved, so upstream merges don't touch it.

## Where it lives

```
user.css                          colours, type, banner, tabs (loaded after every other stylesheet)
javascript/thing-o-matic-neo.js   browser-tab title and icon; line icons in place of emoji
html/thing-o-matic/               the painting, its banner cut, and the fonts (served locally)
favicon.svg                       the icon as a file (the script embeds its own copy)
```

- Colours mostly work by setting Gradio's own variables, for both its light and dark modes.
- The script marks small buttons with `data-tom-icon` and never changes their text, so code that
  reads a button's emoji still works. An emoji it doesn't know simply stays an emoji; add it to `ICONS`.
- The MOSS Layout tab styles itself (its own repo) and reads the `--tom-*` colours from `user.css`.

## Changing it

Edit the file, then click **Reload UI** at the bottom of the page. A browser refresh is not enough: the
page names each file with a version stamp Forge works out when it loads, so the browser keeps its old copy.

## The painting

Made here with Krea Sick Ollie (9 steps, CFG 1), seed 1977934667. `picture-forge-banner.webp` is a
strip of the same picture with its empty sky widened.

## Turning it off

Delete `user.css` and `javascript/thing-o-matic-neo.js`, then click **Reload UI**.
