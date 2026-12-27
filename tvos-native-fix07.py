from pathlib import Path
import re, shutil, hashlib, plistlib, subprocess, sys
root=Path("source")
def edit(path,old,new):
 p=root/path;s=p.read_text(encoding="utf-8")
 assert s.count(old)==1,(path,old[:100],s.count(old))
 p.write_text(s.replace(old,new),encoding="utf-8",newline="\n")
def put(path,body):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(body,encoding="utf-8",newline="\n")
asset=Path("daiki-music.png")
assert hashlib.sha256(asset.read_bytes()).hexdigest()=="6579ecc0d3aca3ba127a983eab4bec1f60944acb366d2386a6403bfb30db173a"
shutil.copyfile(asset,root/"tvos/daiki-music.png")
# Real brand, both in-app and SpringBoard, without changing bundle identity.
shell="src/ui/shell.rs"
edit(shell,'''// Monochrome Daiki Music play mark, drawn crisply at every TV scale.
            ui.painter().rect_filled(mark.shrink2(vec2(1.0, 6.0)), 5.0, theme::text());
            super::widgets::play_triangle(ui, mark.center(), 6.5, if theme::light() { Color32::WHITE } else { Color32::BLACK });''','''let key = egui::Id::new("daiki-tv-original-logo");
            let tex = ui.ctx().data(|d| d.get_temp::<egui::TextureHandle>(key)).or_else(|| {
                let img = image::load_from_memory(include_bytes!("../../tvos/daiki-music.png")).ok()?.to_rgba8();
                let pixels = egui::ColorImage::from_rgba_unmultiplied([img.width() as usize, img.height() as usize], &img);
                let tex = ui.ctx().load_texture("daiki-tv-logo", pixels, egui::TextureOptions::LINEAR);
                ui.ctx().data_mut(|d| d.insert_temp(key, tex.clone()));
                Some(tex)
            });
            if let Some(tex) = tex {
                ui.painter().image(tex.id(), mark, Rect::from_min_max(pos2(0.0,0.0),pos2(1.0,1.0)), Color32::WHITE);
            }''')
# One logical focus target for the now-playing song card; no focus on an invisible full-width click catcher.
edit(shell,'ui.interact(full, ui.scope_id().with("bar-np"), Sense::click())','ui.interact(full, ui.scope_id().with("bar-np"), if cfg!(target_os = "tvos") { Sense::CLICK } else { Sense::click() })')
edit(shell,'let song_menu = ui.interact(song_area, ui.scope_id().with("song-menu"), Sense::click());','''let song_hit = if cfg!(target_os = "tvos") { Rect::from_min_max(art.left_top(), pos2(x + w, art.bottom())).expand(3.0) } else { song_area };
        let song_menu = named(ui.interact(song_hit, ui.scope_id().with("song-menu"), Sense::click()), crate::tr!("ui-open-now-playing"));''')
for ident,rect in [("np-art","art"),("np-title","tr"),("byline","byline_area"),("album","r")]:
 old=f'ui.interact({rect}, ui.scope_id().with("{ident}"), Sense::click())'
 # Other album link instances may exist; scope this replacement to player_bar only.
 p=root/shell;s=p.read_text(encoding="utf-8");start=s.index("pub fn player_bar(");head,tail=s[:start],s[start:]
 assert tail.count(old)==1,(ident,tail.count(old))
 tail=tail.replace(old,f'ui.interact({rect}, ui.scope_id().with("{ident}"), if cfg!(target_os = "tvos") {{ Sense::CLICK }} else {{ Sense::click() }})')
 p.write_text(head+tail,encoding="utf-8",newline="\n")
