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


# Build 8: television-native content hierarchy and original album-art motion.
p="src/ui/pages.rs"
edit(p, 'fn home(app: &mut App, ui: &mut Ui, now: f64) {', """#[cfg(target_os = "tvos")]
fn tv_home(app: &mut App, ui: &mut Ui, now: f64) {
    // One focus target per tile; no desktop chips, arrow buttons or shelf menus.
    if app.home.as_ref().is_none_or(|h| app.home_loading && h.shelves.is_empty()) {
        placeholder(app, ui, now, 3, CARD);
        return;
    }
    let rows = Rows::new(app, now);
    let Some(h) = &app.home else { return };
    if h.shelves.is_empty() {
        ui.label(RichText::new(crate::tr!("nav-empty")).color(theme::text_dim()));
    }
    let card_px = ((ui.available_width()-72.0)/4.5).clamp(150.0,260.0);
    for (i,s) in h.shelves.iter().enumerate() {
        if app.hidden_home.iter().any(|t| same_home_section(t,&s.title)){continue;}
        let id = ("tv-home-row",i,&s.title);
        let cards: Vec<Card> = match &s.kind {
            ShelfKind::Cards(cs)=>cs.iter().filter(|c| !matches!(&c.target,Target::Song(t) if !rows.shows(t))).cloned().collect(),
            ShelfKind::Songs{tracks,..}=>tracks.iter().filter(|t| rows.shows(t)).map(|t| Card{
                title:t.title.clone(),subtitle:t.artist_line(),thumbs:t.thumbs.clone(),
                target:Target::Song(t.clone()),round:false,links:Vec::new(),album:None,
            }).collect(),
        };
        if cards.is_empty(){continue;}
        ui.add_space(22.0);
        ui.label(RichText::new(home_label(&s.title)).font(theme::bold(24.0)).color(theme::text()));
        ui.add_space(10.0);
        egui::ScrollArea::horizontal().id_salt(id)
            .scroll_bar_visibility(egui::scroll_area::ScrollBarVisibility::AlwaysHidden)
            .auto_shrink([false,true]).show(ui,|ui|{
                ui.horizontal(|ui|{
                    ui.spacing_mut().item_spacing.x=18.0;
                    for c in &cards {
                        widgets::tv_home_card(ui,c,card_px,&mut app.actions);
                    }
                });
            });
    }
    if h.loading_more.is_some(){widgets::skeleton(ui,now,1,CARD);}
}
fn home(app: &mut App, ui: &mut Ui, now: f64) {
    #[cfg(target_os = "tvos")]
    { tv_home(app,ui,now);return; }""")
edit(p, '    page_title(ui, tr!("nav-library"));\n    ui.add_space(12.0);', """    page_title(ui, tr!("nav-library"));
    #[cfg(target_os = "tvos")]
    if pill(ui,"Mis playlists de Google",Some(icon::LIBRARY),false).clicked() {
        super::google_tv::open(app.backend.data_dir(),ui.ctx());
    }
    ui.add_space(12.0);""")
edit("src/ui/widgets.rs", 'pub fn card_sized(ui: &mut Ui, c: &Card, size: Vec2, wide: bool, liked: bool, pin: Option<Side>, acts: &mut Vec<Action>) {', """#[cfg(target_os = "tvos")]
pub(super) fn tv_home_card(ui:&mut Ui,c:&Card,width:f32,acts:&mut Vec<Action>){
    let (rect,resp)=ui.allocate_exact_size(vec2(width,width+58.0),Sense::click());
    if resp.gained_focus(){resp.scroll_to_me(None);}
    if !ui.is_rect_visible(rect){return;}
    let resp=named(resp,&c.title);
    let img=Rect::from_min_size(rect.min,Vec2::splat(width));
    let radius=if c.round {width*0.5} else {theme::card_radius().min(18.0)};
    match &c.target{
        Target::Album(id)|Target::Playlist(id)=>paint_list_cover(ui,img,&c.thumbs,id,radius,1.0),
        Target::Song(t)=>paint_song_cover_zoomed(ui,img,t,radius,1.0,(width*ui.ctx().pixels_per_point()) as u32),
        Target::Artist(_)=>paint_cover(ui,img,&c.thumbs,radius,1.0),
    }
    focus_ring(ui,&resp,img,radius);
    let fg=theme::text();
    let title=galley_wrapped(ui,&c.title,theme::semibold(17.0),fg,width,1);
    galley_tipped(ui,pos2(rect.left(),img.bottom()+10.0),title,fg,&c.title);
    let dim=theme::text_dim();
    let subtitle=galley_wrapped(ui,&c.subtitle,theme::regular(13.0),dim,width,1);
    galley_tipped(ui,pos2(rect.left(),img.bottom()+32.0),subtitle,dim,&c.subtitle);
    if resp.clicked(){acts.push(Action::Open(c.target.clone()));}
    right_click_menu(&resp).show(|ui|card_menu_contents(ui,c,false,None,acts));
}
pub fn card_sized(ui: &mut Ui, c: &Card, size: Vec2, wide: bool, liked: bool, pin: Option<Side>, acts: &mut Vec<Action>) {""")
edit("src/ui/shell.rs", 'pub fn background_clock(app: &mut App, now: f64) {', """pub(super) fn tv_lyrics_motion(app:&App)->bool {
    cfg!(target_os = "tvos") && app.np_open && app.np_tab==super::NpTab::Lyrics && app.anim_bg
}
pub fn background_clock(app: &mut App, now: f64) {""")
edit("src/ui/shell.rs", 'let animated = matches!(b.mode, BgMode::Kawarp | BgMode::CoverFullbleed) && b.speed > 0.0;', """let tv_motion=tv_lyrics_motion(app);
    let speed=if tv_motion {b.speed.max(0.6)} else {b.speed};
    let animated = tv_motion || (matches!(b.mode, BgMode::Kawarp | BgMode::CoverFullbleed) && speed > 0.0);""")
