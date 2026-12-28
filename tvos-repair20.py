from pathlib import Path
import plistlib
root=Path("source")
def edit(rel,replacements):
 p=root/rel
 s=p.read_text(encoding="utf-8")
 for old,new in replacements:
  assert s.count(old)==1,(rel,old[:80],s.count(old))
  s=s.replace(old,new,1)
 p.write_text(s,encoding="utf-8")
# Preserve the original Aeri authenticated feed. Official Google auth has library only.
edit("src/ui/google_tv.rs",[
('pub(super) fn library_matches(q:&str)->Vec<Track>{', '''pub(super) fn account_shelves()->Vec<Shelf>{
 let Ok(s)=state().lock()else{return vec![]};
 if s.account.refresh.is_empty(){return vec![]}
 s.groups.iter().filter(|(_,tracks)|!tracks.is_empty()).map(|(name,tracks)|shelf(name.clone(),tracks.clone())).collect()
}
pub(super) fn account_status()->(bool,String){
 state().lock().map(|s|(s.busy,s.status.clone())).unwrap_or((false,"Cuenta no disponible".into()))
}
pub(super) fn library_matches(q:&str)->Vec<Track>{'''),
('Duration::from_secs(900)','Duration::from_secs(3600)'),
('("fields","items(id,snippet(title,channelTitle,categoryId,thumbnails))")','("fields","nextPageToken,items(id,snippet(title,channelTitle,categoryId,thumbnails))")'),
('for list in lists.iter().take(20){if !active(g){break}', 'for list in lists.iter(){if !active(g){break}'),
('let result=c.get(ITEMS).bearer_auth(access).query(&[("part","snippet"),("playlistId",list.id.as_str()),("maxResults","50"),("fields","items(snippet(title,videoOwnerChannelTitle,resourceId(videoId),thumbnails))")]).send().await;\n  if let Ok(r)=result{if r.status().is_success(){if let Ok(v)=r.json::<Value>().await{if let Some(a)=v.get("items").and_then(Value::as_array){let tracks:Vec<Track>=a.iter().filter_map(track).collect();if !tracks.is_empty(){groups.push((list.title.clone(),tracks));update(g,ctx,|s|{s.personal=mix(groups.iter().map(|(_,ts)|ts.clone()).collect());s.groups=groups.clone();s.cached_home=None;});}}}}}', '''let result=pages(c,access,ITEMS,&[("part","snippet"),("playlistId",list.id.as_str()),("maxResults","50"),("fields","nextPageToken,items(snippet(title,videoOwnerChannelTitle,resourceId(videoId),thumbnails))")],g).await;
  match result {
   Ok(a)=>{let tracks:Vec<Track>=a.iter().filter_map(track).collect();if !tracks.is_empty(){groups.push((list.title.clone(),tracks));update(g,ctx,|s|{s.personal=mix(groups.iter().map(|(_,ts)|ts.clone()).collect());s.groups=groups.clone();s.cached_home=None;});}},
   Err(e)=>{if active(g){update(g,ctx,|s|s.status=format!("Sincronización parcial: {e}"));}break;}
  }'''),
('#[derive(Clone,Copy)] enum AccountAction', '''// An official Google connection is not the original Aeri account. Never send it to an unrelated sign-in screen.
pub(super) fn draw_library_tab(app:&mut App,ui:&mut egui::Ui,tab:super::LibTab)->bool{
 ensure(app.backend.data_dir(),ui.ctx());
 if !connected(){return false}
 if tab==super::LibTab::Playlists{return draw_library(app,ui)}
 if tab==super::LibTab::Downloads{return false}
 let Ok(s)=state().lock()else{return true};
 let busy=s.busy;let status=s.status.clone();
 let title=match tab{
  super::LibTab::Saved=>"Canciones de tus playlists",
  super::LibTab::Songs=>"Tus canciones favoritas",
  super::LibTab::History=>"Escuchado recientemente en Daiki Music",
  _=>"Biblioteca conectada",
 };
 let mut tracks:Vec<Track>=match tab{
  super::LibTab::Saved=>s.groups.iter().flat_map(|(_,ts)|ts.iter().cloned()).collect(),
  super::LibTab::Songs=>s.groups.iter().find(|(name,_)|name=="Tus canciones favoritas").map(|(_,ts)|ts.clone()).unwrap_or_default(),
  super::LibTab::History=>s.recent.clone(),
  _=>vec![],
 };
 let mut seen=std::collections::HashSet::new();tracks.retain(|t|seen.insert(t.id.clone()));drop(s);
 ui.label(egui::RichText::new(title).font(theme::semibold(24.)).color(theme::text()));
 if super::widgets::pill(ui,"Cuenta de Google",Some(theme::icon::CIRCLE_USER),false).clicked(){open(app.backend.data_dir(),ui.ctx());}
 if busy{ui.spinner();ui.label("Sincronizando tu biblioteca…");}
 if !status.is_empty(){ui.label(egui::RichText::new(status).color(theme::text_dim()));}
 if matches!(tab,super::LibTab::Saved|super::LibTab::Songs|super::LibTab::History){
   if tracks.is_empty()&&!busy{ui.label("No hay canciones disponibles en esta lista.");}
   if !tracks.is_empty()&&super::widgets::pill(ui,"Reproducir",Some(theme::icon::PLAY),true).clicked(){app.actions.push(Action::PlayFound(tracks.clone(),0));}
   for (i,t) in tracks.iter().enumerate(){
     let label=format!("{}  ·  {}",t.title,t.artist_line());
     if super::widgets::pill(ui,&label,None,false).clicked(){app.actions.push(Action::PlayFound(tracks.clone(),i));}
   }
 }else{
   ui.label("Esta sección de YouTube Music no está disponible mediante la API oficial de Google. Puedes ver tus playlists y favoritos.");
 }
 true
}
#[derive(Clone,Copy)] enum AccountAction'''),
])
edit("src/ui/pages.rs",[
('    let public_home=super::google_tv::connected() && !app.logged_in;\n    if app.home.as_ref().is_none_or(|h|app.home_loading&&h.shelves.is_empty()){placeholder(app,ui,now,3,CARD);return;}', '''    let google_only=super::google_tv::connected() && !app.logged_in;
    let account_shelves=if google_only{super::google_tv::account_shelves()}else{Vec::new()};
    if google_only {
        ui.label(RichText::new("Tu biblioteca · Google").font(theme::semibold(24.)).color(theme::text()));
        ui.label(RichText::new("El feed original de YouTube Music necesita su sesión original; estas son tus playlists y favoritos reales.").color(theme::text_dim()));
        if account_shelves.is_empty(){let (busy,status)=super::google_tv::account_status();if busy{ui.spinner();}ui.label(status);super::tv_navigation::home_counts(ui.ctx(),vec![]);return;}
    } else if app.home.as_ref().is_none_or(|h|app.home_loading&&h.shelves.is_empty()){placeholder(app,ui,now,3,CARD);return;}'''),
('    let shelves:Vec<(usize,&crate::model::Shelf)>=app.home.as_ref().map(|h|h.shelves.iter().enumerate().collect()).unwrap_or_default();',
 '    let shelves:Vec<(usize,&crate::model::Shelf)>=if google_only{account_shelves.iter().enumerate().collect()}else{app.home.as_ref().map(|h|h.shelves.iter().enumerate().collect()).unwrap_or_default()};'),
('    if public_home {ui.label(RichText::new("Inicio público · Tu biblioteca de Google está conectada.").color(theme::text_dim()));}', ''),
('    if !app.logged_in && tab==LibTab::Playlists && super::google_tv::draw_library(app,ui){return;}', '    if !app.logged_in && super::google_tv::draw_library_tab(app,ui,tab){return;}'),
('    let out = area.show(ui, |ui| {\n        ui.set_max_width', '''    let out = area.show(ui, |ui| {
        #[cfg(target_os="tvos")]
        if matches!(page,Page::Explore|Page::NewReleases|Page::Mood(_)){
            super::tv_navigation::tv_explore_scroll_fallback(ui);
        }
        ui.set_max_width'''),
])
# Actual focus must scroll even when the target is just outside the clip. Preserve all existing card actions.
edit("src/ui/widgets.rs",[
('    if jump{resp.request_focus();}\n    let activate=',
 '    if jump{resp.request_focus();}\n    if !home && resp.gained_focus() && !ui.is_rect_visible(rect){resp.scroll_to_me(Some(egui::Align::Center));}\n    let activate='),
('    let (rect, resp) = ui.allocate_exact_size(vec2(width, height), Sense::click());\n    if !ui.is_rect_visible(rect) {\n        return;\n    }\n    let resp = named(resp, &c.title)', '''    let (rect, resp) = ui.allocate_exact_size(vec2(width, height), Sense::click());
    #[cfg(target_os="tvos")]
    if resp.gained_focus() && !ui.is_rect_visible(rect){resp.scroll_to_me(Some(egui::Align::Center));}
    if !ui.is_rect_visible(rect) {return;}
    let resp = named(resp, &c.title)'''),
('    if cfg!(target_os = "tvos") {\n        if resp.has_focus()', '''    if cfg!(target_os = "tvos") {
        if resp.gained_focus() && resp.enabled(){resp.scroll_to_me(None);}
        if resp.has_focus()'''),
])
edit("src/ui/tv_navigation.rs",[
('fn key_of(raw:&egui::RawInput)->Option<egui::Key>{','''pub(super) fn tv_explore_scroll_fallback(ui:&Ui){
 let key=ui.input(|i|if i.key_pressed(egui::Key::ArrowDown){1.}else if i.key_pressed(egui::Key::ArrowUp){-1.}else{0.});
 if key==0.{return}
 let lost=ui.ctx().memory(|m|m.focused()).and_then(|id|ui.ctx().read_response(id)).is_none_or(|r|!r.rect.intersects(ui.clip_rect()));
 if lost {ui.scroll_with_delta(vec2(0.,-key*ui.clip_rect().height()*0.42));ui.ctx().request_repaint();}
}
fn key_of(raw:&egui::RawInput)->Option<egui::Key>{'''),
('int dummy that will not occur','')
] if False else [
('fn key_of(raw:&egui::RawInput)->Option<egui::Key>{','''pub(super) fn tv_explore_scroll_fallback(ui:&Ui){
 let key=ui.input(|i|if i.key_pressed(egui::Key::ArrowDown){1.}else if i.key_pressed(egui::Key::ArrowUp){-1.}else{0.});
 if key==0.{return}
 let lost=ui.ctx().memory(|m|m.focused()).and_then(|id|ui.ctx().read_response(id)).is_none_or(|r|!r.rect.intersects(ui.clip_rect()));
 if lost {ui.scroll_with_delta(vec2(0.,-key*ui.clip_rect().height()*0.42));ui.ctx().request_repaint();}
}
fn key_of(raw:&egui::RawInput)->Option<egui::Key>{'''),
('1=>"Permiso de cámara o micrófono no autorizado",2=>"Apple TV no confirmó la conexión del iPhone; vuelve a conectarlo"', '1=>"Permiso de cámara o micrófono no autorizado",2=>"No se detectó un dispositivo de continuidad tras esperar la conexión"'),
])
# Keep existing timeline; restore previous larger artwork geometry in the now-playing body only.
layout=root/"src/tvos_layout.rs"
with layout.open("a",encoding="utf8") as f:
 f.write('''
pub fn tv_lyrics_geometry_v20(w:f32,h:f32,overlay:f32,lyrics:bool)->(f32,f32,f32){
 let inner_w=(w-36.).max(1.);let inner_h=(h-16.).max(1.);
 let side=(inner_w*0.43*0.88).min((inner_h-180.).max(120.)*0.79);
 (if lyrics{18.+inner_w*0.215}else{w*0.5},8.+(inner_h-120.*overlay)*0.43,side)
}
#[cfg(test)] mod tv20_tests{
 use super::*;
 #[test]fn restores_larger_cover(){
   for (w,h) in [(960.,540.),(1280.,720.),(1920.,1080.),(3840.,2160.)]{
     let (x,y,s)=tv_lyrics_geometry_v20(w,h,0.,true);
     let (_,_,old)=tv_lyrics_geometry(w,h,0.,true);
     assert!(s>=old-0.5);assert!(x-s*0.5>=0.);assert!(y-s*0.5>=0.);
   }
 }
}
''')
edit("src/ui/nowplaying.rs",[
('      let (tx,ty,side)=crate::tvos_layout::tv_lyrics_geometry(area.width(),area.height(),alpha,lyrics_mode);','      let (tx,ty,side)=crate::tvos_layout::tv_lyrics_geometry_v20(area.width(),area.height(),alpha,lyrics_mode);'),
('      widgets::paint_song_cover(ui,art,&track,15.);\n      let title=', '      if !camera {widgets::paint_song_cover(ui,art,&track,15.);}\n      let title='),
('      let y=art.bottom()+16.;\n      ui.painter().galley', '      let y=if camera {area.top()+area.height()*0.72}else{art.bottom()+16.};\n      ui.painter().galley'),
('        let right=area.with_min_x(area.left()+area.width()*0.438).with_max_x(area.right()-area.width()*0.045).with_max_y(area.bottom()-164.*alpha);','''        let right=area.with_min_x(area.left()+area.width()*0.46).with_max_x(area.right()-area.width()*0.035).with_max_y(area.bottom()-164.*alpha);
        if camera {super::shell::smooth_hgradient(ui.painter(),right,Color32::TRANSPARENT,Color32::from_black_alpha(117));}'''),
])
# Camera: don't declare failed when picker dismissal arrives before successful device callback.
edit("tvos/native-media.m",[
('boolForKey:@"DaikiGoogleReset15Applied"','boolForKey:@"DaikiGoogleReset20Applied"'),
('forKey:@"DaikiGoogleReset15Applied"','forKey:@"DaikiGoogleReset20Applied"'),
('static int selectedCaptureMode;','static int selectedCaptureMode;\nstatic NSString *prePickerCameraUID;\nstatic BOOL pickerDidEnd;'),
(' if(selectedCaptureMode==2&&video){beginCamera(video,generation);return;}',' if(selectedCaptureMode==2&&!video)video=AVCaptureDevice.systemPreferredCamera;\n if(selectedCaptureMode==2&&video){beginCamera(video,generation);return;}'),
('-(void)continuityDevicePickerDidCancel:(AVContinuityDevicePickerViewController *)picker{ if(atomic_load(&captureState)==1){NSLog(@"Daiki Continuity picker ended without device");captureFail(2);} }','-(void)continuityDevicePickerDidCancel:(AVContinuityDevicePickerViewController *)picker{ if(atomic_load(&captureState)==1){NSLog(@"Daiki Continuity picker cancelled");captureStopMain(0);} }'),
(' if(atomic_load(&captureState)==1){unsigned g=atomic_load(&captureGeneration);dispatch_after(dispatch_time(DISPATCH_TIME_NOW,500*NSEC_PER_MSEC),dispatch_get_main_queue(),^{if(g==atomic_load(&captureGeneration)&&atomic_load(&captureState)==1)captureFail(2);});}', ''' pickerDidEnd=YES;
 if(atomic_load(&captureState)==1){
   unsigned g=atomic_load(&captureGeneration);
   // Dismissal can arrive before the hardware becomes available. Never treat it as an immediate failure.
   dispatch_after(dispatch_time(DISPATCH_TIME_NOW,15*NSEC_PER_SEC),dispatch_get_main_queue(),^{
     if(g!=atomic_load(&captureGeneration)||atomic_load(&captureState)!=1||!pickerDidEnd)return;
     AVCaptureDevice *video=AVCaptureDevice.systemPreferredCamera;
     if(selectedCaptureMode==2&&video&&(!prePickerCameraUID||![video.uniqueID isEqualToString:prePickerCameraUID])){
       atomic_store(&captureState,4);beginCamera(video,g);return;
     }
     captureFail(2);
   });
 }'''),
('connectSelected(generation,40);','connectSelected(generation,120);'),
(' selectedCaptureMode=mode;atomic_store(&captureState,1);',' selectedCaptureMode=mode;pickerDidEnd=NO;prePickerCameraUID=AVCaptureDevice.systemPreferredCamera.uniqueID;atomic_store(&captureState,1);'),
('if(!allowed){captureFail(1);return;}presentContinuityPicker(mode,generation);','''if(!allowed){captureFail(1);return;}
       // The user explicitly selected camera; reuse a system-connected camera when present.
       AVCaptureDevice *existing=(mode==2)?AVCaptureDevice.systemPreferredCamera:nil;
       if(existing){atomic_store(&captureState,4);beginCamera(existing,generation);}else{presentContinuityPicker(mode,generation);}'''),
])
# Upgrade plist only for existing product.
for p in (root/"tvos").rglob("*.plist"):
 try:d=plistlib.loads(p.read_bytes())
 except Exception:continue
 if d.get("CFBundleVersion") in ("18","19"):
  d["CFBundleVersion"]="20";p.write_bytes(plistlib.dumps(d))
print("V20 fixes applied, version preserved for one final device build")