edit(shell,'ui.interact(r, ui.scope_id().with(("artist", i)), Sense::click())','ui.interact(r, ui.scope_id().with(("artist", i)), if cfg!(target_os = "tvos") { Sense::CLICK } else { Sense::click() })')
# Focus outside text, one outline only, not a thick inner stroke cutting through the glyphs.
ui="src/ui/mod.rs"
edit(ui,'''let global = ctx.layer_transform_to_global(response.layer_id).map_or(response.interact_rect, |t| t * response.interact_rect);
                    let r = global.intersect(ctx.content_rect()).shrink(1.0);
                    if r.is_finite() && r.is_positive() {
                        let painter = ctx.layer_painter(egui::LayerId::new(egui::Order::Foreground, egui::Id::new("tvos-focus-outline")));
                        painter.rect_stroke(r, 8.0, egui::Stroke::new(5.0, Color32::BLACK), egui::StrokeKind::Inside);
                        painter.rect_stroke(r, 8.0, egui::Stroke::new(3.0, Color32::WHITE), egui::StrokeKind::Inside);
                    }''','''let global = ctx.layer_transform_to_global(response.layer_id).map_or(response.rect, |t| t * response.rect);
                    let visible = global.intersect(ctx.content_rect());
                    if visible.is_finite() && visible.is_positive() {
                        // The glyphs remain unpainted; expand to a comfortable remote target.
                        let size = visible.size().max(egui::vec2(34.0, 30.0));
                        let r = egui::Rect::from_center_size(visible.center(), size).expand(3.5).intersect(ctx.viewport_rect().shrink(3.0));
                        let painter = ctx.layer_painter(egui::LayerId::new(egui::Order::Foreground, egui::Id::new("tvos-focus-outline")));
                        painter.rect_stroke(r, 9.0, egui::Stroke::new(2.0, Color32::WHITE), egui::StrokeKind::Outside);
                    }''')
edit("src/ui/widgets.rs",'pub fn focus_ring(ui: &Ui, resp: &Response, rect: Rect, radius: f32) {','pub fn focus_ring(ui: &Ui, resp: &Response, rect: Rect, radius: f32) {\n    if cfg!(target_os = "tvos") { return; }')
edit("src/ui/widgets.rs",'ui.interact(r, ui.scope_id().with(("artist-link", text, i, pos.x as i32, pos.y as i32)), Sense::click())','ui.interact(r, ui.scope_id().with(("artist-link", text, i, pos.x as i32, pos.y as i32)), if cfg!(target_os = "tvos") { Sense::CLICK } else { Sense::click() })')
# Swipe reacts on movement instead of waiting for release; one directional step per threshold.
edit("src/tvos_layout.rs",'dx.abs().max(dy.abs()) < 36.0','dx.abs().max(dy.abs()) < 22.0')
edit(ui,'''egui::TouchPhase::End => {
                            if let Some(p) = start.take() {
                                gesture = crate::tvos_layout::swipe_direction(pos.x - p.x, pos.y - p.y);
                            }
                        }''','''egui::TouchPhase::Move => {
                            if let Some(p) = start {
                                if let Some(dir) = crate::tvos_layout::swipe_direction(pos.x - p.x, pos.y - p.y) {
                                    gesture = Some(dir);
                                    start = Some(*pos);
                                }
                            }
                        }
                        egui::TouchPhase::End => {
                            if let Some(p) = start.take() {
                                if gesture.is_none() { gesture = crate::tvos_layout::swipe_direction(pos.x - p.x, pos.y - p.y); }
                            }
                        }''')
