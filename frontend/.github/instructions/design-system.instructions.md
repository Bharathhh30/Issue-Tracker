---
applyTo: "frontend/src/**"
---

# Issue Tracker — Design System
### Version 2.0 | Professional Edition
> Stack: React · TypeScript · Tailwind CSS · shadcn/ui · Aceternity UI · Framer Motion · TanStack Query

---

## Design Philosophy

**Aesthetic Direction: Editorial Precision**

This is not a generic SaaS dashboard. The Issue Tracker UI is built on one governing principle:
**white space is architecture, motion is language, and every element earns its place.**

The visual identity draws from high-end editorial design — light surfaces, near-black ink, one
commanding accent color. Motion that confirms, guides, and delights — never decorates.

> **The wow factor is motion.** Every state change, every page entry, every interaction
> communicates through smooth, purposeful animation. Nothing pops in. Nothing disappears.
> Everything *moves with intent*.

**Three words that govern every decision:** Precision. Weight. Motion.

---

## 1. Color System

### 1.1 Brand Accent

One accent color. Never two competing colors.

```css
--accent:            #D97706;   /* Amber-600 — primary actions, active states */
--accent-hover:      #B45309;   /* Amber-700 — hover */
--accent-light:      #FEF3C7;   /* Amber-100 — subtle tints, badge backgrounds */
--accent-muted:      #FFFBEB;   /* Amber-50  — page-level tints */
--accent-foreground: #FFFFFF;   /* text on filled accent buttons */
```

### 1.2 Light Mode (Default)

```css
--bg-page:          #FFFFFF;
--bg-surface:       #FFFFFF;
--bg-elevated:      #FFFFFF;
--bg-subtle:        #F4F4F5;   /* Zinc-100 */
--bg-inset:         #E4E4E7;   /* Zinc-200 */

--text-primary:     #09090B;   /* Zinc-950 */
--text-secondary:   #52525B;   /* Zinc-600 */
--text-muted:       #A1A1AA;   /* Zinc-400 */
--text-inverse:     #FAFAFA;

--border-default:   #E4E4E7;   /* Zinc-200 */
--border-strong:    #D4D4D8;   /* Zinc-300 */
--border-focus:     #D97706;   /* Accent */
--border-subtle:    #F4F4F5;   /* Zinc-100 */
```

### 1.3 Dark Mode

```css
--bg-page:          #000000;
--bg-surface:       #111111;
--bg-elevated:      #1A1A1A;
--bg-subtle:        #1F1F1F;
--bg-inset:         #2A2A2A;

--text-primary:     #FAFAFA;
--text-secondary:   #A1A1AA;
--text-muted:       #52525B;
--text-inverse:     #09090B;

--border-default:   #1F1F1F;
--border-strong:    #2A2A2A;
--border-focus:     #D97706;
--border-subtle:    #161616;
```

### 1.4 Semantic Status Colors

Fixed. Non-negotiable. Never swap for brand reasons.

```css
--status-open:           #16A34A; --status-open-bg: #F0FDF4; --status-open-border: #BBF7D0;
--status-progress:       #D97706; --status-progress-bg: #FFFBEB; --status-progress-border: #FDE68A;
--status-review:         #7C3AED; --status-review-bg: #F5F3FF; --status-review-border: #DDD6FE;
--status-done:           #52525B; --status-done-bg: #F4F4F5; --status-done-border: #E4E4E7;
--status-blocked:        #DC2626; --status-blocked-bg: #FEF2F2; --status-blocked-border: #FECACA;
```

### 1.5 Priority Colors

```css
--priority-urgent: #DC2626;
--priority-high:   #D97706;
--priority-medium: #52525B;
--priority-low:    #A1A1AA;
```

---

## 2. Typography

### 2.1 Font Stack

```ts
fontFamily: {
  display: ['"Instrument Serif"', 'Georgia', 'serif'],
  sans:    ['"DM Sans"', 'system-ui', 'sans-serif'],
  mono:    ['"JetBrains Mono"', 'Menlo', 'monospace'],
}
```

### 2.2 Type Scale

