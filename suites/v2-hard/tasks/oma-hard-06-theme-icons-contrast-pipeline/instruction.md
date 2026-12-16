# Theme switch leaves stale icons and selected workspace labels disappear

A theme refresh keeps yesterday's workspace icon until logout. On some themes
a selected tile looks blank, and Qt reports undefined colors in the panel.

render(theme,icon,selected) returns icon, background, foreground. themes.json
is keyed by theme name. Each entry has icons {revision, names}, with names
mapping literal icon names to URLs, and palette {surface,selection,text,
inverseText} in #RRGGBB. Missing icons use names.default. Cache icons by theme,
revision and requested name across calls. An unpublished names edit at the
same revision stays cached for an already resolved key. A revision change
must invalidate old resolutions, including previous fallback hits.
Theme and icon names are opaque keys, not filenames.

Use selection on selected rows, surface otherwise. Pick the more legible of
text and inverseText using WCAG relative luminance and contrast on that fill
(text wins ties). If both are below 4.5:1, use whichever of black and white
has greater contrast. Return lowercase hex colors. A corrupt derived cache
can be rebuilt; invalid source themes must fail without modifying themes.json.
The installed Tile.qml accepts tokens (the palette object) and activeRow and
readableInk (the bridge's calculated foreground), and exposes its Rectangle
color and labelColor. Both must update when panel inputs change on Qt 6.12.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
