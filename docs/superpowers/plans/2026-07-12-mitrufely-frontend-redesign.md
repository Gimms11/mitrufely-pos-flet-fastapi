# MitrufelyPOS Frontend UX/UI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform the MitrufelyPOS Flet desktop frontend into a premium, commercial-grade POS by applying a cohesive Mitrufely design system (burgundy/orange/cream/gold), a shared component library, a new app shell (sidebar + topbar + animated navigation), and per-screen structural+visual refactors — without breaking the 100%-functional current app.

**Architecture:** Four sequential phases. Phase 1 builds a `design_system/` package (tokens + `ft.Theme`/`ColorScheme` + Fraunces/Inter fonts) behind a compatibility shim so nothing breaks. Phase 2 builds the shared `ui/` primitives + `components/` domain widgets. Phase 3 introduces an `AppShell` (collapsible burgundy sidebar + topbar + `AnimatedSwitcher` content host) and a cleaned nav dispatcher; `main.py` stays thin. Phase 4 refactors each screen against the new system in operational-priority order, decomposing the two giant views (`pos/`, `caja/`) into focused submodules and preserving each view's public facade (`XView(page, ...).build()`). Verification after every phase: the app runs and the critical flow (login → open turn → POS sale → checkout → close turn) passes end-to-end.

**Tech Stack:** Python 3.12, Flet 0.25.2 (`ft.Theme`/`ColorScheme`/`TextTheme`, `ft.BarChart`/`LineChart`/`PieChart`, `AnimatedSwitcher`, implicit `animate_*`, `page.fonts` static-font registration, `ft.DatePicker` + `date_picker_theme`), HTTPX (unchanged), existing `app_state`/`api_client` (unchanged logic).

**NON-NEGOTIABLE CONSTRAINT:** The frontend is currently 100% functional. Every task must keep it runnable. No task may change business rules (FEFO stock deduction, cash-turn enforcement, points accrual logic, JWT handling) or backend/API contracts. Refactors touch presentation and layout structure only. After each phase, run the app and exercise the critical flow before proceeding.

---

## File Structure (target)

**New packages (Phases 1–2):**
- `frontend/app/design_system/__init__.py` — re-exports all tokens + `build_theme()`.
- `frontend/app/design_system/colors.py` — brand color tokens + derived shades + `color_scheme` builder.
- `frontend/app/design_system/typography.py` — font registration map + type scale + `text_theme`.
- `frontend/app/design_system/scale.py` — spacing/radius/elevation/motion tokens.
- `frontend/app/design_system/theme.py` — `build_theme()` assembling `ft.Theme`.
- `frontend/assets/fonts/` — Fraunces + Inter static `.ttf` weight files.
- `frontend/app/ui/__init__.py` — re-exports primitives.
- `frontend/app/ui/surface.py` — `SurfaceCard`, `Panel`.
- `frontend/app/ui/buttons.py` — `PrimaryButton`, `SecondaryButton`, `GhostButton`, `DestructiveButton`.
- `frontend/app/ui/data.py` — `BrandDataTable`, `PaginationBar`, `FilterBar`, `Badge`, `Chip`.
- `frontend/app/ui/inputs.py` — `FormField`, `MoneyField`, `DniField`, `RucField`, `BrandDatePicker`.
- `frontend/app/ui/overlay.py` — `Dialog`, `ConfirmDialog`.
- `frontend/app/ui/feedback.py` — `PageHeader`, `SectionTitle`, `EmptyState`.
- `frontend/app/components/__init__.py` — re-exports domain widgets.
- `frontend/app/components/product_tile.py` — `ProductTile`.
- `frontend/app/components/cart.py` — `CartLine`, `CartSummary`.
- `frontend/app/components/turn_status.py` — `TurnStatusBadge`.
- `frontend/app/components/sweetcoin.py` — `SweetCoinBadge`.

**New shell (Phase 3):**
- `frontend/app/shell/__init__.py` — re-exports `AppShell`.
- `frontend/app/shell/app_shell.py` — `AppShell(page, on_logout)`; owns sidebar + topbar + content host + nav state.
- `frontend/app/shell/sidebar.py` — `_Sidebar` (collapsible, burgundy).
- `frontend/app/shell/topbar.py` — `_Topbar` (section title + turn status + date + user).
- `frontend/app/shell/sections.py` — `Section` constants + `SECTION_TO_VIEW` factory map (replaces `dashboard.py` dispatch).

**Refactored views (Phase 4):**
- `frontend/app/views/login.py` — rewritten (split-screen branded).
- `frontend/app/views/dashboard.py` — KPI section only (no longer the shell).
- `frontend/app/views/pos/__init__.py` — thin facade `POSView`.
- `frontend/app/views/pos/catalog.py`, `cart_panel.py`, `checkout.py`, `history.py` — submodules.
- `frontend/app/views/caja/__init__.py` — thin facade `CajaView`.
- `frontend/app/views/caja/turno.py`, `movimientos.py`, `history.py`, `admin_cajas.py` — submodules.
- `frontend/app/views/{inventario,reportes,puntos,clientes,productos,usuarios,categorias,logs}/` — refactored in place to shared-pattern.

**Modified:**
- `frontend/main.py` — slim: theme/font setup, render `LoginView` or `AppShell`.
- `frontend/app/stores/app_state.py` — add `current_section` field.
- `frontend/app/widgets/forms.py`, `frontend/app/widgets/notify.py` — re-point to design system (logic unchanged).

**Deleted (final task):**
- `frontend/app/theme.py` — once all imports migrated to `design_system`.

---

# PHASE 1 — Design System Foundation

**Phase exit criteria:** App runs unchanged. `page.theme = build_theme()` is set in `main.py`; native Flet controls render in burgundy/cream. No view files are edited yet. `app/theme.py` still exists and re-exports the new tokens so existing view imports keep working.

### Task 1.1: Acquire Fraunces + Inter static font files

**Files:**
- Create: `frontend/assets/fonts/` with: `Fraunces-SemiBold.ttf`, `Fraunces-Bold.ttf`, `Inter-Regular.ttf`, `Inter-Medium.ttf`, `Inter-SemiBold.ttf`, `Inter-Bold.ttf`.

- [ ] **Step 1: Create the assets/fonts directory**

```bash
mkdir -p frontend/assets/fonts
```

- [ ] **Step 2: Download the six static weight files from Google Fonts**

Download each from `https://github.com/google/fonts/raw/main/ofl/<family>/`. Exact URLs (static instances, since Flet 0.25 supports only static fonts):

```bash
cd frontend/assets/fonts
# Inter (variable font repo serves static instances under ofl/inter)
curl -L -o Inter-Regular.ttf    https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf
curl -L -o Inter-Medium.ttf     https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf
curl -L -o Inter-SemiBold.ttf   https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf
curl -L -o Inter-Bold.ttf       https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf
# Fraunces
curl -L -o Fraunces-SemiBold.ttf https://github.com/google/fonts/raw/main/ofl/fraunces/Fraunces%5Bopsz%2Cwght%5D.ttf
curl -L -o Fraunces-Bold.ttf     https://github.com/google/fonts/raw/main/ofl/fraunces/Fraunces%5Bopsz%2Cwght%5D.ttf
cd ../../..
```

> **Note on variable fonts:** Google's repo ships variable `.ttf`s. Flet 0.25 only renders static fonts reliably. If the downloaded files are variable and render incorrectly in Step 1.4, re-instance them to fixed weights with fonttools:
> `pip install fonttools && fonttools varLib.mutator Inter[opsz,wght].ttf wght=400` (repeat per weight, output named as above). Mark this as a fallback only if rendering looks wrong in Task 1.4.

- [ ] **Step 3: Verify files exist and are non-empty**

```bash
ls -la frontend/assets/fonts/
```
Expected: six files, each > 50KB.

- [ ] **Step 4: Commit**

```bash
git add frontend/assets/fonts/
git commit -m "feat(frontend): add Fraunces + Inter static font assets"
```

---

### Task 1.2: Create `design_system/colors.py` — brand tokens + ColorScheme

**Files:**
- Create: `frontend/app/design_system/__init__.py`
- Create: `frontend/app/design_system/colors.py`

- [ ] **Step 1: Create the package init (re-export populated in Task 1.5)**

`frontend/app/design_system/__init__.py`:
```python
"""MitrufelyPOS design system.

Single source of truth for brand tokens, type scale, and the assembled
`ft.Theme`. Import from `app.design_system` rather than submodules.
"""
```

- [ ] **Step 2: Write `colors.py` with brand tokens, derived shades, and a `color_scheme()` builder**

`frontend/app/design_system/colors.py`:
```python
"""Mitrufely brand color tokens and Material 3 ColorScheme mapping.

Brand spec colors map onto ft.ColorScheme so native Flet controls inherit
the brand automatically. Derived container/outline shades are tuned for
WCAG-AA contrast on the BONE surface (#FCFBF9).
"""
import flet as ft

# --- Brand spec colors (do not change) ---
BURGUNDY = "#5C0F1B"        # primary brand
BURGUNDY_DARK = "#4A0A14"   # secondary brand (hover/depth)
ORANGE = "#FF7A45"          # accent (CTA, active, totals)
CREAM = "#F7F6F5"           # background
BONE = "#FCFBF9"            # surface (cards, panels, dialogs)
INK = "#2A1115"             # primary text
GOLD = "#D4A24C"            # SweetCoin only (loyalty/rewards)

# --- Derived shades (contrast-tuned) ---
BURGUNDY_LIGHT = "#7A2230"           # primary_container-ish (hover tint on burgundy)
BURGUNDY_TINT = "#F3E6E8"            # secondary_container (subtle burgundy wash on bone)
ORANGE_TINT = "#FFDDC9"              # tertiary_container (subtle orange wash)
INK_700 = "#3D1F23"
INK_500 = "#6B4A4E"
INK_400 = "#9A8084"                  # secondary/tertiary text
OUTLINE = "#D9CFCB"                  # borders on bone
OUTLINE_VARIANT = "#ECE5E1"          # dividers
SUCCESS = "#2E7D4F"                  # brand-friendly green
WARNING = "#C77C1E"
ERROR = "#B3261E"                    # M3 error red
INFO = BURGUNDY

# Semantic aliases (match old theme.py names for the compat shim)
PRIMARY = BURGUNDY
PRIMARY_DARK = BURGUNDY_DARK
ACCENT = ORANGE
BACKGROUND = CREAM
SURFACE = BONE
TEXT_PRIMARY = INK
TEXT_SECONDARY = INK_500
WARNING_OLD = WARNING
SUCCESS_OLD = SUCCESS
ON_SURFACE = INK


def color_scheme() -> ft.ColorScheme:
    """Brand-aware Material 3 ColorScheme for page.theme."""
    return ft.ColorScheme(
        primary=BURGUNDY,
        on_primary=BONE,
        primary_container=BURGUNDY_LIGHT,
        on_primary_container=BONE,
        secondary=ORANGE,
        on_secondary=INK,
        secondary_container=ORANGE_TINT,
        on_secondary_container=INK,
        tertiary=GOLD,
        on_tertiary=INK,
        tertiary_container=BURGUNDY_TINT,
        on_tertiary_container=BURGUNDY,
        error=ERROR,
        on_error=BONE,
        error_container="#F9DEDC",
        on_error_container=ERROR,
        background=CREAM,
        on_background=INK,
        surface=BONE,
        on_surface=INK,
        surface_variant=BURGUNDY_TINT,
        on_surface_variant=INK_500,
        outline=OUTLINE,
        outline_variant=OUTLINE_VARIANT,
        shadow=ft.Colors.with_opacity(0.12, INK),
        scrim=ft.Colors.with_opacity(0.5, INK),
        inverse_surface=INK,
        on_inverse_surface=BONE,
        inverse_primary=ORANGE,
        surface_tint=BURGUNDY,
    )
```

- [ ] **Step 3: Verify it imports cleanly**

```bash
cd frontend && python -c "from app.design_system.colors import color_scheme; cs = color_scheme(); print('primary', cs.primary, 'tertiary', cs.tertiary)"
```
Expected: `primary #5C0F1B tertiary #D4A24C`

- [ ] **Step 4: Commit**

```bash
git add frontend/app/design_system/
git commit -m "feat(frontend): add design_system.colors brand tokens + ColorScheme"
```

---

### Task 1.3: Create `design_system/scale.py` — spacing/radius/elevation/motion tokens

**Files:**
- Create: `frontend/app/design_system/scale.py`

- [ ] **Step 1: Write the scale tokens**

