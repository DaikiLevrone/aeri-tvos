from pathlib import Path
import sys
root=Path("source")
def edit(name, old, new):
    p=root/name
    s=p.read_text(encoding="utf-8")
    if s.count(old)!=1: raise RuntimeError(f"{name}: expected one anchor, got {s.count(old)}")
    p.write_text(s.replace(old,new), encoding="utf-8", newline="\n")
# Remote buttons enter the original egui spatial focus system. No virtual mouse.
view="vendor/winit/src/platform_impl/ios/view.rs"
edit(view,'#[cfg(target_os = "tvos")]\nuse super::tv_remote::{self, Direction};\n','')
edit(view,'    #[cfg(target_os = "tvos")]\n    remote_cursor: Cell<Option<(f64, f64)>>,\n','')
edit(view,'            #[cfg(target_os = "tvos")]\n            remote_cursor: Cell::new(None),\n','')
p=root/view
s=p.read_text(encoding="utf-8")
a=s.index("        let bounds = self.bounds();",s.index("fn handle_remote_presses"))
b=s.index("                _ => None,\n            };",s.index("            let key = match kind {",a))+len("                _ => None,\n            };")
s=s[:a]+'''        for press in presses {
            let kind = unsafe { press.r#type() };
            let key = match kind {
                UIPressType::UpArrow => Some((NamedKey::ArrowUp, KeyCode::ArrowUp)),
                UIPressType::DownArrow => Some((NamedKey::ArrowDown, KeyCode::ArrowDown)),
                UIPressType::LeftArrow => Some((NamedKey::ArrowLeft, KeyCode::ArrowLeft)),
                UIPressType::RightArrow => Some((NamedKey::ArrowRight, KeyCode::ArrowRight)),
                UIPressType::Select => Some((NamedKey::Enter, KeyCode::Enter)),
                UIPressType::Menu => Some((NamedKey::Escape, KeyCode::Escape)),
                // A dedicated key keeps play/pause separate from activating the focused widget.
                UIPressType::PlayPause => Some((NamedKey::F8, KeyCode::F8)),
                _ => None,
            };'''+s[b:]
p.write_text(s,encoding="utf-8",newline="\n")
edit("vendor/winit/src/platform_impl/ios/mod.rs",'#[cfg(target_os = "tvos")]\nmod tv_remote;\n','')
# Keep the original desktop player bar; make it persistent and docked on tvOS.
m="src/ui/mod.rs"
edit(m,'''        #[cfg(target_os = "tvos")]
        if let Some(pos) = ctx.input(|i| i.pointer.hover_pos()) {
            ctx.layer_painter(egui::LayerId::new(egui::Order::Foreground, egui::Id::new("tvos-remote-cursor")))
                .circle_stroke(pos, 9.0, egui::Stroke::new(2.0, egui::Color32::WHITE));
        }''','''        #[cfg(target_os = "tvos")]
        {
            // The television is already fullscreen. Never enter desktop's window-only Now Playing mode.
            self.fullscreen = false;
            if ctx.memory(|m| m.focused().is_none()) &&
                ctx.input(|i| [egui::Key::ArrowUp, egui::Key::ArrowDown, egui::Key::ArrowLeft, egui::Key::ArrowRight].iter().any(|&k| i.key_pressed(k))) {
                ctx.memory_mut(|m| m.move_focus(egui::output::FocusDirection::Next));
            }
            if ctx.input(|i| [egui::Key::ArrowUp, egui::Key::ArrowDown, egui::Key::ArrowLeft, egui::Key::ArrowRight].iter().any(|&k| i.key_pressed(k))) {
                ctx.request_repaint();
            }
        }''' .replace("egui::output::FocusDirection","egui::FocusDirection"))
edit(m,'''        let layout = self.mini.layout(&ctx);''','''        #[cfg(not(target_os = "tvos"))]
        let layout = self.mini.layout(&ctx);
        #[cfg(target_os = "tvos")]
        let layout = mini::Layout::Full;''')
