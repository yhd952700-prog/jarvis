# Visual baseline fix batch T1 (2026-12-26, three-bot 5,7,9,12,13)
Shape unchanged (three zones, menu entries, mobile companion).
- 5 lead profile 部门 reads 无部门 like CEO (department is
  members-only); member keeps 未分部门 / its department.
- 7+12 chat header: role · 向{boss}汇报 · status · model, built
  from non-empty parts — no empty-dept double dot. CEO reports
  to Hughes, lead to CEO name, member to lead name.
- 9 roster member row indented one step under its lead
  (.bot-indent, padding-left sp-2+sp-6); CEO/lead flush.
- 13 default avatar next unused family avatar (create island +
  bridge usedAvatarIds, verified; three Bots distinct).