# Don't drag layout or scale items during remote focus, avoid lag from enter animations.
edit("src/ui/arrive.rs",'let Some(since) = since else { return add(ui) };','if cfg!(target_os = "tvos") { return add(ui); }\n    let Some(since) = since else { return add(ui) };')
edit("src/ui/widgets.rs",'let rect = if rl.hover_scale != 1.0 || press != 1.0 { Rect::from_center_size(rect.center(), rect.size() * (1.0 + (rl.hover_scale - 1.0) * h) * press) } else { rect };','let rect = if !cfg!(target_os = "tvos") && (rl.hover_scale != 1.0 || press != 1.0) { Rect::from_center_size(rect.center(), rect.size() * (1.0 + (rl.hover_scale - 1.0) * h) * press) } else { rect };')
edit("src/ui/widgets.rs",'let rect = rect.translate(vec2(0.0, -rl.hover_lift * h));','let rect = if cfg!(target_os = "tvos") { rect } else { rect.translate(vec2(0.0, -rl.hover_lift * h)) };')
# Native audio session and system Now Playing. The app's one existing audio engine remains authoritative.
put("tvos/native-media.m",r'''#import <Foundation/Foundation.h>
#import <AVFoundation/AVFoundation.h>
#import <MediaPlayer/MediaPlayer.h>
#import <UIKit/UIKit.h>
typedef int (*DaikiMediaHandler)(int,double);
static DaikiMediaHandler handler;
static NSMutableArray *tokens;
static NSMutableArray<MPRemoteCommand *> *commands;
static NSMutableDictionary *metadata;
static BOOL audioActive;
static MPRemoteCommandHandlerStatus sendEvent(int code,double value) {
    if (!handler) return MPRemoteCommandHandlerStatusCommandFailed;
    return handler(code,value) ? MPRemoteCommandHandlerStatusSuccess : MPRemoteCommandHandlerStatusCommandFailed;
}
static void registerCommand(MPRemoteCommand *cmd, int code) {
    cmd.enabled=YES;
    id token=[cmd addTargetWithHandler:^MPRemoteCommandHandlerStatus(MPRemoteCommandEvent *event) {
        double value=0;
        if (code==6 && [event isKindOfClass:MPChangePlaybackPositionCommandEvent.class])
            value=((MPChangePlaybackPositionCommandEvent *)event).positionTime;
        MPRemoteCommandHandlerStatus status=sendEvent(code,value);
        if (status==MPRemoteCommandHandlerStatusSuccess && (code==0 || code==1 || code==5)) {
            dispatch_async(dispatch_get_main_queue(), ^{
                if (metadata) {
                    metadata[MPNowPlayingInfoPropertyPlaybackRate]=@(code==0 ? 1.0 : 0.0);
                    MPNowPlayingInfoCenter.defaultCenter.nowPlayingInfo=metadata;
                }
            });
        }
        return status;
    }];
    [commands addObject:cmd]; [tokens addObject:token];
}
int daiki_media_enable(DaikiMediaHandler cb) {
    @autoreleasepool {
        NSError *error=nil;
        if (![AVAudioSession.sharedInstance setCategory:AVAudioSessionCategoryPlayback error:&error]) {
            NSLog(@"Daiki audio category failed: %@",error.localizedDescription);
            return 0;
        }
        handler=cb;
        if (tokens) return 1;
        tokens=[NSMutableArray array]; commands=[NSMutableArray array];
        MPRemoteCommandCenter *c=MPRemoteCommandCenter.sharedCommandCenter;
        registerCommand(c.playCommand,0); registerCommand(c.pauseCommand,1);
        registerCommand(c.togglePlayPauseCommand,2); registerCommand(c.nextTrackCommand,3);
        registerCommand(c.previousTrackCommand,4); registerCommand(c.stopCommand,5);
        registerCommand(c.changePlaybackPositionCommand,6);
        return 1;
    }
}
static NSString *str(const char *p) { return p ? ([NSString stringWithUTF8String:p] ?: @"") : @""; }
void daiki_media_metadata(const char *title,const char *artist,const char *album,const char *cover,double length) {
    @autoreleasepool {
        metadata=[NSMutableDictionary dictionary];
        metadata[MPMediaItemPropertyTitle]=str(title);
        metadata[MPMediaItemPropertyArtist]=str(artist);
        metadata[MPMediaItemPropertyAlbumTitle]=str(album);
        if (length>0) metadata[MPMediaItemPropertyPlaybackDuration]=@(length);
        NSString *path=str(cover);
        if ([path hasPrefix:@"file:"]) path=[NSURL URLWithString:path].path;
        if ([path hasPrefix:@"/"]) {
            UIImage *img=[UIImage imageWithContentsOfFile:path];
            if (img) metadata[MPMediaItemPropertyArtwork]=[[MPMediaItemArtwork alloc] initWithBoundsSize:img.size requestHandler:^UIImage *(CGSize size){return img;}];
        }
        metadata[MPNowPlayingInfoPropertyDefaultPlaybackRate]=@1.0;
        metadata[MPNowPlayingInfoPropertyPlaybackRate]=@0.0;
        MPNowPlayingInfoCenter.defaultCenter.nowPlayingInfo=metadata;
    }
}
void daiki_media_state(int playing,double position) {
    @autoreleasepool {
        if (playing && !audioActive) {
            NSError *error=nil;
            audioActive=[AVAudioSession.sharedInstance setActive:YES error:&error];
            if (!audioActive) NSLog(@"Daiki audio activation failed: %@",error.localizedDescription);
        }
        if (metadata) {
            metadata[MPNowPlayingInfoPropertyElapsedPlaybackTime]=@(position);
            metadata[MPNowPlayingInfoPropertyPlaybackRate]=@(playing?1.0:0.0);
            MPNowPlayingInfoCenter.defaultCenter.nowPlayingInfo=metadata;
        }
    }
}
void daiki_media_disable(void) {
    @autoreleasepool {
        for (NSUInteger i=0;i<tokens.count;i++) [commands[i] removeTarget:tokens[i]];
        tokens=nil; commands=nil; handler=NULL; metadata=nil;
        MPNowPlayingInfoCenter.defaultCenter.nowPlayingInfo=nil;
        // Do not interrupt ongoing local audio just because system controls were disabled.
    }
}
''')
put("src/media/tvos.rs",r'''//! Native MediaPlayer/AVAudioSession bridge for tvOS.
use super::{Direct, MediaControlEvent, MediaPosition, Sender, Arc, Duration};
use std::{ffi::CString, sync::Mutex};
type Callback = Box<dyn Fn(MediaControlEvent) + Send + Sync>;
static CALLBACK: Mutex<Option<Callback>> = Mutex::new(None);
unsafe extern "C" {
    fn daiki_media_enable(cb: extern "C" fn(i32, f64) -> i32) -> i32;
    fn daiki_media_metadata(title:*const std::ffi::c_char, artist:*const std::ffi::c_char, album:*const std::ffi::c_char, cover:*const std::ffi::c_char, len:f64);
    fn daiki_media_state(playing:i32, pos:f64);
    fn daiki_media_disable();
}
extern "C" fn command(code:i32, value:f64)->i32 {
    let event=match code {
        0=>MediaControlEvent::Play,1=>MediaControlEvent::Pause,2=>MediaControlEvent::Toggle,
        3=>MediaControlEvent::Next,4=>MediaControlEvent::Previous,5=>MediaControlEvent::Stop,
        6 if value.is_finite() && (0.0..=86400.0).contains(&value) => MediaControlEvent::SetPosition(MediaPosition(Duration::from_secs_f64(value))),
        _=>return 0,
    };
    if let Ok(slot)=CALLBACK.lock() {
        if let Some(cb)=slot.as_ref(){cb(event);return 1;}
    }
    0
}
pub(super) fn enable(tx:Sender<MediaControlEvent>, wake:Arc<dyn Fn()+Send+Sync>, direct:Direct)->bool {
    let Ok(mut slot)=CALLBACK.lock() else{return false};
    *slot=Some(Box::new(move|ev| {
        if !direct.handle(&ev){let _=tx.send(ev);}
        wake();
    }));
    drop(slot);
    let ok=unsafe{daiki_media_enable(command)}!=0;
    if !ok {if let Ok(mut s)=CALLBACK.lock(){*s=None;}}
    ok
}
pub(super) fn disable(){
    unsafe{daiki_media_disable()};
    if let Ok(mut s)=CALLBACK.lock(){*s=None;}
}
fn c(s:&str)->CString{CString::new(s.replace('\0',"")).unwrap_or_default()}
pub(super) fn metadata(title:&str,artist:&str,album:Option<&str>,cover:Option<&str>,len:Option<Duration>){
    let (t,a,b,img)=(c(title),c(artist),c(album.unwrap_or("")),c(cover.unwrap_or("")));
    unsafe{daiki_media_metadata(t.as_ptr(),a.as_ptr(),b.as_ptr(),img.as_ptr(),len.map_or(0.0,|d|d.as_secs_f64()))}
}
pub(super) fn state(playing:bool,pos:Duration){unsafe{daiki_media_state(i32::from(playing),pos.as_secs_f64())}}
''')
media="src/media.rs"
edit(media,'#[cfg(windows)]\nmod thumbbar;','#[cfg(windows)]\nmod thumbbar;\n#[cfg(target_os = "tvos")]\nmod tvos;')
edit(media,'controls: Option<MediaControls>,','controls: Option<MediaControls>,\n    #[cfg(target_os = "tvos")]\n    native_enabled: bool,')
edit(media,'controls: None,\n            hwnd,','controls: None,\n            #[cfg(target_os = "tvos")]\n            native_enabled: false,\n            hwnd,')
edit(media,'pub fn set_enabled(&mut self, on: bool) {','#[cfg(not(target_os = "tvos"))]\n    pub fn set_enabled(&mut self, on: bool) {')
edit(media,'''    #[cfg(target_os = "tvos")]
    fn attach(&self) -> Option<MediaControls> {
        // MediaPlayer integration is not provided by the desktop Souvlaki backend.
        // App playback and Siri Remote input remain independent of MPRIS.
        None
    }''','''    #[cfg(target_os = "tvos")]
    pub fn set_enabled(&mut self, on: bool) {
        if on == self.native_enabled { return; }
        if on {
            self.native_enabled = tvos::enable(self.tx.clone(), self.wake.clone(), self.direct.clone());
            log::info!("tvOS native Now Playing enabled: {}", self.native_enabled);
            self.sent = None;
            self.show();
        } else {
            tvos::disable();
            self.native_enabled = false;
        }
    }''')