edit(m,'''        let beside_bar = app_style.sidebar_full_height && look.chrome.player_bar == crate::preset::PlayerBar::Floating && !self.fullscreen && !covered;''','''        let beside_bar = !cfg!(target_os = "tvos") && app_style.sidebar_full_height && look.chrome.player_bar == crate::preset::PlayerBar::Floating && !self.fullscreen && !covered;''')
edit(m,'''        if !self.fullscreen && !beside_bar {
            let pages = theme::set_mode(&ctx, bar_light);''','''        #[cfg(target_os = "tvos")]
        {
            let pages = theme::set_mode(&ctx, bar_light);
            let fill = shell::bar_fill(shell::flat_bar_color(self), look, 1.0);
            let bar_frame = egui::Frame::new()
                .fill(fill)
                .stroke(egui::Stroke::new(1.0, theme::glass(0.20)))
                .inner_margin(egui::Margin { left: 12, right: 12, top: 0, bottom: 12 });
            egui::Panel::bottom("player").resizable(false)
                .exact_size(self.bar_height())
                .frame(if over_np.is_some() { egui::Frame::new() } else { bar_frame })
                .show_separator_line(false)
                .show(ui, |ui| {
                    if bar_light != light {
                        ui.style_mut().visuals = ctx.global_style().visuals.clone();
                    }
                    if let Some(layer) = over_np {
                        let r = ui.max_rect();
                        let mut bar = ui.new_child(egui::UiBuilder::new().layer_id(layer).max_rect(r));
                        bar.painter().add(bar_frame.paint(r));
                        bar_layer_state(&ctx, layer, r);
                        shell::player_bar(self, &mut bar, now);
                    } else {
                        shell::player_bar(self, ui, now);
                    }
                });
            theme::set_mode(&ctx, pages);
        }
        #[cfg(not(target_os = "tvos"))]
        if !self.fullscreen && !beside_bar {
            let pages = theme::set_mode(&ctx, bar_light);''')
edit(m,'''        let c = &self.look().chrome;
        if c.player_bar == crate::preset::PlayerBar::Floating { c.bar_height + c.bar_margin[1] } else { c.bar_height }
    }''','''        let c = &self.look().chrome;
        if cfg!(target_os = "tvos") {
            return c.bar_height.max(84.0) + 12.0;
        }
        if c.player_bar == crate::preset::PlayerBar::Floating { c.bar_height + c.bar_margin[1] } else { c.bar_height }
    }''')
# Paint a strong, rectangular TV focus indicator even when a theme has no custom ring.
edit(m,'''        // Last, so it wins over whatever pointer a hover asked for.
        pointer_hide::after_frame(&ctx, self.fullscreen, self.autoscroll.active(), now);''','''        // On tvOS highlight the actual focused control, never draw a pointer.
        #[cfg(target_os = "tvos")]
        if let Some(id) = ctx.memory(|m| m.focused()) {
            if let Some(response) = ctx.read_response(id) {
                if response.enabled() {
                    if response.gained_focus() { response.scroll_to_me(None); }
                    let r = response.interact_rect.intersect(ctx.content_rect()).shrink(1.0);
                    if r.is_finite() && r.is_positive() {
                        let painter = ctx.layer_painter(egui::LayerId::new(egui::Order::Foreground, egui::Id::new("tvos-focus-outline")));
                        painter.rect_stroke(r, 8.0, egui::Stroke::new(5.0, Color32::BLACK), egui::StrokeKind::Inside);
                        painter.rect_stroke(r, 8.0, egui::Stroke::new(3.0, Color32::WHITE), egui::StrokeKind::Inside);
                    }
                }
            }
        }
        #[cfg(not(target_os = "tvos"))]
        pointer_hide::after_frame(&ctx, self.fullscreen, self.autoscroll.active(), now);''')
# TV navigation starts on the active sidebar page.
edit("src/ui/shell.rs",'''        let mut resp = named(resp, label).on_hover_cursor(egui::CursorIcon::PointingHand);
        // A label too long''','''        let mut resp = named(resp, label).on_hover_cursor(egui::CursorIcon::PointingHand);
        #[cfg(target_os = "tvos")]
        if selected && ui.ctx().memory(|m| m.focused().is_none() && m.top_modal_layer().is_none()) {
            resp.request_focus();
        }
        // A label too long''')
# Arrow keys navigate instead of triggering global seek; dedicated Play/Pause works despite focus.
edit("src/ui/actions.rs",'''                k(egui::Key::Space),''','''                if cfg!(target_os = "tvos") {
                    i.events.iter().any(|e| matches!(e, egui::Event::Key { key: egui::Key::F8, pressed: true, repeat: false, .. }))
                } else { k(egui::Key::Space) },''')
edit("src/ui/actions.rs",'''        if !typing && !covered {
            let seeks: Vec<(bool, bool)>''','''        if !cfg!(target_os = "tvos") && !typing && !covered {
            let seeks: Vec<(bool, bool)>''')
