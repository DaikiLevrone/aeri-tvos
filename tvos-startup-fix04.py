from pathlib import Path
import json, plistlib, subprocess, re
from PIL import Image
root=Path("source")
def edit(path, old, new):
 p=root/path; s=p.read_text(); assert s.count(old)==1,(path,old,s.count(old)); p.write_text(s.replace(old,new))
# UIKit's screen-edge gesture API is unavailable on tvOS; it was called unconditionally during window creation.
edit("vendor/winit/src/platform_impl/ios/view_controller.rs",
 "if os_capabilities.defer_system_gestures {",
 'if os_capabilities.defer_system_gestures && !cfg!(target_os = "tvos") {')
# Use the whole TV screen, not a desktop-sized viewport, and avoid querying an OpenGL-only class.
edit("vendor/winit/src/platform_impl/ios/window.rs",
 "let frame = match window_attributes.inner_size {",
 '#[cfg(target_os = "tvos")]\n        let frame = screen_bounds;\n        #[cfg(not(target_os = "tvos"))]\n        let frame = match window_attributes.inner_size {')
edit("vendor/winit/src/platform_impl/ios/window.rs",
 "let gl_or_metal_backed =\n            view.isKindOfClass(class!(CAMetalLayer)) || view.isKindOfClass(class!(CAEAGLLayer));",
 '#[cfg(target_os = "tvos")]\n        let gl_or_metal_backed = view.isKindOfClass(class!(CAMetalLayer));\n        #[cfg(not(target_os = "tvos"))]\n        let gl_or_metal_backed =\n            view.isKindOfClass(class!(CAMetalLayer)) || view.isKindOfClass(class!(CAEAGLLayer));')
# Add evidence markers that survive a native exception, without logging user data.
p=root/"vendor/winit/src/platform_impl/ios/mod.rs"
p.write_text(p.read_text()+'''
#[cfg(target_os = "tvos")]
pub(crate) fn startup_marker(s: &str) {
    use std::io::Write;
    if let Some(home) = std::env::var_os("HOME") {
        let path = std::path::PathBuf::from(home).join("Library/Caches/Aeri/startup.log");
        if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(path) {
            let _ = writeln!(f, "{s}");
            let _ = f.sync_data();
        }
    }
}
''')
for path, old, marker in [
 ("event_loop.rs", "let (sender, receiver) = mpsc::channel();","winit event loop created"),
 ("event_loop.rs", "app_state::will_launch(self.mtm, handler);","UIApplicationMain impending"),
 ("app_state.rs", "pub fn did_finish_launching(mtm: MainThreadMarker) {","UIKit finished launching"),
 ("window.rs", "let view = WinitView::new(mtm, &window_attributes, frame);","creating TV view"),
 ("window.rs", "let view_controller = WinitViewController::new(mtm, &window_attributes, &view);","creating TV controller"),
 ("window.rs", "let window = WinitUIWindow::new(mtm, &window_attributes, frame, &view_controller);","creating TV window"),
 ("window.rs", "app_state::set_key_window(mtm, &window);","making TV window visible")
]:
 line='#[cfg(target_os = "tvos")]\n        super::startup_marker("'+marker+'");'
 new=old+'\n    '+line if old.endswith('{') else line+'\n        '+old
 edit("vendor/winit/src/platform_impl/ios/"+path,old,new)
# UIKit may lay out detached views; don't unwrap the window before attachment.
edit("vendor/winit/src/platform_impl/ios/view.rs", "let window = self.window().unwrap();\n            let window_bounds", "let Some(window) = self.window() else { return };\n            let window_bounds")
edit("src/main.rs", "let run = eframe::run_native(", 'log::info!("entering native window loop");\n    let run = eframe::run_native(')
edit("src/main.rs", "started.set(true);", 'started.set(true);\n            log::info!("native window and Metal context initialized");')
# Asset catalog with the upstream logo and opaque neutral background.
icon=Image.open(root/"assets/icon/icon.png").convert("RGBA")
cat=root/"tvos/Assets.xcassets"
info={"author":"xcode","version":1}
def savejson(p,d):
 p.mkdir(parents=True,exist_ok=True); (p/"Contents.json").write_text(json.dumps({"info":info,**d},indent=2))
