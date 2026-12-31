# Overflow


## Sheets without springs: the iOS sheet curve

Base UI's Drawer is unstyled, so its motion is yours to write. Use the curve Vaul uses to mimic the iOS sheet with pure CSS: `cubic-bezier(0.32, 0.72, 0, 1)` over **500ms**. The curve is extremely steep at the start — that's what lets a 500ms duration still feel snappy while landing with a spring-like gentle settle. Three rules for it:

- A **small floating drawer** (not touching the screen edge) should override to ~200ms — the 500ms iOS timing only reads right on a full-width edge-attached sheet:
  ```css
  .DrawerPopup    { transition: transform 0.2s cubic-bezier(0.165, 0.84, 0.44, 1); }
  .DrawerBackdrop { transition: opacity  0.2s cubic-bezier(0.165, 0.84, 0.44, 1); }
  ```
- **The component must feel like a single entity.** If the drawer opens in 200ms, its height changes and content crossfades must live in the same timing family — one slow sub-animation makes the whole thing feel broken.
- **No transition while the finger is down.** The popup has `data-swiping` during a drag, so turn the transition off there (`.DrawerPopup[data-swiping] { transition: none; }`), or the drawer trails the finger.

Mark interactive children with `data-base-ui-swipe-ignore` so pressing a button inside the drawer doesn't start a drag. On a widget that scrolls along one axis, like a horizontal row of chips, set it to `x` so vertical drags still move the drawer. With Vaul, the attribute is `data-vaul-no-drag`.

## Spatial consistency

**An element dismisses in the direction it entered.** Sonner's toast slides up from the bottom, so swipe-down dismisses it — enter and exit share one axis, which is what makes the gesture feel discoverable and intuitive without instruction. A gesture that dismisses along an axis the element never moved on has to be learned; one that reverses the entrance is *felt*.

## Hold gestures are asymmetric

Hold-to-delete and similar press-and-hold interactions use **`linear`** during the hold — the animation visualizes time passing, and time passes linearly; any other curve lies about how long is left. On release before completion, snap back fast with `ease-out`. The deliberate phase is slow and honest; the cancel is instant. Symmetric timing here is a bug.

Fire the action from a timer you start on press, not from `transitionend`. A second press while the fill drains reverses the transition, and browsers shorten a reversed transition, so the action can fire early. Start the fill from empty on every press, so it always shows the time that's left.

Sliding off the button cancels. On touch, `pointerleave` won't tell you: the browser captures the pointer for the element you pressed. Check on `pointermove` that the finger is still inside the button's box.

## Touch checklist

Run through this for every gesture you ship:

- **Test on a real phone** — hit the dev server by local IP. Trackpad simulation lies about touch, and a 60Hz desktop monitor hides opacity-transition roughness that a 120Hz phone shows.
- **Hit targets ≥ 44×44px.** Enlarge small visual targets with an invisible `::before` hitbox instead of growing the layout.
- **`touch-action`** on the drag axis (`touch-action: pan-x` for a vertical drag, etc.) so the browser doesn't fight the gesture with native scrolling.
- **Gate hover effects** behind `@media (hover: hover) and (pointer: fine)` — touch fires phantom hovers on tap.

## Reduced motion

Tracking is direct manipulation — the user is producing the motion — so it stays. What reduces: momentum flings, bounce, and any decorative motion around the gesture. On release under `prefers-reduced-motion`, settle with a short opacity/position change instead of a bouncy spring.

## When it still feels wrong

A "weird" spring is usually fixed by increasing `damping`. A gesture that stutters is a performance problem — check the track-phase rules above first, then use `/improve-animations performance`. To diagnose a feeling you can't name, record the gesture and scrub it frame by frame.

---

Before/after examples and docs for this skill: https://aiforui.dev/skills/gestures