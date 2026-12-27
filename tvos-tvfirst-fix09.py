from pathlib import Path
import plistlib
root=Path("source")
def edit(name,old,new):
 p=root/name;s=p.read_text(encoding="utf-8")
 assert s.count(old)==1,(name,old[:80],s.count(old))
 p.write_text(s.replace(old,new),encoding="utf-8",newline="\n")
m="src/ui/mod.rs"
for src,dst in [("google-tv09.rs","src/ui/google_tv.rs"),("tv-navigation09.rs","src/ui/tv_navigation.rs"),("google-protocol09.rs","src/ui/google_protocol.rs")]:
 text=Path(src).read_text(encoding="utf-8-sig").replace("icon::GEAR","icon::SETTINGS")
 (root/dst).write_text(text,encoding="utf-8",newline="\n")
edit(m,"mod account;\n","mod account;\n#[cfg(target_os = \"tvos\")]\nmod google_tv;\n#[cfg(target_os = \"tvos\")]\nmod google_protocol;\n#[cfg(target_os = \"tvos\")]\nmod tv_navigation;\n")
edit(m,'''            if raw.safe_area_insets.is_none() {
                if let Some(rect) = raw.screen_rect {
                let (x, y) = crate::tvos_layout::safe_padding(rect.width(), rect.height());
                raw.safe_area_insets = Some(egui::SafeAreaInsets(egui::epaint::MarginF32 { left: x, right: x, top: y, bottom: y }));
                }
            }''','''            // The content layer is full-bleed. TV control padding is applied by the dedicated layout.
            raw.safe_area_insets = Some(egui::SafeAreaInsets(egui::epaint::MarginF32 { left: 0.0, right: 0.0, top: 0.0, bottom: 0.0 }));''')
edit(m,'''        if !self.fullscreen && !covered {
            use crate::preset::SidebarStyle;''','''        #[cfg(target_os = "tvos")]
        if !self.fullscreen && !covered {
            tv_navigation::page(self, ui, now);
        }
        #[cfg(not(target_os = "tvos"))]
        if !self.fullscreen && !covered {
            use crate::preset::SidebarStyle;''')
edit(m,'''        self.draw_dialog(&ctx);
        recap::overlays''','''        self.draw_dialog(&ctx);
        #[cfg(target_os = "tvos")]
        {
            tv_navigation::draw(self, &ctx);
            google_tv::draw(self, &ctx);
        }
        recap::overlays''')
# No types inferred through desktop-only assignments on tvOS.
edit(m,"let mut floating_slot = None;","let mut floating_slot: Option<egui::Rect> = None;")
edit(m,"let mut queue_foot = None;","let mut queue_foot: Option<egui::Rect> = None;")
edit(m,"let mut side_foot = None;","let mut side_foot: Option<egui::Rect> = None;")
# Full width bar keeps controls comfortably inset; no dark safe-area stripe.
edit(m,".inner_margin(egui::Margin { left: 12, right: 12, top: 0, bottom: 8 });",".inner_margin(egui::Margin { left: 32, right: 32, top: 0, bottom: 12 });")
# No global oversized white rectangle, use a subtle highlight on the exact visible control.
edit(m,'''                        painter.rect_stroke(r, 7.0, egui::Stroke::new(1.5, Color32::WHITE), egui::StrokeKind::Outside);''','''                        painter.rect_filled(visible, 7.0, Color32::from_white_alpha(22));
                        painter.rect_stroke(r.shrink(2.0), 7.0, egui::Stroke::new(1.0, Color32::from_white_alpha(160)), egui::StrokeKind::Inside);''')
s="src/ui/shell.rs"
edit(s,"let show_logo = logo_in_bar(tb, is_rail(app), ui.available_width());","let show_logo = !cfg!(target_os = \"tvos\") && logo_in_bar(tb, is_rail(app), ui.available_width());")
edit(s,'''        let back = icon_button(ui, icon::CHEVRON_LEFT, 20.0, crate::tr!("nav-back"), false);
        if back.clicked() {
            app.nav_back(ui.ctx());
        }
        if icon_button(ui, icon::CHEVRON_RIGHT, 20.0, crate::tr!("nav-forward"), false).clicked() {
            app.nav_forward();
        }
        if refresh_button(ui).clicked() {
            app.refresh();
        }''','''        #[cfg(target_os = "tvos")]
        let back = super::tv_navigation::header_button(app, ui);
        #[cfg(not(target_os = "tvos"))]
        let back = {
            let b = icon_button(ui, icon::CHEVRON_LEFT, 20.0, crate::tr!("nav-back"), false);
            if b.clicked() { app.nav_back(ui.ctx()); }
            if icon_button(ui, icon::CHEVRON_RIGHT, 20.0, crate::tr!("nav-forward"), false).clicked() { app.nav_forward(); }
            if refresh_button(ui).clicked() { app.refresh(); }
            b
        };''')