edit(media,'fn show(&mut self) {\n        if let Some(t) = &self.track','''fn show(&mut self) {
        #[cfg(target_os = "tvos")]
        if self.native_enabled {
            if let Some(t)=&self.track { tvos::metadata(&t.title,&t.artist,t.album.as_deref(),t.cover.as_deref(),t.len); }
        }
        if let Some(t) = &self.track''')
edit(media,'let progress = Some(MediaPosition(pos));\n        if let Some(controls)','let progress = Some(MediaPosition(pos));\n        #[cfg(target_os = "tvos")]\n        if self.native_enabled && self.track.is_some() { tvos::state(playing,pos); }\n        if let Some(controls)')
# Direct seeks on an already loaded local player work without waiting for a UI frame, just like play/pause.
edit(media,'MediaControlEvent::Play => AudioCmd::Resume,\n            MediaControlEvent::Toggle','MediaControlEvent::Play => AudioCmd::Resume,\n            MediaControlEvent::SetPosition(MediaPosition(pos)) if cfg!(target_os = "tvos") => AudioCmd::Seek(*pos),\n            MediaControlEvent::Toggle')
# Build Objective-C glue with the actual tvOS SDK; no new Cargo dependency and no paid service.
edit("build.rs",'fn main() {\n    println!("cargo:rerun-if-changed=assets/icon/icon.ico");','''fn main() {
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("tvos") {
        use std::process::Command;
        let out=std::path::PathBuf::from(std::env::var_os("OUT_DIR").unwrap());
        let object=out.join("native-media.o");
        let archive=out.join("libdaiki_native_media.a");
        let sdk=Command::new("xcrun").args(["--sdk","appletvos","--show-sdk-path"]).output().expect("tvOS SDK");
        assert!(sdk.status.success());
        let sdk=String::from_utf8(sdk.stdout).unwrap();
        assert!(Command::new("xcrun").args(["--sdk","appletvos","clang","-target","arm64-apple-tvos17.0","-isysroot",sdk.trim(),"-fobjc-arc","-fblocks","-O2","-c","tvos/native-media.m","-o"]).arg(&object).status().unwrap().success());
        assert!(Command::new("xcrun").args(["--sdk","appletvos","ar","rcs"]).arg(&archive).arg(&object).status().unwrap().success());
        println!("cargo:rerun-if-changed=tvos/native-media.m");
        println!("cargo:rustc-link-search=native={}",out.display());
        println!("cargo:rustc-link-lib=static=daiki_native_media");
        for framework in ["Foundation","AVFoundation","MediaPlayer","UIKit"] { println!("cargo:rustc-link-lib=framework={framework}"); }
    }
    println!("cargo:rerun-if-changed=assets/icon/icon.ico");''')
