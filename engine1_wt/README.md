# MediRoute — Engine 1: Web Technology (WT) Foundation

## The Logistics Intelligence Hub (Hubballi–Dharwad, Karnataka)

This package contains the complete frontend architecture of MediRoute, built as a commercial-grade logistics technology SaaS product.

### Design System Architecture

- **Manager Experience (`theme-manager`):** Futuristic dark logistics command centre (`#0B1220` midnight navy, illuminated cyan/blue accents, radar sweeps, high information density).
- **Driver Experience (`theme-driver`):** High-clarity light mobile-first interface (`#F5F7FB` background, crisp white cards, large $\ge 48\text{px}$ touch controls, high contrast daylight readability).
- **Typography:** Inter and Manrope with JetBrains Mono for telemetry codes.
- **Micro-Interactions:** Smooth Framer Motion transitions (page entrance, modals, drawers, toasts, spring button presses).

### Reusable UI Components Implemented

1. `PrimaryButton` — Variants (cyan, blue, success, danger), loading spinner, icons
2. `SecondaryButton` — Variants (outline, subtle, ghost), disabled states
3. `IconButton` — Hover glow, active highlight, accessibility titles
4. `MetricCard` — Real-time telemetry, trend delta, glow accent bar
5. `StatusBadge` — Delivered, in-transit, scheduled, pending, error with live beacon pulse
6. `PageHeader` — Breadcrumbs, title, status tags, action buttons
7. `SectionHeader` — Section grouping and action bars
8. `SearchBar` — Instant query filter with clear trigger
9. `FormInput` — Floating/standard label, icon prefix, validation error, hint
10. `SelectField` — Custom styled dropdown
11. `DataTable` — Sortable columns, custom cell renderers, row click actions, skeleton loader
12. `Modal` — Backdrop blur, keyboard escape, animated entry/exit
13. `Drawer` — Slide-over inspection panel for stop & order details
14. `ToastNotification` & `ToastContainer` — Stacked dismissible status alerts
15. `LoadingSkeleton` — Shimmering skeleton loader for async data
16. `EmptyState` — Illustrated icon state with action CTA
17. `ErrorState` — Diagnostic error state with retry callback
18. `ConfirmationDialog` — Dual-action modal for critical operations
19. `Sidebar` — Collapsible navigation with brand identity & Hubballi Central Warehouse tag
20. `TopNavigation` — Search bar, live IST clock, notification bell, user profile menu
21. `NotificationBell` — Real-time unread badge & popover notification feed
22. `ProfileMenu` — User avatar, role badge, switch role shortcut, sign out

### Core Routes

- `/` — Landing Page with brand identity, Hubballi–Dharwad stats, and role cards
- `/login` — Role-specific authentication portal (Manager vs Driver)
- `/manager` — Dark Logistics Command Centre dashboard
- `/driver` — Mobile-first driver field interface
- `/components` — Live interactive design system & component library showcase

### Scripts

- `npm run dev` — Start Vite development server
- `npm run build` — Production build
- `npm run preview` — Preview built bundle

