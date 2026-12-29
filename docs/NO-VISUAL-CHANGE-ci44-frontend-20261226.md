# NO-VISUAL-CHANGE ci44-frontend

CI 52468666482 Frontend Gates pageerror fix only: remove duplicate
identical setMobile + let __modalIslandUnmount/jcCloseModalIsland/
jcRegisterModalCleanup trio from both indexes (single unmount
semantics kept), restore marker-anchor comments, counts/i18n/sw
re-pin. No CSS, layout, copy, button, or shape change; visual
baseline unchanged (threshold 0.001, baseline only from CI
artifact approved form).