# Change the actual launcher icon, Top Shelf asset and display name, retain original bundle identifier.
p=root/"tvos/Info.plist"; manifest=plistlib.loads(p.read_bytes())
assert manifest["CFBundleVersion"]=="4"
manifest["CFBundleVersion"]="5"
manifest["CFBundleDisplayName"]="Daiki Music"
manifest["CFBundleName"]="Daiki Music"
manifest["UIBackgroundModes"]=["audio"]
if sys.platform=="darwin":
 from PIL import Image
 cat=root/"tvos/Assets.xcassets"
 brand=cat/"App Icon & Top Shelf Image.brandassets"
 icon=Image.open(asset).convert("RGBA")
 for path in list(brand.rglob("Logo-*.png"))+list(brand.rglob("banner-*.png")):
    with Image.open(path) as old: w,h=old.size
    is_banner=path.name.startswith("banner-")
    im=Image.new("RGBA",(w,h),(24,24,28,255) if is_banner else (0,0,0,0))
    side=int(h*.86)
    logo=icon.resize((side,side),Image.Resampling.LANCZOS)
    im.alpha_composite(logo,((w-side)//2,(h-side)//2))
    (im.convert("RGB") if is_banner else im).save(path)
 out=root/"tvos/compiled-assets";partial=out/"icon-info.plist"
 subprocess.run(["xcrun","actool","--compile",str(out),"--platform","appletvos","--minimum-deployment-target","17.0","--target-device","tv","--app-icon",brand.stem,"--output-partial-info-plist",str(partial),str(cat)],check=True)
 assert (out/"Assets.car").stat().st_size>0
 manifest.update(plistlib.loads(partial.read_bytes()))
p.write_bytes(plistlib.dumps(manifest))
print("Build 5: full target focus, responsive event handling, exact logo, Native MediaPlayer/AVAudioSession and background mode.")