edit("src/ui/shell.rs", 'app.bg_time += dt * (b.speed * app.bg_speed) as f64 * boost as f64;', 'app.bg_time += dt * (speed * app.bg_speed) as f64 * boost as f64;')
p="src/ui/nowplaying.rs"
edit(p, 'let art = matches!(b.mode, BgMode::Kawarp | BgMode::CoverStatic);', 'let tv_motion=super::shell::tv_lyrics_motion(app);\n    let art = tv_motion || matches!(b.mode, BgMode::Kawarp | BgMode::CoverStatic);')
edit(p, '    let themed = !app.flat_bg;', '    let themed = tv_motion || !app.flat_bg;')
edit(p,'if themed && let (Some(layer), Some(bg)) = (b.layer, app.bg.as_ref()) {','if themed && !tv_motion && let (Some(layer), Some(bg)) = (b.layer, app.bg.as_ref()) {')
edit(p,'if themed && b.mode == BgMode::CoverFullbleed {','if themed && !tv_motion && b.mode == BgMode::CoverFullbleed {')
edit(p,'intensity: if b.mode == BgMode::CoverStatic { 0.0 } else { b.intensity },','intensity: if tv_motion { b.intensity.max(0.65) } else if b.mode == BgMode::CoverStatic { 0.0 } else { b.intensity },')
edit(p,'if themed && b.fullbleed(app.fullscreen) {','if themed && !tv_motion && b.fullbleed(app.fullscreen) {')
edit("src/ui/mod.rs",'pace::repaint_after(ctx, pace::playback_gap(self.high_refresh, still));',"""// tvOS follows the original adaptive pacing: 60 only for lyrics/transition,
            // 30 for moving content, 10 for a still browsing page, idle when paused.
            let tv_full_rate=cfg!(target_os = "tvos") && (np_transition || (playing && shell::tv_lyrics_motion(self)));
            let gap=if tv_full_rate { Duration::from_secs_f64(1.0/60.0) } else { pace::playback_gap(self.high_refresh,still) };
            pace::repaint_after(ctx,gap);""")
p=root/"tvos/Info.plist";v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="7";v["CFBundleVersion"]="8";p.write_bytes(plistlib.dumps(v,sort_keys=False))
print("Build 8: minimal TV Home and adaptive original motion")


# Build8 branding from the supplied PNG, and Apple TV native animated Top Shelf.
import sys,subprocess,hashlib,shutil
from PIL import Image,ImageDraw,ImageFont
logo=Path("daiki-new-logo.png")
assert hashlib.sha256(logo.read_bytes()).hexdigest()=="5501612701ab9224e04ad8c0e0126c8086a2e8d97431e5e8982c3a69111a00c8"
im=Image.open(logo).convert("RGB")
mask=im.convert("L").point(lambda v:0 if v<12 else v)
note=Image.new("RGBA",im.size,(255,255,255,255));note.putalpha(mask);note=note.crop(mask.getbbox())
def mark(w,h):
    n=note.copy(); n.thumbnail((int(w),int(h)),Image.Resampling.LANCZOS);return n