edit(s,'ui.scope_id().with("song-menu"), Sense::click()), crate::tr!("ui-open-now-playing"));','ui.scope_id().with("song-menu"), if cfg!(target_os = "tvos") { Sense::CLICK } else { Sense::click() }), crate::tr!("ui-open-now-playing"));')
edit(s,'with("np-art"), if cfg!(target_os = "tvos") { Sense::CLICK } else { Sense::click() }','with("np-art"), if cfg!(target_os = "tvos") { Sense::click() } else { Sense::click() }')
edit(s,'''        if ar.clicked() {
            app.actions.push(Action::OpenNowPlaying(!np_open));
        }''','''        if cfg!(target_os = "tvos") { widgets::focus_ring(ui, &ar, art, thumb_r); }
        if ar.clicked() {
            app.actions.push(Action::OpenNowPlaying(!np_open));
        }''')
edit(s,'''    if presp.clicked() {
        app.toggle();
    }''','''    if cfg!(target_os = "tvos") { widgets::focus_ring(ui, &presp, pr, 23.0); }
    if presp.clicked() {
        app.toggle();
    }''')
w="src/ui/widgets.rs"
edit(w,'''            ui.painter().rect_stroke(rect.expand(1.5), radius.min(9.0), egui::Stroke::new(1.5, Color32::WHITE), egui::StrokeKind::Outside);''','''            ui.painter().rect_filled(rect, radius, Color32::from_white_alpha(18));
            ui.painter().rect_stroke(rect.shrink(0.75), radius, egui::Stroke::new(1.0, Color32::from_white_alpha(160)), egui::StrokeKind::Inside);''')
a="src/ui/account.rs"
edit(a,'''    pub(super) fn start_sign_in(&self, ctx: &egui::Context) {
        if self.signing_in.swap(true, Ordering::Relaxed)''','''    pub(super) fn start_sign_in(&self, ctx: &egui::Context) {
        #[cfg(target_os = "tvos")]
        { super::google_tv::open(self.backend.data_dir(), ctx); return; }
        #[cfg(not(target_os = "tvos"))]
        if self.signing_in.swap(true, Ordering::Relaxed)''')
# Existing desktop code remains compiled but unreachable on tvOS; wrap to avoid misleading flow.
p=root/a;s0=p.read_text(encoding="utf-8");start=s0.index("        #[cfg(not(target_os = \"tvos\"))]\n        if self.signing_in.swap")
end=s0.index("\n    }\n}",start)
s0=s0[:start]+s0[start:end].replace('#[cfg(not(target_os = "tvos"))]\n        if','#[cfg(not(target_os = "tvos"))]\n        {\n        if',1)+"\n        }"+s0[end:];p.write_text(s0,encoding="utf-8",newline="\n")
# Replace menu key's inert default with menu navigation, preserve close Now Playing first.
edit("src/ui/actions.rs",'''            } else {
                self.np_open = false;
            }
        }
        if vol_up || vol_down''','''            } else if cfg!(target_os = "tvos") && !self.np_open {
                #[cfg(target_os = "tvos")]
                super::tv_navigation::show_menu(ctx);
            } else {
                self.np_open = false;
            }
        }
        if vol_up || vol_down''')
# Important: the TV native bridge loads only local artwork. Existing desktop path sent an http URL.
edit("src/ui/playback.rs",'let by_url = matches!(crate::proxy::active(), crate::proxy::Setting::System) && !crate::proxy::dns_active();','let by_url = !cfg!(target_os = "tvos") && matches!(crate::proxy::active(), crate::proxy::Setting::System) && !crate::proxy::dns_active();')
edit(m,'media_controls: get("media_controls").is_none_or(|v| v == "1"),','media_controls: cfg!(target_os = "tvos") || get("media_controls").is_none_or(|v| v == "1"),')
edit("tvos/native-media.m",'''        if (length>0) metadata[MPMediaItemPropertyPlaybackDuration]=@(length);''','''        if (length>0) metadata[MPMediaItemPropertyPlaybackDuration]=@(length);
        metadata[MPNowPlayingInfoPropertyMediaType]=@(MPNowPlayingInfoMediaTypeAudio);
        metadata[MPNowPlayingInfoPropertyIsLiveStream]=@(length<=0);''')
edit("tvos/native-media.m",'''        if (playing && !audioActive) {''','''        if (playing && (![AVAudioSession.sharedInstance.category isEqualToString:AVAudioSessionCategoryPlayback] || !audioActive)) {
            [AVAudioSession.sharedInstance setCategory:AVAudioSessionCategoryPlayback error:NULL];''')
# Menu and auth: no raw-cookie option on tvOS (official flow only).
p=root/"src/ui/pages.rs";ss=p.read_text(encoding="utf-8")
a0=ss.index("            divider(ui);\n            setting_row(ui, tr!(\"settings-sign-in-with-cookies\")")
b0=ss.index("\n        }\n    });\n    if busy",a0)
ss=ss[:a0]+"            #[cfg(not(target_os = \"tvos\"))]\n            {\n"+ss[a0:b0]+"\n            }"+ss[b0:];p.write_text(ss,encoding="utf-8",newline="\n")
p=root/"tvos/Info.plist";v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="6";v["CFBundleVersion"]="7";p.write_bytes(plistlib.dumps(v,sort_keys=False))
print("TV-first navigation, official read-only Google access and Now Playing metadata applied, build7")

