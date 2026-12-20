# EL gaze design system v1

Design rules adapted from the owner's list for a readable desktop OS shell.

## Tokens and visual language

- Primary palette: one blue/cyan hue family at varied lightness. Accent, backgrounds, borders, selection, shadows, and status highlights stay within that hue family; no unrelated purple/pink/gold accents.
- Use eased gradients and low-noise backgrounds. Depth uses tinted blue shadows rather than generic black.
- Text uses high contrast, comfortable line-height, and medium-or-heavier weights. No essential labels below 13 CSS px in the desktop prototype.
- Focus rings remain highly visible. Hover/selected states visibly lift from their surfaces.
- Maintain a clear spacing grid but avoid decorative alignment rules and excess separators.

## Applied rules

- **Home:** keep the desktop almost empty—changeable wallpaper, the EL gaze mark centered, and a compact icon-only taskbar. No hero copy, app cards, or paragraphs on the home canvas.
- **Navigation:** the centered taskbar's launcher opens the **Horizon App Shelf**, which rises from the bottom with vertical Pinned / All apps / Spaces tabs. A sliding active dot moves vertically. Notepad document tabs also run vertically. The launcher is informed by familiar desktop app shelves but does not copy another OS's exact layout.
- **Boot:** the **Horizon Align** intro assembles the selected four-fin mark and fills four steady progress segments with plain status messages—no spinner or bouncing loader. It is a visual browser prototype, not firmware or a real bootloader.

1. **Fewer alignment lines:** retain only meaningful section/card dividers; avoid decorative grids.
2. **Meta tags + preview image:** title, description, Open Graph/Twitter tags, viewport-fit, and `og-preview.svg`.
3. **24 fps or more:** animation is limited to transform/opacity for compositor-friendly rendering; users requesting reduced motion get near-zero transitions. Browser/hardware frame rate cannot be guaranteed by CSS, so performance must be profiled on target devices.
4. **All shades the same hue:** blue/cyan hue family throughout the shell; semantic warning copy stays explicit rather than relying on red/yellow alone.
5. **Buttons on one line:** keep related controls in single flex rows; allow labels/content to wrap instead of overflowing.
6. **Eased gradients:** use smooth, restrained color transitions and easing on interactive changes.
7. **Slashed zeros in code:** `font-variant-numeric: slashed-zero` and OpenType zero feature for code/monospace contexts.
8. **Fade overlaps as a group:** modal backdrop and window content animate as a coordinated group.
9. **Highlights stick out:** clear active states, visible focus rings, and understated tinted glow.
10. **Use my design system:** central CSS custom properties and shared spacing/color/type rules.
11. **Keep the focus ring:** high-contrast `:focus-visible` indicators retained.
12. **Nothing scrolls sideways:** clip horizontal overflow; responsive grid and wrapping for content.
13. **No thin small text:** body labels and metadata are raised to readable sizes and weights.
14. **Urgency in words:** important state is stated plainly, e.g. “Prototype only — not an installer; it will not replace your current OS.”
15. **Full screens in svh:** use `100svh` for desktop shell and modal sizing, with `100vh` fallback from base styles.
16. **Tint shadows on color:** shadows carry the blue/cyan tint of the surface.
17. **Hang the quote marks:** use `hanging-punctuation` for future quoted copy.

## Accessibility and performance

- Keyboard navigation, semantic buttons/labels, and visible focus states are required.
- `prefers-reduced-motion` disables nonessential motion.
- Test at mobile widths and at 200% zoom; no sideways page scroll.
- Avoid using color as the only carrier of status; include text labels.
