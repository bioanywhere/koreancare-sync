# Subscriptions, smart refills and "My routine"

Shopify is the only record of subscription plans, contracts, payments and orders. This folder holds the storefront
side (theme files) and the notes; the refill estimate is in `refill/`, the size data it is built on in `pack/`.

## Architecture

| Layer | Where |
|---|---|
| Plans, contracts, renewals, retries, customer emails | the Shopify Subscriptions app (to be installed by the owner) + Shopify Payments |
| Customer self-service (pause, skip, cancel, card, address) | Shopify customer accounts |
| Size of every variant | `pack.*` metafields (`pack/`) |
| How long a pack lasts, recommended interval | `refill.*` metafields (`refill/estimate.py`, model `typical-use-v1`) |
| Product page: estimate, One-time / Subscribe & save, frequency, "Add to my routine" | `snippets/bp-subscribe.liquid`, rendered inside the product form in `blocks/buy-buttons.liquid` |
| Routine page: "My routine" with one refill interval per product, one button to cart | `snippets/bp-my-routine.liquid`, rendered by `sections/bp-routine-page.liquid` |
| Product data for the routine list | `templates/product.bp-item.liquid` (`/products/<handle>?view=bp-item`) |
| Behaviour / styles | `assets/bp-subscribe.js`, `assets/bp-subscribe.css` |
| The routine list itself | key `routine` of My Beauty Profile (browser + customer account, `profile/sync-app`) |

