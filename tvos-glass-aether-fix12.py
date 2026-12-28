from pathlib import Path
import plistlib,sys
root=Path("source")
def edit(n,old,new):
 p=root/n;s=p.read_text(encoding="utf-8")
 assert s.count(old)==1,(n,old[:80],s.count(old))
 p.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")
native=r'''
// Native tvOS Liquid Glass sidebar. Only the system draws the glass material.
#import <stdatomic.h>
#import <dlfcn.h>
static atomic_int glassResult;
static UIViewController *daiki_root_controller(void) {
    for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
        if (scene.activationState != UISceneActivationStateForegroundActive || ![scene isKindOfClass:UIWindowScene.class]) continue;
        for (UIWindow *window in ((UIWindowScene *)scene).windows) {
            if (!window.isKeyWindow || !window.rootViewController) continue;
            UIViewController *c=window.rootViewController;
            while(c.presentedViewController && !c.presentedViewController.isBeingDismissed) c=c.presentedViewController;
            return c;
        }
    }
    return nil;
}
@interface DaikiGlassSidebar : UIViewController
@property(nonatomic) NSInteger selectedIndex;
@property(nonatomic,strong) NSArray<UIButton *> *items;
@end
@implementation DaikiGlassSidebar
- (NSArray<id<UIFocusEnvironment>> *)preferredFocusEnvironments {
    if(self.items.count==0) return [super preferredFocusEnvironments];
    NSInteger i=MAX(0,MIN(self.selectedIndex,(NSInteger)self.items.count-1));
    return @[self.items[i]];
}
- (void)viewDidLoad {
    [super viewDidLoad];
    self.view.backgroundColor=[UIColor colorWithWhite:0 alpha:0.11];
    UIVisualEffect *effect;
    if (@available(tvOS 26.0,*)) {
        UIGlassEffect *glass=[UIGlassEffect effectWithStyle:UIGlassEffectStyleRegular];
        glass.interactive=YES;
        effect=glass;
    } else {
        effect=[UIBlurEffect effectWithStyle:UIBlurEffectStyleSystemMaterialDark];
    }
    UIVisualEffectView *panel=[[UIVisualEffectView alloc] initWithEffect:effect];
    panel.translatesAutoresizingMaskIntoConstraints=NO;
    panel.layer.cornerRadius=34;
    panel.clipsToBounds=YES;
    [self.view addSubview:panel];
    UIStackView *stack=[[UIStackView alloc]init];
    stack.axis=UILayoutConstraintAxisVertical; stack.spacing=8;stack.translatesAutoresizingMaskIntoConstraints=NO;
    [panel.contentView addSubview:stack];
    NSArray *names=@[@"Buscar",@"Inicio",@"Novedades",@"Biblioteca",@"En reproducción",@"Ajustes"];
    NSArray *symbols=@[@"magnifyingglass",@"house",@"sparkles",@"music.note.list",@"play.circle",@"gearshape"];
    NSMutableArray *buttons=[NSMutableArray array];
    for(NSInteger i=0;i<(NSInteger)names.count;i++){
        UIButton *button=[UIButton buttonWithType:UIButtonTypeSystem];
        UIButtonConfiguration *config=[UIButtonConfiguration plainButtonConfiguration];
        config.title=names[i];config.image=[UIImage systemImageNamed:symbols[i]];
        config.imagePadding=16;config.contentInsets=NSDirectionalEdgeInsetsMake(12,18,12,18);
        config.baseForegroundColor=UIColor.whiteColor;
        button.configuration=config;button.contentHorizontalAlignment=UIControlContentHorizontalAlignmentLeading;
        button.tag=i+1;
        [button addTarget:self action:@selector(chosen:) forControlEvents:UIControlEventPrimaryActionTriggered];
        [button.heightAnchor constraintEqualToConstant:56].active=YES;
        [stack addArrangedSubview:button];[buttons addObject:button];
    }
    self.items=buttons;
    [NSLayoutConstraint activateConstraints:@[
       [panel.leadingAnchor constraintEqualToAnchor:self.view.safeAreaLayoutGuide.leadingAnchor constant:16],
       [panel.centerYAnchor constraintEqualToAnchor:self.view.centerYAnchor],
       [panel.widthAnchor constraintEqualToConstant:330],
       [stack.leadingAnchor constraintEqualToAnchor:panel.contentView.leadingAnchor constant:16],
       [stack.trailingAnchor constraintEqualToAnchor:panel.contentView.trailingAnchor constant:-16],
       [stack.topAnchor constraintEqualToAnchor:panel.contentView.topAnchor constant:22],
       [stack.bottomAnchor constraintEqualToAnchor:panel.contentView.bottomAnchor constant:-22]
    ]];
}
- (void)viewDidAppear:(BOOL)animated {
    [super viewDidAppear:animated]; [self setNeedsFocusUpdate]; [self updateFocusIfNeeded];
}
- (void)finish:(int)result {
    [self dismissViewControllerAnimated:YES completion:^{atomic_store(&glassResult,result);}];
}
- (void)chosen:(UIButton *)sender {[self finish:(int)sender.tag];}
- (void)pressesBegan:(NSSet<UIPress *> *)presses withEvent:(UIPressesEvent *)event {
    for(UIPress *p in presses)if(p.type==UIPressTypeMenu){[self finish:-1];return;}
    [super pressesBegan:presses withEvent:event];
}
@end
int daiki_glass_menu_show(int selected) {
    if (@available(tvOS 26.0,*)) {} else {return 0;}
    atomic_store(&glassResult,0);
    dispatch_async(dispatch_get_main_queue(),^{
        UIViewController *root=daiki_root_controller();
        if(!root || root.isBeingDismissed){atomic_store(&glassResult,-2);return;}
        DaikiGlassSidebar *sidebar=[DaikiGlassSidebar new];
        sidebar.selectedIndex=selected;
        sidebar.modalPresentationStyle=UIModalPresentationOverFullScreen;
        sidebar.modalTransitionStyle=UIModalTransitionStyleCrossDissolve;
        [root presentViewController:sidebar animated:YES completion:nil];
    });
    return 1;
}
int daiki_glass_menu_take(void){return atomic_exchange(&glassResult,0);}
// AetherEngine 7.87.0 is linked into a bundled, signed Swift package product.
// Never load code from a remote URL; only locate the included framework.
typedef int (*DaikiAetherFn)(void);
static DaikiAetherFn spatialPresent,spatialActive;
static void *spatialHandle;
int daiki_spatial_active(void){return spatialActive ? spatialActive() : 0;}
int daiki_spatial_show(void) {
    if(!spatialHandle){
        NSURL *frameworks=NSBundle.mainBundle.privateFrameworksURL;
        NSArray *paths=@[@"DaikiAetherBridge.framework/DaikiAetherBridge",@"libDaikiAetherBridge.dylib"];
        for(NSString *entry in paths){
            NSString *p=[[frameworks URLByAppendingPathComponent:entry] path];
            spatialHandle=dlopen(p.fileSystemRepresentation,RTLD_NOW|RTLD_LOCAL);
            if(spatialHandle)break;
        }
        if(!spatialHandle)return 0;
        spatialPresent=(DaikiAetherFn)dlsym(spatialHandle,"daiki_aether_present");
        spatialActive=(DaikiAetherFn)dlsym(spatialHandle,"daiki_aether_is_active");
    }
    return spatialPresent && spatialActive ? spatialPresent() : 0;
}
'''
p=root/"tvos/native-media.m"
s=p.read_text(encoding="utf-8")
s=s.replace("typedef int (*DaikiMediaHandler)(int,double);","int daiki_spatial_active(void);\ntypedef int (*DaikiMediaHandler)(int,double);",1)
s=s.replace("    if (!handler) return MPRemoteCommandHandlerStatusCommandFailed;","    if (!handler || daiki_spatial_active()) return MPRemoteCommandHandlerStatusCommandFailed;",1)
s=s.replace("    @autoreleasepool {\n        metadata=[NSMutableDictionary dictionary];","    if(daiki_spatial_active())return;\n    @autoreleasepool {\n        metadata=[NSMutableDictionary dictionary];",1)
s=s.replace("void daiki_media_state(int playing,double position) {\n    @autoreleasepool {","void daiki_media_state(int playing,double position) {\n    if(daiki_spatial_active())return;\n    @autoreleasepool {",1)
p.write_text(s+"\n"+native,encoding="utf-8",newline="\n")
p=root/"src/ui/tv_navigation.rs"
s=p.read_text(encoding="utf-8")
s=s.replace('use crate::theme::{self,icon};','''use crate::theme::{self,icon};
unsafe extern "C"{
 fn daiki_glass_menu_show(selected:i32)->i32;
 fn daiki_glass_menu_take()->i32;
 fn daiki_spatial_show()->i32;
}
fn show_spatial(app:&mut App){
 if unsafe{daiki_spatial_show()}!=0{app.audio.send(crate::audio::AudioCmd::Pause);}
 else{app.toast("El motor AetherEngine no se pudo cargar.");}
}
''',1)
s=s.replace('d.insert_temp(menu_id().with("first"),true);','d.insert_temp(menu_id().with("first"),true);d.remove::<bool>(menu_id().with("native"));d.remove::<bool>(menu_id().with("fallback"));',1)
a=s.index('pub(super) fn draw(app:&mut App,ctx:&egui::Context){')
a1=s.index(' let first=',a)
s=s[:a1]+'''
 let native=ctx.data(|d|d.get_temp::<bool>(menu_id().with("native"))).unwrap_or(false);
 let fallback=ctx.data(|d|d.get_temp::<bool>(menu_id().with("fallback"))).unwrap_or(false);
 if !fallback {
   if !native {
      let idx=if app.np_open{4}else if app.settings_open{5}else{match &app.page{Page::Search(_)=>0,Page::Home=>1,Page::Explore=>2,Page::Library(_)=>3,_=>1}};
      if unsafe{daiki_glass_menu_show(idx)}!=0 {
        ctx.data_mut(|d|d.insert_temp(menu_id().with("native"),true));
        ctx.request_repaint_after(std::time::Duration::from_millis(80));return;
      }
      ctx.data_mut(|d|d.insert_temp(menu_id().with("fallback"),true));
   }else{
      let result=unsafe{daiki_glass_menu_take()};
      if result==0{ctx.request_repaint_after(std::time::Duration::from_millis(80));return;}
      ctx.data_mut(|d|{d.remove::<bool>(menu_id().with("native"));});
      if result==-2 {ctx.data_mut(|d|d.insert_temp(menu_id().with("fallback"),true));}
      else {
       ctx.data_mut(|d|{d.insert_temp(menu_id(),false);d.insert_temp(menu_id().with("return"),true);});
       let choice=match result{1=>Some(Choice::Search),2=>Some(Choice::Page(Page::Home)),3=>Some(Choice::Page(Page::Explore)),4=>Some(Choice::Page(Page::Library(LibTab::Playlists))),5=>Some(Choice::Playing),6=>Some(Choice::Page(Page::Settings)),_=>None};
       if let Some(c)=choice{apply_menu_choice(app,ctx,c);}
       return;
      }
   }
 }
'''+s[a1:]
a=s.index(' if let Some(c)=choice{match c{')
b=s.index('\n}\n',a)+2
body=s[a:b]
assert body.endswith('\n }}\n}')
body=body.removeprefix(" if let Some(c)=choice{match c{").removesuffix("\n }}\n}")
s=s[:a]+" if let Some(c)=choice{apply_menu_choice(app,ctx,c);}\n}\nfn apply_menu_choice(app:&mut App,ctx:&egui::Context,c:Choice){match c{"+body+"\n}}"+s[b:]
s=s.replace("enum SettingAction{Page(u8),Back,Google,Auto,Quality,","enum SettingAction{Page(u8),Back,Google,Auto,Quality,Spatial,",1)
s=s.replace('row("Audio de alta calidad",yes(app.high_quality),SettingAction::Quality)]','row("Audio de alta calidad",yes(app.high_quality),SettingAction::Quality),row("Audio espacial","AetherEngine".into(),SettingAction::Spatial)]',1)
# Insert explicitly into action match, without disturbing old transport.
s=s.replace('   LyricSizeUp=>','   Spatial=>{show_spatial(app);},\n   LyricSizeUp=>',1)
s=s.replace('2=>vec!["Información de la canción".into(),"Añadir a playlist".into(),"Reproducir después".into(),"Iniciar radio".into(),"Volver".into()],','2=>vec!["Información de canción".into(),"Añadir a playlist".into(),"Reproducir después".into(),"Iniciar radio".into(),"Escuchar juntos".into(),"Audio espacial • AetherEngine".into(),"Reducir voz (no disponible)".into(),"Micrófono del iPhone (no disponible)".into(),"Volver".into()],',1)
s=s.replace('      (3,0)=>','      (2,4)=>{set_overlay_menu(ctx,0);control_action(app,ctx,9);},\n      (2,5)=>{set_overlay_menu(ctx,0);show_spatial(app);},\n      (2,6)=>{set_overlay_menu(ctx,0);control_action(app,ctx,4);},\n      (2,7)=>{set_overlay_menu(ctx,0);control_action(app,ctx,8);},\n      (3,0)=>',1)
s=s.replace('    for i in 0..7 {\n      let x=if i<3{0.26+(i as f32-1.)*0.055}else{0.69+(i as f32-4.5)*0.055};','    let visible_top=[0usize,1,2,3,5,6];\n    for i in visible_top {\n      let x=match i{0=>0.22,1=>0.28,2=>0.34,3=>0.73,5=>0.79,_=>0.85};',1)
s=s.replace('    let lower=[(8,icon::MIC_VOCAL,false,false),(9,icon::USERS,true,false),(10,icon::MUSIC,true,app.np_tab==super::NpTab::Lyrics),(11,icon::LIST_MUSIC,true,app.np_tab==super::NpTab::UpNext)];','    let visible_lower=[(10,icon::MUSIC,true,app.np_tab==super::NpTab::Lyrics),(11,icon::LIST_MUSIC,true,app.np_tab==super::NpTab::UpNext)];',1)
s=s.replace('for(i,g,ok,active)in lower{','for(i,g,ok,active)in visible_lower{',1)
# All secondary controls remain behind More rather than adding unused buttons.
s=s.replace('ui.painter().rect_filled(panel,23.,Color32::from_black_alpha(74));','ui.painter().rect_filled(panel,23.,Color32::from_black_alpha(38));',1)
s=s.replace('let menu=Rect::from_min_size(pos2(panel.right()-410.,panel.top()-(items.len() as f32*43.+20.)),vec2(390.,items.len() as f32*43.+14.));','let menu=Rect::from_min_size(pos2(panel.right()-410.,(panel.top()-(items.len() as f32*43.+20.)).max(area.top()+12.)),vec2(390.,items.len() as f32*43.+14.));',1)
assert 'SettingAction::Spatial' in s and 'Spatial=>{show_spatial' in s and 'visible_top' in s
p.write_text(s,encoding="utf-8",newline="\n")
p=root/"src/tvos_layout.rs"
s=p.read_text(encoding="utf-8")
s=s.replace('(0..=6,Direction::Left)=>Some(i.saturating_sub(1)),','(5,Direction::Left)=>Some(3),\n        (0..=6,Direction::Left)=>Some(i.saturating_sub(1)),',1)
s=s.replace('(0..=6,Direction::Right)=>Some((i+1).min(6)),','(3,Direction::Right)=>Some(5),\n        (0..=6,Direction::Right)=>Some((i+1).min(6)),',1)
s=s.replace('Some(i.saturating_sub(1).max(8))','Some(i.saturating_sub(1).max(10))',1)
s=s.replace('overlay_move(10,Direction::Left),Some(9)','overlay_move(10,Direction::Left),Some(10)',1)
p.write_text(s,encoding="utf-8",newline="\n")
edit("build.rs",'        println!("cargo:rustc-link-lib=static=daiki_native_media");','        println!("cargo:rustc-link-lib=static=daiki_native_media");\n        println!("cargo:rustc-link-arg=-Wl,-rpath,@executable_path/Frameworks");')
p=root/"tvos/AetherBridge"
(p/"Sources/DaikiAetherBridge").mkdir(parents=True,exist_ok=True)
(p/"Package.swift").write_text('''// swift-tools-version: 6.1
import PackageDescription
let package = Package(
 name: "DaikiAetherBridge",
 platforms: [.tvOS("17.4")],
 products: [.library(name:"DaikiAetherBridge", type: .dynamic, targets:["DaikiAetherBridge"])],
 dependencies: [.package(url:"https://github.com/superuser404notfound/AetherEngine.git",exact:"7.87.0")],
 targets: [.target(name:"DaikiAetherBridge",dependencies:[.product(name:"AetherEngine",package:"AetherEngine")])]
)
''',encoding="utf-8",newline="\n")
(p/"Sources/DaikiAetherBridge/Bridge.swift").write_text(r'''
// Daiki Music — native spatial-audio path using the real LGPL AetherEngine 7.87.0.
// Only user-authorized files or media URLs are accepted. No catalogue downloader.
import Foundation
import UIKit
import AVFoundation
import os
import AetherEngine
private let activeFlag = OSAllocatedUnfairLock(initialState: false)
@MainActor private var currentPanel: SpatialPanel?
@_cdecl("daiki_aether_is_active")
public func daikiAetherIsActive() -> Int32 { activeFlag.withLock { $0 ? 1 : 0 } }
@_cdecl("daiki_aether_present")
public func daikiAetherPresent() -> Int32 {
    Task { @MainActor in
        if currentPanel != nil {return}
        guard let scene = UIApplication.shared.connectedScenes.compactMap({$0 as? UIWindowScene}).first(where:{$0.activationState == .foregroundActive}),
              let root = scene.windows.first(where:{$0.isKeyWindow})?.rootViewController else {return}
        var host = root
        while let top=host.presentedViewController {host=top}
        let panel=SpatialPanel()
        currentPanel=panel
        activeFlag.withLock { $0=true }
        panel.modalPresentationStyle = .overFullScreen
        panel.modalTransitionStyle = .crossDissolve
        host.present(panel,animated:true)
    }
    return 1
}
@MainActor final class SpatialPanel: UIViewController, UITextFieldDelegate {
    private var player:AetherEngine?
    private var loadTask:Task<Void,Never>?
    private var timer:Timer?
    private var selectedAtmos:Int?
    private let urlField=UITextField()
    private let status=UILabel()
    private let format=UILabel()
    private let timeline=UILabel()
    private let seekProgress=UIProgressView(progressViewStyle:.default)
    private var playButton:UIButton!
    private func button(_ title:String,_ fn:Selector)->UIButton {
        let b=UIButton(type:.system)
        var c=UIButton.Configuration.plain();c.title=title
        c.contentInsets=NSDirectionalEdgeInsets(top:12,leading:20,bottom:12,trailing:20)
        b.configuration=c
        b.addTarget(self,action:fn,for:.primaryActionTriggered)
        b.heightAnchor.constraint(equalToConstant:58).isActive=true
        return b
    }
    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor=UIColor.black.withAlphaComponent(0.22)
        let effect:UIVisualEffect
        if #available(tvOS 26.0,*) {effect=UIGlassEffect(style:.regular)}
        else {effect=UIBlurEffect(style:.dark)}
        let panel=UIVisualEffectView(effect:effect);panel.translatesAutoresizingMaskIntoConstraints=false
        panel.layer.cornerRadius=36;panel.clipsToBounds=true;view.addSubview(panel)
        let stack=UIStackView();stack.axis = .vertical;stack.spacing=18;stack.translatesAutoresizingMaskIntoConstraints=false
        panel.contentView.addSubview(stack)
        let title=UILabel();title.text="Audio espacial";title.font = .systemFont(ofSize:38,weight:.bold);stack.addArrangedSubview(title)
        let desc=UILabel();desc.text="AetherEngine 7.87.0 • Introduce una URL directa autorizada o un archivo local compatible.";desc.numberOfLines=0;desc.font = .systemFont(ofSize:21);stack.addArrangedSubview(desc)
        urlField.placeholder="https://… o file://…";urlField.borderStyle = .roundedRect;urlField.autocapitalizationType = .none;urlField.autocorrectionType = .no;urlField.keyboardType = .URL;urlField.delegate=self;urlField.heightAnchor.constraint(equalToConstant:62).isActive=true;stack.addArrangedSubview(urlField)
        stack.addArrangedSubview(button("Abrir audio",#selector(openSource)))
        for label in [status,format,timeline]{label.font = .systemFont(ofSize:21,weight:.medium);label.numberOfLines=0;stack.addArrangedSubview(label)}
        status.text="Sin pista";format.text="Atmos: no confirmado";timeline.text="00:00 / 00:00"
        stack.addArrangedSubview(seekProgress)
        let row=UIStackView();row.axis = .horizontal;row.distribution = .fillEqually;row.spacing=14
        row.addArrangedSubview(button("−15 s",#selector(backward)))
        playButton=button("Reproducir / pausa",#selector(toggle));row.addArrangedSubview(playButton)
        row.addArrangedSubview(button("+15 s",#selector(forward)))
        stack.addArrangedSubview(row)
        stack.addArrangedSubview(button("Cerrar audio espacial",#selector(closePanel)))
        NSLayoutConstraint.activate([
            panel.centerXAnchor.constraint(equalTo:view.centerXAnchor),panel.centerYAnchor.constraint(equalTo:view.centerYAnchor),
            panel.widthAnchor.constraint(equalTo:view.safeAreaLayoutGuide.widthAnchor,multiplier:0.72),
            stack.leadingAnchor.constraint(equalTo:panel.contentView.leadingAnchor,constant:32),stack.trailingAnchor.constraint(equalTo:panel.contentView.trailingAnchor,constant:-32),stack.topAnchor.constraint(equalTo:panel.contentView.topAnchor,constant:28),stack.bottomAnchor.constraint(equalTo:panel.contentView.bottomAnchor,constant:-28)
        ])
        timer=Timer.scheduledTimer(withTimeInterval:0.5,repeats:true){[weak self] _ in Task { @MainActor in self?.refresh() }}
    }
    @objc private func openSource(){
        let raw=(urlField.text ?? "").trimmingCharacters(in:.whitespacesAndNewlines)
        guard let url=URL(string:raw),let scheme=url.scheme?.lowercased(),["http","https","file"].contains(scheme) else {status.text="Introduce una URL de audio válida.";return}
        if url.isFileURL && !FileManager.default.fileExists(atPath:url.path){status.text="Archivo no encontrado en esta app.";return}
        loadTask?.cancel();player?.stop();selectedAtmos=nil
        status.text="Cargando fuente…";format.text="Atmos: comprobando"
        loadTask=Task { @MainActor [weak self] in
            guard let self else{return}
            do {
                let engine=try AetherEngine()
                self.player=engine;engine.backgroundPlaybackEnabled=true
                var opts=LoadOptions();opts.audioOnly=true;opts.confirmAtmos=true
                _=try await engine.load(url:url,options:opts)
                guard !Task.isCancelled, self.player === engine else {engine.stop();return}
                engine.play()
                self.refresh()
            }catch{if !Task.isCancelled{self.status.text="No se pudo reproducir la fuente autorizada.";self.format.text="Atmos no confirmado";self.player?.stop()}}
        }
    }
    private func time(_ seconds:Double)->String{let s=Int(seconds.isFinite ? max(0,min(seconds,999999)) : 0);return String(format:"%02d:%02d",s/60,s%60)}
    private func refresh(){
        guard let p=player else{return}
        status.text="Estado: \(String(describing:p.state))"
        if let atmos=p.audioTracks.first(where:{$0.isAtmos && $0.codec.lowercased()=="eac3"}){
            if selectedAtmos != atmos.id {selectedAtmos=atmos.id;p.selectAudioTrack(index:atmos.id)}
            format.text="Dolby Atmos E-AC-3/JOC detectado • confirma la salida en tu receptor."
        }else{format.text="Atmos no confirmado • "+(p.audioTracks.first?.codec ?? "desconocido")}
        timeline.text="\(time(p.currentTime)) / \(time(p.duration))"
        seekProgress.progress=p.duration>0 && p.currentTime.isFinite && p.duration.isFinite ? Float(max(0,min(1,p.currentTime/p.duration))) : 0
    }
    @objc private func backward(){seek(-15)}
    @objc private func forward(){seek(15)}
    private func seek(_ delta:Double){guard let p=player else{return};Task { @MainActor in await p.seek(to:max(0,min(p.duration,p.currentTime+delta)))}}
    @objc private func toggle(){player?.togglePlayPause()}
    @objc private func closePanel(){
        timer?.invalidate();timer=nil;loadTask?.cancel();player?.stop();player=nil
        activeFlag.withLock { $0=false }
        dismiss(animated:true){currentPanel=nil}
    }
    override func pressesBegan(_ presses:Set<UIPress>,with event:UIPressesEvent?){
        if presses.contains(where:{$0.type == .menu}) {closePanel();return}
        super.pressesBegan(presses,with:event)
    }
    func textFieldShouldReturn(_ textField:UITextField)->Bool {textField.resignFirstResponder();return true}
}
''',encoding="utf-8",newline="\n")
# Build the real package on the same free GitHub macOS runner. Include its runtime frameworks,
# SwiftPM resource bundles and license; never download a player executable at runtime.
(root/"tvos/build-aether.sh").write_text(r'''#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
base="$PWD"
dd="${RUNNER_TEMP:-/tmp}/daiki-aether-dd"
mkdir -p "$base/tvos/aether-output/Frameworks"
cd "$base/tvos/AetherBridge"
xcodebuild -resolvePackageDependencies -scheme DaikiAetherBridge -derivedDataPath "$dd" -destination 'generic/platform=tvOS'
xcodebuild -scheme DaikiAetherBridge -configuration Release -destination 'generic/platform=tvOS' -derivedDataPath "$dd" CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO COMPILER_INDEX_STORE_ENABLE=NO build
product="$dd/Build/Products/Release-appletvos"
test -d "$product"
python3 - "$product" "$base/tvos/aether-output" <<'PY'
from pathlib import Path
import sys,shutil
p,d=map(Path,sys.argv[1:])
f=d/"Frameworks"; f.mkdir(parents=True,exist_ok=True)
for x in p.rglob("*"):
 if x.is_dir() and x.suffix==".framework" and "PackageFrameworks" not in x.name:
  if any(parent.suffix in (".framework",".xcframework") for parent in x.parents if parent!=p):continue
  shutil.copytree(x,f/x.name,dirs_exist_ok=True,symlinks=True)
 elif x.is_file() and x.name=="libDaikiAetherBridge.dylib":
  shutil.copy2(x,f/x.name)
 elif x.is_dir() and x.suffix==".bundle" and not any(parent.suffix==".framework" for parent in x.parents):shutil.copytree(x,d/x.name,dirs_exist_ok=True,symlinks=True)
assert (f/"DaikiAetherBridge.framework/DaikiAetherBridge").is_file() or (f/"libDaikiAetherBridge.dylib").is_file(),"AetherEngine bridge product not found"
PY
for f in "$base/tvos/aether-output/Frameworks/"*.framework; do
  [[ -d "$f" ]] || continue
  name="$(basename "$f" .framework)"
  if [[ -f "$f/$name" ]]; then xcrun lipo -verify_arch arm64 "$f/$name"; fi
done
license="$(find "$dd/SourcePackages/checkouts" -maxdepth 2 -name LICENSE -ipath '*AetherEngine*/LICENSE' -print -quit)"
test -n "$license"
cp "$license" "$base/tvos/aether-output/AetherEngine-LICENSE"
cat > "$base/tvos/aether-output/AetherEngine-NOTICE" <<'NOTICE'
AetherEngine 7.87.0 / Vincent Herbst, LGPL-3.0 with Apple Store exception.
Source: https://github.com/superuser404notfound/AetherEngine/tree/7.87.0
Dependency source: https://github.com/superuser404notfound/FFmpegBuild and https://github.com/superuser404notfound/LibDovi.
Daiki's open integration: https://github.com/DaikiLevrone/aeri-tvos
Only the default core of AetherEngine is enabled; no optional proprietary/undocumented traits.
NOTICE
''',encoding="utf-8",newline="\n")
edit("tvos/build-ipa.sh",'cp LICENSE "$app/LICENSE"','''cp LICENSE "$app/LICENSE"
test -d tvos/aether-output/Frameworks
mkdir -p "$app/Frameworks"
cp -R tvos/aether-output/Frameworks/. "$app/Frameworks/"
for bundle in tvos/aether-output/*.bundle; do [[ -d "$bundle" ]] && cp -R "$bundle" "$app/" || true; done
cp tvos/aether-output/AetherEngine-LICENSE tvos/aether-output/AetherEngine-NOTICE "$app/"''')
p=root/"tvos/Info.plist";v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="11";v["CFBundleVersion"]="12";p.write_bytes(plistlib.dumps(v,sort_keys=False))
if sys.platform=="darwin":
 p=root/"tvos/DaikiTopShelf.appex/Info.plist";v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="11";v["CFBundleVersion"]="12";p.write_bytes(plistlib.dumps(v,sort_keys=False))
print("Build12: native Liquid Glass sidebar, compact controls, bundled AetherEngine audio route")

