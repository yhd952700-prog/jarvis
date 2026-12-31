Send everything above its `---` line, word for word. **STOP** and wait for the reply. Do not build, and do not answer for them. In plan mode, ExitPlanMode is the approval step: add the brief's Review line and any research gaps to the plan file first, then record the answer below.

- **They want something different:** edit the plan file, run `revise` with the same `--out` and `--plan`, and show the new brief.

Once approved, run `gstack-autoplan export --out "<RUN>"`, name the plan file, and build it. `/gstack-ship` lands the code.

End with `GSTACK_RESULT: skill=autoplan status=<status> run=<RUN>`, the last line the command printed.