def square_logo():
    n=mark(190,190);a=Image.new("RGBA",(256,256),(0,0,0,0));a.alpha_composite(n,((256-n.width)//2,(256-n.height)//2));return a
square_logo().save(root/"tvos/daiki-music.png")
if sys.platform=="darwin":
    from imageio_ffmpeg import get_ffmpeg_exe
    cat=root/"tvos/Assets.xcassets";brand=cat/"App Icon & Top Shelf Image.brandassets"
    def banner(w,h):
        # Opaque black background, note and Daiki Music title at an ample TV safe margin.
        c=Image.new("RGBA",(w,h),(0,0,0,255))
        n=mark(h*.45,h*.45)
        font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",max(20,int(h*.14)))
        d=ImageDraw.Draw(c);tx="Daiki Music";tw=d.textlength(tx,font=font);gap=int(h*.055)
        x=int((w-n.width-gap-tw)/2);y=int(h*.43)
        c.alpha_composite(n,(x,y-n.height//2))
        d.text((x+n.width+gap,y),tx,font=font,fill=(255,255,255,255),anchor="lm")
        return c.convert("RGB")
    for f in brand.rglob("Logo-*.png"):
        with Image.open(f) as old:w,h=old.size
        c=Image.new("RGBA",(w,h),(0,0,0,0));n=mark(w*.52,h*.68);c.alpha_composite(n,((w-n.width)//2,(h-n.height)//2));c.save(f)
    for f in brand.rglob("Background-*.png"):
        with Image.open(f) as old:w,h=old.size
        Image.new("RGBA",(w,h),(0,0,0,255)).save(f)
    for f in brand.rglob("banner-*.png"):
        with Image.open(f) as old:w,h=old.size
        banner(w,h).save(f)
    out=root/"tvos/compiled-assets";partial=out/"icon-info.plist"
    subprocess.run(["xcrun","actool","--compile",str(out),"--platform","appletvos","--minimum-deployment-target","17.0","--target-device","tv","--app-icon",brand.stem,"--output-partial-info-plist",str(partial),str(cat)],check=True)
    assert (out/"Assets.car").stat().st_size>0
    p=root/"tvos/Info.plist";d=plistlib.loads(p.read_bytes());d.update(plistlib.loads(partial.read_bytes()))
    d["CFBundleURLTypes"]=[{"CFBundleURLName":"app.daiki.aeri.tv.home","CFBundleURLSchemes":["daikimusic"]}]
    p.write_bytes(plistlib.dumps(d,sort_keys=False))
    ext=root/"tvos/DaikiTopShelf.appex";ext.mkdir(exist_ok=True)
    banner(1920,1080).save(ext/"poster.png")
    # Original logo animation; silent, no music or network. 60fps, smooth zoom loop.
    cmd=[get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-y","-i",str(ext/"poster.png"),
         "-vf","scale=3840:2160,zoompan=z='1.015+0.018*(1-cos(2*PI*on/240))':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=240:s=1920x1080:fps=60",
         "-frames:v","240","-an","-c:v","libx264","-preset","fast","-crf","22","-pix_fmt","yuv420p","-movflags","+faststart",str(ext/"preview.mp4")]
    subprocess.run(cmd,check=True)
    assert (ext/"preview.mp4").stat().st_size>10000
    sw=root/"tvos/DaikiTopShelfProvider.swift"
    sw.write_text("""import Foundation
import TVServices
@objc(DaikiTopShelfProvider)
final class DaikiTopShelfProvider: TVTopShelfContentProvider {
    override func loadTopShelfContent(completionHandler: @escaping ((any TVTopShelfContent)?) -> Void) {
        guard let poster = Bundle.main.url(forResource: "poster", withExtension: "png"),
              let preview = Bundle.main.url(forResource: "preview", withExtension: "mp4") else {
            completionHandler(nil); return
        }
        let item = TVTopShelfCarouselItem(identifier: "daiki-music-brand")
        item.title = "Daiki Music"
        item.setImageURL(poster, for: .screenScale1x)
        item.setImageURL(poster, for: .screenScale2x)
        item.cinemagraphURL = preview
        item.previewVideoURL = preview
        if let url = URL(string: "daikimusic://home") {
            item.displayAction = TVTopShelfAction(url: url)
        }
        completionHandler(TVTopShelfCarouselContent(style: .actions, items: [item]))
    }
}
""",encoding="utf-8")
    e={"CFBundleIdentifier":"app.daiki.aeri.tv.topshelf","CFBundleExecutable":"DaikiTopShelf","CFBundleName":"DaikiTopShelf","CFBundleDisplayName":"Daiki Music","CFBundlePackageType":"XPC!","CFBundleVersion":"8","CFBundleShortVersionString":"0.5.1","CFBundleInfoDictionaryVersion":"6.0","MinimumOSVersion":"17.0","CFBundleSupportedPlatforms":["AppleTVOS"],"UIDeviceFamily":[3],"NSExtension":{"NSExtensionPointIdentifier":"com.apple.tv-top-shelf","NSExtensionPrincipalClass":"DaikiTopShelfProvider"}}
    (ext/"Info.plist").write_bytes(plistlib.dumps(e,sort_keys=False))
    sdk=subprocess.check_output(["xcrun","--sdk","appletvos","--show-sdk-path"],text=True).strip()
    subprocess.run(["xcrun","swiftc","-parse-as-library","-application-extension","-target","arm64-apple-tvos17.0","-sdk",sdk,"-framework","Foundation","-framework","TVServices","-Xlinker","-e","-Xlinker","_NSExtensionMain",str(sw),"-o",str(ext/"DaikiTopShelf")],check=True)
    subprocess.run(["xcrun","vtool","-show-build",str(ext/"DaikiTopShelf")],check=True)
    edit("tvos/build-ipa.sh", 'cp LICENSE "$app/LICENSE"', 'cp LICENSE "$app/LICENSE"\nmkdir -p "$app/PlugIns"\ncp -R tvos/DaikiTopShelf.appex "$app/PlugIns/"\ntest -s "$app/PlugIns/DaikiTopShelf.appex/preview.mp4"')
    print("Verified native Top Shelf extension, silent branded animation and layered assets")


# Build 9: deterministic TV focus zones, native audio timing and lyrics controls.
p=root/"src/tvos_layout.rs"
s=p.read_text(encoding="utf-8")
s+="""
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]
pub enum HomeZone { Header, #[default] Cards, Mini }
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct HomeCursor { pub row:usize,pub col:usize,pub zone:HomeZone,pub pending:bool }
impl Default for HomeCursor {fn default()->Self{Self{row:0,col:0,zone:HomeZone::Cards,pending:true}}}
pub fn move_home(mut c:HomeCursor,d:Direction,counts:&[usize])->HomeCursor{
 if counts.is_empty(){c.zone=if d==Direction::Down{HomeZone::Mini}else{HomeZone::Header};c.pending=true;return c}
 c.row=c.row.min(counts.len()-1);c.col=c.col.min(counts[c.row].saturating_sub(1));
 match(c.zone,d){
  (HomeZone::Header,Direction::Down)=>c.zone=HomeZone::Cards,
  (HomeZone::Mini,Direction::Up)=>c.zone=HomeZone::Cards,
  (HomeZone::Cards,Direction::Right)=>c.col=(c.col+1).min(counts[c.row].saturating_sub(1)),
  (HomeZone::Cards,Direction::Left)=>c.col=c.col.saturating_sub(1),
  (HomeZone::Cards,Direction::Up) if c.row==0=>c.zone=HomeZone::Header,
  (HomeZone::Cards,Direction::Up)=>c.row-=1,
  (HomeZone::Cards,Direction::Down) if c.row+1>=counts.len()=>c.zone=HomeZone::Mini,
  (HomeZone::Cards,Direction::Down)=>c.row+=1,
  _=>{}
 }
 c.col=c.col.min(counts[c.row].saturating_sub(1));c.pending=true;c
}
pub fn compensated_latency_ms(estimated:u64,limiter:u64,output:f64,io:f64)->u64{
 if !output.is_finite()||!io.is_finite()||output<0.0||io<=0.0||output>5.0||io>1.0{return estimated}
 let configured=estimated.saturating_sub(limiter+10);
 let buffer=configured.max((io*1000.0).round() as u64);
 buffer+(output*1000.0).round() as u64+limiter
}
#[cfg(test)]
mod tv9_tests{
 use super::*;
 #[test] fn rows_and_mini(){let n=[7,2,4];let mut c=HomeCursor{col:6,..Default::default()};c=move_home(c,Direction::Down,&n);assert_eq!((c.row,c.col),(1,1));c=move_home(c,Direction::Down,&n);assert_eq!((c.row,c.col),(2,1));c=move_home(c,Direction::Down,&n);assert_eq!(c.zone,HomeZone::Mini);c=move_home(c,Direction::Up,&n);assert_eq!((c.zone,c.row,c.col),(HomeZone::Cards,2,1));}
 #[test] fn header_edge(){let mut c=HomeCursor::default();c=move_home(c,Direction::Up,&[5]);assert_eq!(c.zone,HomeZone::Header);c=move_home(c,Direction::Down,&[5]);assert_eq!(c.zone,HomeZone::Cards);}
 #[test] fn native_latency(){assert_eq!(compensated_latency_ms(65,5,0.025,0.01),80);assert_eq!(compensated_latency_ms(65,5,2.0,0.02),2055);assert_eq!(compensated_latency_ms(65,5,f64::NAN,0.01),65);}
}
"""
p.write_text(s,encoding="utf-8")
p="src/ui/pages.rs"
edit(p,'    let card_px = ((ui.available_width()-72.0)/4.5).clamp(150.0,260.0);','    let card_px = ((ui.available_width()-72.0)/4.5).clamp(150.0,260.0);\n    let cursor=super::tv_navigation::home_cursor(ui.ctx());\n    let mut counts=Vec::new();')
edit(p,'        if cards.is_empty(){continue;}\n        ui.add_space(22.0);','        if cards.is_empty(){continue;}\n        let row=counts.len();counts.push(cards.len());\n        let selected=cursor.zone==crate::tvos_layout::HomeZone::Cards&&row==cursor.row;\n        let start=ui.cursor().top();\n        ui.add_space(22.0);')
edit(p,"""        egui::ScrollArea::horizontal().id_salt(id)\n            .scroll_bar_visibility(egui::scroll_area::ScrollBarVisibility::AlwaysHidden)\n            .auto_shrink([false,true]).show(ui,|ui|{\n                ui.horizontal(|ui|{\n                    ui.spacing_mut().item_spacing.x=18.0;\n                    for c in &cards {\n                        widgets::tv_home_card(ui,c,card_px,&mut app.actions);\n                    }\n                });\n            });""","""        let mut strip=egui::ScrollArea::horizontal().id_salt(id)\n            .scroll_bar_visibility(egui::scroll_area::ScrollBarVisibility::AlwaysHidden).auto_shrink([false,true]);\n        if selected&&cursor.pending{\n            let x=cursor.col as f32*(card_px+18.0)-(ui.available_width()-card_px)*0.5;\n            strip=strip.horizontal_scroll_offset(x.max(0.0));\n        }\n        strip.show(ui,|ui|{\n            ui.horizontal(|ui|{\n                ui.spacing_mut().item_spacing.x=18.0;\n                for (col,c) in cards.iter().enumerate(){\n                    widgets::tv_home_card(ui,c,card_px,selected&&col==cursor.col,selected&&cursor.pending&&col==cursor.col,&mut app.actions);\n                }\n            });\n        });\n        if selected&&cursor.pending{\n            ui.scroll_to_rect(Rect::from_min_max(pos2(ui.max_rect().left(),start),pos2(ui.max_rect().right(),ui.cursor().top())),Some(egui::Align::Center));\n            super::tv_navigation::clear_home_pending(ui.ctx());\n        }""")
edit(p,'    if h.loading_more.is_some(){widgets::skeleton(ui,now,1,CARD);}','    super::tv_navigation::home_counts(ui.ctx(),counts);\n    if h.loading_more.is_some(){widgets::skeleton(ui,now,1,CARD);}')
p="src/ui/widgets.rs"
edit(p,'pub(super) fn tv_home_card(ui:&mut Ui,c:&Card,width:f32,acts:&mut Vec<Action>){','pub(super) fn tv_home_card(ui:&mut Ui,c:&Card,width:f32,selected:bool,jump:bool,acts:&mut Vec<Action>){')
edit(p,'    if resp.gained_focus(){resp.scroll_to_me(None);}\n    if !ui.is_rect_visible(rect){return;}','    if jump{resp.request_focus();resp.scroll_to_me(None);}\n    if selected&&super::tv_navigation::take_home_activate(ui.ctx()){acts.push(Action::Open(c.target.clone()));}\n    if !ui.is_rect_visible(rect){return;}')
edit(p,'    focus_ring(ui,&resp,img,radius);','    if matches!(c.target,Target::Song(_)){super::tv_navigation::cover_mark(ui,img);}\n    if selected{ui.painter().rect_stroke(img.shrink(1.0),radius,egui::Stroke::new(2.0,Color32::WHITE),egui::StrokeKind::Inside);ui.ctx().data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),resp.id));}\n    focus_ring(ui,&resp,img,radius);')
p="src/ui/shell.rs"
edit(p,'    if cfg!(target_os = "tvos") { widgets::focus_ring(ui, &presp, pr, 23.0); }','    #[cfg(target_os = "tvos")]\n    super::tv_navigation::focus_mini(ui.ctx(),&presp);\n    if cfg!(target_os = "tvos") { widgets::focus_ring(ui, &presp, pr, 23.0); }')
p="src/ui/mod.rs"
edit(p,'        #[cfg(target_os = "tvos")]\n        {\n            let pages = theme::set_mode(&ctx, bar_light);','        #[cfg(target_os = "tvos")]\n        if !self.settings_open && !(self.np_open && self.np_tab==NpTab::Lyrics) {\n            let pages = theme::set_mode(&ctx, bar_light);')
edit(p,'        pages::settings_sheet(self, &ctx, screen.with_max_y(screen.bottom() - under_bar));','        #[cfg(not(target_os = "tvos"))]\n        pages::settings_sheet(self, &ctx, screen.with_max_y(screen.bottom() - under_bar));\n        #[cfg(target_os = "tvos")]\n        tv_navigation::settings(self,&ctx);')
edit(p,'            let mut direct = false;\n            raw.events.retain','            let held_down=raw.events.iter().any(|e|matches!(e,egui::Event::Key{key:egui::Key::ArrowDown,pressed:true,repeat:true,..}));\n            let mut direct = false;\n            raw.events.retain')
edit(p,'            ctx.data_mut(|d| {\n                d.insert_temp(last_arrow, last);','            tv_navigation::route_remote(self,ctx,raw,held_down);\n            ctx.data_mut(|d| {\n                d.insert_temp(last_arrow, last);')
p="src/ui/nowplaying.rs"
edit(p,'    let content_h = if app.fullscreen { screen.height() } else { screen.height() - app.bar_height() };','    let content_h = if app.fullscreen || (cfg!(target_os = "tvos")&&app.np_tab==NpTab::Lyrics) { screen.height() } else { screen.height() - app.bar_height() };')
edit(p,'fn body(app: &mut App, ui: &mut Ui, now: f64) {',"""#[cfg(target_os = "tvos")]\nfn tv_lyrics_body(app:&mut App,ui:&mut Ui,now:f64){\n    let Some(track)=app.current().cloned() else{return};\n    let area=ui.max_rect().shrink2(vec2(18.0,8.0));\n    let left=area.with_max_x(area.left()+area.width()*0.43);\n    let right=area.with_min_x(left.right()+46.0);\n    let side=(left.width()*0.8).min(area.height()*0.57);\n    let art=Rect::from_center_size(pos2(left.center().x,left.top()+side*0.5+16.0),Vec2::splat(side));\n    widgets::paint_song_cover(ui,art,&track,15.0);\n    super::tv_navigation::cover_mark(ui,art);\n    let title=widgets::galley_wrapped(ui,&track.title,theme::bold(24.0),theme::text(),left.width()-22.0,2);\n    let y=art.bottom()+20.0;\n    ui.painter().galley(pos2(left.center().x-title.size().x*0.5,y),title.clone(),theme::text());\n    let artist=track.artist_line();\n    let ag=widgets::galley_wrapped(ui,&artist,theme::regular(18.0),theme::text_dim(),left.width()-22.0,1);\n    ui.painter().galley(pos2(left.center().x-ag.size().x*0.5,y+title.size().y+5.0),ag,theme::text_dim());\n    let mut controls=ui.new_child(egui::UiBuilder::new().max_rect(Rect::from_min_size(pos2(left.center().x-125.0,(art.bottom()+100.0).min(area.bottom()-65.0)),vec2(250.0,52.0))));\n    super::tv_navigation::playback_controls(app,&mut controls);\n    let mut lyrics=ui.new_child(egui::UiBuilder::new().max_rect(right));\n    lyrics.set_clip_rect(right.intersect(ui.clip_rect()));\n    lyrics_panel(app,&mut lyrics,right,now,false);\n}\nfn body(app: &mut App, ui: &mut Ui, now: f64) {\n    #[cfg(target_os = "tvos")]\n    if app.np_tab==NpTab::Lyrics && app.shown_video().is_none(){tv_lyrics_body(app,ui,now);return;}""")
# Unsynced text has no seek timestamps; enable up/down scroll rather than invent time.
edit(p,'    let pos = app.lyric_clock.tick(pos, playing, now, app.audio.status.speed() as f64);','    let pos = app.lyric_clock.tick(pos.max(0.0), playing, now, app.audio.status.speed() as f64);')
p="src/ui/karaoke.rs"
edit(p,'        let user = f.now < self.user_until;\n\n        // Scroll animations: per line, eased from where it was.',"""        #[cfg(target_os = "tvos")]
        let (tv_selected,tv_seek)=if !f.soft && lines_n>0 && super::tv_navigation::lyric_zone(&ctx)==super::tv_navigation::LyricZone::Lyrics {
            let key=egui::Id::new("daiki-tv-lyrics-selected");
            let cmd=super::tv_navigation::take_lyric_command(&ctx);
            let mut chosen=ctx.data(|d|d.get_temp::<(u64,usize)>(key)).filter(|(k,_)|*k==f.key).map(|(_,i)|i);
            if cmd.resume{chosen=None;self.user_until=0.0;}
            if cmd.step!=0{
                let base=chosen.or_else(||active.last().copied()).unwrap_or(0).min(lines_n-1);
                let step=cmd.step.signum();
                let mut n=base as i32+step;
                while n>=0&&(n as usize)<lines_n&&layout.blocks[n as usize].instrumental{n+=step;}
                chosen=Some(if n<0||n as usize>=lines_n{base}else{n as usize});
            }
            let mut seek=None;
            if cmd.seek{
                if let Some(i)=chosen.filter(|&i|i<lines_n){
                    if let Some(li)=layout.blocks[i].line{seek=Some(f.lyrics.lines[li].start as f64/1000.0);}
                }
                chosen=None;self.user_until=0.0;
            }
            if let Some(i)=chosen.filter(|&i|i<lines_n){
                if cmd.step!=0{
                    self.scroll_top=(layout.blocks[i].top+layout.blocks[i].height*0.5+layout.pad_top-view_h*0.5).clamp(0.0,max_scroll);
                    self.scrolls.clear();self.scroll_set=true;self.coast=0.0;
                }
                self.user_until=f.now+30.0;
                ctx.data_mut(|d|d.insert_temp(key,(f.key,i)));
            }else{ctx.data_mut(|d|d.remove::<(u64,usize)>(key));}
            super::tv_navigation::tvar_manual(&ctx,chosen.is_some());
            (chosen,seek)
        }else{(None,None)};
        let user = f.now < self.user_until;

        // Scroll animations: per line, eased from where it was.""")
edit(p,'        let mut seek = None;\n        let mut copied', '        let mut seek = None;\n        #[cfg(target_os = "tvos")]\n        { seek=tv_seek; }\n        let mut copied')
edit(p,'            let block_rect = Rect::from_min_size(pos2(x0, top), vec2(line_w, b.height));','            let block_rect = Rect::from_min_size(pos2(x0, top), vec2(line_w, b.height));\n            #[cfg(target_os = "tvos")]\n            if tv_selected==Some(i){let hit=block_rect.intersect(rect);painter.rect_filled(hit,12.0,Color32::from_white_alpha(25));painter.rect_stroke(hit.shrink(1.0),12.0,egui::Stroke::new(1.0,Color32::from_white_alpha(140)),egui::StrokeKind::Inside);}')
p="src/audio.rs"
edit(p,'        if self.cast_clock.load(Ordering::Relaxed) || self.elsewhere().is_some() { Duration::ZERO } else { self.output_latency() }',"""        if self.cast_clock.load(Ordering::Relaxed) || self.elsewhere().is_some() { return Duration::ZERO; }\n        #[cfg(target_os = "tvos")]\n        {\n            unsafe extern "C" {fn daiki_audio_latency(output:*mut f64,buffer:*mut f64);}\n            static CACHE:std::sync::Mutex<Option<(Instant,f64,f64)>>=std::sync::Mutex::new(None);\n            let mut c=CACHE.lock().unwrap();\n            if c.as_ref().is_none_or(|(at,..)|at.elapsed()>Duration::from_secs(1)){\n                let(mut out,mut io)=(0.0,0.0);unsafe{daiki_audio_latency(&mut out,&mut io)};\n                *c=Some((Instant::now(),out,io));\n            }\n            let (_,out,io)=c.as_ref().copied().unwrap();\n            let ms=crate::tvos_layout::compensated_latency_ms(self.latency_ms.load(Ordering::Relaxed) as u64,limiter::LOOKAHEAD_MS as u64,out,io);\n            return Duration::from_millis(ms).mul_f32(self.own_speed());\n        }\n        #[cfg(not(target_os = "tvos"))]\n        self.output_latency()""")
p=root/"tvos/native-media.m";s=p.read_text(encoding="utf-8")
s+="""
void daiki_audio_latency(double *output,double *buffer) {
    @autoreleasepool {
        AVAudioSession *session=AVAudioSession.sharedInstance;
        *output=session.outputLatency;
        *buffer=session.IOBufferDuration;
    }
}
"""
p.write_text(s,encoding="utf-8")
edit("src/ui/actions.rs",'                self.seek_to(Duration::from_secs_f32(secs.max(0.0)));\n                self.lyric_view.resume();','                self.seek_to(Duration::from_secs_f32(secs.max(0.0)));\n                #[cfg(target_os = "tvos")]\n                {self.lyric_clock=Default::default();}\n                self.lyric_view.resume();')
p=root/"tvos/Info.plist";v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="8";v["CFBundleVersion"]="9";p.write_bytes(plistlib.dumps(v,sort_keys=False))
if sys.platform=="darwin":
    ep=root/"tvos/DaikiTopShelf.appex/Info.plist";e=plistlib.loads(ep.read_bytes());assert e["CFBundleVersion"]=="8";e["CFBundleVersion"]="9";ep.write_bytes(plistlib.dumps(e,sort_keys=False))
print("Build9 explicit focus zones, native output timing and user calibration")


# Complete TV navigation: accessible direct Mini shortcut, unsynced reading, native
# playback progress, and draw the watermark on all sufficiently large song artwork.
p="src/ui/widgets.rs"
edit(p,'    if matches!(c.target,Target::Song(_)){super::tv_navigation::cover_mark(ui,img);}\n','')
edit(p,'    match file_cover(ui, t, px) {\n        Some((texture, uv)) => {\n            paint_texture(ui, texture, rect, radius, Rect::from_center_size(uv.center(), uv.size() / zoom.max(1.0)), Color32::WHITE);\n            true\n        }\n        None => cover_px_shown(ui, rect, &t.thumbs, radius, zoom, px, false),\n    }','    let shown=match file_cover(ui, t, px) {\n        Some((texture, uv)) => {\n            paint_texture(ui, texture, rect, radius, Rect::from_center_size(uv.center(), uv.size() / zoom.max(1.0)), Color32::WHITE);\n            true\n        }\n        None => cover_px_shown(ui, rect, &t.thumbs, radius, zoom, px, false),\n    };\n    #[cfg(target_os = "tvos")]\n    if shown&&rect.width()>=110.0&&rect.height()>=110.0{super::tv_navigation::cover_mark(ui,rect);}\n    shown')
p="src/ui/nowplaying.rs"
edit(p,'    super::tv_navigation::cover_mark(ui,art);\n','')
edit(p,'    let side=(left.width()*0.8).min(area.height()*0.57);','    let side=(left.width()*0.8).min(area.height()*0.51);')
edit(p,'    let mut controls=ui.new_child(egui::UiBuilder::new().max_rect(Rect::from_min_size(pos2(left.center().x-125.0,(art.bottom()+100.0).min(area.bottom()-65.0)),vec2(250.0,52.0))));',"""    let bar_y=(art.bottom()+90.0).min(area.bottom()-92.0);\n    let bar=Rect::from_center_size(pos2(left.center().x,bar_y),vec2(left.width()*0.74,4.0));\n    let total=app.audio.status.duration().map_or(0.0,|d|d.as_secs_f32());\n    let heard=(app.audio.status.position_smooth().as_secs_f32()-app.audio.status.lyric_latency().as_secs_f32()).clamp(0.0,total.max(0.0));\n    let frac=if total>0.0{heard/total}else{0.0};\n    ui.painter().rect_filled(bar,2.0,Color32::from_white_alpha(45));\n    ui.painter().rect_filled(bar.with_max_x(bar.left()+bar.width()*frac),2.0,Color32::from_white_alpha(220));\n    let time=|v:f32|format!("{:02}:{:02}",v as u32/60,v as u32%60);\n    ui.painter().text(pos2(bar.left(),bar.bottom()+8.0),egui::Align2::LEFT_TOP,time(heard),theme::regular(13.0),theme::text_dim());\n    ui.painter().text(pos2(bar.right(),bar.bottom()+8.0),egui::Align2::RIGHT_TOP,time(total),theme::regular(13.0),theme::text_dim());\n    let mut controls=ui.new_child(egui::UiBuilder::new().max_rect(Rect::from_min_size(pos2(left.center().x-125.0,(bar_y+30.0).min(area.bottom()-58.0)),vec2(250.0,52.0))));""")
edit(p,'    egui::ScrollArea::vertical().id_salt("plain-lyrics").auto_shrink(false).show(&mut child, |ui| {',"""    let mut scroll=egui::ScrollArea::vertical().id_salt("plain-lyrics").auto_shrink(false);\n    #[cfg(target_os = "tvos")]\n    {\n        let command=super::tv_navigation::take_lyric_command(child.ctx());\n        let key=egui::Id::new(("tv-plain-lyrics-offset",id));\n        if command.step!=0{let at=child.ctx().data(|d|d.get_temp::<f32>(key)).unwrap_or(0.0);scroll=scroll.vertical_scroll_offset((at+command.step as f32*70.0).max(0.0));}\n    }\n    let out=scroll.show(&mut child, |ui| {""")
edit(p,'        ui.add_space(80.0);\n    });\n    copied_toast(app, copied);','        ui.add_space(80.0);\n    });\n    #[cfg(target_os = "tvos")]\n    child.ctx().data_mut(|d|d.insert_temp(egui::Id::new(("tv-plain-lyrics-offset",id)),out.state.clamped_offset().y));\n    copied_toast(app, copied);')

# Floating TV player, same action system and original transport controls.
p="src/ui/mod.rs"
edit(p,'''            let fill = shell::bar_fill(shell::flat_bar_color(self), look, 1.0);
            let bar_frame = egui::Frame::new()
                .fill(fill)
                .inner_margin(egui::Margin { left: 32, right: 32, top: 0, bottom: 12 });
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
                });''','''            // One floating, dark glass-like tray. The original player_bar keeps its
            // shuffle, previous, play/pause, next, repeat, volume, lyrics, queue, and expand actions.
            egui::Panel::bottom("player").resizable(false)
                .exact_size(self.bar_height()+12.0)
                .frame(egui::Frame::new())
                .show_separator_line(false)
                .show(ui, |ui| {
                    if bar_light != light {
                        ui.style_mut().visuals = ctx.global_style().visuals.clone();
                    }
                    let slot=ui.max_rect();
                    let pill=egui::Rect::from_min_max(slot.min+egui::vec2(28.0,4.0),slot.max-egui::vec2(28.0,12.0));
                    let mut builder=egui::UiBuilder::new().max_rect(pill.shrink2(egui::vec2(18.0,8.0)));
                    if let Some(layer)=over_np {builder=builder.layer_id(layer);bar_layer_state(&ctx,layer,pill);}
                    let mut bar=ui.new_child(builder);
                    bar.painter().rect_filled(pill,26.0,theme::shade(0.82));
                    bar.painter().rect_stroke(pill.shrink(1.0),26.0,egui::Stroke::new(1.0,Color32::from_white_alpha(54)),egui::StrokeKind::Inside);
                    bar.set_clip_rect(pill.intersect(ctx.viewport_rect()));
                    shell::player_bar(self,&mut bar,now);
                });''')
p="src/ui/shell.rs"
edit(p,'let inset = if look.chrome.player_bar == crate::preset::PlayerBar::Floating { look.chrome.bar_radius.min(full.height() / 2.0) } else { 0.0 };','let inset = if cfg!(target_os = "tvos") { 12.0 } else if look.chrome.player_bar == crate::preset::PlayerBar::Floating { look.chrome.bar_radius.min(full.height() / 2.0) } else { 0.0 };')
edit(p,'if chrome.bar_tint.len() >= 2 && chrome.bar_tint_alpha > 0.0 && !theme::light() {','if !cfg!(target_os = "tvos") && chrome.bar_tint.len() >= 2 && chrome.bar_tint_alpha > 0.0 && !theme::light() {')
edit(p,'if chrome.player_bar != crate::preset::PlayerBar::Floating {','if !cfg!(target_os = "tvos") && chrome.player_bar != crate::preset::PlayerBar::Floating {')
edit(p,'    if chrome.bar_cover_alpha > 0.0\n        && !app.np_open','    if !cfg!(target_os = "tvos") && chrome.bar_cover_alpha > 0.0\n        && !app.np_open')
print("Floating TV mini tray, original transport actions retained")