Selling plans must be created by the app that bills them, so nothing here creates plans. The theme shows whatever
plans a product has (`variant.selling_plan_allocations`): no plans -> the estimate and "My routine" work, purchases
are one-time; plans present -> the picker appears and the recommended interval is pre-selected (the longest plan
that arrives before the pack runs out, matched by the number of weeks in the plan's name). The hidden
`selling_plan` input sits inside the product form, so Add to cart and express checkout send it.

A routine is several separate subscriptions bought in one checkout (Shopify's app has no bundles), which is what
gives each product its own schedule. Changing "My routine" never changes an existing contract; the page says so
and links to the account.

## Status (2026-11-24)

The Subscriptions app is installed with one plan, "Subscribe & Save": every 4, 6, 8 and 12 weeks, 10% off.
73 products are in the plan; 2,222 more are eligible (tag `bp-refill`) and can be added in the app's product picker.
Tested on the live store: picker, cart, a mixed-interval routine through checkout, and one paid TEST order (#1002,
Shopify Payments test mode): two subscribed lines on different intervals plus a one-time line in one checkout.
Not tested (needs a customer login by emailed code, or the billing dates): pause / skip / cancel in the customer
account, renewal orders, failed-payment retries, the emails.

## Storefront pieces added after the plan existed

| Piece | Where |
|---|---|
| "Subscribe & save 10%" label on product cards | `blocks/price.liquid` (not on the product page itself), style in `assets/bp-theme.css` |
| Home page band | `sections/bp-subscribe-band.liquid`, placed after the routine section in `templates/index.json` |
| "My subscriptions" panel | `sections/bp-profile.liquid`: links to the Shopify customer account and to My routine |
| Collection "Subscribe & save" (`/collections/subscribe-and-save`) | smart collection on the tag `bp-subscribe`; `subscriptions/tag_subscribable.py --write` keeps the tag on exactly the products that have a plan. Run it after changing the plan's products. |
| Subscription policy text | `policies/beauty-plan/subscription-policy.html` (the owner pastes it in Settings > Policies) |
| Report | `subscriptions/report.py` (orders only; contracts, churn and exact MRR are in the app's Performance page) |

Limits of the native app (see the proposal in the session notes): intervals in weeks, customers cannot change
interval / quantity / product themselves (the owner can, in the app), no bundles, each subscription ships and pays
shipping separately.

## Owner checklist

1. Add the rest of the `bp-refill` products to the plan (picker filter "Tagged with bp-refill"), then run
   `python3 subscriptions/tag_subscribable.py --write`.
2. Paste the subscription policy (Settings > Policies).
3. Keep the app's own "Subscription widget" app embed OFF in the theme editor (the theme has its own picker).
4. Cancel test order #1002 and its two test contracts; turn Shopify Payments test mode off.

## My routine: what it stores and shows (2026-11-24)

Everything lives in My Beauty Profile (browser copy + the customer's account through `profile/sync-app`):

| Key | Meaning |
|---|---|
| `routine[]` | `h` handle, `v` variant, `w` interval (weeks), `q` quantity, `s` subscribe, `o` already have it (`d` since), `t` used `am` / `pm` / `both` |
| `have[]` | steps 1-5 whose gap suggestion the customer hid ("Hide"); "Show hidden suggestions" empties it |
| `goal` | `c` concern handle or `x-<slug>` of a hair / body / make-up preference, `w` weeks, `d` start, `r` review answer (`better` / `same` / `worse`), `rd` review date |

- Savings: per order and per year, from the plan price vs the one-time price and each line's interval.
- Views: Everything / Morning / Evening, in order of use (`ORDER` in `assets/bp-subscribe.js`; sunscreen is
  morning, cleansing oils, sleeping masks and weekly care are evening, the customer can change each product).
- "I already have this": the line is not bought again and shows how long it should still last (pack duration minus
  days since it was ticked), with a "running low" note in the last two weeks.
- Routine gaps: missing steps 1-5 not hidden (`have[]`), each with the best profile match ("Add all" when
  several). Products that target the skin goal rank first.
- My goal: one thing to work on for 4, 8, 12 or 16 weeks. Choices: the 9 skin concerns, plus the profile's hair
  goals, body care and make-up finish preferences (goal id `x-<slug>`; products for such a goal are listed under
  the card, best profile matches first, never one with an ingredient alert). For every goal: week counter, review date with a Google Calendar link, and a
  review question when the time is up. The wording promises no result and "worse" points to a dermatologist.
  There is no email reminder (no email tool is connected): the reminder is the calendar link and the card itself.
- Cart (`snippets/bp-cart-subscribe.liquid`): a one-time line whose variant has plans offers "Get it automatically
  and save N%" with the recommended interval pre-selected; it changes the line with `/cart/change.js`.

`assets/bp-subscribe.js` is now loaded on every page (`snippets/bp-profile-head.liquid`) because of the cart.

## Nightly refresh

`bash subscriptions/nightly.sh` runs, in order: sizes (`pack/`), refill estimates and the `bp-refill` tag
(`refill/`), and the `bp-subscribe` tag that feeds the "Subscribe & save" collection. It writes only differences,
stops at the first failure and ends with SUMMARY lines. It is step 5e of the scheduled task "beauty plan daily
ingredient and routine sync" (03:17 America/Bogota). New products whose listing states no size stay without a
refill estimate until a research run (`pack/research/BRIEF.md`); the summary counts them.

## My plan (routine page)

`theme/snippets/bp-my-plan.liquid`, `theme/assets/bp-plan.js`, `theme/assets/bp-plan.css`, rendered by
`sections/bp-routine-page.liquid` above My routine. Hidden while the routine list is empty. Four tabs:

- **Today**: rings (morning, evening, last 7 days, goal week), morning and evening checklists, and a guided
  player that walks through the steps left with each product's how-to video or text.
- **Shelf**: how much of each product is left (refill estimate minus days in use), and "Add n running low to cart".
- **Calendar**: last 5 weeks of check-offs, streaks, and the weekday missed most often (after 14 days).
- **Companion**: five fixed questions answered from the customer's own data. No AI model.

Stored in My Beauty Profile, so it follows the account: `day` (today's ticks), `log` (per day
`[morning done, morning steps, evening done, evening steps]`, last 120 days) and `routine[].b` (day the pack in
use was started; set on first tick or from the Shelf). No separate database: the log is about 3 KB.
`templates/product.bp-item.liquid` now also returns `how`, `steps`, `video` and `poster` for the player.
Weekly-care products are listed in the evening as optional and do not count toward the day.

## My goals (several at once)

The goal card on My routine now holds up to 6 goals in priority order (profile key `goals`, each
`{c, w, d, r?, rd?, p?, a?}`; `past` keeps archived goals for "Restore"). A profile saved with the older single
`goal` is read as a one-item list and rewritten as `goals` on the next change. Each goal has Move up, Pause /
Resume (paused weeks do not count: the start date moves forward on resume) and Archive. Routine-gap suggestions
favour products for skin goals in progress, the first in priority most. My plan shows one ring per goal in
progress (up to 3) and the companion reports every goal.

## My beauty plan page (/pages/my-beauty-routines)

**Dashboard (design J, current).** "All routines" is a dashboard (`dashHtml` in `bp-plan.js`, `.bp-db__*` in
`bp-plan.css`). Routine pills right under the title (several at a time; none = all, kept in `S.fsel` and
sessionStorage `bp-db-sel`) scope everything: the scope line, the four tiles (Today %, Streak, Routines, To get), the
folding sections Today (morning/evening checklist with ticks, locked products and missing steps), Your routines (cards;
a card selects that routine), Calendar (month grid: all done / some done / missed, a dot per routine when several are
picked, the picked day's detail, a summary count) and Progress (14-day strip, a bar per routine), the buying bar and
Products and deliveries (the existing product list, shown only when open). With one routine picked a header shows its
covers, week, review date and progress with **Manage routine**, which opens that routine's page: the tabs Steps /
Progress / Calendar / About and a back link to the dashboard. Open sections are kept in sessionStorage `bp-db-open`.
Ticking a step also saves `p.logr[date] = { goalId: [done, steps] }` (last 45 days; kept by the sync server's
`clean()`), so the calendar and streak can follow the pills. Days before this existed show as not tracked for a
picked routine; "All routines" uses the overall `p.log`.
The routine page reuses the dashboard parts scoped to that routine: Calendar = the Today checklist (with a button
that starts the guided player for that routine only) and the month calendar; Progress = the tiles, the 14-day strip
and bar, then the review/pause card, unlocks, milestones and the assistant. On that page cards, the product list and
the About forms use the dashboard's white outlined style (`[data-bp-scope="plan"]` rules at the end of `bp-plan.css`).

My plan and My routine now live on one dedicated page: `theme/sections/bp-plan-page.liquid`,
`theme/templates/page.my-plan.json` (Shopify page "My beauty plan", handle `my-beauty-routines`). The routine page keeps only
the planner plus a link to the new page. Layout: title and goal filter in a side column (top on phones), then
three tabs. Opens on a tab with `?tab=today|routine|progress`.

- **Today** (`bp-plan.js`): next-up card that starts the guided player, rings, running-low card with restock,
  morning and evening checklists. "Details" on a step opens the product behind it (how much is left, refill, mark
  as opened, edit in Routine).
- **Routine** (`bp-subscribe.js`): the product list, missing-step suggestions, totals and the cart button.
- **Progress**: goal cards (`bp-subscribe.js`), then the 5-week calendar, streaks and the ready-made questions.

The goal filter narrows all three tabs; a product counts toward a goal when it targets that goal's skin concern or
preference (profile data, `BPProfile`). Both scripts stay mounted and `bp-plan.css` shows the right parts through
`data-bp-tab` on the page wrapper. Product JSON is fetched once and shared (`window.BPItemCache`); a throttled
request is retried and only a 404 removes a product from the list. The phone tab bar has a "My plan" entry
(`snippets/bp-tabbar.liquid`). The desktop header shows "My plan" right after the Routine link; it is added in `blocks/_header-menu.liquid` (theme only), not in the Shopify menu, so it does not appear under Content > Menus.

## Products for a goal

Under a hair, body or make-up goal (Progress tab), `goalPicks` in `bp-subscribe.js` lists the products that carry
the goal's attribute, minus those already in the routine: one "Best match for you" card with up to three reasons,
then a ranked list (six products in all). Order: no ingredient flag first, then score (great match 4, good 2,
within budget 1, clean ingredient check 0.5), ties in a fixed mixed order; "Review", "Unverified" and "Allergen"
products stay visible, last, with the reason. Statuses use the Shop page's names and colours. Sort: best match or
price. "See all n" opens `/collections/all` with the shop filter for that kind of goal (`care_focus`,
`makeup_finish`, `base_shade`); goals with no shop filter get no link.

## Goal setup apart from progress

On `/pages/my-beauty-routines` goal setup is separate from results, and all of it is drawn by `bp-plan.js`; the goal cards of
`bp-subscribe.js` are not used on this page (`goalCard` returns early inside `[data-bp-plan-page]`).

- **Add a goal** (under the goal filter) shows four short steps in the main column, in place of the tabs: what, how
  long, products, start. The goal is saved on the last step; products added in step 3 go straight to the routine.
- **Setup tab**: appears beside Today / Routine / Progress while one goal is selected in the filter. Length
  (4, 8, 12, 16 weeks), review reminder with a calendar link, the products for the goal, and Move up, Pause /
  Resume, Archive.
- **Progress tab**: results only (`trackHtml`): one card per goal with its status, week, review date, how many of
  today's steps count toward it, and the better / same / worse review with "Give it 4 more weeks" when it is due.

Product lists come from `window.BPGoals` (set by `bp-subscribe.js`: `list`, `find`, `picks(id, box)`, `sort`).
`goalPicks` now also covers skin goals (products that target the concern; "See all" uses the concerns filter).
Archived goals are kept in `past` but there is no restore list on this page: they can be added again as new goals.

## Cart page colours

Theme-only (the end of `assets/bp-theme.css`, not copied in this repo). The cart is plain, like Dawn: the summary
column keeps the page colour (the Horizon panel tint is overridden), the delivery ID box (`.hcd*`, injected from
the footer group) has no card and a token-coloured input, the subscribe offer in each row has no filled box and an
outlined button, and the checkout button keeps its normal solid look while `.hcd-locked`. The injected script
still stops the click and shows its message when the ID is missing.

## Locked products and the path (My plan, Today tab)

A routine step can be ticked only once its product is unlocked. `assets/bp-plan.js` works the state out per product:

| State | When | Shown as |
|---|---|---|
| `own` | "I already own this" (`routine[].o`), "It arrived" (`routine[].u`), or a fulfilled order of the signed-in customer | in colour, tick box |
| `ordered` | a paid, not yet fulfilled order | "Ordered · on its way", "It arrived" button |
| `cart` | the product is in the cart (`/cart.js`) | "In your cart", "View cart" |
| `locked` | everything else | greyed, lock, "Unlock · price" |

- Orders come from `customer.orders` (last 30), printed by `snippets/bp-my-plan.liquid` into `[data-plan-orders]`.
  Cancelled, voided and fully refunded orders are left out, so their products are locked again. Guests have no
  order list: for them only the cart and the two manual buttons change a state.
- Locked steps are left out of the day's totals (`counted()`), so they never break a streak, and the guided player
  skips them.
- Today shows the path (one stop per product, ending at "Full routine"), the unlock card ("Unlock the rest" adds every
  locked, in-stock product to the cart with its refill plan), the milestones, and the checklists with locked rows.
- Any stop or locked row opens the product panel: why it is in the plan, what it unlocks, add to cart, "I already
  own this".
- A product seen unlocked for the first time gets one banner (`localStorage` `bp-plan-seen`).

## Plans instead of goals plus a routine (My plans page)

The page is now "My beauty plans". A plan is a goal plus the products added to it; the customer never builds a
routine. `assets/bp-plan.js`:

- **Membership.** `routine[].g` lists the plans (goal ids) a product was added to. A product without `g` (added
  elsewhere on the site, or before this change) belongs to every plan whose concern or preference it targets, and to
  "Essentials" when it targets none. A product in two plans is bought and applied once.
- **Schedule.** Time of day comes from the product (`timeOf`: sunscreen in the morning, sleeping masks and
  cleansing oils in the evening, the rest both, or the customer's own choice in the product list). Weekly-care
  products (`bp-weekly`) are set on Wednesdays and Sundays; everything else is daily. There is no per-product
  frequency data and no incompatibility data yet.
- **Tabs.** Progress (unlock card, plan cards, milestones, last 5 weeks, streaks, questions), Calendar (day, week,
  month; today's page has the next routine, the checklists and the guided player), Products (the product list drawn
  by `bp-subscribe.js`, each row with its state and schedule, plus what is running low; for one plan also products
  to add, length, pause, archive). `?tab=progress|calendar|products`; the old `today` opens Calendar.
- **New plan.** Three steps: goal, products, schedule and length. Cancelling takes back the products added for it.
- **Sync.** `profile/sync-app/api/profile.js` keeps `routine[].g` and `routine[].u`.

## One model for the whole site: plans and products (no routine)

First release of the unified model. The word "routine" is gone from the customer-facing flow; a routine is now only
the daily schedule the system works out.

- **Discover** (first tab of `/pages/my-beauty-routines`, `?tab=discover`; the landing tab while the customer has no plan):
  starter plans "By beauty plan", one per skin goal, built in the browser by `templates()` in `assets/bp-plan.js`
  from the matching data: the best product per step (cleanse, treat, moisturise, protect) for that goal, never one
  with an avoided ingredient. A plan can be read in full (products, schedule, cost) before "Follow this plan",
  which creates the plan and adds its products (`routine[].g`). "Build your own plan" opens the three steps.
- **Landing.** With a plan the page opens on Calendar (today), which also shows a "Suggested next unlock" card.
- **Product page.** "Add to my routine" is now "Add to a plan": with plans it opens a chooser (one button per plan,
  "No plan (Essentials)", "New plan" -> `/pages/my-beauty-routines?new=1`); without plans it adds the product on its own.
  `snippets/bp-subscribe.liquid`, `assets/bp-subscribe.js`.
- **Theme-only changes** (not copied in this repo): header menu and phone bottom bar show "Discover" (in place of
  "Routine", pointing to `?tab=discover`) and "My plans"; `/pages/routine` redirects to Discover; home page hero
  button, section heading and subscribe band copy; profile page links; About page button.
- **Not done yet:** public and community plans, sharing links, expert plans (second phase; needs a public store
  of plans). The shop filter label "Routine step" comes from the Search & Discovery app, not the theme.

## Rename and delete a plan

On the Products tab with one plan selected: a "Plan name" field (stored as `goals[].n`, kept by the sync function)
and "Delete this plan" with a confirmation. Deleting removes the plan and the products that were only in it and
not unlocked; unlocked products stay, without a plan ("Essentials"). The product pickers of a plan say "Add to
this plan" (`data-add-label`), and a missing-step suggestion added while a plan is selected joins that plan.
With six plans, New plan and Follow say so instead of doing nothing. On phones the selected plan is kept in view
in the plan row, which is redrawn on every update.

## Missing steps while building a plan

Step 2 of New plan shows, under the product picker, "Your plan is missing a step": for each of the five steps not
yet covered by a product added to this plan, the best match for the goal (else for the profile), with "Add to this
plan" and "Add all N suggestions". `stepBest()` and `gapsHtml()` in `assets/bp-plan.js`. Skin goals only: hair,
body and make-up plans do not get skincare steps suggested.

## Plan screen (no Products tab)

The tabs are Discover, Progress and Calendar. A plan in the list (or its card under Discover) opens the plan
screen: the plan card, then the product list drawn by `bp-subscribe.js` (delivery, quantity, when it is used,
"I already have this", Remove, today's total and Subscribe), then the plan settings. "All plans" and
"Essentials" open the same screen for those products. `?tab=products` still works and opens it.

## New plan: steps by track

After the goal, New plan shows one page per step and then a last page that suggests a product for every step
left empty. Skin goals use the five routine steps. Make-up goals use Prep, Base, Conceal & set, Cheeks,
Eyes & brows, Lips; hair and body goals use Hair care & styling, Body & hands, Fragrance, Nails. Those steps
follow the product type, as on the home page.

## Discover: the plan marketplace

`/pages/discover` (`sections/bp-discover-page.liquid`, `assets/bp-discover.js`, `assets/bp-discover.css`) is the
only place to find plans; My plans has no Discover tab. The header and phone bar link to it, and `/pages/my-beauty-routines?tab=discover` redirects there.
`/pages/routine` (old address) now opens My routines (/pages/my-beauty-routines); the footer links straight to My routines.

- Official plans are made in the browser from the catalogue and the beauty profile, one per goal (skin, make-up,
  hair, body). Expert, brand and community plans are read from the app proxy (`profile/sync-app`, `?market=1`).
- Joining copies the plan into the customer's own plans (`goals[].src` records where it came from). The copy is
  independent: later changes to the published plan do not reach it, and changes to the copy never reach the original.
- A plan is published from My plans, Settings. Only the goal, product handles and length are stored, plus the
  first name if the customer ticks it. No free text. A customer tagged `bp-expert` or `bp-brand` in Shopify admin
  publishes as an expert or brand under their display name.
- Ratings are 1 to 5 stars plus three fixed labels, one per signed-in customer. Saved plans live in the profile
  (`saved`). Published plans and counters are app-owned metafields on the app installation (`beauty_plans.m0..m7`).
- Cards show the routine's own products (its first three, photos loaded as the card scrolls into view from
  `/products/<handle>?view=bp-item`), tinted in the area's colour (skin blue, hair sand, make-up rose, body sage;
  the photo areas stay pastel in dark mode). A "Card style" dropdown next to the sort and cost filters (beside the search box on a phone) picks the look: Shelf (default: the
  products side by side on the tinted cover), Poster (one large product, title over a deep gradient; two columns
  on a phone) or Detailed (patterned band, products as round photos, and the steps spelled out: skin and make-up
  steps, or the brands for hair and body). The choice is kept in the browser (`localStorage` `bp-dc-view`). The
  heart on each card saves or unsaves the routine.
- On every screen size the controls are one compact block: a "Discover" title line with a search icon and a
  card-style icon, category tabs, and one slim line with the routine count, Sort and Filter (with a count of
  applied filters). The tabs and that line stay under the store header while scrolling. Search, Sort, Filter (cost
  and creator, with Clear all and "Show N routines") and Card style open a bottom sheet (Escape or the scrim closes
  it; focus returns to the button that opened it); on larger screens the panels open as centred dialogs. The page
  heading stays for screen readers.
- Search on phones (the search icon on the Discover title line) is a full-screen panel: area chips under the field;
  before typing, recent searches (kept in the browser), "What would you like to solve?" goal tiles, popular routines and creators,
  all following the chosen area chip (All takes the areas in turn); while typing, suggestions (goals, creators, brands), matching routines as
  compact rows (first product photo, creator and area, cost, Fits you / In my routines) and creators; "Show N routines"
  closes it with the page filtered. Tapping a routine opens it. On larger screens it opens as a centred dialog.
- Page links are built as `routes.root_url | append: '/pages/…' | replace: '//pages', '/pages'`, so they work on
  the Spanish site (`/es/pages/…`) as well as the English one.

## Pending steps in a plan

On a plan's Products tab the step pills follow the plan's track (five skin steps, six make-up steps, or the one
hair or body step the goal needs). A step with no product yet is a dashed pill; opening it shows the products for
that step, best match first, eight to a page. Adding one turns the pill solid and the list shows that step. The
old "Your plans are missing a step" block is hidden for a single plan, and the "For this goal" list is gone, since
both jobs are done inside the pending steps. "All plans" and "Essentials" keep the block and the routine steps.

## All plans: morning and evening (design F)

With "All plans" selected, the Products tab shows every plan merged into one morning and one evening sequence.
Area tabs (All, Skin, Hair, Makeup, Body) show only the areas the customer has plans or products in, with the
number of plans and a dashed count of pending steps. Each product appears once, with a coloured dot for every plan
it belongs to (colours follow the order of the plans; grey is Essentials). Steps follow the routine order of each
area: the five skin steps, the six make-up steps, hair care, body & hands.

A step that no plan of the area covers is a dashed row in the sequence (make-up and sunscreen in the morning only).
Opening it lists the products for that step, best match first; adding one puts it in every plan of the area that
lacked it. Below the two sequences, the delivery list, the total and Subscribe follow the selected area.

## Naming: routines

Customer-facing copy calls plans "routines" (Spanish "rutinas"): My routines, New routine, Discover routines,
"Add to a routine", and so on. The brand "beauty plan" stays, and so do page addresses (/pages/my-beauty-routines,
/pages/discover), code names (data-plan-*, bp-plan.*), profile keys and the word "plan" used as a verb.
Shopify "selling plans" (subscription plans) are a different thing and keep their name.

## All routines: routine pills

Under All routines, one pill per routine in the selected area (in the routine's colour, with its product count,
plus Essentials when there are products outside any routine) replaces the colour legend. With no pill picked,
every routine shows. Picking pills narrows the morning and evening sequences, the missing steps, the delivery
list, the total and Subscribe to those routines combined; a product shared by several picked routines appears
once. "Show all" clears the pick. The pick is kept while moving between areas.

## Store search

`snippets/bp-search.liquid` (rendered in `layout/theme.liquid` after the tab bar), `assets/bp-search.js`,
`assets/bp-search.css`. One panel for every search entry point: the phone tab bar's Search, the header search button
(it takes over Horizon's `#search-modal`) and the desktop top-bar field. Full screen on phones; a panel under the
header on desktop, in two columns. Test hook: `?bp_search=1`.
On phones a search bar sits in the header under the logo / currency / cart row (theme-only: `sections/header.liquid`,
styles in `assets/bp-topbar.css`, `data-bp-search-bar`); it stays pinned with the header and opens the same panel.

- Before typing: recent searches (kept in the browser, removable), "What would you like to solve?" concern tiles,
  trending searches, category tiles and popular brands.
- While typing: Shopify predictive search (`/search/suggest.json`) for suggested searches, products (photo, brand,
  price, "Fits you", quick add) and collections, plus brands and ingredients from the beauty-profile data and the
  ingredient index, and "Routines for … in Discover" (`/pages/discover?q=…`, which pre-fills Discover's search).
  "See all results" opens the normal search page.
- A concern tile shows a one-line explanation, a link to that concern's routine in Discover (`?plan=bp-<concern>`)
  and the best products for it grouped by step (from the beauty-profile data).
- "Fits my profile" (on by default when a beauty profile exists; the choice is kept in the browser) puts products that
  suit the profile first and marks them. Without a profile the bar links to the beauty profile instead.
- Quick add uses the first available variant and tells the header cart icon the new count
  (`shopify:cart:lines-update`). Copy for both languages is in the snippet's two JSON blocks.