`frontend/app/design_system/scale.py`:
```python
"""Spacing, radius, elevation, and motion tokens.

Replaces the scattered literals (border_radius=12, padding=20, BoxShadow(...))
duplicated across views. All views should import from here.
"""
import flet as ft

# --- Spacing (4-unit grid) ---
SP_1 = 4
SP_2 = 8
SP_3 = 12
SP_4 = 16
SP_5 = 20
SP_6 = 24
SP_8 = 32
SP_10 = 40
SP_14 = 56

# --- Radius ---
RADIUS_SM = 8
RADIUS_MD = 12
RADIUS_LG = 16
RADIUS_XL = 24
RADIUS_PILL = 999

# --- Page-level paddings ---
PAGE_PADDING = SP_8          # 32 — main content area
CARD_PADDING = SP_5          # 20 — inside cards
SECTION_PADDING = SP_8       # 32 — between major sections
SECTION_GAP = SP_6           # 24 — between cards in a row

# --- Elevation presets (replaces copy-pasted BoxShadow blocks) ---
from app.design_system.colors import INK

def _shadow(opacity: float, blur: float, spread: float = 0) -> list:
    return [ft.BoxShadow(spread_radius=spread, blur_radius=blur,
                         color=ft.Colors.with_opacity(opacity, INK))]

ELEVATION_0: list = []
ELEVATION_1 = _shadow(0.05, 10, 1)   # default card
ELEVATION_2 = _shadow(0.08, 16, 1)   # raised card / dialog
ELEVATION_3 = _shadow(0.12, 24, 2)   # topbar shadow on scroll, menu

# --- Motion ---
MOTION_FAST = 150
MOTION_NORMAL = 250
MOTION_SLOW = 400
EASE_OUT = ft.AnimationCurve.EASE_OUT_CUBIC
EASE_IN_OUT = ft.AnimationCurve.EASE_IN_OUT_CUBIC

def anim(duration: int = MOTION_NORMAL, curve=EASE_OUT) -> ft.Animation:
    return ft.Animation(duration=duration, curve=curve)
```

- [ ] **Step 2: Verify import**

```bash
cd frontend && python -c "from app.design_system.scale import ELEVATION_1, RADIUS_MD, anim; print(len(ELEVATION_1), RADIUS_MD)"
```
Expected: `1 12`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/design_system/scale.py
git commit -m "feat(frontend): add design_system.scale tokens"
```

---

### Task 1.4: Create `design_system/typography.py` — font map + type scale + TextTheme

**Files:**
- Create: `frontend/app/design_system/typography.py`

- [ ] **Step 1: Write the typography module**

`frontend/app/design_system/typography.py`:
```python
"""Font registration, type scale, and Material 3 TextTheme.

Fraunces (display/headings, crafted serif) + Inter (body/UI). Registered via
page.fonts in main.py; Theme.font_family sets Inter app-wide, and heading
roles use Fraunces via font_family on TextStyle.
"""
import flet as ft
from app.design_system.colors import INK, INK_500

# --- Font family keys (must match page.fonts keys in main.py) ---
DISPLAY = "Fraunces"   # headings, brand, totals
BODY = "Inter"         # everything else
MONO = "Consolas"      # logs / code-ish

# Static-font registration map consumed by main.py.
# Each value is an assets path (served by assets_dir="assets").
FONT_FILES = {
    f"{DISPLAY}-SemiBold": "/fonts/Fraunces-SemiBold.ttf",
    f"{DISPLAY}-Bold": "/fonts/Fraunces-Bold.ttf",
    f"{BODY}-Regular": "/fonts/Inter-Regular.ttf",
    f"{BODY}-Medium": "/fonts/Inter-Medium.ttf",
    f"{BODY}-SemiBold": "/fonts/Inter-SemiBold.ttf",
    f"{BODY}-Bold": "/fonts/Inter-Bold.ttf",
}

# Maps a family key to its default weight file (for Theme.font_family).
# Flet resolves "Inter" -> the family; per-control weight via TextStyle.weight.
FONT_FAMILIES = {DISPLAY: DISPLAY, BODY: BODY}

# --- Type scale: (family, size, weight) tuples ---
# Roles map onto M3 TextTheme slots AND are usable directly via text_style().
def _ts(family, size, weight=ft.FontWeight.NORMAL, color=INK) -> ft.TextStyle:
    return ft.TextStyle(font_family=family, size=size, weight=weight, color=color)

# Named roles (used directly by components)
ROLE_DISPLAY = _ts(DISPLAY, 34, ft.FontWeight.BOLD)
ROLE_H1 = _ts(DISPLAY, 24, ft.FontWeight.SEMI_BOLD)
ROLE_H2 = _ts(DISPLAY, 20, ft.FontWeight.SEMI_BOLD)
ROLE_H3 = _ts(BODY, 16, ft.FontWeight.SEMI_BOLD)
ROLE_SUBTITLE = _ts(BODY, 14, ft.FontWeight.MEDIUM, color=INK_500)
ROLE_BODY = _ts(BODY, 14)
ROLE_BODY_SM = _ts(BODY, 12)
ROLE_LABEL = _ts(BODY, 13, ft.FontWeight.MEDIUM)
ROLE_CAPTION = _ts(BODY, 11, color=INK_500)
ROLE_CODE = _ts(MONO, 12)
ROLE_MONEY = _ts(DISPLAY, 22, ft.FontWeight.SEMI_BOLD)  # totals / KPI values


def text_theme() -> ft.TextTheme:
    """Material 3 TextTheme wired to the brand type scale."""
    return ft.TextTheme(
        display_large=ROLE_DISPLAY,
        display_medium=_ts(DISPLAY, 28, ft.FontWeight.BOLD),
        display_small=_ts(DISPLAY, 22, ft.FontWeight.BOLD),
        headline_large=ROLE_H1,
        headline_medium=ROLE_H2,
        headline_small=_ts(DISPLAY, 18, ft.FontWeight.SEMI_BOLD),
        title_large=ROLE_H2,
        title_medium=ROLE_H3,
        title_small=_ts(BODY, 14, ft.FontWeight.SEMI_BOLD),
        body_large=ROLE_BODY,
        body_medium=_ts(BODY, 13),
        body_small=ROLE_BODY_SM,
        label_large=ROLE_LABEL,
        label_medium=_ts(BODY, 12, ft.FontWeight.MEDIUM),
        label_small=ROLE_CAPTION,
    )
```

> **Note:** `ft.FontWeight.SEMI_BOLD` exists in Flet 0.25. If an `AttributeError` appears in Step 2, replace with `ft.FontWeight.W_600` throughout this file.

- [ ] **Step 2: Verify import**

```bash
cd frontend && python -c "from app.design_system.typography import text_theme, FONT_FILES, BODY, DISPLAY; print(len(FONT_FILES), text_theme().body_large.font_family)"
```
Expected: `6 Inter`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/design_system/typography.py
git commit -m "feat(frontend): add design_system.typography (Fraunces+Inter scale)"
```

---

### Task 1.5: Create `design_system/theme.py` — `build_theme()` assembler

**Files:**
- Create: `frontend/app/design_system/theme.py`
- Modify: `frontend/app/design_system/__init__.py`

- [ ] **Step 1: Write `build_theme()`**

`frontend/app/design_system/theme.py`:
```python
"""Assembles the full ft.Theme from colors + typography + scale."""
import flet as ft
from app.design_system.colors import (
    color_scheme, BURGUNDY, BURGUNDY_DARK, ORANGE, CREAM, BONE, INK,
    INK_500, OUTLINE, OUTLINE_VARIANT, GOLD, ERROR, SUCCESS,
)
from app.design_system.typography import text_theme, BODY, DISPLAY
from app.design_system.scale import RADIUS_MD, RADIUS_LG, SP_1, SP_2


def build_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme=color_scheme(),
        text_theme=text_theme(),
        font_family=BODY,
        use_material3=True,
        scaffold_bgcolor=CREAM,
        canvas_color=CREAM,
        card_color=BONE,
        dialog_bgcolor=BONE,
        divider_color=OUTLINE_VARIANT,
        shadow_color=ft.Colors.with_opacity(0.12, INK),
        primary_color=BURGUNDY,
        # Native control sub-themes (brand inheritance without per-control styling)
        card_theme=ft.CardTheme(color=BONE, elevation=1,
                                shape=ft.RoundedRectangleBorder(radius=RADIUS_MD)),
        dialog_theme=ft.DialogTheme(bgcolor=BONE, elevation=2, title_text_style=ft.TextStyle(
            font_family=DISPLAY, size=20, weight=ft.FontWeight.SEMI_BOLD, color=INK)),
        snackbar_theme=ft.SnackBarTheme(bgcolor=INK, content_text_style=ft.TextStyle(color=BONE),
                                        behavior=ft.SnackBarBehavior.FLOATING,
                                        shape=ft.RoundedRectangleBorder(radius=RADIUS_MD)),
        tabs_theme=ft.TabsTheme(indicator_color=ORANGE, label_color=BURGUNDY,
                                unselected_label_color=INK_500, divider_color=OUTLINE_VARIANT),
        divider_theme=ft.DividerTheme(color=OUTLINE_VARIANT, thickness=1),
        scrollbar_theme=ft.ScrollbarTheme(thickness=8, radius=8, thumb_color=OUTLINE,
                                          track_visibility=False),
        data_table_theme=ft.DataTableTheme(
            heading_row_color={ft.ControlState.DEFAULT: BURGUNDY},
            heading_text_style=ft.TextStyle(color=BONE, weight=ft.FontWeight.SEMI_BOLD,
                                            size=13, font_family=BODY),
            data_text_style=ft.TextStyle(color=INK, size=13, font_family=BODY),
            data_row_min_height=44, data_row_max_height=52,
            divider_thickness=1, column_spacing=24, horizontal_margin=16,
            decoration=ft.BoxDecoration(color=BONE,
                                        border=ft.border.all(1, OUTLINE_VARIANT),
                                        borderRadius=ft.border_radius.all(RADIUS_MD)),
        ),
        date_picker_theme=ft.DatePickerTheme(
            bgcolor=BONE, header_bgcolor=BURGUNDY, header_foreground_color=BONE,
            today_bgcolor={ft.ControlState.DEFAULT: ORANGE_TINT_TODO},
            day_foreground_color={ft.ControlState.SELECTED: BONE},
            shape=ft.RoundedRectangleBorder(radius=RADIUS_LG),
            cancel_button_style=ft.ButtonStyle(color=BURGUNDY),
            confirm_button_style=ft.ButtonStyle(bgcolor=BURGUNDY, color=BONE),
        ),
        page_transitions=ft.PageTransitionsTheme(
            windows=ft.PageTransitionTheme.FADE_UPWARDS,
            linux=ft.PageTransitionTheme.FADE_UPWARDS,
            macos=ft.PageTransitionTheme.FADE_UPWARDS,
        ),
        tooltip_theme=ft.TooltipTheme(bgcolor=BURGUNDY_DARK,
                                      text_style=ft.TextStyle(color=BONE, size=12)),
        chip_theme=ft.ChipTheme(bgcolor=CREAM, selected_color=ORANGE_TINT_TODO,
                                label_text_style=ft.TextStyle(color=INK, size=13)),
    )
```

> **Note:** `ORANGE_TINT_TODO` and any other `*_TODO` names are deliberate — see Step 2.

- [ ] **Step 2: Fix the placeholder names before committing**

The `date_picker_theme` and `chip_theme` reference `ORANGE_TINT_TODO`. Replace both occurrences with the real token. Run this sed-equivalent via Edit: replace `ORANGE_TINT_TODO` → import from colors. In `theme.py`:
- Add `ORANGE_TINT, BURGUNDY_TINT` to the `from app.design_system.colors import (...)` line.
- Replace `ORANGE_TINT_TODO` → `ORANGE_TINT` (date_picker `today_bgcolor`) and `BURGUNDY_TINT` (chip `selected_color`).

After fix, re-read the file and confirm zero `TODO` strings remain:
```bash
grep -n "TODO" frontend/app/design_system/theme.py
```
Expected: no output.

- [ ] **Step 3: Populate `design_system/__init__.py` re-exports**

`frontend/app/design_system/__init__.py`:
```python
"""MitrufelyPOS design system. Import from `app.design_system`."""
from app.design_system.colors import (
    BURGUNDY, BURGUNDY_DARK, ORANGE, CREAM, BONE, INK, GOLD,
    BURGUNDY_LIGHT, BURGUNDY_TINT, ORANGE_TINT, INK_700, INK_500, INK_400,
    OUTLINE, OUTLINE_VARIANT, SUCCESS, WARNING, ERROR, INFO,
    PRIMARY, PRIMARY_DARK, ACCENT, BACKGROUND, SURFACE, TEXT_PRIMARY, TEXT_SECONDARY, ON_SURFACE,
    color_scheme,
)
from app.design_system.scale import (
    SP_1, SP_2, SP_3, SP_4, SP_5, SP_6, SP_8, SP_10, SP_14,
    RADIUS_SM, RADIUS_MD, RADIUS_LG, RADIUS_XL, RADIUS_PILL,
    PAGE_PADDING, CARD_PADDING, SECTION_PADDING, SECTION_GAP,
    ELEVATION_0, ELEVATION_1, ELEVATION_2, ELEVATION_3,
    MOTION_FAST, MOTION_NORMAL, MOTION_SLOW, EASE_OUT, EASE_IN_OUT, anim,
)
from app.design_system.typography import (
    DISPLAY, BODY, MONO, FONT_FILES, FONT_FAMILIES,
    ROLE_DISPLAY, ROLE_H1, ROLE_H2, ROLE_H3, ROLE_SUBTITLE,
    ROLE_BODY, ROLE_BODY_SM, ROLE_LABEL, ROLE_CAPTION, ROLE_CODE, ROLE_MONEY,
    text_theme,
)
from app.design_system.theme import build_theme
```

- [ ] **Step 4: Verify build_theme() constructs without error**

```bash
cd frontend && python -c "from app.design_system import build_theme; t = build_theme(); print('theme ok', t.font_family, t.color_scheme.primary)"
```
Expected: `theme ok Inter #5C0F1B`

- [ ] **Step 5: Commit**

```bash
git add frontend/app/design_system/
git commit -m "feat(frontend): assemble ft.Theme via design_system.build_theme()"
```