| Token | Tailwind Classes | Use |
|---|---|---|
| `display-xl` | `font-display text-5xl font-normal` | Page hero (login, onboarding) |
| `display-lg` | `font-display text-4xl font-normal` | Section hero titles |
| `display-sm` | `font-display text-2xl font-normal` | Card feature headings |
| `heading-xl` | `text-xl font-semibold` | Page titles, dialog titles |
| `heading-lg` | `text-lg font-semibold` | Section headers |
| `heading-sm` | `text-base font-semibold` | Card titles, group labels |
| `body-lg` | `text-base font-normal` | Primary body copy |
| `body-sm` | `text-sm font-normal` | Secondary copy, metadata |
| `caption` | `text-xs font-normal` | Timestamps, captions |
| `label` | `text-xs font-medium tracking-wide` | Form labels, column headers |
| `code` | `font-mono text-sm` | Issue IDs, code, hashes |

### 2.3 Typography Rules

- `font-display` only for `display-*` tokens — never on body or UI labels
- Column headers: `text-xs font-medium tracking-widest uppercase text-muted`
- Issue IDs: always `font-mono text-xs text-muted` — e.g. `#ISS-0042`
- Never `font-bold` on body text — `font-semibold` is the maximum
- Line height: `leading-tight` on headings, `leading-relaxed` on body paragraphs

---

## 3. Motion System

### 3.1 Core Principles

1. **Enter, don't appear.** Everything fades + slides in.
2. **Exit fast, enter slow.** Exits ~100ms, enters 200–300ms.
3. **Stagger with intent.** Lists animate children with `0.04s` delay.
4. **Respect `prefers-reduced-motion`.** Always wrap with `useReducedMotion()` guard.

### 3.2 Duration & Easing Tokens (`lib/motion.ts`)

```ts
export const duration = {
  instant: 0.08,
  fast:    0.15,
  base:    0.25,
  slow:    0.40,
  crawl:   0.60,
}

export const ease = {
  out:          [0.0, 0.0, 0.2, 1.0],
  in:           [0.4, 0.0, 1.0, 1.0],
  inOut:        [0.4, 0.0, 0.2, 1.0],
  spring:       { type: 'spring', stiffness: 400, damping: 30 },
  springGentle: { type: 'spring', stiffness: 200, damping: 25 },
}
```

### 3.3 Animation Presets (`lib/motion.ts`)

```ts
export const fadeUp = {
  initial:    { opacity: 0, y: 12 },
  animate:    { opacity: 1, y: 0 },
  exit:       { opacity: 0, y: -8 },
  transition: { duration: duration.slow, ease: ease.out },
}

export const staggerContainer = {
  animate: { transition: { staggerChildren: 0.04, delayChildren: 0.1 } },
}

export const staggerItem = {
  initial:    { opacity: 0, y: 8 },
  animate:    { opacity: 1, y: 0 },
  transition: { duration: duration.base, ease: ease.out },
}

export const scaleIn = {
  initial:    { opacity: 0, scale: 0.96 },
  animate:    { opacity: 1, scale: 1 },
  exit:       { opacity: 0, scale: 0.98 },
  transition: ease.springGentle,
}

export const slideRight = {
  initial:    { opacity: 0, x: -16 },
  animate:    { opacity: 1, x: 0 },
  exit:       { opacity: 0, x: -16 },
  transition: { duration: duration.base, ease: ease.out },
}

export const toastSlide = {
  initial:    { opacity: 0, y: 16, scale: 0.96 },
  animate:    { opacity: 1, y: 0,  scale: 1 },
  exit:       { opacity: 0, y: 8,  scale: 0.98 },
  transition: { duration: duration.base, ease: ease.out },
}
```

### 3.4 Motion Wrapper Components

Every page and list must use these. Never animate raw divs inline.

```tsx
// components/motion/PageWrapper.tsx
export const PageWrapper = ({ children }: { children: React.ReactNode }) => (
  <motion.div {...fadeUp} className="h-full">{children}</motion.div>
)

// components/motion/StaggerList.tsx
export const StaggerList = ({ children }: { children: React.ReactNode }) => (
  <motion.ul variants={staggerContainer} initial="initial" animate="animate">{children}</motion.ul>
)

// components/motion/StaggerItem.tsx
export const StaggerItem = ({ children, className }: StaggerItemProps) => (
  <motion.li variants={staggerItem} className={className}>{children}</motion.li>
)
```

---

## 4. Spacing & Layout