brand=cat/"App Icon & Top Shelf Image.brandassets"
savejson(cat,{})
entries=[]
def layer_image(size, mode):
 w,h=size
 if mode=="Background": return Image.new("RGBA",(w,h),(24,24,28,255))
 im=Image.new("RGBA",(w,h),(0,0,0,0)); logo=icon.copy(); logo.thumbnail((int(h*.70),int(h*.70)),Image.Resampling.LANCZOS)
 # upscale the upstream bitmap at larger sizes without stretching
 side=int(h*.70); logo=icon.resize((side,side),Image.Resampling.LANCZOS)
 im.alpha_composite(logo,((w-side)//2,(h-side)//2)); return im
for name,w,h,scales in [("App Icon",400,240,[1,2]),("App Icon - App Store",1280,768,[1])]:
 stack=brand/(name+".imagestack")
 entries.append({"idiom":"tv","size":f"{w}x{h}","filename":stack.name,"role":"primary-app-icon"})
 savejson(stack,{"layers":[{"filename":n+".imagestacklayer"} for n in ["Logo","Background"]]})
 for mode in ["Logo","Background"]:
  layer=stack/(mode+".imagestacklayer"); aset=layer/"Content.imageset"; savejson(layer,{})
  imgs=[]
  for scale in scales:
   filename=f"{mode}-{scale}x.png"; imgs.append({"idiom":"tv","scale":f"{scale}x","filename":filename})
   aset.mkdir(parents=True,exist_ok=True); layer_image((w*scale,h*scale),mode).save(aset/filename)
  savejson(aset,{"images":imgs})
for name,w,h,role in [("Top Shelf Image",1920,720,"top-shelf-image"),("Top Shelf Image Wide",2320,720,"top-shelf-image-wide")]:
 aset=brand/(name+".imageset"); entries.append({"idiom":"tv","size":f"{w}x{h}","filename":aset.name,"role":role})
 imgs=[]
 for scale in (1,2):
  filename=f"banner-{scale}x.png"; imgs.append({"idiom":"tv","scale":f"{scale}x","filename":filename})
  aset.mkdir(parents=True,exist_ok=True); im=layer_image((w*scale,h*scale),"Background"); im.alpha_composite(layer_image((w*scale,h*scale),"Logo")); im.convert("RGB").save(aset/filename)
 savejson(aset,{"images":imgs})
savejson(brand,{"assets":entries})
out=root/"tvos/compiled-assets"; out.mkdir(exist_ok=True)
partial=out/"icon-info.plist"
subprocess.run(["xcrun","actool","--compile",str(out),"--platform","appletvos","--minimum-deployment-target","17.0","--target-device","tv","--app-icon",brand.stem,"--output-partial-info-plist",str(partial),str(cat)],check=True)
assert (out/"Assets.car").stat().st_size>0
p=root/"tvos/Info.plist"; manifest=plistlib.loads(p.read_bytes()); metadata=plistlib.loads(partial.read_bytes()); print("icon metadata:",metadata)
assert any(k.startswith("CFBundleIcon") for k in metadata),metadata
manifest.update(metadata); manifest["CFBundleVersion"]="2"; p.write_bytes(plistlib.dumps(manifest))
edit("tvos/build-ipa.sh",'cp tvos/Info.plist "$app/Info.plist"','cp tvos/Info.plist "$app/Info.plist"\ncp tvos/compiled-assets/Assets.car "$app/Assets.car"\ntest -s "$app/Assets.car"')
print("Validated icon catalog and guarded unavailable UIKit startup API.")
