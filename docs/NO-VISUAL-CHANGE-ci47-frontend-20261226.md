# NO-VISUAL-CHANGE ci47-frontend (CI 52541756497)

No visual change: exact count re-pins for beauty6 b272-b280
growth (innerHTML 107->116 audited static jc-* steward rows, no
interpolation, counts via textContent; listeners 306/308 ->
333/335); i18n dictionary entries for 7 steward rows
(en.json + en-dict x2); sw precache revision hash. Perf budget
unchanged and still holds (author/raw/gzip measured within the
ci46 registration). ui2-clean/index.html and
ui2-workbench/index.html untouched, shape unchanged
(workbench-ui owned by beauty line).
WCAG job failure was gateway boot (backend error-definition
import ValueError, gateway never healthy, exit 7), not
frontend; owned by ci47-backend.
