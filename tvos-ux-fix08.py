from pathlib import Path
import plistlib
root=Path("source")
def edit(name,old,new):
 p=root/name;s=p.read_text(encoding="utf-8")
 assert s.count(old)==1,(name,old[:70],s.count(old))
 p.write_text(s.replace(old,new),encoding="utf-8",newline="\n")
m="src/ui/mod.rs"
l="src/tvos_layout.rs"
edit(l,'pub fn swipe_direction(dx: f32, dy: f32) -> Option<Direction> {\n    if !dx.is_finite() || !dy.is_finite() || dx.abs().max(dy.abs()) < 22.0 { return None; }','''const SWIPE_MIN: f32 = 48.0;
pub fn swipe_direction(dx: f32, dy: f32) -> Option<Direction> {
    let major = dx.abs().max(dy.abs());
    let minor = dx.abs().min(dy.abs());
    if !dx.is_finite() || !dy.is_finite() || major < SWIPE_MIN || major < 1.3 * minor { return None; }''')
# One step per deliberate touch; hardware button wins. Prevent touchpad and native press from double stepping.
p=root/m;s=p.read_text(encoding="utf-8")
a=s.index('            let anchor = egui::Id::new("tvos-swipe-anchor");')
b=s.index('        }\n        dev::dev_script(ctx, raw);',a)
s=s[:a]+'''            let anchor = egui::Id::new("tvos-swipe-anchor");
            let consumed_id = egui::Id::new("tvos-swipe-consumed");
            let last_arrow = egui::Id::new("tvos-last-direction");
            let now = raw.time.unwrap_or(0.0);
            let mut last = ctx.data(|d| d.get_temp::<f64>(last_arrow)).unwrap_or(-1000.0);
            let mut direct = false;
            raw.events.retain(|e| {
                if let egui::Event::Key { key: egui::Key::ArrowUp | egui::Key::ArrowDown | egui::Key::ArrowLeft | egui::Key::ArrowRight, pressed: true, .. } = e {
                    if direct || now - last < 0.15 { return false; }
                    direct = true;
                    last = now;
                }
                true
            });
            let mut start = ctx.data(|d| d.get_temp::<egui::Pos2>(anchor));
            let mut consumed = ctx.data(|d| d.get_temp::<bool>(consumed_id)).unwrap_or(false);
            let mut gesture = None;
            for e in &raw.events {
                if let egui::Event::Touch { phase, pos, .. } = e {
                    match phase {
                        egui::TouchPhase::Start => { start = Some(*pos); consumed = direct; }
                        egui::TouchPhase::Move | egui::TouchPhase::End => {
                            if direct { consumed = true; }
                            if !consumed {
                                if let Some(p) = start {
                                    if let Some(dir) = crate::tvos_layout::swipe_direction(pos.x - p.x, pos.y - p.y) {
                                        gesture = Some(dir);
                                        consumed = true;
                                    }
                                }
                            }
                            if *phase == egui::TouchPhase::End { start = None; consumed = false; }
                        }
                        egui::TouchPhase::Cancel => { start = None; consumed = false; }
                    }
                }
            }
            raw.events.retain(|e| !matches!(e, egui::Event::PointerMoved(_) | egui::Event::PointerButton { .. } | egui::Event::Touch { .. } | egui::Event::MouseWheel { .. }));
            if !direct && now - last >= 0.20 {
                use crate::tvos_layout::Direction::*;
                let key = match gesture {
                    Some(Up) => Some(egui::Key::ArrowUp), Some(Down) => Some(egui::Key::ArrowDown),
                    Some(Left) => Some(egui::Key::ArrowLeft), Some(Right) => Some(egui::Key::ArrowRight), None => None,
                };
                if let Some(key) = key {
                    last = now;
                    for pressed in [true, false] {
                        raw.events.push(egui::Event::Key { key, physical_key: Some(key), pressed, repeat: false, modifiers: egui::Modifiers::NONE });
                    }
                }
            }
            ctx.data_mut(|d| {
                d.insert_temp(last_arrow, last);
                d.insert_temp(consumed_id, consumed);
                if let Some(p) = start { d.insert_temp(anchor, p); } else { d.remove::<egui::Pos2>(anchor); }
            });
'''+s[b:]
p.write_text(s,encoding="utf-8",newline="\n")
edit(m,'            if let Some(rect) = raw.screen_rect {','            if raw.safe_area_insets.is_none() {\n                if let Some(rect) = raw.screen_rect {')
edit(m,'raw.safe_area_insets = Some(egui::SafeAreaInsets(egui::epaint::MarginF32 { left: x, right: x, top: y, bottom: y }));\n            }','raw.safe_area_insets = Some(egui::SafeAreaInsets(egui::epaint::MarginF32 { left: x, right: x, top: y, bottom: y }));\n                }\n            }')
edit(m,'        let ctx = ui.ctx().clone();\n        #[cfg(target_os = "tvos")]\n        {\n            let rect = ctx.viewport_rect();','        let ctx = ui.ctx().clone();\n        #[cfg(target_os = "tvos")]\n        ctx.data_mut(|d| d.remove::<egui::Id>(egui::Id::new("tvos-painted-focus")));\n        #[cfg(target_os = "tvos")]\n        {\n            let rect = ctx.viewport_rect();')
# Use actual painted control geometry from its own widget where available; fallback uses clipped interactive area.
edit(m,'''                if response.enabled() {
                    if response.gained_focus() { response.scroll_to_me(None); }
                    let global = ctx.layer_transform_to_global(response.layer_id).map_or(response.rect, |t| t * response.rect);
                    let visible = global.intersect(ctx.content_rect());
                    if visible.is_finite() && visible.is_positive() {
                        // The glyphs remain unpainted; expand to a comfortable remote target.
                        let size = visible.size().max(egui::vec2(34.0, 30.0));
                        let r = egui::Rect::from_center_size(visible.center(), size).expand(3.5).intersect(ctx.viewport_rect().shrink(3.0));
                        let painter = ctx.layer_painter(egui::LayerId::new(egui::Order::Foreground, egui::Id::new("tvos-focus-outline")));
                        painter.rect_stroke(r, 9.0, egui::Stroke::new(2.0, Color32::WHITE), egui::StrokeKind::Outside);
                    }
                }''','''                if response.enabled() && response.visible() && response.sense.is_focusable() {
                    if response.gained_focus() { response.scroll_to_me(None); }
                    let painted = ctx.data(|d| d.get_temp::<egui::Id>(egui::Id::new("tvos-painted-focus"))) == Some(id);
                    let hit = response.interact_rect.intersect(response.rect);
                    let global = ctx.layer_transform_to_global(response.layer_id).map_or(hit, |t| t * hit);
                    let visible = global.intersect(ctx.content_rect());
                    if !painted && visible.is_finite() && visible.is_positive() && visible.width() < ctx.content_rect().width() * 0.65 && visible.height() > 14.0 {
                        let r = visible.expand(2.0).intersect(ctx.viewport_rect().shrink(2.0));
                        let painter = ctx.layer_painter(egui::LayerId::new(egui::Order::Foreground, egui::Id::new("tvos-focus-outline")));
                        painter.rect_stroke(r, 7.0, egui::Stroke::new(1.5, Color32::WHITE), egui::StrokeKind::Outside);
                    }
                }''')