### 4.1 Spacing

Only multiples of 4px. No arbitrary values like `p-[13px]`.

### 4.2 App Shell Layout

```
Sidebar (w-64 expanded / w-[68px] collapsed) | Main Area (flex-1)
  Logo area h-14                             |   Topbar h-14 (sticky, border-b, backdrop-blur)
  Nav items                                  |   Page Content (px-8 py-6)
  Projects list                              |     max-w-6xl lists
  User + settings (pinned bottom)            |     max-w-4xl detail views
                                             |     max-w-lg forms
```

### 4.3 Grid Conventions

| View | Rule |
|---|---|
| Dashboard widgets | `grid grid-cols-12 gap-4` |
| Stat cards | `col-span-3` |
| Issue detail | content `col-span-8`, meta `col-span-4` |
| Project cards | `grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5` |
| Forms | single-column `max-w-lg` |

---

## 5. Component Specifications

### 5.1 Buttons (shadcn base + overrides)

```tsx
// Primary
"bg-amber-600 hover:bg-amber-700 active:bg-amber-800 text-white shadow-sm hover:shadow-md
 transition-all duration-150 hover:scale-[1.02] active:scale-[0.98]"

// Outline
"border border-zinc-200 bg-white hover:bg-zinc-50 text-zinc-800 shadow-sm hover:shadow transition-all duration-150"

// Ghost
"bg-transparent hover:bg-zinc-100 text-zinc-700 transition-colors duration-100"

// Destructive
"bg-red-600 hover:bg-red-700 text-white transition-all duration-150"
```

**Rules:**
- Every async button shows `<Loader2 className="animate-spin size-4" />` while pending
- Disable button AND show spinner during loading — never just one
- Never two filled buttons side by side — one primary, one outline/ghost

### 5.2 Form Fields

```tsx
<div className="space-y-2">
  <Label className="text-xs font-medium text-zinc-600 tracking-wide uppercase">
    Title <span className="text-red-500 ml-0.5">*</span>
  </Label>
  <Input
    className="h-10 bg-zinc-50 border-zinc-200
               focus-visible:ring-amber-500 focus-visible:border-amber-500
               transition-all duration-150"
  />
  <p className="text-xs text-zinc-400">Helper or error text</p>
</div>
```

### 5.3 Cards

```tsx
<Card className="
  bg-white border border-zinc-200 rounded-2xl
  shadow-[0_1px_4px_rgba(0,0,0,0.06)]
  hover:shadow-[0_4px_16px_rgba(0,0,0,0.10)]
  hover:-translate-y-0.5
  transition-all duration-200
">
```

- Border radius: `rounded-2xl` cards, `rounded-xl` inner, `rounded-lg` small
- Padding: `p-6` standard, `p-4` compact

### 5.4 Badges

- Shape: always `rounded-full` (pill) — never rectangular
- Status badges: outlined (tint bg + colored border + colored text)
- Priority Urgent + High: filled. Priority Medium + Low: outlined.

### 5.5 Sidebar Navigation

Active item uses Framer `layoutId="nav-active-bg"` — this is the signature motion of the sidebar.

```tsx
{isActive && (
  <motion.div
    layoutId="nav-active-bg"
    className="absolute inset-0 bg-amber-50 rounded-xl border border-amber-100"
    transition={ease.springGentle}
  />
)}
```

### 5.6 Tables

- Initial load: `StaggerList` + `StaggerItem`
- Row click → navigate to detail page (never a modal for detail)
- Column order: Checkbox | ID | Title | Status | Priority | Assignee | Updated
- Selected row: `bg-amber-50 border-l-2 border-amber-500`

### 5.7 Dialogs & Modals

- Always enter with `scaleIn` preset via Framer `AnimatePresence`
- Overlay: `bg-black/30 backdrop-blur-[2px]`
- Destructive confirmations: require typing item name to confirm

### 5.8 Empty States

- Every list, table, and grid must have an empty state — no exceptions
- Icon always inside `rounded-2xl bg-zinc-100` container — never bare
- Always enters with `fadeUp` animation

### 5.9 Skeleton Loading

- Skeletons must mirror real content — same size, shape, columns
- Always `animate-pulse`
- Transition to content: Framer `AnimatePresence` + `fadeUp`

