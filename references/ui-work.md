# Phase 1 — UI design (only for tasks that add or change screens/visuals)

Do this inline before writing logic. Skip entirely for backend/CLI/library work.

1. **Find the design source.** Order: design MCP if connected (Stitch, Figma, check your tool list; do not go hunting for servers that aren't there) → the design source named in `AGENTS.md` → the project's existing screens/components. Copy their conventions; do not invent a new look.
2. **Reuse the design system.** Use the project's theme/tokens for colors, text styles, spacing, radii and durations. A raw hex color, hardcoded font size or magic number in a widget/component is a review failure later. If the project has a shared component library (buttons, inputs, empty states), use it.
3. **Build presentation only.** Screens/components take data and callbacks; leave clearly named hooks (`onSubmit`, `onRetry`, a view-model/provider/hook seam) for the logic phase. No API calls, repositories or business rules in view code.
4. **Cover every state:** loading, empty, error (with retry), success, and long/short/RTL text when the project localizes.
5. **Accessibility floor:** labels for icon-only controls, tap targets ≥ 44px, text that survives large font scales (no fixed heights on text), contrast ≥ 4.5:1, never color as the only signal.
6. **Responsive:** size from available constraints, not device checks.

Stack hints (use the matching installed skill if Step 2 found one, it is more precise than these lines):
- Flutter: widgets small and `const`; read theme via `Theme.of`/extensions; `LayoutBuilder` over platform checks.
- React/Vue/Svelte: components + design tokens (CSS variables/Tailwind config); semantic HTML before ARIA.
- Native (Kotlin/Swift): follow the existing Compose/SwiftUI theme and previews.