# Render focus using each control's actual local rect, not a previous-pass generic rectangle.
w="src/ui/widgets.rs"
edit(w,'''    if cfg!(target_os = "tvos") { return; }
    let Some(f) = crate::preset::active().app.controls.focus.as_ref() else { return };''','''    if cfg!(target_os = "tvos") {
        if resp.has_focus() && resp.enabled() && resp.visible() && rect.is_positive() && rect.is_finite() {
            ui.painter().rect_stroke(rect.expand(1.5), radius.min(9.0), egui::Stroke::new(1.5, Color32::WHITE), egui::StrokeKind::Outside);
            ui.ctx().data_mut(|d| d.insert_temp(egui::Id::new("tvos-painted-focus"), resp.id));
        }
        return;
    }
    let Some(f) = crate::preset::active().app.controls.focus.as_ref() else { return };''')
edit(w,'''    if response.hovered() || egui::Popup::is_id_open(ui.ctx(), egui::Popup::default_response_id(&response)) {''','''    if cfg!(target_os = "tvos") { focus_ring(ui, &response, rect, 7.0); }
    if response.hovered() || egui::Popup::is_id_open(ui.ctx(), egui::Popup::default_response_id(&response)) {''')
s="src/ui/shell.rs"
edit(s,'ui.scope_id().with("progress"), Sense::click_and_drag());','ui.scope_id().with("progress"), if cfg!(target_os = "tvos") { Sense::CLICK | Sense::DRAG } else { Sense::click_and_drag() });')
edit(s,'let always = progress_thumb && app.seek_knob_always','let always = !cfg!(target_os = "tvos") && progress_thumb && app.seek_knob_always')
edit(s,'let lip_resp = (!above && !at_bottom && total > 0.0).then','let lip_resp = (!cfg!(target_os = "tvos") && !above && !at_bottom && total > 0.0).then')
edit(s,'if !chrome.like_on_hover || on_song || ui.data(|d| d.get_temp::<bool>(open_id).unwrap_or(false)) {','if cfg!(target_os = "tvos") || !chrome.like_on_hover || on_song || ui.data(|d| d.get_temp::<bool>(open_id).unwrap_or(false)) {')
edit(m,'                .stroke(egui::Stroke::new(1.0, theme::glass(0.20)))\n                .inner_margin(egui::Margin { left: 12, right: 12, top: 0, bottom: 12 });','                .inner_margin(egui::Margin { left: 12, right: 12, top: 0, bottom: 8 });')
n="src/ui/nowplaying.rs"
edit(n,'        .fixed_pos(sheet.min)\n        // While it','        .fixed_pos(sheet.min)\n        .constrain(false)\n        // While it')
# Same viewport for visible sheet and backdrop; do not offset/scale a second time.
edit(n,'    let bleed = cfg!(target_os = "tvos") && clip.height() >= ctx.content_rect().height() - 2.0;','    let bleed = cfg!(target_os = "tvos") && clip.height() >= ctx.content_rect().height() - 2.0;')
# Keep actual UI colors, not a duplicate outline or desktop app window chrome.
p=root/"tvos/Info.plist"; v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="5";v["CFBundleVersion"]="6";p.write_bytes(plistlib.dumps(v,sort_keys=False))
p=root/"tvos/tests/remote.rs"
p.write_text(p.read_text(encoding="utf-8")+'''\\n#[test] fn touch_jitter_and_ambiguous_diagonal_do_not_move() {
    assert_eq!(swipe_direction(35.0, 0.0), None);
    assert_eq!(swipe_direction(70.0, 68.0), None);
    assert_eq!(swipe_direction(50.0, 12.0), Some(Direction::Right));
}
'''.replace("\\n","\n"),encoding="utf-8",newline="\n")
print("TV UX fix08 applied, build 6")