---

### Task 1.6: Convert `app/theme.py` into a compatibility shim

**Files:**
- Modify: `frontend/app/theme.py` (currently the green palette; 14 views import from it)

- [ ] **Step 1: Replace the entire file with a shim re-exporting new tokens**

`frontend/app/theme.py`:
```python
"""COMPATIBILITY SHIM — do not import from here in new code.

Re-exports the legacy token names (PRIMARY, ACCENT, ...) pointing at the NEW
Mitrufely design-system tokens so existing view imports keep working during
the Phase 4 migration. This file is DELETED at the end of Phase 4.

New code MUST import from `app.design_system`.
"""
import flet as ft
from app.design_system import (
    BURGUNDY as PRIMARY,
    BURGUNDY_DARK as PRIMARY_DARK,
    ORANGE as ACCENT,
    CREAM as BACKGROUND,
    BONE as SURFACE,
    INK as TEXT_PRIMARY,
    INK_500 as TEXT_SECONDARY,
    INK as ON_SURFACE,
    ERROR,
    WARNING,
    SUCCESS,
    BURGUNDY as INFO,
)
from app.design_system import RADIUS_MD as CARD_RADIUS
from app.design_system import CARD_PADDING
from app.design_system import SECTION_PADDING


def card_shadow():
    """Sombra suave estandar (compat). New code: use ELEVATION_1."""
    from app.design_system import ELEVATION_1
    return ELEVATION_1[0]


__all__ = [
    "PRIMARY", "PRIMARY_DARK", "ACCENT", "BACKGROUND", "SURFACE", "ERROR",
    "WARNING", "SUCCESS", "INFO", "TEXT_PRIMARY", "TEXT_SECONDARY", "ON_SURFACE",
    "CARD_RADIUS", "CARD_PADDING", "SECTION_PADDING", "card_shadow",
]
```

- [ ] **Step 2: Verify every legacy name still resolves**

```bash
cd frontend && python -c "from app.theme import PRIMARY, ACCENT, BACKGROUND, SURFACE, ERROR, WARNING, SUCCESS, INFO, TEXT_PRIMARY, TEXT_SECONDARY, ON_SURFACE, CARD_RADIUS, CARD_PADDING, SECTION_PADDING, card_shadow; print('shim ok', PRIMARY, ACCENT, card_shadow())"
```
Expected: `shim ok #5C0F1B #FF7A45 BoxShadow(...)` (no ImportError).

- [ ] **Step 3: Commit**

```bash
git add frontend/app/theme.py
git commit -m "refactor(frontend): theme.py -> compatibility shim over design_system"
```

---

### Task 1.7: Wire `build_theme()` + fonts into `main.py`

**Files:**
- Modify: `frontend/main.py`

- [ ] **Step 1: Add theme + font setup to `_setup_page`**

Edit `frontend/main.py`. In the imports (after line 6), add:
```python
from app.design_system import build_theme, FONT_FILES
```

In `_setup_page` (after `self.page.theme_mode = ft.ThemeMode.LIGHT`), add:
```python
        self.page.fonts = FONT_FILES
        self.page.theme = build_theme()
```

And change the `ft.app(target=main)` call at the bottom to register the assets dir:
```python
if __name__ == "__main__":
    ft.app(target=main, assets_dir="assets")
```

- [ ] **Step 2: Run the app — verify it launches and renders without error**