# Touch surface: only swipe gestures become direction keys, no mouse/cursor movement.
edit(m,'''        self.zoom = ctx.zoom_factor();
        dev::dev_script(ctx, raw);''','''        self.zoom = ctx.zoom_factor();
        #[cfg(target_os = "tvos")]
        {
            let anchor = egui::Id::new("tvos-swipe-anchor");
            let last_arrow = egui::Id::new("tvos-last-direction");
            let now = raw.time.unwrap_or(0.0);
            let direct = raw.events.iter().any(|e| matches!(e, egui::Event::Key { key: egui::Key::ArrowUp | egui::Key::ArrowDown | egui::Key::ArrowLeft | egui::Key::ArrowRight, pressed: true, .. }));
            if direct { ctx.data_mut(|d| d.insert_temp(last_arrow, now)); }
            let mut start = ctx.data(|d| d.get_temp::<egui::Pos2>(anchor));
            let mut gesture = None;
            for e in &raw.events {
                if let egui::Event::Touch { phase, pos, .. } = e {
                    match phase {
                        egui::TouchPhase::Start => start = Some(*pos),
                        egui::TouchPhase::End => {
                            if let Some(p) = start.take() {
                                gesture = crate::tvos_layout::swipe_direction(pos.x - p.x, pos.y - p.y);
                            }
                        }
                        egui::TouchPhase::Cancel => start = None,
                        _ => {}
                    }
                }
            }
            ctx.data_mut(|d| { if let Some(p) = start { d.insert_temp(anchor, p); } else { d.remove::<egui::Pos2>(anchor); } });
            raw.events.retain(|e| !matches!(e, egui::Event::PointerMoved(_) | egui::Event::PointerButton { .. } | egui::Event::Touch { .. }));
            let recent = ctx.data(|d| d.get_temp::<f64>(last_arrow)).is_some_and(|t| now - t < 0.2);
            if !direct && !recent {
                use crate::tvos_layout::Direction::*;
                let key = match gesture { 
                    Some(Up) => Some(egui::Key::ArrowUp), Some(Down) => Some(egui::Key::ArrowDown),
                    Some(Left) => Some(egui::Key::ArrowLeft), Some(Right) => Some(egui::Key::ArrowRight), None => None,
                };
                if let Some(key) = key {
                    for pressed in [true, false] {
                        raw.events.push(egui::Event::Key { key, physical_key: Some(key), pressed, repeat: false, modifiers: egui::Modifiers::NONE });
                    }
                }
            }
        }
        dev::dev_script(ctx, raw);''')
p=root/"src/tvos_layout.rs"
s=p.read_text(encoding="utf-8")
s+='''

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Direction { Up, Down, Left, Right }
pub fn swipe_direction(dx: f32, dy: f32) -> Option<Direction> {
    if !dx.is_finite() || !dy.is_finite() || dx.abs().max(dy.abs()) < 36.0 { return None; }
    Some(if dx.abs() >= dy.abs() {
        if dx > 0.0 { Direction::Right } else { Direction::Left }
    } else if dy > 0.0 { Direction::Down } else { Direction::Up })
}
'''
p.write_text(s,encoding="utf-8",newline="\n")
(root/"tvos/tests/remote.rs").write_text('''#[path = "../../src/tvos_layout.rs"]
mod tvos_layout;
use tvos_layout::{Direction, swipe_direction};
#[test] fn direction_is_cardinal() {
    assert_eq!(swipe_direction(80.0, 10.0), Some(Direction::Right));
    assert_eq!(swipe_direction(-80.0, 10.0), Some(Direction::Left));
    assert_eq!(swipe_direction(10.0, -80.0), Some(Direction::Up));
    assert_eq!(swipe_direction(10.0, 80.0), Some(Direction::Down));
}
#[test] fn taps_and_invalid_coordinates_are_not_navigation() {
    assert_eq!(swipe_direction(12.0, 5.0), None);
    assert_eq!(swipe_direction(f32::NAN, 80.0), None);
}
#[test] fn diagonal_chooses_dominant_axis() {
    assert_eq!(swipe_direction(42.0, 90.0), Some(Direction::Down));
    assert_eq!(swipe_direction(-90.0, -42.0), Some(Direction::Left));
}
''',encoding="utf-8",newline="\n")
# Preserve installed bundle identity; bump monotonically.
p=root/"tvos/Info.plist"
s=p.read_text(encoding="utf-8")
import re
s,n=re.subn(r"(<key>CFBundleVersion</key>\s*<string>)\d+(</string>)",r"\g<1>3\2",s)
assert n==1
p.write_text(s,encoding="utf-8",newline="\n")
print("tvOS directional navigation, dedicated playback key, persistent player bar, focus visuals and swipe tests applied")

edit("src/ui/actions.rs",'''    pub(super) fn set_fullscreen(&mut self, ctx: &egui::Context, on: bool) {
        self.fullscreen = on;''','''    pub(super) fn set_fullscreen(&mut self, ctx: &egui::Context, on: bool) {
        if cfg!(target_os = "tvos") { self.fullscreen = false; return; }
        self.fullscreen = on;''')
edit("src/ui/actions.rs",'''    pub(super) fn set_mini(&mut self, ctx: &egui::Context, on: bool, now: f64) {
        if on == self.mini.active() {''','''    pub(super) fn set_mini(&mut self, ctx: &egui::Context, on: bool, now: f64) {
        if cfg!(target_os = "tvos") { return; }
        if on == self.mini.active() {''')
edit("src/ui/shell.rs",'''    if fold < 2 && right_btn(ui, icon::PICTURE_IN_PICTURE, crate::tr!("ui-mini-shortcut"), false).clicked() {''','''    if !cfg!(target_os = "tvos") && fold < 2 && right_btn(ui, icon::PICTURE_IN_PICTURE, crate::tr!("ui-mini-shortcut"), false).clicked() {''')