### 5.10 Toasts

- Success: 3s | Error: 6s | Loading: persist until resolved
- Error copy: "Something went wrong. Try again." — never raw API messages
- Add Retry button on actionable errors

---

## 6. Aceternity UI — Usage Charter

Aceternity is a **prestige layer** — used to elevate specific moments only.

| Component | Allowed On | Notes |
|---|---|---|
| `BackgroundBeams` | Login page | 40% opacity behind card |
| `SparklesCore` | Empty dashboard (first login only) | Subtle |
| `TextGenerateEffect` | Login page heading | One-time on mount |
| `HoverBorderGradient` | Dashboard primary CTA | amber → orange |
| `CardSpotlight` | Project detail hero card | Spotlight: amber |
| `WavyBackground` | 404 / Error page | Subdued palette |

**Hard rules:**
- Maximum **1 Aceternity component visible at any time**
- All wrapped in `Suspense` with plain fallback
- All must respect `prefers-reduced-motion`
- Never on data-dense screens: issue list, tables, settings, forms
- Never stack Framer Motion on top of Aceternity components

---

## 7. Icons

**Lucide React exclusively.** No Heroicons, no mixing.

```tsx
size-3   // 12px — inline badge icons
size-4   // 16px — nav, button, table row icons
size-5   // 20px — section/page header icons
size-6   // 24px — empty state icons
```

- Always `currentColor` — never hardcode color on icons
- Icon + text: always `gap-2`, icon on left
- Standalone icon button: `size="icon"` + `aria-label` required

---

## 8. Dark Mode

- Strategy: Tailwind `class` — `dark` class on `<html>`
- Storage key: `localStorage` → `"theme"`: `"light" | "dark" | "system"`
- Always write both pairs:

```tsx
// ✅ Correct
className="bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-100"

// ❌ Missing dark pair
className="bg-white text-zinc-900"
```

---

## 9. Screen-by-Screen Rules

### Login / Auth
- `BackgroundBeams` 40% opacity, `bg-zinc-950` base
- Card: `max-w-sm`, `scaleIn` entry, heading via `TextGenerateEffect`
- Field errors inline — never a toast

### Dashboard
- Greeting in `font-display text-3xl`
- Stat cards with `numberFlip` + `staggerContainer`

### Issue List
- Table view: `StaggerList` + `StaggerItem`
- Board (Kanban): `@dnd-kit/core` for drag
- Bulk action bar: `toastSlide` from bottom

### Issue Detail
- `grid grid-cols-12` — content `col-span-8`, meta `col-span-4`
- Title inline-editable on click
- Breadcrumb: `Project → Issues → #ISS-042`

### Issue Create
- `Dialog max-w-2xl` + `scaleIn`
- Keyboard shortcut: `C` when not in an input
- Optimistic update — revert on failure

### Project CRUD
- Delete: type project name to confirm
- Color swatches: Zinc, Amber, Green, Violet, Blue, Red only

### Settings
- Auto-save with 800ms debounce
- Danger zone: `bg-red-50 border border-red-200 rounded-xl p-6`

---

## 10. Accessibility Standards

- All interactive elements keyboard-navigable
- Focus ring: `focus-visible:ring-2 ring-amber-500 ring-offset-2` — never remove
- Color never sole state indicator — always pair with icon or text
- Icon-only buttons: `aria-label` required
- Forms: `htmlFor` + `id` always paired, errors via `aria-describedby`
- Minimum touch target: `44×44px` on mobile
- Semantic HTML: `<nav>`, `<main>`, `<aside>`, `<header>`

---

## 11. Definition of Done — UI Quality Gate

- [ ] Light mode correct
- [ ] Dark mode correct
- [ ] Empty state implemented
- [ ] Skeleton matches real content shape
- [ ] Error state handled
- [ ] Async buttons show loading spinner
- [ ] Page entry uses `<PageWrapper>`
- [ ] Lists use `<StaggerList>` + `<StaggerItem>`
- [ ] Dialogs use `scaleIn`
- [ ] `prefers-reduced-motion` respected
- [ ] Keyboard navigable
- [ ] Icon-only buttons have `aria-label`
- [ ] No hardcoded hex colors
- [ ] No inline animation durations
- [ ] Tested at 375px mobile viewport