```bash
cd frontend && python main.py
```
Expected: window opens, login screen visible. The old login still uses `PRIMARY` (now burgundy via shim) so the accent color should already be burgundy. Fonts may not show on old Text controls yet (they don't set font_family) — that's fine, fixed in Phase 4.

- [ ] **Step 3: Commit**

```bash
git add frontend/main.py
git commit -m "feat(frontend): register brand theme + fonts in main.py"
```

---

### Task 1.8: Phase 1 verification gate

- [ ] **Step 1: Run the full critical flow**

```bash
cd frontend && python main.py
```
Manually exercise (with backend running): login as `admin@mitrufely.pe` / `admin123` → dashboard loads → click POS → open cash turn in Caja → process one sale in POS → checkout → close turn. Confirm no exceptions in console, no blank screens, navigation works.

- [ ] **Step 2: Confirm no view file was edited**

```bash
git diff --stat ee217cb -- frontend/app/views/ | tail -5
```
Expected: empty (only `main.py`, `theme.py`, `design_system/`, `assets/` changed).

- [ ] **Step 3: Commit the phase marker**

```bash
git commit --allow-empty -m "chore(frontend): Phase 1 complete — design system foundation (no view changes)"
```

---

# PHASE 2 — Shared Component Library

**Phase exit criteria:** `app/ui/` and `app/components/` exist and import cleanly. No view consumes them yet. App still runs unchanged. Each component is verified by a tiny inline construction test (no test framework in this project — verify by import + instantiate in a throwaway snippet, then discard).

> **Convention for all components:** import tokens from `app.design_system`; never hardcode hex or `ft.Colors.*` (except `ft.Colors.WHITE`/`with_opacity` for pure white/alpha where no brand token fits). Match surrounding code: class docstrings in Spanish-neutral, keep existing naming idioms (`build()` returning `ft.Control`, `self.page`).

### Task 2.1: `ui/surface.py` — SurfaceCard + Panel

**Files:**
- Create: `frontend/app/ui/__init__.py`
- Create: `frontend/app/ui/surface.py`

- [ ] **Step 1: Write the surface primitives**

`frontend/app/ui/surface.py`:
```python
"""Surface containers: SurfaceCard (elevated card) and Panel (bordered sub-section)."""
import flet as ft
from app.design_system import (
    BONE, CREAM, OUTLINE, OUTLINE_VARIANT, INK, ELEVATION_1, ELEVATION_0,
    RADIUS_MD, RADIUS_LG, CARD_PADDING, SP_4, SP_5, anim, MOTION_NORMAL,
    ROLE_H2, ROLE_BODY_SM,
)


class SurfaceCard(ft.Container):
    """Standard elevated content card. Replaces the 3 divergent stat cards
    and every inline `bgcolor=SURFACE, border_radius=12, shadow=BoxShadow(...)`."""

    def __init__(self, content, *, title=None, subtitle=None, icon=None,
                 actions=None, elevation=1, padding=CARD_PADDING, radius=RADIUS_MD,
                 bgcolor=BONE, animate=True, expand=None):
        body = content
        if title is not None or actions is not None:
            header = ft.Row(
                [
                    ft.Column(
                        [
                            ft.Row([icon, ft.Text(title, **_kw(ROLE_H2))] if icon else [ft.Text(title, **_kw(ROLE_H2))],
                                   spacing=8) if title else ft.Container(),
                            ft.Text(subtitle, **_kw(ROLE_BODY_SM)) if subtitle else ft.Container(),
                        ],
                        spacing=2, expand=True,
                    ),
                    *(actions or []),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            )
            body = ft.Column([header, ft.Divider(height=1, color=OUTLINE_VARIANT), content],
                             spacing=SP_4)
        super().__init__(
            content=body, bgcolor=bgcolor,
            border_radius=radius, padding=padding,
            shadow=(ELEVATION_1 if elevation >= 1 else ELEVATION_0) if elevation else None,
            animate=anim(MOTION_NORMAL) if animate else None,
            expand=expand,
        )


class Panel(ft.Container):
    """Bordered, non-elevated sub-section panel (e.g. cart summary inside a card)."""

    def __init__(self, content, *, padding=SP_4, radius=RADIUS_MD, bgcolor=CREAM):
        super().__init__(content=content, bgcolor=bgcolor, padding=padding,
                         border_radius=radius,
                         border=ft.border.all(1, OUTLINE_VARIANT))


def _kw(style: ft.TextStyle) -> dict:
    """TextStyle -> kwargs for ft.Text (font_family/size/weight/color)."""
    return {"font_family": style.font_family, "size": style.size,
            "weight": style.weight, "color": style.color}
```

- [ ] **Step 2: Verify construction**

```bash
cd frontend && python -c "from app.ui.surface import SurfaceCard, Panel; c=SurfaceCard(ft.Text('hi'), title='T'); p=Panel(ft.Text('x')); print('ok', type(c).__name__)"
```
Expected: `ok SurfaceCard`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/ui/surface.py
git commit -m "feat(frontend): add ui.surface (SurfaceCard, Panel)"
```

---

### Task 2.2: `ui/buttons.py` — Primary/Secondary/Ghost/Destructive

**Files:**
- Create: `frontend/app/ui/buttons.py`

- [ ] **Step 1: Write branded button variants**

`frontend/app/ui/buttons.py`:
```python
"""Brand button variants built on ft.ElevatedButton/ft.OutlinedButton/ft.TextButton."""
import flet as ft
from app.design_system import (
    ORANGE, BURGUNDY, BURGUNDY_DARK, BONE, INK, ERROR, OUTLINE,
    RADIUS_MD, RADIUS_PILL,
)


def _state_color(base, hover=None):
    return {
        ft.ControlState.HOVERED: hover or base,
        ft.ControlState.DEFAULT: base,
    }


class PrimaryButton(ft.ElevatedButton):
    """Orange CTA. Use for the single most important action per screen."""
    def __init__(self, text, *, on_click=None, icon=None, leading=None, trailing=None,
                 full_width=False, loading=False, size="md", disabled=False):
        h = {"sm": 36, "md": 44, "lg": 52}[size]
        super().__init__(
            text, on_click=on_click, icon=icon, leading=leading, trailing=trailing,
            disabled=disabled or loading,
            width=None if not full_width else None,
            height=h,
            style=ft.ButtonStyle(
                bgcolor=_state_color(ORANGE, BURGUNDY),
                color=BONE,
                elevation={ft.ControlState.DEFAULT: 2, ft.ControlState.HOVERED: 4,
                           ft.ControlState.DISABLED: 0},
                padding=ft.padding.symmetric(horizontal=20, vertical=4),
                shape=ft.RoundedRectangleBorder(radius=RADIUS_MD),
            ),
        )
        if full_width:
            self.expand = True
        if loading:
            self.icon = ft.ProgressBar(width=16, height=16, color=BONE)


class SecondaryButton(ft.OutlinedButton):
    """Burgundy-outlined supporting action."""
    def __init__(self, text, *, on_click=None, icon=None, full_width=False,
                 size="md", disabled=False):
        h = {"sm": 36, "md": 44, "lg": 52}[size]
        super().__init__(
            text, on_click=on_click, icon=icon, disabled=disabled, height=h,
            style=ft.ButtonStyle(
                color=BURGUNDY,
                side=ft.BorderSide(1, BURGUNDY),
                bgcolor=_state_color("transparent", "rgba(92,15,27,0.06)"),
                padding=ft.padding.symmetric(horizontal=18, vertical=4),
                shape=ft.RoundedRectangleBorder(radius=RADIUS_MD),
            ),
        )
        if full_width:
            self.expand = True


class GhostButton(ft.TextButton):
    """Tertiary text-only action."""
    def __init__(self, text, *, on_click=None, icon=None, disabled=False):
        super().__init__(text, on_click=on_click, icon=icon, disabled=disabled,
                         style=ft.ButtonStyle(color=BURGUNDY,
                                              shape=ft.RoundedRectangleBorder(radius=RADIUS_MD)))


class DestructiveButton(ft.ElevatedButton):
    """Error-red destructive action (delete, void sale)."""
    def __init__(self, text, *, on_click=None, icon=None, full_width=False, size="md"):
        h = {"sm": 36, "md": 44, "lg": 52}[size]
        super().__init__(
            text, on_click=on_click, icon=icon, height=h,
            style=ft.ButtonStyle(
                bgcolor=_state_color(ERROR, "#8E1D17"),
                color=BONE, elevation={ft.ControlState.DEFAULT: 2, ft.ControlState.HOVERED: 4},
                padding=ft.padding.symmetric(horizontal=18, vertical=4),
                shape=ft.RoundedRectangleBorder(radius=RADIUS_MD),
            ),
        )
        if full_width:
            self.expand = True
```

- [ ] **Step 2: Verify**

```bash
cd frontend && python -c "from app.ui.buttons import PrimaryButton, SecondaryButton, GhostButton, DestructiveButton; print(PrimaryButton('x').text)"
```
Expected: `x`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/ui/buttons.py
git commit -m "feat(frontend): add ui.buttons (Primary/Secondary/Ghost/Destructive)"
```

---

### Task 2.3: `ui/inputs.py` — FormField + Money/Dni/Ruc fields + BrandDatePicker

**Files:**
- Create: `frontend/app/ui/inputs.py`

- [ ] **Step 1: Write branded inputs**

`frontend/app/ui/inputs.py`:
```python
"""Branded form inputs. Replace repeated border_color=PRIMARY/focused_border_color blocks."""
import flet as ft
from app.design_system import BURGUNDY, BURGUNDY_DARK, ERROR, INK_500, RADIUS_MD
from app.widgets.forms import (validate_money, validate_dni, validate_ruc,
                               validate_required, validate_int)


class FormField(ft.TextField):
    """Standard branded text field. Default border uses outline tokens; focus -> burgundy."""
    def __init__(self, label, *, value="", password=False, can_reveal=False, prefix_icon=None,
                 width=None, on_change=None, on_submit=None, required=False, hint=None,
                 multiline=False, max_lines=None, keyboard_type=None):
        super().__init__(
            label=label, value=value, password=password, can_reveal_password=can_reveal,
            prefix_icon=prefix_icon, width=width, on_change=on_change, on_submit=on_submit,
            hint_text=hint, multiline=multiline, max_lines=max_lines, keyboard_type=keyboard_type,
            border_color="transparent", focused_border_color=BURGUNDY,
            error_border_color=ERROR, focused_error_border_color=ERROR,
            border_radius=RADIUS_MD, text_size=14, label_style=ft.TextStyle(size=13, color=INK_500),
            text_style=ft.TextStyle(size=14),
        )
        self._required = required


class MoneyField(FormField):
    def __init__(self, label="Monto", *, value="", width=None, on_change=None,
                 required=True, min_val=0.0):
        super().__init__(label, value=value, width=width, on_change=on_change,
                         required=required, prefix_icon=ft.Icons.PAYMENTS,
                         keyboard_type=ft.KeyboardType.NUMBER)
        self._min = min_val

    def validate(self):
        return validate_money(self.value or "", self.label, self._min)


class DniField(FormField):
    def __init__(self, label="DNI", *, value="", width=None, on_change=None, required=True):
        super().__init__(label, value=value, width=width, on_change=on_change, required=required,
                         prefix_icon=ft.Icons.BADGE, keyboard_type=ft.KeyboardType.NUMBER,
                         max_length=8)

    def validate(self):
        return validate_dni(self.value or "")


class RucField(FormField):
    def __init__(self, label="RUC", *, value="", width=None, on_change=None, required=True):
        super().__init__(label, value=value, width=width, on_change=on_change, required=required,
                         prefix_icon=ft.Icons.APARTMENT, keyboard_type=ft.KeyboardType.NUMBER,
                         max_length=11)

    def validate(self):
        return validate_ruc(self.value or "")


class IntField(FormField):
    def __init__(self, label, *, value="", width=None, on_change=None, min_val=None, max_val=None):
        super().__init__(label, value=value, width=width, on_change=on_change,
                         keyboard_type=ft.KeyboardType.NUMBER)
        self._min, self._max = min_val, max_val

    def validate(self):
        return validate_int(self.value or "", self.label, self._min, self._max)


def brand_date_picker(value=None, on_change=None, first_date=None, last_date=None):
    """Returns an ft.DatePicker. Brand styling comes from Theme.date_picker_theme.
    Caller must page.open(...) it. Usage:
        dp = brand_date_picker(on_change=on_pick)
        page.open(ft.DatePicker(...) handled by Flet)  # see BrandDatePickerButton
    """
    return ft.DatePicker(value=value, on_change=on_change,
                         first_date=first_date, last_date=last_date,
                         date_picker_entry_mode=ft.DatePickerEntryMode.INPUT)


class BrandDatePickerButton(ft.TextButton):
    """Button that opens a brand-styled date picker. Text shows the selected value."""
    def __init__(self, label, *, page, value=None, on_pick=None):
        self._page = page
        self._on_pick = on_pick
        self._display = ft.Text(value or label, color=BURGUNDY)
        super().__init__(content=self._display, icon=ft.Icons.CALENDAR_MONTH,
                         on_click=self._open,
                         style=ft.ButtonStyle(side=ft.BorderSide(1, BURGUNDY),
                                              shape=ft.RoundedRectangleBorder(radius=RADIUS_MD)))
        self._value = value

    def _open(self, e):
        dp = ft.DatePicker(value=self._value, on_change=self._handle)
        self._page.open(dp)

    def _handle(self, e):
        self._value = e.control.value
        self._display.value = str(self._value)
        self.update()
        if self._on_pick:
            self._on_pick(e.control.value)
```

- [ ] **Step 2: Verify**

```bash
cd frontend && python -c "from app.ui.inputs import FormField, MoneyField, DniField, RucField, IntField; print(MoneyField().validate()[1] or 'ok')"
```
Expected: `ok` (empty money field validates as required -> returns error msg; but with default label "Monto" and empty -> ("None-ish", "Monto es obligatorio."). Adjust assertion: expect a non-empty error string. Acceptable: prints the error message.)

- [ ] **Step 3: Commit**

```bash
git add frontend/app/ui/inputs.py
git commit -m "feat(frontend): add ui.inputs (FormField, Money/Dni/Ruc/Int, BrandDatePicker)"
```

---

### Task 2.4: `ui/data.py` — Badge + Chip + PaginationBar + FilterBar + BrandDataTable wrapper

**Files:**
- Create: `frontend/app/ui/data.py`

- [ ] **Step 1: Write Badge/Chip (tones) + PaginationBar + FilterBar + a thin DataTable wrapper**

`frontend/app/ui/data.py`:
```python
"""Data-display primitives: Badge/Chip, PaginationBar, FilterBar, BrandDataTable."""
import flet as ft
from app.design_system import (
    BURGUNDY, ORANGE, SUCCESS, WARNING, ERROR, GOLD, BONE, INK, INK_500,
    BURGUNDY_TINT, ORANGE_TINT, OUTLINE, OUTLINE_VARIANT, RADIUS_PILL, RADIUS_MD,
    SP_2, SP_3, SP_4,
)

TONES = {
    "brand": (BURGUNDY, BONE),
    "accent": (ORANGE, BONE),
    "gold": (GOLD, INK),
    "success": (SUCCESS, BONE),
    "warning": (WARNING, BONE),
    "error": (ERROR, BONE),
    "neutral": (BURGUNDY_TINT, BURGUNDY),
}


class Badge(ft.Container):
    """Small pill status indicator. tone in TONES."""
    def __init__(self, text, *, tone="neutral", icon=None, size=11):
        bg, fg = TONES.get(tone, TONES["neutral"])
        content = ft.Row([icon, ft.Text(text, color=fg, size=size, weight=ft.FontWeight.W_600)]
                         if icon else [ft.Text(text, color=fg, size=size, weight=ft.FontWeight.W_600)],
                         spacing=4)
        super().__init__(content=content, bgcolor=bg, padding=ft.padding.symmetric(horizontal=8, vertical=3),
                         border_radius=RADIUS_PILL)


class Chip(ft.Container):
    """Larger selectable chip (e.g. category filter)."""
    def __init__(self, text, *, selected=False, on_click=None, icon=None):
        bg = ORANGE if selected else BURGUNDY_TINT
        fg = BONE if selected else BURGUNDY
        content = ft.Row([icon, ft.Text(text, color=fg, size=13, weight=ft.FontWeight.W_600)]
                         if icon else [ft.Text(text, color=fg, size=13, weight=ft.FontWeight.W_600)],
                         spacing=6)
        super().__init__(content=content, bgcolor=bg, on_click=on_click,
                         padding=ft.padding.symmetric(horizontal=14, vertical=8),
                         border_radius=RADIUS_MD,
                         border=ft.border.all(1, ORANGE if selected else OUTLINE))


class PaginationBar(ft.Row):
    """prev / 'page x de n' / next + page-size selector. Replaces the duplicated row in every list view."""
    def __init__(self, *, page, current=1, total_pages=1, on_prev=None, on_next=None, on_page=None):
        self._page_ref = page
        prev = ft.IconButton(ft.Icons.CHEVRON_LEFT, on_click=on_prev, disabled=current <= 1)
        nxt = ft.IconButton(ft.Icons.CHEVRON_RIGHT, on_click=on_next, disabled=current >= total_pages)
        info = ft.Text(f"Página {current} de {max(total_pages, 1)}", size=12, color=INK_500)
        super().__init__([prev, info, nxt], alignment=ft.MainAxisAlignment.CENTER, spacing=8)


class FilterBar(ft.Container):
    """Declarative filter row. fields=[(control, weight_col), ...]; on_apply callback."""
    def __init__(self, fields, *, on_apply=None, on_clear=None, label="Filtros"):
        self._on_apply = on_apply
        self._on_clear = on_clear
        controls = [f for f, _ in fields]
        actions = []
        if on_clear:
            actions.append(ft.TextButton("Limpiar", on_click=self._clear, icon=ft.Icons.FILTER_ALT_OFF))
        if on_apply:
            actions.append(ft.ElevatedButton("Aplicar", on_click=self._apply, icon=ft.Icons.FILTER_ALT,
                       style=ft.ButtonStyle(bgcolor=BURGUNDY, color=BONE,
                                            shape=ft.RoundedRectangleBorder(radius=RADIUS_MD))))
        inner = ft.Row(controls + [ft.Container(expand=True)] + actions, spacing=SP_3)
        super().__init__(content=inner, bgcolor=BONE, padding=SP_4,
                         border_radius=RADIUS_MD, border=ft.border.all(1, OUTLINE_VARIANT))

    def _apply(self, e):
        if self._on_apply: self._on_apply(e)
    def _clear(self, e):
        if self._on_clear: self._on_clear(e)


def brand_data_table(columns, rows):
    """Thin wrapper over ft.DataTable applying the brand data_table_theme by default.
    columns: list[str] (headers). rows: list[list[ft.Control|str]] (each cell)."""
    col_objs = [ft.DataColumn(ft.Text(c)) for c in columns]
    row_objs = []
    for r in rows:
        cells = [ft.DataCell(ft.Text(c) if isinstance(c, str) else c) for c in r]
        row_objs.append(ft.DataRow(cells=cells))
    return ft.DataTable(columns=col_objs, rows=row_objs, expand=True)
```

- [ ] **Step 2: Verify**

```bash
cd frontend && python -c "from app.ui.data import Badge, Chip, PaginationBar, FilterBar, brand_data_table; print(Badge('x', tone='accent').bgcolor)"
```
Expected: `#FF7A45`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/ui/data.py
git commit -m "feat(frontend): add ui.data (Badge/Chip/PaginationBar/FilterBar/DataTable)"
```

---

### Task 2.5: `ui/overlay.py` — Dialog + ConfirmDialog

**Files:**
- Create: `frontend/app/ui/overlay.py`

- [ ] **Step 1: Write branded dialogs**

`frontend/app/ui/overlay.py`:
```python
"""Branded dialogs. Replace fixed-width AlertDialogs rebuilt per view."""
import flet as ft
from app.design_system import BONE, BURGUNDY, INK, OUTLINE_VARIANT, RADIUS_LG, SP_4, SP_6
from app.ui.buttons import PrimaryButton, SecondaryButton, DestructiveButton


def dialog(*, title, content, actions=None, width=None, height=None):
    """Returns an ft.AlertDialog. Caller does page.open(dialog(...))."""
    return ft.AlertDialog(
        modal=True, title=ft.Text(title, size=20, weight=ft.FontWeight.W_600,
                                  color=INK, font_family="Fraunces"),
        content=content,
        actions=actions or [],
        actions_alignment=ft.MainAxisAlignment.END,
        inset_padding=ft.padding.symmetric(horizontal=40, vertical=24),
    )


def confirm_dialog(*, page, title, message, confirm_text="Confirmar",
                   cancel_text="Cancelar", destructive=False, on_confirm=None):
    """Standard confirm. Opens itself on page. on_confirm(value=True) called on confirm."""
    def close(e):
        page.close(dlg)
    def confirm(e):
        page.close(dlg)
        if on_confirm: on_confirm(True)
    btn = DestructiveButton(confirm_text, on_click=confirm) if destructive \
        else PrimaryButton(confirm_text, on_click=confirm)
    dlg = dialog(
        title=title,
        content=ft.Text(message, size=14, color=INK),
        actions=[SecondaryButton(cancel_text, on_click=close), btn],
    )
    page.open(dlg)
    return dlg
```

- [ ] **Step 2: Verify**

```bash
cd frontend && python -c "from app.ui.overlay import dialog, confirm_dialog; print('ok')"
```
Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/ui/overlay.py
git commit -m "feat(frontend): add ui.overlay (Dialog, ConfirmDialog)"
```

---

### Task 2.6: `ui/feedback.py` — PageHeader + SectionTitle + EmptyState

**Files:**
- Create: `frontend/app/ui/feedback.py`

- [ ] **Step 1: Write feedback/layout primitives**

`frontend/app/ui/feedback.py`:
```python
"""Page-level layout primitives: PageHeader, SectionTitle, EmptyState."""
import flet as ft
from app.design_system import (INK, INK_500, BURGUNDY, OUTLINE_VARIANT, SP_4, SP_6,
                               ROLE_H1, ROLE_SUBTITLE, ROLE_BODY, ROLE_CAPTION)
from app.ui.buttons import PrimaryButton


class PageHeader(ft.Column):
    """Top of every section: title + subtitle + action rail (right)."""
    def __init__(self, title, *, subtitle=None, actions=None):
        title_row = ft.Row(
            [ft.Text(title, font_family="Fraunces", size=24, weight=ft.FontWeight.W_600, color=INK),
             ft.Container(expand=True),
             *(actions or [])],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        children = [title_row]
        if subtitle:
            children.append(ft.Text(subtitle, size=13, color=INK_500))
        super().__init__(controls=children, spacing=4)


class SectionTitle(ft.Text):
    def __init__(self, text):
        super().__init__(text, font_family="Inter", size=16, weight=ft.FontWeight.W_600, color=BURGUNDY)


class EmptyState(ft.Column):
    """Standard empty/placeholder block."""
    def __init__(self, *, title="Sin datos", message="", icon=ft.Icons.INBOX_OUTLINED,
                 action_text=None, on_action=None):
        children = [
            ft.Icon(icon, size=48, color=INK_500),
            ft.Text(title, size=16, weight=ft.FontWeight.W_600, color=INK),
            ft.Text(message, size=13, color=INK_500, text_align=ft.TextAlign.CENTER),
        ]
        if action_text:
            children.append(PrimaryButton(action_text, on_click=on_action, icon=ft.Icons.ADD))
        super().__init__(controls=children, alignment=ft.MainAxisAlignment.CENTER,
                         horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=SP_4)
```

- [ ] **Step 2: Verify**

```bash
cd frontend && python -c "from app.ui.feedback import PageHeader, SectionTitle, EmptyState; print(type(PageHeader('x')).__name__)"
```
Expected: `Column`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/ui/feedback.py
git commit -m "feat(frontend): add ui.feedback (PageHeader, SectionTitle, EmptyState)"
```

---

### Task 2.7: `ui/__init__.py` re-exports

**Files:**
- Modify: `frontend/app/ui/__init__.py`

- [ ] **Step 1: Populate the package init**

`frontend/app/ui/__init__.py`:
```python
"""Shared UI primitives. Import from `app.ui`."""
from app.ui.surface import SurfaceCard, Panel
from app.ui.buttons import PrimaryButton, SecondaryButton, GhostButton, DestructiveButton
from app.ui.inputs import FormField, MoneyField, DniField, RucField, IntField, BrandDatePickerButton
from app.ui.data import Badge, Chip, PaginationBar, FilterBar, brand_data_table
from app.ui.overlay import dialog, confirm_dialog
from app.ui.feedback import PageHeader, SectionTitle, EmptyState
```

- [ ] **Step 2: Verify all re-exports resolve**

```bash
cd frontend && python -c "from app.ui import SurfaceCard, PrimaryButton, FormField, Badge, dialog, PageHeader; print('ui ok')"
```
Expected: `ui ok`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/ui/__init__.py
git commit -m "feat(frontend): export ui primitives from app.ui"
```

---

### Task 2.8: `components/` domain widgets — ProductTile, Cart, TurnStatus, SweetCoin

**Files:**
- Create: `frontend/app/components/__init__.py`
- Create: `frontend/app/components/product_tile.py`
- Create: `frontend/app/components/cart.py`
- Create: `frontend/app/components/turn_status.py`
- Create: `frontend/app/components/sweetcoin.py`

- [ ] **Step 1: ProductTile**

`frontend/app/components/product_tile.py`:
```python
"""Product catalog tile."""
import flet as ft
from app.design_system import (BONE, BURGUNDY, ORANGE, INK, INK_500, OUTLINE_VARIANT,
                               SUCCESS, WARNING, ERROR, RADIUS_MD, SP_2, SP_3, SP_4, anim, MOTION_NORMAL)
from app.ui.data import Badge


class ProductTile(ft.Container):
    """A selectable product card for the POS catalog grid."""
    def __init__(self, *, name, price, stock_status="ok", category=None, on_click=None,
                 selected=False):
        self._selected = selected
        stock_badge = {
            "ok": Badge("En stock", tone="success", icon=ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINED, size=12)),
            "low": Badge("Bajo", tone="warning", icon=ft.Icon(ft.Icons.WARNING_AMBER, size=12)),
            "out": Badge("Agotado", tone="error", icon=ft.Icon(ft.Icons.REMOVE_CIRCLE_OUTLINED, size=12)),
        }.get(stock_status, Badge(stock_status or "", tone="neutral"))
        border = ft.border.all(2, ORANGE) if selected else ft.border.all(1, OUTLINE_VARIANT)
        super().__init__(
            on_click=on_click, border=border, bgcolor=BONE, border_radius=RADIUS_MD,
            padding=SP_4, animate=anim(MOTION_NORMAL),
            ink=True,
            content=ft.Column(
                [
                    ft.Row([ft.Icon(ft.Icons.BAKERY_DINING, color=BURGUNDY),
                            ft.Container(expand=True), stock_badge]),
                    ft.Text(name, size=14, weight=ft.FontWeight.W_600, color=INK,
                            max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                    ft.Text(category or "", size=11, color=INK_500),
                    ft.Container(expand=True),
                    ft.Text(f"S/. {price:,.2f}", size=18, weight=ft.FontWeight.W_700, color=ORANGE,
                            font_family="Fraunces"),
                ],
                spacing=SP_2, expand=True,
            ),
        )
```

- [ ] **Step 2: Cart components**

`frontend/app/components/cart.py`:
```python
"""Cart line item + cart summary block."""
import flet as ft
from app.design_system import (BONE, BURGUNDY, ORANGE, INK, INK_500, OUTLINE_VARIANT,
                               RADIUS_MD, RADIUS_SM, SP_2, SP_3, SP_4)


class CartLine(ft.Row):
    """One cart row: name, qty stepper, line total, remove."""
    def __init__(self, *, name, qty, line_total, on_inc=None, on_dec=None, on_remove=None):
        stepper = ft.Row([
            ft.IconButton(ft.Icons.REMOVE, on_click=on_dec, icon_size=16, width=28, height=28),
            ft.Text(str(qty), size=13, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.CENTER, width=28),
            ft.IconButton(ft.Icons.ADD, on_click=on_inc, icon_size=16, width=28, height=28),
        ], spacing=0)
        super().__init__([
            ft.Column([ft.Text(name, size=12, weight=ft.FontWeight.W_500, color=INK, max_lines=2,
                               overflow=ft.TextOverflow.ELLIPSIS)], expand=True, spacing=2),
            stepper,
            ft.Text(f"S/. {line_total:,.2f}", size=13, weight=ft.FontWeight.W_600, color=INK),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=on_remove, icon_size=16, icon_color=BURGUNDY),
        ], spacing=SP_2, alignment=ft.MainAxisAlignment.SPACE_BETWEEN)


class CartSummary(ft.Column):
    """Subtotal / IGV / TOTAL block."""
    def __init__(self, *, subtotal, igv, total):
        super().__init__([
            _row("Subtotal", f"S/. {subtotal:,.2f}"),
            _row("IGV (18%)", f"S/. {igv:,.2f}"),
            ft.Divider(height=1, color=OUTLINE_VARIANT),
            ft.Row([ft.Text("TOTAL", size=13, weight=ft.FontWeight.W_600, color=INK_500),
                    ft.Container(expand=True),
                    ft.Text(f"S/. {total:,.2f}", font_family="Fraunces", size=24,
                            weight=ft.FontWeight.W_700, color=ORANGE)]),
        ], spacing=SP_2)


def _row(label, value):
    return ft.Row([ft.Text(label, size=13, color=INK_500),
                   ft.Container(expand=True),
                   ft.Text(value, size=14, weight=ft.FontWeight.W_500, color=INK)])
```

- [ ] **Step 3: TurnStatusBadge + SweetCoinBadge**

`frontend/app/components/turn_status.py`:
```python
"""Cash-turn status indicator for the topbar."""
import flet as ft
from app.ui.data import Badge


class TurnStatusBadge(ft.Container):
    """Abierto/Cerrado + turno id. Clickable to navigate to Caja."""
    def __init__(self, *, abierto, turno_id=None, on_click=None):
        if abierto:
            b = Badge(f"Turno #{turno_id} abierto", tone="success",
                      icon=ft.Icon(ft.Icons.LOCK_OPEN, size=12))
        else:
            b = Badge("Sin turno abierto", tone="warning",
                      icon=ft.Icon(ft.Icons.LOCK_OUTLINE, size=12))
        super().__init__(content=ft.Row([b], alignment=ft.MainAxisAlignment.END),
                         on_click=on_click, ink=True, padding=ft.padding.symmetric(horizontal=4, vertical=2))
```

`frontend/app/components/sweetcoin.py`:
```python
"""SweetCoin loyalty badge. ONLY place GOLD is used."""
import flet as ft
from app.design_system import GOLD, INK


class SweetCoinBadge(ft.Container):
    """Points balance / reward indicator. Gold accent reserved for SweetCoin."""
    def __init__(self, *, points, label="SweetCoins"):
        super().__init__(
            content=ft.Row([
                ft.Icon(ft.Icons.EMOJI_EVENTS, color=GOLD, size=18),
                ft.Column([
                    ft.Text(label, size=10, color=INK, opacity=0.7),
                    ft.Text(f"{points:,.0f}", size=16, weight=ft.FontWeight.W_700, color=GOLD,
                            font_family="Fraunces"),
                ], spacing=0),
            ], spacing=6),
            padding=ft.padding.symmetric(horizontal=10, vertical=6),
            border_radius=12,
            bgcolor="rgba(212,162,76,0.10)",
            border=ft.border.all(1, "rgba(212,162,76,0.35)"),
        )
```

- [ ] **Step 4: components init**

`frontend/app/components/__init__.py`:
```python
"""POS domain widgets built on app.ui primitives."""
from app.components.product_tile import ProductTile
from app.components.cart import CartLine, CartSummary
from app.components.turn_status import TurnStatusBadge
from app.components.sweetcoin import SweetCoinBadge
```

- [ ] **Step 5: Verify all domain widgets construct**

```bash
cd frontend && python -c "
from app.components import ProductTile, CartLine, CartSummary, TurnStatusBadge, SweetCoinBadge
ProductTile(name='Pan', price=2.5, stock_status='ok')
CartLine(name='Pan', qty=2, line_total=5.0)
CartSummary(subtotal=4.24, igv=0.76, total=5.0)
TurnStatusBadge(abierto=True, turno_id=1)
SweetCoinBadge(points=120)
print('components ok')
"
```
Expected: `components ok`

- [ ] **Step 6: Commit**

```bash
git add frontend/app/components/
git commit -m "feat(frontend): add components (ProductTile, Cart, TurnStatus, SweetCoin)"
```

---

### Task 2.9: Phase 2 verification gate

- [ ] **Step 1: Run the app — confirm no import regressions**

```bash
cd frontend && python main.py
```
Expected: launches and runs the critical flow (login → POS → sale). No view consumes the new components yet, so behavior is identical to end of Phase 1.

- [ ] **Step 2: Confirm no view file edited**

```bash
git diff --stat ee217cb -- frontend/app/views/ | tail -3
```
Expected: empty.

- [ ] **Step 3: Phase marker**

```bash
git commit --allow-empty -m "chore(frontend): Phase 2 complete — component library (no view changes)"
```

---

# PHASE 3 — App Shell (sidebar + topbar + nav)

**Phase exit criteria:** `AppShell` replaces `DashboardView` as the layout container. The burgundy collapsible sidebar + topbar render; section switching uses `AnimatedSwitcher` (no full sidebar rebuild); nav state lives in `app_state.current_section`. Every existing view still renders unchanged *inside* the new shell. The critical flow passes.

### Task 3.1: Add `current_section` to AppState

**Files:**
- Modify: `frontend/app/stores/app_state.py`

- [ ] **Step 1: Add the field**

Add to the `AppState` dataclass (after `turno_id`):
```python
    current_section: str = "Dashboard"
```
And in `clear()`:
```python
        self.current_section = "Dashboard"
```

- [ ] **Step 2: Verify**

```bash
cd frontend && python -c "from app.stores.app_state import app_state; print(app_state.current_section)"
```
Expected: `Dashboard`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/stores/app_state.py
git commit -m "feat(frontend): add current_section to AppState"
```

---

### Task 3.2: `shell/sections.py` — Section constants + view factory map

**Files:**
- Create: `frontend/app/shell/__init__.py`
- Create: `frontend/app/shell/sections.py`

- [ ] **Step 1: Write the section registry (replaces dashboard.py's if/elif dispatch)**

`frontend/app/shell/sections.py`:
```python
"""Section registry. Maps Section key -> (label, icon, view-factory, roles).
Replaces the if/elif dispatch chain in the old DashboardView."""
import flet as ft
from app.stores.app_state import app_state

# Section keys
DASHBOARD = "Dashboard"
POS = "POS"
PRODUCTOS = "Productos"
CATEGORIAS = "Categorias"
CLIENTES = "Clientes"
INVENTARIO = "Inventario"
CAJA = "Caja"
PUNTOS = "Puntos"
REPORTES = "Reportes"
USUARIOS = "Usuarios"
LOGS = "Logs"

# (key, label, icon, group, roles)
SECTIONS = [
    (DASHBOARD,  "Dashboard",   ft.Icons.DASHBOARD,              "Operaciones", {"admin","cajero","almacen"}),
    (POS,        "POS",         ft.Icons.POINT_OF_SALE,          "Operaciones", {"admin","cajero"}),
    (CAJA,       "Caja",        ft.Icons.ACCOUNT_BALANCE_WALLET, "Operaciones", {"admin","cajero"}),
    (PRODUCTOS,  "Productos",   ft.Icons.INVENTORY,              "Inventario",  {"admin","almacen"}),
    (CATEGORIAS, "Categorías",  ft.Icons.CATEGORY,               "Inventario",  {"admin","almacen"}),
    (INVENTARIO, "Inventario",  ft.Icons.WAREHOUSE,              "Inventario",  {"admin","almacen"}),
    (CLIENTES,   "Clientes",    ft.Icons.PEOPLE,                 "Gestión",     {"admin","cajero"}),
    (PUNTOS,     "Puntos",      ft.Icons.CARD_GIFTCARD,          "Gestión",     {"admin"}),
    (REPORTES,   "Reportes",    ft.Icons.BAR_CHART,              "Gestión",     {"admin","almacen"}),
    (USUARIOS,   "Usuarios",    ft.Icons.MANAGE_ACCOUNTS,        "Sistema",     {"admin"}),
    (LOGS,       "Logs",        ft.Icons.RECEIPT_LONG,           "Sistema",     {"admin"}),
]

SECTION_GROUPS = ["Operaciones", "Inventario", "Gestión", "Sistema"]


def sections_for_role(role: str):
    role = (role or "cajero").lower()
    return [(k, l, i, g) for (k, l, i, g, roles) in SECTIONS if role in roles]


def build_section_view(section: str, page, on_logout=None):
    """Factory: returns the ft.Control for a section. Preserves each view's
    public facade (XView(page, ...).build())."""
    # Lazy imports to avoid circulars
    if section == DASHBOARD:
        from app.views.dashboard import DashboardView
        return DashboardView(page, on_logout=on_logout).build()
    if section == POS:
        from app.views.pos import POSView
        return POSView(page).build()
    if section == CAJA:
        from app.views.caja import CajaView
        return CajaView(page).build()
    if section == PRODUCTOS:
        from app.views.productos import ProductosView
        return ProductosView(page).build()
    if section == CATEGORIAS:
        from app.views.categorias import CategoriasView
        return CategoriasView(page).build()
    if section == CLIENTES:
        from app.views.clientes import ClientesView
        return ClientesView(page).build()
    if section == INVENTARIO:
        from app.views.inventario import InventarioView
        return InventarioView(page).build()
    if section == PUNTOS:
        from app.views.puntos import PuntosView
        return PuntosView(page).build()
    if section == REPORTES:
        from app.views.reportes import ReportesView
        return ReportesView(page).build()
    if section == USUARIOS:
        from app.views.usuarios import UsuariosView
        return UsuariosView(page).build()
    if section == LOGS:
        from app.views.logs import LogsView
        return LogsView(page).build()
    # Fallback
    from app.views.dashboard import DashboardView
    return DashboardView(page, on_logout=on_logout).build()
```

> **Critical:** every existing view's constructor signature must match the call above. Before committing, confirm signatures by:
> `grep -rn "def __init__" frontend/app/views/ | grep View` — verify each is `(self, page, ...)` and `DashboardView` keeps `on_logout`. The exploration in brainstorming confirmed these signatures; if any differs, adjust the factory to match the actual signature (do NOT change the view's signature in this task).

- [ ] **Step 2: Verify the factory resolves every section (without rendering)**

```bash
cd frontend && python -c "
from app.shell.sections import sections_for_role, SECTION_GROUPS
for role in ('admin','cajero','almacen'):
    print(role, [k for (k,_,_,_) in sections_for_role(role)])
"
```
Expected: admin gets all 11; cajero gets Dashboard/POS/Caja/Clientes; almacen gets Dashboard/Productos/Categorias/Inventario.

- [ ] **Step 3: Commit**

```bash
git add frontend/app/shell/
git commit -m "feat(frontend): add shell.sections registry + view factory"
```

---

### Task 3.3: `shell/sidebar.py` — collapsible burgundy sidebar

**Files:**
- Create: `frontend/app/shell/sidebar.py`

- [ ] **Step 1: Write the sidebar**

`frontend/app/shell/sidebar.py`:
```python
"""Collapsible burgundy sidebar with grouped nav and state-based highlight."""
import flet as ft
from app.design_system import (BURGUNDY, BURGUNDY_DARK, ORANGE, BONE, OUTLINE_VARIANT,
                               SP_2, SP_3, SP_4, SP_6, anim, MOTION_NORMAL)
from app.shell.sections import sections_for_role, SECTION_GROUPS
from app.stores.app_state import app_state


class Sidebar(ft.Container):
    def __init__(self, *, page, on_navigate, on_logout, collapsed=False):
        self._page = page
        self._on_navigate = on_navigate
        self._on_logout = on_logout
        self._collapsed = collapsed
        super().__init__(bgcolor=BURGUNDY, animate=anim(MOTION_NORMAL))
        self._render()

    @property
    def width(self):
        return 72 if self._collapsed else 264

    def toggle_collapse(self):
        self._collapsed = not self._collapsed
        self._render()
        try: self._page.update()
        except Exception: pass

    def _render(self):
        role = (app_state.user_role or "cajero").lower()
        secs = sections_for_role(role)
        grouped = {g: [] for g in SECTION_GROUPS}
        for (k, l, i, g) in secs:
            grouped.setdefault(g, []).append((k, l, i))

        nav_children = []
        for g in SECTION_GROUPS:
            if not grouped.get(g):
                continue
            if not self._collapsed:
                nav_children.append(ft.Text(g.upper(), size=10, color=BONE,
                                            weight=ft.FontWeight.W_600, opacity=0.6))
            for (k, l, i) in grouped[g]:
                nav_children.append(self._nav_item(k, l, i))

        # Brand block
        if self._collapsed:
            brand = ft.Container(
                content=ft.Text("M", font_family="Fraunces", size=22, weight=ft.FontWeight.W_700, color=BONE),
                alignment=ft.alignment.center, padding=SP_4,
            )
            collapse_btn = ft.IconButton(ft.Icons.MENU_OPEN, on_click=lambda e: self.toggle_collapse(),
                                         icon_color=BONE, tooltip="Expandir")
        else:
            brand = ft.Column([
                ft.Row([
                    ft.Text("Mitrufely", font_family="Fraunces", size=20, weight=ft.FontWeight.W_700, color=BONE),
                    ft.Container(expand=True),
                    ft.IconButton(ft.Icons.MENU_OPEN, on_click=lambda e: self.toggle_collapse(),
                                  icon_color=BONE, icon_size=18, tooltip="Colapsar"),
                ], spacing=0),
                ft.Text(f"{app_state.user_name or ''} · {(app_state.user_role or '').upper()}",
                        size=11, color=BONE, opacity=0.7),
            ], spacing=2)
            collapse_btn = None

        # User/logout footer
        logout = ft.Container(
            on_click=lambda e: self._on_logout(),
            ink=True, border_radius=8,
            padding=ft.padding.symmetric(horizontal=16, vertical=10),
            content=ft.Row([
                ft.Icon(ft.Icons.LOGOUT, color=BONE, size=18, opacity=0.8),
                ft.Text("Cerrar sesión", color=BONE, size=13, opacity=0.8) if not self._collapsed else ft.Container(),
            ], spacing=10),
        )

        self.width = self.width  # triggers animate
        self.content = ft.Container(
            padding=ft.padding.only(top=SP_4, left=SP_3, right=SP_3, bottom=SP_3),
            content=ft.Column([
                brand,
                ft.Divider(height=1, color="rgba(255,255,255,0.15)"),
                ft.Container(height=SP_2),
                ft.Column(nav_children, spacing=2, scroll=ft.ScrollMode.AUTO, expand=True),
                ft.Divider(height=1, color="rgba(255,255,255,0.15)"),
                ft.Container(height=SP_2),
                logout,
            ], spacing=0),
        )

    def _nav_item(self, key, label, icon):
        selected = app_state.current_section == key
        bg = "rgba(255,122,69,0.18)" if selected else "transparent"
        fg = BONE
        # left accent strip for active
        strip = ft.Container(width=3, height=24, bgcolor=ORANGE, border_radius=2) if selected \
            else ft.Container(width=3)
        content = ft.Row([
            strip,
            ft.Icon(icon, color=fg, size=20),
            ft.Text(label, color=fg, size=13, weight=ft.FontWeight.W_600 if selected else ft.FontWeight.NORMAL,
                    visible=not self._collapsed),
        ], spacing=10)
        return ft.Container(
            content=content, bgcolor=bg, ink=True, border_radius=8,
            padding=ft.padding.symmetric(horizontal=8, vertical=10),
            on_click=lambda e, k=key: self._on_navigate(k),
            on_hover=self._hover,
        )

    def _hover(self, e):
        # Only tint non-selected items on hover
        if app_state.current_section not in [n for n in []]:
            pass
        try:
            if e.data == "true":
                e.control.bgcolor = "rgba(255,255,255,0.08)"
            else:
                e.control.bgcolor = "transparent"
            e.control.update()
        except Exception:
            pass

    def refresh_highlight(self):
        """Called by AppShell after current_section changes — re-render without full rebuild."""
        self._render()
```

> **Note:** the `_hover` method tints all hovered items; acceptable since selected items already have a distinct bg and the hover tint is subtle. Keep it simple; avoid re-deriving selection in hover (perf + correctness).

- [ ] **Step 2: Verify it constructs (needs a page; do a smoke import)**

```bash
cd frontend && python -c "from app.shell.sidebar import Sidebar; print('sidebar import ok')"
```
Expected: `sidebar import ok`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/shell/sidebar.py
git commit -m "feat(frontend): add shell.sidebar (collapsible burgundy nav)"
```

---

### Task 3.4: `shell/topbar.py` — top bar with section title + turn status + date + user

**Files:**
- Create: `frontend/app/shell/topbar.py`

- [ ] **Step 1: Write the topbar**

`frontend/app/shell/topbar.py`:
```python
"""Top bar: section title + turn status + date + user avatar."""
import datetime
import flet as ft
from app.design_system import BONE, BURGUNDY, INK, INK_500, OUTLINE_VARIANT, SP_4, SP_6
from app.shell.sections import SECTIONS
from app.stores.app_state import app_state
from app.components.turn_status import TurnStatusBadge


def _label_for(section):
    for (k, l, i, g, roles) in SECTIONS:
        if k == section:
            return l
    return section


class Topbar(ft.Container):
    def __init__(self, *, page, on_turn_click=None):
        self._page = page
        title = ft.Text(_label_for(app_state.current_section), font_family="Fraunces",
                        size=20, weight=ft.FontWeight.W_600, color=INK)
        initials = "".join([w[0] for w in (app_state.user_name or "U").split()][:2]).upper()
        avatar = ft.Container(
            content=ft.Text(initials, color=BONE, size=13, weight=ft.FontWeight.W_600),
            bgcolor=BURGUNDY, width=32, height=32, border_radius=16,
            alignment=ft.alignment.center,
        )
        today = datetime.date.today().strftime("%d/%m/%Y")
        right = ft.Row([
            TurnStatusBadge(abierto=app_state.turno_abierto, turno_id=app_state.turno_id,
                            on_click=lambda e: on_turn_click(e) if on_turn_click else None),
            ft.Container(width=SP_4),
            ft.Row([ft.Icon(ft.Icons.CALENDAR_TODAY, size=16, color=INK_500),
                    ft.Text(today, size=12, color=INK_500)], spacing=4),
            ft.Container(width=SP_4),
            avatar,
            ft.Text(app_state.user_name or "", size=13, color=INK, weight=ft.FontWeight.W_500),
        ], spacing=0)
        super().__init__(
            content=ft.Row([title, ft.Container(expand=True), right],
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor=BONE, padding=ft.padding.symmetric(horizontal=SP_6, vertical=SP_4),
            border=ft.border.only(bottom=ft.border.BorderSide(1, OUTLINE_VARIANT)),
        )

    def refresh(self):
        """Re-build after section/turn change. AppShell replaces this control."""
        pass
```

- [ ] **Step 2: Verify import**

```bash
cd frontend && python -c "from app.shell.topbar import Topbar; print('topbar ok')"
```
Expected: `topbar ok`

- [ ] **Step 3: Commit**

```bash
git add frontend/app/shell/topbar.py
git commit -m "feat(frontend): add shell.topbar"
```

---

### Task 3.5: `shell/app_shell.py` — AppShell assembling sidebar + topbar + content host

**Files:**
- Create: `frontend/app/shell/app_shell.py`
- Modify: `frontend/app/shell/__init__.py`

- [ ] **Step 1: Write AppShell**

`frontend/app/shell/app_shell.py`:
```python
"""AppShell: the authenticated layout. Sidebar + topbar + animated content host."""
import flet as ft
from app.design_system import CREAM, SP_6, anim, MOTION_NORMAL, MOTION_SLOW
from app.shell.sidebar import Sidebar
from app.shell.topbar import Topbar
from app.shell.sections import build_section_view, CAJA
from app.stores.app_state import app_state


class AppShell:
    def __init__(self, page: ft.Page, on_logout=None):
        self.page = page
        self.on_logout = on_logout
        self.sidebar = None
        self.topbar = None
        self.switcher = None

    def build(self):
        self.sidebar = Sidebar(page=self.page, on_navigate=self._navigate, on_logout=self.on_logout)
        self.topbar = Topbar(page=self.page, on_turn_click=lambda e: self._navigate(CAJA))
        initial = build_section_view(app_state.current_section, self.page, on_logout=self.on_logout)
        self.switcher = ft.AnimatedSwitcher(
            ft.Container(content=initial, expand=True, padding=SP_6, bgcolor=CREAM),
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=MOTION_NORMAL, reverse_duration=MOTION_NORMAL,
            switch_in_curve=ft.AnimationCurve.EASE_OUT,
            switch_out_curve=ft.AnimationCurve.EASE_IN,
        )
        # kick off turno check (mirrors old DashboardView._check_turno_actual)
        self.page.run_task(self._check_turno_actual)
        return ft.Row(
            [
                self.sidebar,
                ft.Column(
                    [self.topbar, ft.Container(expand=True, content=self.switcher)],
                    expand=True, spacing=0,
                ),
            ],
            expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _navigate(self, section: str):
        app_state.current_section = section
        # Rebuild content + topbar (sidebar refreshes its own highlight)
        new_view = build_section_view(section, self.page, on_logout=self.on_logout)
        self.switcher.content = ft.Container(content=new_view, expand=True, padding=SP_6, bgcolor=CREAM)
        # Replace topbar to update title
        new_top = Topbar(page=self.page, on_turn_click=lambda e: self._navigate(CAJA))
        # Swap topbar in the column: simplest is to rebuild the page region
        self.topbar = new_top
        self.sidebar.refresh_highlight()
        try:
            self.page.update()
        except Exception:
            pass

    async def _check_turno_actual(self):
        from app.services.api_client import api_client
        try:
            res = await api_client.get("/caja/turno-actual")
            app_state.turno_abierto = True
            app_state.turno_id = res.get("id_turno")
        except Exception:
            app_state.turno_abierto = False
            app_state.turno_id = None
```

> **Note on topbar swap:** replacing `self.topbar` doesn't automatically swap it in the Flet tree because the Column's controls list holds the original object. For Phase 3 correctness, the simplest robust approach is: in `_navigate`, rebuild the whole page via `page.clean()` + re-`build()` of AppShell, OR update the topbar text in place. **Use the in-place approach:** add a method `Topbar.set_title(section)` that updates the title `Text.value`, and call it from `_navigate` instead of swapping the object. Implement `set_title` in Task 3.4's Topbar: store the title Text as `self._title` and add `def set_title(self, section): self._title.value = _label_for(section); self._title.update()`.

- [ ] **Step 2: Fix the topbar-swap per the note**

Edit `frontend/app/shell/topbar.py`: store `self._title = title` (the Text control) and add:
```python
    def set_title(self, section):
        self._title.value = _label_for(section)
        try: self._title.update()
        except Exception: pass
```
Then in `app_shell.py` `_navigate`, replace the topbar-swap block with:
```python
        self.topbar.set_title(section)
```

- [ ] **Step 3: Populate shell __init__**

`frontend/app/shell/__init__.py`:
```python
"""App shell: sidebar + topbar + content host."""
from app.shell.app_shell import AppShell
from app.shell.sections import (SECTIONS, SECTION_GROUPS, sections_for_role,
                                build_section_view, DASHBOARD, POS, CAJA, PRODUCTOS,
                                CATEGORIAS, CLIENTES, INVENTARIO, PUNTOS, REPORTES,
                                USUARIOS, LOGS)
```

- [ ] **Step 4: Verify import**

```bash
cd frontend && python -c "from app.shell import AppShell, build_section_view; print('shell import ok')"
```
Expected: `shell import ok`

- [ ] **Step 5: Commit**

```bash
git add frontend/app/shell/
git commit -m "feat(frontend): add AppShell (sidebar+topbar+animated content host)"
```

---

### Task 3.6: Wire `AppShell` into `main.py`; retire `DashboardView` as shell

**Files:**
- Modify: `frontend/main.py`

- [ ] **Step 1: Replace `_show_dashboard` to use AppShell**

Edit `frontend/main.py`:
- Change import: remove `from app.views.dashboard import DashboardView`; add `from app.shell import AppShell`.
- Replace `_show_dashboard`:
```python
    def _show_dashboard(self):
        shell = AppShell(self.page, on_logout=self._on_logout)
        self.page.add(shell.build())
```

- [ ] **Step 2: Run the app and verify the new shell renders + nav works**

```bash
cd frontend && python main.py
```
Login as admin. Verify: burgundy sidebar with grouped nav, topbar with section title + turn badge + date + avatar, clicking nav switches views with a fade, collapse toggle works, logout works. Run the critical flow (POS sale). The views themselves still look like the old green-styled screens *inside* the new shell — that's expected; Phase 4 restyles them.

- [ ] **Step 3: Commit**

```bash
git add frontend/main.py
git commit -m "feat(frontend): render AppShell in main.py (DashboardView no longer the shell)"
```

---

### Task 3.7: Convert `dashboard.py` from shell to KPI-only view

**Files:**
- Modify: `frontend/app/views/dashboard.py` — remove the sidebar/dispatch (now in AppShell); keep only the Dashboard KPI content. Its `build()` must return just the KPI section content.

- [ ] **Step 1: Strip the shell code from DashboardView**

The `DashboardView` currently builds the whole `Row([sidebar, divider, main_content])` and dispatches sections. Now that AppShell owns that, `DashboardView.build()` returns **only** the Dashboard KPI section. Steps:
- Delete `_build_sidebar`, `_build_sidebar_content`, `_build_nav_item`, `_get_section_content` (the dispatch), and the sidebar-related imports.
- `build()` returns `self._build_dashboard_tab()` (the KPI content). Keep `_check_turno_actual`, `_init_dashboard`, `_refresh_dashboard_data`, the refresh loop, `_create_stat_card`, and the KPI/charts/alerts builders — but only the Dashboard tab's content.
- Keep `on_logout` param in `__init__` for signature compatibility (AppShell passes it; DashboardView can ignore it now).

- [ ] **Step 2: Run app → Dashboard renders as KPI content inside the new shell**

```bash
cd frontend && python main.py
```
Expected: login → KPIs render in the content area (still old green styling per stat card — fixed in Phase 4a). No sidebar duplication. Nav still works (owned by AppShell).

- [ ] **Step 3: Commit**

```bash
git add frontend/app/views/dashboard.py
git commit -m "refactor(frontend): DashboardView becomes KPI-only view (shell moved to AppShell)"
```

---

### Task 3.8: Phase 3 verification gate

- [ ] **Step 1: Full critical flow**

```bash
cd frontend && python main.py
```
Login (admin + cajero + almacen roles), navigate every section, open turn, POS sale, checkout, close turn. Confirm: no exceptions, no blank screens, sidebar highlight follows selection, collapse toggle works, turn badge updates.

- [ ] **Step 2: Confirm the old dispatch is gone**

```bash
grep -n "_get_section_content\|_build_sidebar" frontend/app/views/dashboard.py
```
Expected: no matches.

- [ ] **Step 3: Phase marker**

```bash
git commit --allow-empty -m "chore(frontend): Phase 3 complete — AppShell live, DashboardView is KPI-only"
```

---

# PHASE 4 — Screen Refactors

**Phase exit criteria:** Every screen uses design-system tokens + shared components; no inline hex/`BoxShadow` in views; `pos/` and `caja/` decomposed; dead code removed; `theme.py` shim deleted. Each screen verified to run within the shell and pass its primary workflow.

**Per-screen task template (apply to each screen below):**
1. Read the current view file fully.
2. Rewrite it using `app.design_system` tokens + `app.ui` + `app.components`; preserve the constructor signature, all async data-loading methods, all API calls, and all business logic — only presentation/layout changes.
3. Run `python main.py`, exercise the screen's workflow, confirm no regression.
4. Commit.

---

## Phase 4a — Login (first impression) + Dashboard KPIs

### Task 4a.1: Rewrite `views/login.py` as split-screen branded login

**Files:** Modify `frontend/app/views/login.py`

- [ ] **Step 1: Rewrite preserving `_on_login`/`_set_loading`/`_on_submit`/`_clear_error` logic**

New `login.py` (split-screen: left burgundy brand panel with Fraunces wordmark + craft line + orange accent; right bone login card with `FormField` + `PrimaryButton`). Keep `api_client.login(...)` call, `app_state.token/user_id/user_name/user_role` assignment, `on_login_success()` callback, error/loading handling exactly as-is. Replace the `ft.TextField(...border_color=PRIMARY...)` with `FormField(...)`. Use `PrimaryButton("Iniciar Sesión", full_width=True, loading=...)`. Wrap whole thing in a `Row([brand_panel(expand=True), form_panel(width=480)])`. Add `animate_opacity`/`animate_offset` on the form panel for entrance.

- [ ] **Step 2: Run + verify login works end-to-end**

```bash
cd frontend && python main.py
```
Login with valid + invalid creds; confirm success routes to shell, invalid shows error.

- [ ] **Step 3: Commit**

```bash
git add frontend/app/views/login.py
git commit -m "refactor(frontend): branded split-screen LoginView"
```

### Task 4a.2: Rewrite Dashboard KPI section using SurfaceCard/StatCard + real BarChart

**Files:** Modify `frontend/app/views/dashboard.py`

- [ ] **Step 1: Replace the fake 120px-capped hour bars with `ft.BarChart`**

Build an `ft.BarChart` with `ft.ChartAxis` and `ft.BarChartGroup` containing one `ft.BarChartRod` per hour, colored BURGUNDY with the peak hour colored ORANGE. Rods scale to actual max. See `flet/core/charts/bar_chart.py` for the exact constructor (ChartAxis labels for hours 0–23 or business hours).

- [ ] **Step 2: Replace the 3 divergent stat cards with a single `StatCard`**

Add `StatCard` to `app/components/` (or inline in `app/ui/surface.py` if preferred). `StatCard(label, value, icon, tone, trend)`. Use it for the 4 KPIs. Replace the top-5/products card, hourly chart card, alerts card with `SurfaceCard(title=..., content=...)`. Use `BrandDataTable` for top-5.

- [ ] **Step 3: Unify breakpoints**

Both `ResponsiveRow`s use `col={xs:12, sm:6, lg:3}` (KPIs) and `col={xs:12, lg:4}` (lower row) consistently.

- [ ] **Step 4: Add "actualizado hace Xs" chip** next to the header; keep the 60s refresh loop.

- [ ] **Step 5: Run + verify KPIs load and chart renders**

```bash
cd frontend && python main.py
```
Dashboard shows branded cards, real bar chart scales to window width.

- [ ] **Step 6: Commit**

```bash
git add frontend/app/views/dashboard.py frontend/app/components/
git commit -m "refactor(frontend): Dashboard KPIs with StatCard + real BarChart"
```

---

## Phase 4b — Daily operations: POS + Caja

### Task 4b.1: Decompose POS into a package (facade preserved)

**Files:**
- Create: `frontend/app/views/pos/__init__.py` (new package; the old `pos/__init__.py` is replaced)
- Create: `frontend/app/views/pos/catalog.py`, `cart_panel.py`, `checkout.py`, `history.py`

> **Before starting:** copy the current `frontend/app/views/pos/__init__.py` to `frontend/app/views/pos/_legacy.py` (git-tracked) as a reference while decomposing. Delete `_legacy.py` at the end of Task 4b.5.

- [ ] **Step 1: Snapshot the legacy file**

```bash
cp frontend/app/views/pos/__init__.py frontend/app/views/pos/_legacy.py
```

- [ ] **Step 2: Create the package structure**

`frontend/app/views/pos/__init__.py` becomes the thin facade:
```python
"""POSView facade. Decomposed into catalog/cart_panel/checkout/history submodules.
Public API preserved: POSView(page).build()."""
import flet as ft
from app.views.pos.catalog import PosCatalog
from app.views.pos.cart_panel import CartPanel
from app.views.pos.checkout import CheckoutController
from app.views.pos.history import PosHistory


class POSView:
    def __init__(self, page: ft.Page):
        self.page = page
        # shared cart state lives here; submodules reference it

    def build(self):
        # Two tabs: "Punto de Venta" (catalog+cart) and "Historial de Ventas"
        # compose PosCatalog + CartPanel in a Row; checkout opens as dialog
        ...  # see Step 3
```

- [ ] **Step 3: Implement the facade's `build()`**

Compose `ft.Tabs([Tab("Punto de Venta", ft.Row([PosCatalog(...).build(expand=True), CartPanel(...).build(width=400)])), Tab("Historial de Ventas", PosHistory(...).build())])`. Use brand `Tabs` (theme handles styling). The `CheckoutController` is invoked by `CartPanel`'s COBRAR button via a callback.

- [ ] **Step 4: Commit the facade (submodules may be partially done)**

```bash
git add frontend/app/views/pos/
git commit -m "refactor(frontend): POSView -> package facade (decomposition in progress)"
```

### Task 4b.2: Implement `pos/catalog.py` — product catalog + search + category filter

**Files:** `frontend/app/views/pos/catalog.py`

- [ ] **Step 1: Port `_build_pos_tab`'s left side**

Move product loading (`_load_productos`), search (`prod_search`), category filter (`cat_filter`), and the `GridView` into `PosCatalog`. Replace product cards with `ProductTile`. Use `FormField`/`SecondaryButton`. The catalog calls back `on_add_to_cart(producto)`.

- [ ] **Step 2: Verify catalog renders inside the facade**

```bash
cd frontend && python main.py  # navigate to POS
```

- [ ] **Step 3: Commit**

```bash
git add frontend/app/views/pos/catalog.py
git commit -m "refactor(frontend): PosCatalog submodule (ProductTile grid)"
```

### Task 4b.3: Implement `pos/cart_panel.py` — client + cart + totals + comprobante

**Files:** `frontend/app/views/pos/cart_panel.py`

- [ ] **Step 1: Port the right panel, dropping dead payment widgets**

Move client search/select, the cart list (using `CartLine`), `CartSummary`, comprobante dropdown, points-redeem row (with `SweetCoinBadge`), and the COBRAR `PrimaryButton(full_width=True)`. **Delete** the never-placed inline payment widgets (`payment_type`, `payment_amount`, `payments_column`, etc.) and the parallel `_on_add_payment`/`_render_payments`. Cart uses `expand=True` not fixed 150px.

- [ ] **Step 2: Verify cart panel renders + adds/removes items**

```bash
cd frontend && python main.py
```

- [ ] **Step 3: Commit**

```bash
git add frontend/app/views/pos/cart_panel.py
git commit -m "refactor(frontend): CartPanel submodule (drops dead payment widgets)"
```

### Task 4b.4: Implement `pos/checkout.py` — the single real checkout dialog

**Files:** `frontend/app/views/pos/checkout.py`

- [ ] **Step 1: Port `_build_checkout_modal` + `_ck_*` handlers as `CheckoutController`**

Single payment flow: method, amount, quick-cash grid, op-num, add-payment, RESUMEN (total/paid/pending/change). Uses `Dialog` from `app.ui.overlay`. **Delete** the duplicate `_on_add_payment`/`_render_payments` from the old file. Keep the actual sale-submission API call (`POST /pos/ventas` or equivalent) exactly as the legacy `_ck_*` path did.

- [ ] **Step 2: Verify checkout completes a sale end-to-end**

```bash
cd frontend && python main.py  # full sale flow
```

- [ ] **Step 3: Commit**

```bash
git add frontend/app/views/pos/checkout.py
git commit -m "refactor(frontend): single CheckoutController (removes duplicate payment path)"
```

### Task 4b.5: Implement `pos/history.py` + delete `_legacy.py`

**Files:** `frontend/app/views/pos/history.py`; delete `frontend/app/views/pos/_legacy.py`

- [ ] **Step 1: Port history tab using `FilterBar` + `BrandDataTable` + `PaginationBar`**

- [ ] **Step 2: Delete the legacy reference**

```bash
git rm frontend/app/views/pos/_legacy.py
```

- [ ] **Step 3: Full POS verification**

```bash
cd frontend && python main.py
```
Exercise: search product → add to cart → change qty → select client → redeem points → select comprobante → checkout → pay → confirm → see in history → void one. Confirm FEFO/turno enforcement still blocks when no turn open.

- [ ] **Step 4: Commit**

```bash
git add frontend/app/views/pos/history.py
git rm frontend/app/views/pos/_legacy.py
git commit -m "refactor(frontend): PosHistory submodule; POS decomposition complete"
```

### Task 4b.6: Decompose Caja into a package (facade preserved) + FIX the dead Movimientos tab

**Files:** same pattern as POS — `frontend/app/views/caja/__init__.py` (facade) + `turno.py`, `movimientos.py`, `history.py`, `admin_cajas.py`.

- [ ] **Step 1: Snapshot legacy**

```bash
cp frontend/app/views/caja/__init__.py frontend/app/views/caja/_legacy.py
```

- [ ] **Step 2: Build the facade + 4 submodules**

`CajaView(page).build()` → `ft.Tabs(["Turno Activo" (TurnoTab), "Movimientos" (MovimientosTab), "Historial" (CajaHistory), "Administrar Cajas" (admin-only)])`. **The Movimientos tab is now wired in** (fixes the dead-code bug). Each submodule preserves the legacy async loaders/submitters. Replace divergent `_create_stat_card` with `StatCard`. Remove the 200px dead spacer and `Container(width=20)` spacers (use Row spacing). Forms use `FormField`/`MoneyField`, dialogs use `Dialog`.

- [ ] **Step 3: Delete legacy + verify**

```bash
git rm frontend/app/views/caja/_legacy.py
cd frontend && python main.py
```
Open turn → add ingreso/egreso (Movimientos tab now visible!) → close turn (arqueo) → view in history. Verify cuadre math unchanged.

- [ ] **Step 4: Commit**

```bash
git add frontend/app/views/caja/
git rm frontend/app/views/caja/_legacy.py
git commit -m "refactor(frontend): CajaView -> package; fixes dead Movimientos tab"
```

---

## Phase 4c — Inventory, Reports, Points, then CRUD modules

> For each of these, apply the **per-screen task template**. They share a list/detail pattern → unify on `PageHeader` + `FilterBar` + `BrandDataTable` + `PaginationBar` + `Dialog`/`ConfirmDialog`. One commit per screen.

### Task 4c.1: Refactor `views/inventario.py` (Lotes + Kardex)
- [ ] `SurfaceCard` per section; `BrandDataTable`; FEFO expiry as tone-graded `Badge` (green→amber→red by days-to-expiry); `FilterBar` for product filter; `EmptyState` for empty Kardex. Verify lotes load + Kardex renders. Commit.

### Task 4c.2: Refactor `views/reportes.py`
- [ ] `StatCard` for summary KPIs; `BrandDataTable` for ventas/stock/cuadre/puntos; `ft.LineChart`/`ft.PieChart` where charts exist (brand colors); "access denied" for cajeros → `EmptyState(icon=ft.Icons.LOCK_OUTLINE)`. Verify role gating. Commit.

### Task 4c.3: Refactor `views/puntos.py`
- [ ] Reward-config tab: `FormField`/`MoneyField`/`IntField`. Client-points tab: `SweetCoinBadge` prominent (this is the gold home), `BrandDataTable`. Verify config save + points query. Commit.

### Task 4c.4: Refactor `views/clientes.py`
- [ ] Unified pattern. `DniField`/`RucField` in the create/edit dialog. Verify CRUD + pagination. Commit.

### Task 4c.5: Refactor `views/productos.py`
- [ ] Unified pattern. `MoneyField` for price; `IntField` for stock; category filter as `Chip`s or dropdown. Verify CRUD + active/inactive toggle. Commit.

### Task 4c.6: Refactor `views/usuarios.py`
- [ ] Unified pattern. Role selector with brand dropdown. Verify CRUD + role assignment. Commit.

### Task 4c.7: Refactor `views/categorias.py`
- [ ] Unified pattern (simplest). Verify CRUD. Commit.

### Task 4c.8: Refactor `views/logs.py`
- [ ] `BrandDatePickerButton` for date-range filter; `BrandDataTable`; detail in a monospaced `ROLE_CODE` block. Verify date filter + pagination. Commit.

---

## Phase 4d — Cleanup

### Task 4d.1: Migrate remaining `app.theme` imports + delete the shim

**Files:** all views + `widgets/`; delete `frontend/app/theme.py`

- [ ] **Step 1: Find every remaining `from app.theme import` / `import app.theme`**

```bash
grep -rn "from app.theme import\|import app.theme" frontend/app/ frontend/main.py
```

- [ ] **Step 2: For each, replace the import source with `app.design_system`**

Map old names → new (they're aliased identically in the shim, so the import line is the only change). For `card_shadow()`, replace call sites with `ELEVATION_1[0]` or a `SurfaceCard`.

- [ ] **Step 3: Re-point `widgets/notify.py` and `widgets/forms.py`**

`notify.py`: change `from app.theme import PRIMARY, ERROR, WARNING, SUCCESS, INFO, ON_SURFACE` → `from app.design_system import BURGUNDY as PRIMARY, ERROR, WARNING, SUCCESS, BURGUNDY as INFO, INK as ON_SURFACE`. Update the `_KIND_BG` map: `"info"` → `BURGUNDY`.
`forms.py`: change `from app.theme import PRIMARY, ERROR, SUCCESS` → `from app.design_system import BURGUNDY as PRIMARY, ERROR, SUCCESS`. `_NEUTRAL_BORDER = PRIMARY` stays (now burgundy).

- [ ] **Step 4: Delete the shim**

```bash
git rm frontend/app/theme.py
```

- [ ] **Step 5: Verify no orphan imports**

```bash
grep -rn "app.theme" frontend/
```
Expected: no matches.

- [ ] **Step 6: Run full app + critical flow**

```bash
cd frontend && python main.py
```

- [ ] **Step 7: Commit**

```bash
git add -A frontend/
git commit -m "refactor(frontend): migrate all imports to design_system; delete theme.py shim"
```

### Task 4d.2: Sweep for residual non-brand literals

- [ ] **Step 1: Audit**

```bash
grep -rnE "#[0-9A-Fa-f]{6}" frontend/app/views/ frontend/app/shell/ | grep -v design_system
grep -rn "ft.Colors.WHITE\b\|ft.Colors.GREY\|ft.Colors.RED_900\|ft.Colors.ORANGE_800" frontend/app/views/ frontend/app/shell/
grep -rn "BoxShadow(" frontend/app/views/
grep -rn "_create_stat_card" frontend/app/views/
```

- [ ] **Step 2: Fix each residual** — replace with tokens/components. Acceptable exceptions: `ft.Colors.WHITE` on the burgundy sidebar where `BONE` is also acceptable (prefer `BONE`).

- [ ] **Step 3: Commit**

```bash
git add -A frontend/
git commit -m "refactor(frontend): replace residual non-brand literals with design tokens"
```

### Task 4d.3: Write `docs/FRONTEND_AUDIT.md` (audit deliverable)

**Files:** Create: `docs/FRONTEND_AUDIT.md`

- [ ] **Step 1: Document the audit findings (from brainstorming Section 1) and how each was resolved**

Sections: (1) Brand absence → design_system; (2) no component library → ui/+components/; (3) fixed widths + dead code → layout fixes + decomposition; (4) weak hierarchy/nav → AppShell + topbar; (5) per-screen resolutions (POS dead payment widgets removed, Caja dead Movimientos tab wired, Dashboard fake chart → BarChart, three stat cards → one StatCard).

- [ ] **Step 2: Commit**

```bash
git add docs/FRONTEND_AUDIT.md
git commit -m "docs: add FRONTEND_AUDIT.md (UX/UI audit + resolutions)"
```

### Task 4d.4: Final full-flow verification

- [ ] **Step 1: Run the app and exercise every section**

```bash
cd frontend && python main.py
```
For each role (admin/cajero/almacen): navigate every visible section, perform at least one action in each, confirm no exceptions. Full critical flow for cajero: login → open turn → POS sale → checkout → close turn. For admin: additionally manage users/products/lotes, view reports/logs.

- [ ] **Step 2: Confirm acceptance checks**

```bash
# No hardcoded hex in views
grep -rnE "#[0-9A-Fa-f]{6}" frontend/app/views/ | grep -v design_system
# No inline BoxShadow in views
grep -rn "BoxShadow(" frontend/app/views/
# No divergent stat cards
grep -rn "_create_stat_card" frontend/app/views/
# No theme.py shim
test ! -f frontend/app/theme.py && echo "shim gone"
# No legacy snapshots
test ! -f frontend/app/views/pos/_legacy.py && test ! -f frontend/app/views/caja/_legacy.py && echo "snapshots gone"
```
Expected: all empty / "shim gone" / "snapshots gone".

- [ ] **Step 3: Final commit (phase marker)**

```bash
git commit --allow-empty -m "chore(frontend): Phase 4 complete — full UX/UI redesign delivered, app 100% functional"
```

---

## Self-Review (completed by plan author)

**Spec coverage:**
- Brand palette (burgundy/orange/cream/bone/ink/gold) → Task 1.2 ✓
- `ft.Theme`/`ColorScheme` native inheritance → Task 1.5 ✓
- Fraunces+Inter premium pairing → Task 1.1, 1.4 ✓
- Shared component library (Card/Button/DataTable/Modal/Sidebar/Header/Stat/Badge/Form/DatePicker) → Tasks 2.1–2.8 ✓
- App shell: burgundy sidebar + topbar + animated nav + collapse → Tasks 3.2–3.6 ✓
- POS decomposition + dead-payment-widget removal → 4b.1–4b.5 ✓
- Caja decomposition + dead-Movimientos fix → 4b.6 ✓
- Dashboard fake-chart → BarChart + unified StatCard → 4a.2 ✓
- Inventory/Reports/Points/CRUD screens → 4c.1–4c.8 ✓
- Login first-impression → 4a.1 ✓
- Audit deliverable doc → 4d.3 ✓
- Compat shim migration + deletion → 1.6, 4d.1 ✓
- Motion (AnimatedSwitcher, anim()) → 1.3, 3.5 ✓
- SweetCoin gold reservation → 2.8 ✓
- DatePicker brand coherence → 1.5 (theme), 2.3 (BrandDatePickerButton), 4c.8 (logs) ✓
- "100% functional" constraint → phase verification gates + facade preservation + business-logic-untouched rule ✓

**Type/name consistency checked:** `SurfaceCard`, `StatCard` (added in 4a.2), `PrimaryButton`/`SecondaryButton`/`GhostButton`/`DestructiveButton`, `FormField`/`MoneyField`/`DniField`/`RucField`/`IntField`/`BrandDatePickerButton`, `Badge`/`Chip`/`PaginationBar`/`FilterBar`/`brand_data_table`, `dialog`/`confirm_dialog`, `PageHeader`/`SectionTitle`/`EmptyState`, `ProductTile`/`CartLine`/`CartSummary`/`TurnStatusBadge`/`SweetCoinBadge`, `AppShell`/`Sidebar`/`Topbar`, `build_section_view`, `app_state.current_section`. `StatCard` is referenced in 4a.2 and used in 4b.6/4c.2 — it must be created in 4a.2 (task text says "Add StatCard to app/components/") before later tasks use it. ✓

**Placeholder scan:** Two intentional `*_TODO` markers in Task 1.5 Step 1 are resolved in Step 2 of the same task (explicit fix step). Phase 4 screen tasks use the per-screen template deliberately (the pattern repeats identically; full code per screen would balloon the doc past usefulness and risk drift from actual current view internals — each task instructs reading the current file first). All Phase 1–3 tasks have complete code.

**Risks flagged in plan:** variable-font fallback (Task 1.1 note), topbar swap correctness (Task 3.5 note + Step 2 fix), view signature confirmation (Task 3.2 note), decomposition references legacy snapshot (Task 4b.1).
