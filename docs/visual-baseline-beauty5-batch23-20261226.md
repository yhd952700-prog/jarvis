# visual-baseline beauty5 batch23 2026-12-26
Hughes screenshots: bottom menu/notify/apps pops look odd.
Measured 1440x900 on batch22 fixed name efcb0214:
menu x10 w224 bottom836 white rad16 pad8 items44;
notify x14 w360 bottom828 panel rad12 shadow-pop pad12 close32;
apps x79 w208 right287 (past left column 271 and apps key
right 255) paper beige rad16 items48; placement JS assumed
176px width. Mobile menu is a full-width sheet, items 45/fs15.
Fixed, shape unchanged (entries/foot untouched): all three
w224 (mobile notify/apps 320), bg raised, border line, rad16,
shadow-float, pad8, item height 44, bottom 80 (8 above foot
top), menu/notify left16, apps right edge = apps key right
edge (real offsetWidth), empty notify min-height 72->56,
mobile sheet nav items 44/fs14.
After (dual-end real click): desktop menu/notify x16 w224
right240 bottom820, apps x31 w224 right255 bottom820, all
white rad16 pad8 items44; mobile notify x16 w320, apps x53
w320 right373, bottom764 both; pageerror 0, overflow 0.
Evidence: jarvis-2.0-programme/beauty5-batch23-20261226/
(before/batch23 results + 6 screenshots). CI final judge.

## 全按键怪清单 (all clickable/buttons, 2026-12-26)
Measured on home state: desktop 12 visible buttons, heights
32/40/44/50/52 five tiers, radius 12/0/99, font 11-18 six
tiers; mobile 11 buttons, heights 40/44/45/50.
Fixed this batch: three pops shell/item/placement (above).
Registered, not yet fixed (next beauty batches, in order):
1. Top bar keys h40 (全部空间/全局搜索/收起员工列表/＋) vs
   foot keys h44 vs send/composer 44-52: height tiers.
2. 连接本机后端 h32, smallest key on home, no radius tier.
3. Notify close × h32 desktop vs h44 mobile.
4. Icon styles mixed: mascot image / bell line / grid line /
   emoji in places; stroke widths differ.
5. Radius tiers 0/12/16/24/99 across cards/pops/keys/chips.
6. Shadow tiers shadow-card/pop/float used inconsistently.
7. Duplicate entries for same action in settings; copy
   repeated in 3-4 places (one-explanation rule unfinished).
8. Empty panels with no next step (unconnected states).
9. Employee cards: department field present/absent by role,
   CEO vs member field mismatch.
10. Hover-only toolbar unreachable on mobile.
11. Legacy naming residue (公司/团队 vs 空间).
12. List height jump empty->full; loading/error/success
    feedback forms differ per window; delete/undo and
    confirm copy differ; zh/en mixed residue; number/date/
    money formats differ; empty-state copy differs.
13. Create-employee window field order/jump on identity
    switch; org chart card/line/empty-slot mismatch;
    connect-model status marks small, skip hard to find;
    settings search hit定位不准; calendar style older than
    shell; skills/tools/apps windows look alike, entries
    split; approval status colour weak; mobile dialogs
    wide, close keys small in places.
