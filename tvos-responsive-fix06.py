from pathlib import Path
import re
root=Path("source")
def edit(path,old,new):
    p=root/path
    s=p.read_text(encoding="utf-8")
    assert s.count(old)==1,(path,old[:100],s.count(old))
    p.write_text(s.replace(old,new),encoding="utf-8",newline="\n")
window="vendor/winit/src/platform_impl/ios/window.rs"
edit(window,"pub fn inner_size(&self) -> PhysicalSize<u32> {","pub fn inner_size(&self) -> PhysicalSize<u32> {\n        // The Metal drawable and egui RawInput must use the same full viewport.\n        if cfg!(target_os = \"tvos\") { return self.outer_size(); }")
edit(window,"pub fn inner_position(&self) -> Result<PhysicalPosition<i32>, NotSupportedError> {","pub fn inner_position(&self) -> Result<PhysicalPosition<i32>, NotSupportedError> {\n        if cfg!(target_os = \"tvos\") { return self.outer_position(); }")
# This function is used both after startup fix04 and in the local source.
edit("vendor/winit/src/platform_impl/ios/view.rs","let scale_factor = screen.scale();","let scale_factor = if cfg!(target_os = \"tvos\") { self.contentScaleFactor() } else { screen.scale() };")
layout="src/tvos_layout.rs"
edit(layout,"width / 1280.0).min(height / 720.0","width / 1440.0).min(height / 810.0")
edit(layout,"\n\n\n#[derive(Clone, Copy, Debug, PartialEq, Eq)]","\n\n/// Modest title/action safe margins, in the same points as the egui viewport.\npub fn safe_padding(width: f32, height: f32) -> (f32, f32) {\n    ((width * 0.025).clamp(0.0, 48.0), (height * 0.025).clamp(0.0, 30.0))\n}\n\n#[derive(Clone, Copy, Debug, PartialEq, Eq)]")
# TV-specific layout tests (pure Rust; no paid dependencies).
p=root/"tvos/tests/layout.rs"
p.write_text('''#[path = "../../src/tvos_layout.rs"]
mod tvos_layout;
fn close(a:f32,b:f32) { assert!((a-b).abs()<0.001, "{a} != {b}"); }
#[test] fn tv_1080p() { close(tvos_layout::initial_zoom(1920.,1080.).unwrap(), 4./3.); }
#[test] fn four_k_retina_matches_1080() { close(tvos_layout::initial_zoom(3840./2.,2160./2.).unwrap(), 4./3.); }
#[test] fn small_tv() { close(tvos_layout::initial_zoom(1280.,720.).unwrap(), 8./9.); }
#[test] fn short_viewport() { close(tvos_layout::initial_zoom(1920.,720.).unwrap(), 8./9.); }
#[test] fn invalid_geometry() { assert_eq!(tvos_layout::initial_zoom(0.,1080.),None); assert_eq!(tvos_layout::initial_zoom(f32::NAN,1080.),None); }
#[test] fn safe_player_visible_at_all_sizes() { for (w,h) in [(1440.,810.),(1280.,720.),(1920.,1080.),(3840.,2160.)] {
    let (x,y)=tvos_layout::safe_padding(w,h); assert!(x>0. && y>0.);
    let bottom=h-y; let top=bottom-96.; assert!(top>0. && bottom<h); assert!(w-2.*x>0.);
} }
''',encoding="utf-8",newline="\n")
ui="src/ui/mod.rs"
p=root/ui;s=p.read_text(encoding="utf-8")
start=s.index('            // Eguis rectangles reflect the current zoom')
end=s.index('\n        }\n        #[cfg(target_os = "tvos")]',start)
s=s[:start]+'''            let rect = ctx.viewport_rect();
            let zoom = ctx.zoom_factor();
            if let Some(scale) = crate::tvos_layout::initial_zoom(rect.width() * zoom, rect.height() * zoom) {
                if (scale - zoom).abs() > 0.01 { ctx.set_zoom_factor(scale); }
            }
            let id = egui::Id::new("tvos-geometry-log");
            let geometry = (rect.size(), ctx.content_rect().size(), ctx.pixels_per_point());
            if ctx.data(|d| d.get_temp::<(egui::Vec2, egui::Vec2, f32)>(id)) != Some(geometry) {
                log::info!("tvOS viewport {:?}, content {:?}, pixels_per_point {}", geometry.0, geometry.1, geometry.2);
                ctx.data_mut(|d| d.insert_temp(id, geometry));
            }'''+s[end:]
p.write_text(s,encoding="utf-8",newline="\n")
edit(ui,'if np >= 1.0 {\n            // Not drawn,','if np >= 1.0 && !cfg!(target_os = "tvos") {\n            // Not drawn,')
edit(ui,'let r = response.interact_rect.intersect(ctx.content_rect()).shrink(1.0);','let global = ctx.layer_transform_to_global(response.layer_id).map_or(response.interact_rect, |t| t * response.interact_rect);\n                    let r = global.intersect(ctx.content_rect()).shrink(1.0);')
edit(ui,'let anchor = egui::Id::new("tvos-swipe-anchor");','''// Geometry is full-bleed; only interactive content gets a single safe inset.
            if let Some(rect) = raw.screen_rect {
                let (x, y) = crate::tvos_layout::safe_padding(rect.width(), rect.height());
                raw.safe_area_insets = Some(egui::SafeAreaInsets(egui::epaint::MarginF32 { left: x, right: x, top: y, bottom: y }));
            }
            let anchor = egui::Id::new("tvos-swipe-anchor");''')
