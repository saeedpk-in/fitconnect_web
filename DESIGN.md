# FitConnect UI design system

## 1. Design direction

FitConnect is a light, minimal fitness journal. Make the latest measurements and the next logging action easy to spot. Use the reference design's restrained typography, thin borders, flat cards, and compact navigation throughout the app.

Use **60% white, 30% black and neutral ink, and 10% blue** as a visual balance across the interface.

| Share | Role | Where to use it |
| --- | --- | --- |
| **60% white** | Surfaces and breathing room | White canvas, cards, forms, dialogs, chart backgrounds, and near-white navigation surfaces |
| **30% black** | Typography and structure | Near-black headings, values, body text, and icons, supported by gray metadata, dividers, and borders |
| **10% blue** | Actions and data emphasis | Primary buttons, active navigation, links, focus rings, and the leading chart series |

Keep the shell, cards, and authentication screens light. Use spacing and borders to establish hierarchy. Use short labels such as **Log meal**, **Save workout**, and **Add weigh-in**. Add helper text where it clarifies units, portions, or recovery from an error.

## 2. Typography

Use **Geist Sans** throughout the web app. Apply tabular numerals to metric values, timestamps, chart ticks, and aligned table figures.

| Element | Size and weight |
| --- | --- |
| Page title | 24px semibold, tight tracking |
| Section or card title | 16px semibold |
| Main metric | 28–32px semibold |
| Body, labels, and controls | 14px regular or medium |
| Captions, dates, and chart axes | 12px regular, muted ink |

Put the unit beside the value. Use `kcal` for energy, `g` for macros, `kg` for weight, and `min` for duration. Align numeric table columns to the right. Use dark ink for primary measurements even when a chart highlights the same measurement in blue.

## 3. Color and shape tokens

Map these values to semantic shadcn/ui tokens in the web app's `globals.css`. Use each token by role across components and charts.

| Token | Value | Use |
| --- | --- | --- |
| `--background`, `--card`, `--popover` | `#FFFFFF` | Canvas, cards, and overlays |
| `--foreground`, `--card-foreground`, `--popover-foreground` | `#111111` | Primary type, values, and icons |
| `--sidebar` | `#FAFAFA` | Desktop navigation surface |
| `--muted` | `#F8F8F8` | Table headers and low-emphasis panels |
| `--muted-foreground` | `#52525B` | Supporting labels, dates, and secondary icons |
| `--border` | `#E4E4E7` | Dividers, cards, and table rules |
| `--input` | `#8B8B94` | Visible form control borders |
| `--primary`, `--ring`, `--chart-1` | `#2563EB` | Primary actions, keyboard focus, and the leading data series |
| `--primary-foreground`, `--destructive-foreground` | `#FFFFFF` | Text on solid buttons |
| `--primary-hover`, `--link` | `#1D4ED8` | Hover for primary actions and inline links |
| `--accent` | `#EFF6FF` | Small active or selected surfaces |
| `--accent-foreground` | `#1E40AF` | Text and icons on selected surfaces |
| `--secondary` | `#F4F4F5` | Secondary controls and neutral badges |
| `--secondary-foreground`, `--destructive` | `#18181B` | Secondary text and destructive action treatment |
| `--chart-2` | `#52525B` | Comparison series with a dashed stroke or direct label |
| `--radius` | `0.5rem` | Base radius for cards and controls |

Apply flat white cards with a 1px border and an 8px radius. Use simple neutral outlines for secondary actions. Pair destructive actions and errors with explicit wording and an icon or border. Give links in body copy an underline.

## 4. Layout and navigation

- **Desktop.** Use a 240px sidebar, a 56px header, and a white main workspace with a maximum content width of 1280px and 24px padding. Put the page title on the left and the relevant primary action on the right. Place account actions and sign-out in the navigation area.
- **Navigation.** Use **Overview, Diet, Workouts, Weight, Sleep** in that order across screen sizes. Use icons with text, mark the current link with `aria-current="page"`, and give it a pale blue background with dark blue text.
- **Mobile.** Collapse the sidebar to a labeled menu using a shadcn/ui Sheet. Stack cards and forms, use 16px page padding, and put the main action within easy reach. Allow only genuinely wide tables to scroll horizontally within their own containers.
- **Spacing.** Use a 4px spacing base with 8px for related elements, 16px between controls and cards, and 24px between major sections. Keep charts and history cards readable at narrow widths.

## 5. Screen patterns

| Route | Page hierarchy | Primary action |
| --- | --- | --- |
| `/` | Today's calories and macros first, followed by latest weight and trend, recent workouts, and sleep | **Log meal** opens the Diet logging form |
| `/diet` | Daily calories and macros, saved targets where available, recent meals, then portions and source details for each meal | **Log meal** |
| `/workouts` | Recent workouts with date, title, and duration. Show optional exercises and sets when recorded. | **Save workout** in the logging form |
| `/weight` | Latest weight, trend chart, and dated weigh-in history | **Add weigh-in** |
| `/sleep` | Wake date, duration, trend, and recent sleep history | History-first layout |
| `/sign-in`, `/sign-up` | A centered, single-column form up to 400px wide with FitConnect branding, persistent field labels, and a link to the other auth screen | **Sign in** or **Create account** |

Use the same metric card pattern on Overview and tracker screens. Keep the metric label, value, unit, and any date close together. Show saved nutrition targets alongside the relevant logged value in supporting text. Use neutral source labels such as **Manual**, **Package label**, **Catalog**, **Agent estimate**, and **Unknown** in meal details.

## 6. Charts and data states

- Use Recharts with white plot backgrounds, light gridlines, readable axis labels, and one blue leading series per chart. Distinguish comparisons with a neutral dashed line or direct labels. Include units in tooltips and expose the readings through a text summary or nearby history.
- Format and group dates in the account timezone. Use the local wake date for sleep and the latest recorded weigh-in per day for the weight trend.
- Keep a visible gap for unrecorded chart dates. Show an em dash for a wholly unknown nutrient and display a recorded zero as a number with its unit. Label known sums **Partial total** when some meal items lack the nutrient.
- Use skeletons sized to the content while loading. In empty states, say what is missing and include the relevant action when one exists. Use neutral inline error messages with a retry action where it can help.

## 7. Forms, components, and accessibility

- Start with shadcn/ui primitives for navigation, buttons, cards, tables, forms, dialogs, and feedback. Use Tailwind utilities for layout and spacing, and Lucide icons where they clarify an action. Give icon-only controls accessible names.
- Keep form labels visible and put units in labels or hints. Place validation next to its field, preserve typed values after validation errors, and announce save outcomes. During a save, show **Saving…** and prevent a second submission.
- In the meal form, group fields by item. Provide **Add item**, a portion description per item, optional nutrition fields, and a source selector. Keep the final **Save meal** action visually clear when the form contains two or more items.
- Maintain at least 4.5:1 contrast for normal text and 3:1 for meaningful control outlines against adjacent surfaces. Use a visible blue keyboard focus ring, clear labels for status, and roughly 44px touch targets. Keep keyboard order aligned with reading order.
- Use short interaction transitions and respect reduced-motion preferences. Define chart colors through theme tokens so charts and controls follow the same palette.

## 8. First implementation check

Verify the first flow at 375px and at desktop width. A user can sign in, log a two-item meal, and see its calories and macros on Overview after refreshing. Both screens preserve missing nutrient values, the form works by keyboard, and blue draws attention to the main action and selected navigation.

Use [WEB-TASKS.md](WEB-TASKS.md) for implementation order and [WEB-DATA-CONTRACT.md](WEB-DATA-CONTRACT.md) for units and aggregation.
