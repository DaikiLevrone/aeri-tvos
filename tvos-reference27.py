#!/usr/bin/env python3
from pathlib import Path
import sys,shutil,re,plistlib
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("source")
repo=Path(__file__).resolve().parent
def edit(path,old,new):
    p=root/path
    s=p.read_text(encoding="utf-8")
    assert s.count(old)==1,(str(path),old,s.count(old))
    p.write_text(s.replace(old,new),encoding="utf-8")
for origin,target in [
    ("native-browse27.rs","src/ui/native_browse.rs"),
    ("native-browse-protocol27.rs","src/ui/native_browse_protocol.rs"),
]:
    p=root/target
    assert not p.exists(),str(p)
    shutil.copyfile(repo/origin,p)
g=root/"src/ui/google_tv.rs"
g.write_text(g.read_text(encoding="utf-8")+"\n"+(repo/"native-google27.rs").read_text(encoding="utf-8"),encoding="utf-8")
p=root/"tvos/native-media.m"
s=p.read_text(encoding="utf-8")
assert "DaikiBrowseController" not in s
p.write_text(s+"\n"+(repo/"native-browse27.m").read_text(encoding="utf-8"),encoding="utf-8")
edit("src/ui/mod.rs", 'mod tv_navigation;', 'mod tv_navigation;\n#[cfg(target_os = "tvos")]\nmod native_browse;')
edit("src/ui/mod.rs",'            tv_navigation::page(self, ui, now);','            if !native_browse::owns_input(){tv_navigation::page(self, ui, now);}')
edit("src/ui/mod.rs",'        if !self.actions.is_empty(){ctx.request_repaint();}', '        {native_browse::frame(self,&ctx,now);if !self.actions.is_empty(){ctx.request_repaint();}}')
edit("src/ui/mod.rs",'            let anchor = egui::Id::new("tvos-swipe-anchor");','''            // Native UIKit focus owns the remote while its catalogue is visible.
            if native_browse::owns_input(){
                raw.events.retain(|e| !matches!(e,egui::Event::Key{..}|egui::Event::Touch{..}|egui::Event::PointerMoved(_)|egui::Event::PointerButton{..}|egui::Event::MouseWheel{..}|egui::Event::Text(_)));
                return;
            }
            let anchor = egui::Id::new("tvos-swipe-anchor");''')

# Native paused scrub uses a bounded proportional preview; Apple scan starts at label 1x.
edit("src/ui/tv_navigation.rs",'preview_scrub(app,base+(value as f32).clamp(-1.,1.)*total,total);','preview_scrub(app,crate::tvos_layout::native_scrub_position(base,value as f32,total),total);')
p=root/"src/ui/tv_navigation.rs"
s=p.read_text(encoding="utf-8")
assert s.count("speed:2,last:now")==2
p.write_text(s.replace("speed:2,last:now","speed:1,last:now"),encoding="utf-8")
p=root/"src/tvos_layout.rs"
p.write_text(p.read_text(encoding="utf-8")+"""\n// A paused clickpad pan changes only the preview position; Select commits it.\npub fn native_scrub_position(start:f32,fraction:f32,total:f32)->f32{\n let limit=if total.is_finite(){total.max(0.)}else{0.};\n let start=if start.is_finite(){start.clamp(0.,limit)}else{0.};\n let delta=if fraction.is_finite(){fraction.clamp(-1.,1.)*limit}else{0.};\n (start+delta).clamp(0.,limit)\n}\n#[cfg(test)] mod native_scrub27_tests{use super::*;\n #[test] fn preview_moves_back_and_forth_proportionally(){assert_eq!(native_scrub_position(50.,0.25,200.),100.);assert_eq!(native_scrub_position(100.,-0.1,200.),80.);}\n #[test] fn preview_clamps_and_rejects_bad_input(){assert_eq!(native_scrub_position(1.,-1.,100.),0.);assert_eq!(native_scrub_position(99.,1.,100.),100.);assert_eq!(native_scrub_position(40.,f32::NAN,100.),40.);}\n}\n""",encoding="utf-8")

# Link QuartzCore explicitly: required for native gradient and focus shadow.
edit("build.rs",'"CoreImage","CoreGraphics"]','"CoreImage","CoreGraphics","QuartzCore"]')
for p in (root/"tvos").rglob("*.plist"):
    try: data=plistlib.loads(p.read_bytes())
    except Exception: continue
    if str(data.get("CFBundleVersion"))=="26":
        data["CFBundleVersion"]="27";p.write_bytes(plistlib.dumps(data))
print("V27 native catalogue integrated into TV source")
