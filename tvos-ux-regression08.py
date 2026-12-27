from pathlib import Path
root=Path("source")
m=(root/"src/ui/mod.rs").read_text(encoding="utf-8")
s=(root/"src/ui/shell.rs").read_text(encoding="utf-8")
n=(root/"src/ui/nowplaying.rs").read_text(encoding="utf-8")
l=(root/"src/tvos_layout.rs").read_text(encoding="utf-8")
checks={
 "gesture must not reset anchor and issue repeated moves": 'start = Some(*pos);\n                                }' not in m and "tvos-swipe-consumed" in m,
 "touch jitter rejected": "SWIPE_MIN" in l,
 "no wide progress focus": 'ui.scope_id().with("progress"), if cfg!(target_os = "tvos")' in s,
 "no phantom seek lip": 'let lip_resp = (!cfg!(target_os = "tvos")' in s,
 "clip to actual interactive geometry": "response.interact_rect" in m and "visible.size().max" not in m,
 "overlay position not clamped": ".fixed_pos(sheet.min)\n        .constrain(false)" in n,
 "no outline around entire bar": ".stroke(egui::Stroke::new(1.0, theme::glass(0.20)))" not in m,
 "no custom override of native safe area": "raw.safe_area_insets.is_none()" in m,
}
for k,v in checks.items(): print(("PASS" if v else "FAIL")+": "+k)
assert all(checks.values()), "TV UX regressions"