edit(ui,'return c.bar_height.max(84.0) + 12.0;','return c.bar_height.max(92.0) + 12.0;')
# Full-bleed painting; safe rectangle still used for all widgets.
shell="src/ui/shell.rs"
edit(shell,'pub fn background(app: &mut App, ui: &mut Ui, screen: Rect, now: f64) {\n    use crate::preset::BgMode;','pub fn background(app: &mut App, ui: &mut Ui, screen: Rect, now: f64) {\n    use crate::preset::BgMode;\n    let screen = if cfg!(target_os = "tvos") { ui.ctx().viewport_rect() } else { screen };')
edit(shell,'let b = &look.background;\n    let painter = ui.painter().clone();','let b = &look.background;\n    let painter = if cfg!(target_os = "tvos") { ui.ctx().layer_painter(ui.layer_id()).with_clip_rect(screen) } else { ui.painter().clone() };')
edit(shell,'fn logo_name(ui: &mut Ui, logo: &crate::preset::TopBarLook, accent: Color32) -> Rect {','fn logo_name(ui: &mut Ui, logo: &crate::preset::TopBarLook, accent: Color32) -> Rect {\n    if cfg!(target_os = "tvos") { return ui.label(egui::RichText::new("Daiki Music").font(theme::bold(18.0)).color(theme::text())).rect; }')
edit(shell,'super::pages::icon_at(ui, crate::appicon::get(crate::appicon::CLASSIC), mark);','''if cfg!(target_os = "tvos") {
            // Monochrome Daiki Music play mark, drawn crisply at every TV scale.
            ui.painter().rect_filled(mark.shrink2(vec2(1.0, 6.0)), 5.0, theme::text());
            super::widgets::play_triangle(ui, mark.center(), 6.5, if theme::light() { Color32::WHITE } else { Color32::BLACK });
        } else {
            super::pages::icon_at(ui, crate::appicon::get(crate::appicon::CLASSIC), mark);
        }''')
edit(shell,'let text_r = if logo.logo_text.is_empty() {','let text_r = if cfg!(target_os = "tvos") { logo_name(ui, &logo, app.accent_color()) } else if logo.logo_text.is_empty() {')
# Avoid selecting an invisible background instead of its transport buttons.
# The existing bar click is useful for opening Now Playing, so keep it focusable.
widgets="src/ui/widgets.rs"
edit(widgets,'let hovered = pointer_on(&base) && (ui.ctx().dragged_id().is_none() || !ui.input(|i| i.pointer.is_decidedly_dragging()));','let hovered = (cfg!(target_os = "tvos") && ui.ctx().memory(|m| m.focused() == Some(base.id.with("play")))) || (pointer_on(&base) && (ui.ctx().dragged_id().is_none() || !ui.input(|i| i.pointer.is_decidedly_dragging())));')
edit(widgets,'let links = if o.album_artists { &[][..] } else { &t.artists[..] };','let links = if o.album_artists || cfg!(target_os = "tvos") { &[][..] } else { &t.artists[..] };')
edit(widgets,'&t.artist_line(), &t.artists, video_id, theme::regular(13.0), dim, room, acts);','&t.artist_line(), if cfg!(target_os = "tvos") { &[][..] } else { &t.artists[..] }, video_id, theme::regular(13.0), dim, room, acts);')
edit(widgets,'ui.interact(ar, resp.id.with("album"), Sense::click())','ui.interact(ar, resp.id.with("album"), if cfg!(target_os = "tvos") { Sense::CLICK } else { Sense::click() })')
edit(widgets,'if !rl.hover_menu || hovered || ui.data(|d| d.get_temp::<bool>(open_id).unwrap_or(false)) {','if cfg!(target_os = "tvos") || !rl.hover_menu || hovered || ui.data(|d| d.get_temp::<bool>(open_id).unwrap_or(false)) {')
edit(widgets,'match o.queue_remove.filter(|_| pointer_on(&base)) {','match o.queue_remove.filter(|_| cfg!(target_os = "tvos") || pointer_on(&base)) {')
# TV focus never moves while cards animate in. Keep all other effects on desktop.
edit("src/ui/arrive.rs","let dy = rise * (1.0 - ease_out_quint(p));","let dy = if cfg!(target_os = \"tvos\") { 0.0 } else { rise * (1.0 - ease_out_quint(p)) };")
# Sheet's catch-all layer must not become a D-pad target.
edit("src/ui/nowplaying.rs","let sheet_id = ui.allocate_rect(shown, Sense::click_and_drag()).id;","let sheet_id = ui.allocate_rect(shown, if cfg!(target_os = \"tvos\") { Sense::CLICK | Sense::DRAG } else { Sense::click_and_drag() }).id;")
# At fully open, paint the sheet under the safe margins too.
edit("src/ui/nowplaying.rs","let ctx = ui.ctx().clone();\n    let painter = ui.painter_at(clip);","let ctx = ui.ctx().clone();\n    let viewport = ctx.viewport_rect();\n    let bleed = cfg!(target_os = \"tvos\") && clip.height() >= ctx.content_rect().height() - 2.0;\n    let rect = if bleed { viewport } else { rect };\n    let painter = if bleed { ctx.layer_painter(ui.layer_id()).with_clip_rect(viewport) } else { ui.painter_at(clip) };")
# Increment version from build3; all existing signing identity retained.
p=root/"tvos/Info.plist"
if not p.exists():
    matches=list(root.rglob("Info.plist"))
    matches=[x for x in matches if "tvos" in str(x) and "CFBundleVersion" in x.read_text(encoding="utf-8",errors="ignore")]
    assert len(matches)==1,matches
    p=matches[0]
s=p.read_text(encoding="utf-8")
s,n=re.subn(r"(<key>CFBundleVersion</key>\s*<string>)3(</string>)",r"\g<1>4\2",s)
assert n==1,(str(p),n)
p.write_text(s,encoding="utf-8",newline="\n")
print("Build 4 responsive/focus/branding patch applied successfully.")

