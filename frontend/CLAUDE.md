# frontend/CLAUDE.md — iYash design system + React conventions

> Loads when working under `frontend/`. Project-wide rules are in the root `CLAUDE.md`.

---

## 🎨 DESIGN SYSTEM — MANDATORY REFERENCE

### Color Palette

**These are the ONLY brand colors. Do not invent new colors.**

| Token | Hex | RGB | Usage |
|---|---|---|---|
| `primary-dark` | `#5a2b29` | `rgb(90, 43, 41)` | Headers, nav, footers, primary buttons, headings |
| `primary-accent` | `#9c5924` | `rgb(156, 89, 36)` | Hover states, active elements, links, metadata text |
| `secondary` | `#cb9960` | `rgb(203, 153, 96)` | Secondary buttons, tags, badges, featured glow |
| `light-warm` | `#e7d7ad` | `rgb(231, 215, 173)` | Card backgrounds, light surfaces, cream tones |
| `muted-sage` | `#b0b397` | `rgb(176, 179, 151)` | Success states, subtle accents, rating stars |

**Dark mode overrides:**
| Token | Value |
|---|---|
| `bg-base` | `#1a1210` |
| `bg-surface` | `rgba(90, 43, 41, 0.3)` |
| `text-primary` | `#e7d7ad` |
| `text-secondary` | `#cb9960` |

### Tailwind Config Pattern

```js
// tailwind.config.js — extend, don't replace
module.exports = {
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          dark: '#5a2b29',
          accent: '#9c5924',
          secondary: '#cb9960',
          light: '#e7d7ad',
          sage: '#b0b397',
        },
        surface: {
          dark: '#1a1210',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    }
  }
}
```

### Glassmorphism — The Exact Recipe

Use this for ALL cards, modals, and floating UI:

```css
/* Light mode */
.glass {
  background: rgba(231, 215, 173, 0.15);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border: 1px solid rgba(231, 215, 173, 0.25);
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(90, 43, 41, 0.1);
}

/* Dark mode */
.dark .glass {
  background: rgba(90, 43, 41, 0.25);
  border: 1px solid rgba(203, 153, 96, 0.15);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}
```

**Do NOT:**
- Use plain white cards (`bg-white`) — always use glassmorphism or a warm-tinted surface
- Use pure black text — use `#3a3a3a` for body, `#5a2b29` for headings
- Use blue links — links are `#9c5924`, hover `#cb9960`
- Use generic grays for borders — use `rgba(231, 215, 173, 0.25)` or `rgba(90, 43, 41, 0.1)`

### Micro-interactions — Required on Every Interactive Element

```css
/* Buttons */
.btn { transition: all 200ms ease; }
.btn:hover { transform: scale(1.02); }
.btn:active { transform: scale(0.98); }

/* Cards */
.card { transition: all 300ms ease; }
.card:hover { transform: translateY(-4px); box-shadow: /* enhanced */; }

/* Page entrance */
.page-enter { animation: fadeIn 300ms ease; }
```

**Every async operation needs:**
1. A loading skeleton (not a spinner — use skeleton shapes matching the content layout)
2. An error state (friendly message + retry button)
3. An empty state (illustration or icon + helpful text)

---

## ⚛️ FRONTEND CONVENTIONS

### Component Patterns

**Functional components only. No class components.**

```jsx
// EVERY component follows this structure:
import { useState } from 'react';

/**
 * AppCard displays a single app in the grid view.
 * @param {Object} props
 * @param {Object} props.app - App data object
 * @param {Function} props.onClick - Click handler
 */
export default function AppCard({ app, onClick }) {
  // 1. Hooks at the top
  const [isHovered, setIsHovered] = useState(false);

  // 2. Derived state / computations
  const ratingDisplay = app.average_rating.toFixed(1);

  // 3. Handlers
  const handleClick = () => onClick(app.slug);

  // 4. Early returns for edge cases
  if (!app) return null;

  // 5. Render
  return (
    <div className="glass rounded-2xl p-4 cursor-pointer card" onClick={handleClick}>
      {/* ... */}
    </div>
  );
}
```

### State Management Rules

| Data Type | Where to Store | Why |
|---|---|---|
| Auth state (user, tokens) | `AuthContext` | Global, needed everywhere |
| Theme (dark/light) | `ThemeContext` | Global, affects all components |
| Server data (apps, reviews) | Component state via hooks (`useApps`) | Fetch on mount, re-fetch on mutation |
| Form state | Local `useState` | Ephemeral, component-scoped |
| UI state (modals, dropdowns) | Local `useState` | Ephemeral, component-scoped |

**No Redux. No Zustand. Context + hooks is sufficient for this scale.**

### API Client Pattern

```js
// frontend/src/api/client.js
// Axios instance with:
// 1. Base URL from env
// 2. Request interceptor: attach access token
// 3. Response interceptor: on 401, try refresh token, retry original request once
// 4. On refresh failure: clear auth state, redirect to login

// Per-resource modules export functions, not classes:
// frontend/src/api/apps.js
export const getApps = (params) => client.get('/apps', { params });
export const getApp = (slug) => client.get(`/apps/${slug}`);
export const downloadApp = (slug) => client.get(`/apps/${slug}/download`, { responseType: 'blob' });
```

### Routing Structure

```jsx
// App.jsx routes
/                       → Home
/browse                 → Browse (with query params for filters)
/apps/:slug             → AppDetail
/login                  → Login
/register               → Register
/profile                → Profile (protected)
/admin                  → Dashboard (admin protected)
/admin/apps             → ManageApps (admin protected)
/admin/apps/new         → CreateApp (admin protected)
/admin/apps/:slug/edit  → EditApp (admin protected)
/admin/analytics        → Analytics (admin protected)
*                       → NotFound
```

### TailwindCSS Rules

- **Use the brand tokens**: `text-brand-dark`, `bg-brand-light`, `border-brand-secondary`, etc.
- **Responsive**: Always design mobile-first, then add `sm:`, `md:`, `lg:` breakpoints
- **Dark mode**: Use `dark:` prefix — `dark:bg-surface-dark`, `dark:text-brand-light`
- **No arbitrary values** unless absolutely necessary (prefer extending the config)
- **Component classes**: Extract repeated patterns into `@apply` utilities in `index.css`, but sparingly — prefer Tailwind classes inline
