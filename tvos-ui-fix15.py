from pathlib import Path
import sys,plistlib
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
def read(p):return (root/p).read_text(encoding='utf-8')
def write(p,s):(root/p).write_text(s,encoding='utf-8',newline='\n')
def edit(p,a,b):
 s=read(p);assert s.count(a)==1,(p,a[:120],s.count(a));write(p,s.replace(a,b,1))
# A private one-time logout only when installer explicitly supplies a reset flag.
edit('src/ui/google_tv.rs','fn configure(s:&mut State,dir:&Path){if !s.configured {if let Some(a)=load(dir).or_else(bundled_client){s.account=a;}s.configured=true;}}',r'''unsafe extern "C"{fn daiki_google_reset_pending()->i32;fn daiki_google_reset_done();}
fn reset_requested()->bool{
 #[cfg(target_os="tvos")]
 {
  let Some(path)=std::env::current_exe().ok().and_then(|p|p.parent().map(|p|p.join("google-tv-client.json")))else{return false};
  std::fs::read(path).ok().and_then(|v|serde_json::from_slice::<Value>(&v).ok()).and_then(|v|v.get("reset_session").and_then(Value::as_bool)).unwrap_or(false) && unsafe{daiki_google_reset_pending()!=0}
 }
 #[cfg(not(target_os="tvos"))]
 {false}
}
fn configure(s:&mut State,dir:&Path){
 if s.configured{return}
 if reset_requested(){
   let mut a=bundled_client().unwrap_or_default();a.refresh.clear();
   crate::vault::delete(STORE,dir);
   if !load(dir).is_some_and(|x|!x.refresh.is_empty()) || save(dir,&a).is_ok(){
      s.account=a;s.status="Sesión anterior cerrada. Inicia sesión desde cero.".into();
      unsafe{daiki_google_reset_done();}s.configured=true;return
   }
   s.status="No se pudo limpiar el llavero; inténtalo desde Cuenta.".into();
 }
 if let Some(a)=load(dir).or_else(bundled_client){s.account=a;}s.configured=true;
}''')
# Account: do not let settings steal the modal's selected row or consume its remote.
p='src/ui/google_tv.rs'
edit(p,' channel_name:String, personal:Vec<Track>, last_sync:Option<Instant>,',' channel_name:String, personal:Vec<Track>, last_sync:Option<Instant>, focus:usize,')
edit(p,'pub(super) fn open(dir:&Path,ctx:&egui::Context){\n ensure(dir,ctx);','pub(super) fn open(dir:&Path,ctx:&egui::Context){\n ensure(dir,ctx);')
# Lock account state across save and generation check to prevent a cancelled token returning after logout.
edit(p,'      if !active(g){return Err("Cancelado.".into())}\n      save(&dir,&a)?;\n      update(g,&ctx,|s|{s.account=a.clone();s.code=None;});','      {let mut s=state().lock().map_err(|_|"Cuenta no disponible.".to_owned())?;\n       if !active(g){return Err("Cancelado.".into())}\n       save(&dir,&a)?;s.account=a.clone();s.code=None;ctx.request_repaint();}')
s=read(p);anchor='pub(super) fn draw(app:&mut App,ctx:&egui::Context){';assert s.count(anchor)==1
s=s[:s.index(anchor)]+r'''
#[derive(Clone,Copy)] enum AccountAction{Connect,Refresh,Logout,Cancel,Close}
fn choices(s:&State)->Vec<(&'static str,AccountAction)>{
 let mut v=if !s.account.refresh.is_empty(){vec![("Actualizar cuenta",AccountAction::Refresh),("Cerrar sesión",AccountAction::Logout)]}
 else if s.busy{vec![("Cancelar autorización",AccountAction::Cancel)]}
 else{vec![("Iniciar sesión con Google",AccountAction::Connect)]};
 v.push(("Volver",AccountAction::Close));v
}
pub(super) fn is_open()->bool{state().lock().is_ok_and(|s|s.open)}
pub(super) fn route_key(ctx:&egui::Context,key:egui::Key)->bool{
 let Ok(mut s)=state().lock()else{return false};if !s.open{return false}
 let n=choices(&s).len();s.focus=s.focus.min(n.saturating_sub(1));
 match key{
  egui::Key::ArrowUp|egui::Key::ArrowLeft=>s.focus=s.focus.saturating_sub(1),
  egui::Key::ArrowDown|egui::Key::ArrowRight=>s.focus=(s.focus+1).min(n.saturating_sub(1)),
  egui::Key::Enter=>{ctx.data_mut(|d|{d.insert_temp(egui::Id::new("google-tv-activate"),true);});},
  egui::Key::Escape=>{ctx.data_mut(|d|{d.insert_temp(egui::Id::new("google-tv-close"),true);});},
  _=>return false
 }
 ctx.request_repaint();true
}
pub(super) fn draw(app:&mut App,ctx:&egui::Context){
 let Ok(mut s)=state().lock()else{return};if !s.open{return}
 let mut action=None;
 let list=choices(&s);s.focus=s.focus.min(list.len().saturating_sub(1));
 let screen=ctx.content_rect();
 let layer=egui::LayerId::new(egui::Order::Foreground,egui::Id::new("google-tv-account"));
 ctx.move_to_top(layer);
 let activate=ctx.data_mut(|d|d.remove_temp::<bool>(egui::Id::new("google-tv-activate")).unwrap_or(false));
 let back=ctx.data_mut(|d|d.remove_temp::<bool>(egui::Id::new("google-tv-close")).unwrap_or(false));
 egui::Area::new(layer.id).order(egui::Order::Foreground).fixed_pos(screen.min).constrain(false).show(ctx,|ui|{
  ui.set_min_size(screen.size());ui.painter().rect_filled(screen,0.,egui::Color32::from_rgb(12,12,16));
  let outer=screen.shrink2(egui::vec2((screen.width()*0.22).clamp(24.,220.),24.));
  let mut child=ui.new_child(egui::UiBuilder::new().max_rect(outer).layout(egui::Layout::top_down(egui::Align::Min)));
  child.set_clip_rect(outer);
  child.label(egui::RichText::new("Cuenta de Google").font(theme::bold(30.)).color(theme::text()));
  if !s.channel_name.is_empty(){child.label(egui::RichText::new(&s.channel_name).font(theme::semibold(24.)).color(theme::text()));}
  else if !s.account.refresh.is_empty(){child.label("Cuenta conectada");}
  child.label(egui::RichText::new("Biblioteca y playlists de tu cuenta • Acceso oficial").font(theme::regular(17.)).color(theme::text_dim()));
  if let Some((uri,code))=&s.code{
   child.add_space(8.);
   child.horizontal(|ui|{qr(ui,uri,(screen.height()*0.30).clamp(100.,220.));ui.add_space(20.);ui.vertical(|ui|{
    ui.label(egui::RichText::new("Escanea desde tu celular").font(theme::semibold(19.)));
    ui.label(egui::RichText::new(uri).font(theme::regular(14.)));
    ui.add_space(9.);ui.label("Introduce este código");ui.label(egui::RichText::new(code).font(theme::bold(32.)));
   });});
  }
  if s.busy{child.spinner();}
  if !s.status.is_empty(){child.label(egui::RichText::new(&s.status).font(theme::regular(15.)).color(theme::text_dim()));}
  child.add_space(10.);
  for(i,(label,a))in list.iter().enumerate(){
   let (r,resp)=child.allocate_exact_size(egui::vec2(child.available_width(),47.),egui::Sense::click());
   let selected=i==s.focus;
   child.painter().rect_filled(r,12.,if selected{egui::Color32::from_rgb(230,230,234)}else{theme::glass(0.06)});
   if selected{resp.request_focus();ctx.data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),resp.id));if activate{action=Some(*a);}}
   child.painter().text(r.left_center()+egui::vec2(15.,0.),egui::Align2::LEFT_CENTER,*label,theme::semibold(18.),if selected{egui::Color32::from_rgb(20,20,25)}else{theme::text()});
   if resp.clicked(){action=Some(*a);}
  }
 });
 if back{action=Some(AccountAction::Close);}
 let dir=app.backend.data_dir().to_path_buf();let mut job=None;
 match action{
  Some(AccountAction::Connect)=>{if valid_client(&s.account.id,&s.account.secret){job=Some(Job::Connect);}else{s.status="El cliente de Google no está incluido en esta instalación.".into();}},
  Some(AccountAction::Refresh)=>{job=Some(Job::Connect);},
  Some(AccountAction::Cancel)=>{GENERATION.fetch_add(1,Ordering::AcqRel);s.busy=false;s.code=None;s.status="Autorización cancelada.".into();s.focus=0;},
  Some(AccountAction::Logout)=>{
   GENERATION.fetch_add(1,Ordering::AcqRel);s.busy=false;s.code=None;
   let mut a=bundled_client().unwrap_or_else(||s.account.clone());a.refresh.clear();
   crate::vault::delete(STORE,&dir);
   if load(&dir).is_some_and(|x|!x.refresh.is_empty()) && save(&dir,&a).is_err(){
    s.status="No se pudo limpiar el llavero. Intenta cerrar sesión otra vez.".into();
   }else{
    s.account=a;s.lists.clear();s.items.clear();s.personal.clear();s.channel_name.clear();s.last_sync=None;s.selected=None;s.focus=0;
    s.status="Sesión cerrada. Puedes conectar otra cuenta.".into();
   }
  },
  Some(AccountAction::Close)=>{s.open=false;s.focus=0;if s.busy&&s.account.refresh.is_empty(){GENERATION.fetch_add(1,Ordering::AcqRel);s.busy=false;s.code=None;}},
  None=>{}
 }
 let a=s.account.clone();drop(s);if let Some(job)=job{start(ctx,dir,a,job);}
}
'''
write(p,s)
p='src/ui/tv_navigation.rs'
edit(p,' fn daiki_brand_set(enabled:i32);',' fn daiki_brand_set(enabled:i32);\n fn daiki_search_open(initial:*const std::ffi::c_char);\n fn daiki_search_take(out:*mut u8,capacity:usize)->i32;')
edit(p,'       super::shell::top_bar(app,ui);','       search_header(app,ui);')
edit(p,' if !app.settings_open{return}',' if !app.settings_open||super::google_tv::is_open(){return}')
edit(p,' let lyrics_active=app.np_open&&matches!(app.np_tab,super::NpTab::Lyrics|super::NpTab::UpNext|super::NpTab::Art);',' if super::google_tv::is_open(){if let Some(key)=key_of(raw){if super::google_tv::route_key(ctx,key){consume(raw,key);}}return;}\n let lyrics_active=app.np_open&&matches!(app.np_tab,super::NpTab::Lyrics|super::NpTab::UpNext|super::NpTab::Art);')
# Native UIKit keyboard prompted only by explicit search navigation/activation.
s=read(p);anchor='enum Choice{Page(Page),Playing,Search}'
assert s.count(anchor)==1
s=s.replace(anchor,r'''
fn search_header(app:&mut App,ui:&mut Ui){
 let mut bytes=[0u8;1024];let n=unsafe{daiki_search_take(bytes.as_mut_ptr(),bytes.len())};
 if n!=0{ui.ctx().data_mut(|d|d.remove::<bool>(Id::new("daiki-search-pending")));}
 if n>0&&n as usize<=bytes.len(){if let Ok(q)=std::str::from_utf8(&bytes[..n as usize]){
  let q=q.trim();if !q.is_empty(){app.search_text=q.to_owned();app.actions.push(Action::Go(Page::Search(q.to_owned())));}
 }}
 let mut activate=std::mem::take(&mut app.search_refocus);
 ui.horizontal(|ui|{
  header_button(app,ui);ui.add_space(14.);
  let (r,resp)=ui.allocate_exact_size(vec2((ui.available_width()-8.).clamp(160.,720.),52.),Sense::click());
  if activate{resp.request_focus();}
  let focused=resp.has_focus();let fg=if focused{Color32::from_rgb(23,23,27)}else{theme::text()};
  ui.painter().rect_filled(r,26.,if focused{Color32::from_rgb(236,236,240)}else{theme::glass(0.12)});
  if focused{ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),resp.id));}
  widgets::icon_at(ui,pos2(r.left()+24.,r.center().y),icon::SEARCH,20.,fg);
  let label=if app.search_text.trim().is_empty(){"Canciones, artistas y álbumes"}else{&app.search_text};
  let g=widgets::galley_wrapped(ui,label,theme::semibold(19.),fg,r.width()-64.,1);
  ui.painter().galley(pos2(r.left()+45.,r.center().y-g.size().y/2.),g,fg);
  if resp.clicked(){activate=true;}
 });
 if activate{
   if let Ok(q)=std::ffi::CString::new(app.search_text.as_str()){ui.ctx().data_mut(|d|d.insert_temp(Id::new("daiki-search-pending"),true));unsafe{daiki_search_open(q.as_ptr());}}
 }
 if ui.ctx().data(|d|d.get_temp::<bool>(Id::new("daiki-search-pending")).unwrap_or(false)){ui.ctx().request_repaint_after(std::time::Duration::from_millis(120));}
}
'''+anchor)
write(p,s)
# Blank search is a browse screen, not a backend request; original search route for actual queries.
p='src/ui/mod.rs'
edit(p,'            Page::Search(q) if self.search.as_ref().is_none_or(|s| &s.query != q) => Some(self.search_req(q)),','            Page::Search(q) if !q.trim().is_empty() && self.search.as_ref().is_none_or(|s| &s.query != q) => Some(self.search_req(q)),')
edit(p,'                    if response.gained_focus() { response.scroll_to_me(None); }\n                    let painted =','                    let painted =')
edit(p,'        if let Page::Search(q) = &page\n            && !self.logged_in','        if let Page::Search(q) = &page\n            && !q.trim().is_empty()\n            && !self.logged_in')
edit(p,'        if let Page::Search(q) = &self.page {\n            match self.scope_for(q) {','        if let Page::Search(q) = &self.page && !q.trim().is_empty() {\n            match self.scope_for(q) {')
# Central generic focus only for unhandled controls, no second outline on a decorated widget.
edit(p,'                    let hit = response.interact_rect.intersect(response.rect);','                    if !painted && response.gained_focus() { response.scroll_to_me(None); }\n                    let hit = response.interact_rect.intersect(response.rect);')
edit(p,'                    let r = visible.expand(2.0).intersect(ctx.viewport_rect().shrink(2.0));','                    let r = visible.intersect(ctx.viewport_rect());')
edit(p,'                        painter.rect_filled(visible, 7.0, Color32::from_white_alpha(22));\n                        painter.rect_stroke(r.shrink(2.0), 7.0, egui::Stroke::new(1.0, Color32::from_white_alpha(160)), egui::StrokeKind::Inside);','                        let radius=(r.height()*0.20).clamp(6.0,18.0);\n                        painter.rect_stroke(r, radius, egui::Stroke::new(2.0, Color32::from_white_alpha(210)), egui::StrokeKind::Inside);')
# Initial focus uses native UI; no desktop editor or loading error on an empty query.
p='src/ui/pages.rs'
edit(p,'fn search(app: &mut App, ui: &mut Ui, q: &str, now: f64) {\n','''fn search(app: &mut App, ui: &mut Ui, q: &str, now: f64) {
    #[cfg(target_os="tvos")]
    if q.trim().is_empty(){
        ui.label(RichText::new("Buscar música").font(theme::bold(30.)));
        ui.add_space(16.);
        ui.label(RichText::new("Búsquedas recientes").font(theme::semibold(22.)));
        let searches=app.recent_searches.clone();
        if searches.is_empty(){ui.label("Selecciona el campo para escribir con el mando o tu iPhone.");}
        for item in searches.into_iter().take(12){
            if pill(ui,&item,Some(icon::SEARCH),false).clicked(){app.actions.push(Action::Go(Page::Search(item)));}
        }
        return
    }
''')
# Single focus geometry; no extra selected Home card outline plus shared focus ring.
p='src/ui/widgets.rs'
edit(p,'            ui.painter().rect_filled(rect, radius, Color32::from_white_alpha(18));\n            ui.painter().rect_stroke(rect.shrink(0.75), radius, egui::Stroke::new(1.0, Color32::from_white_alpha(160)), egui::StrokeKind::Inside);','            let r=rect.intersect(ui.clip_rect());\n            if r.is_positive(){ui.painter().rect_stroke(r, radius.min(r.height()/2.0), egui::Stroke::new(2.0, Color32::from_white_alpha(210)), egui::StrokeKind::Inside);}')
edit(p,'    focus_ring(ui,&resp,target,if hero{18.}else{radius});','    if !selected {focus_ring(ui,&resp,target,if hero{18.}else{radius});}')
edit(p,'    if resp.has_focus() && crate::preset::active().app.controls.focus.is_none() {','    if !cfg!(target_os="tvos") && resp.has_focus() && crate::preset::active().app.controls.focus.is_none() {')
edit(p,'    #[cfg(target_os = "tvos")]\n    if shown&&rect.width()>=110.0&&rect.height()>=110.0{super::tv_navigation::cover_mark(ui,rect);}\n','')
# All grid cards retain exact image geometry on TV; focus surrounds the cover once.
edit(p,'    let img = Rect::from_center_size(rect.min + size / 2.0 - vec2(0.0, cl.lift_px * h), size * ((1.0 + (cl.hover_scale - 1.0) * h) * press));','    let img = if cfg!(target_os="tvos"){Rect::from_min_size(rect.min,size)}else{Rect::from_center_size(rect.min + size / 2.0 - vec2(0.0, cl.lift_px * h), size * ((1.0 + (cl.hover_scale - 1.0) * h) * press))};')
edit(p,'    if look.card_stroke > 0.0 && !c.round {','    if look.card_stroke > 0.0 && !c.round && !(cfg!(target_os="tvos") && resp.has_focus()) {')
edit(p,'    if cl.image_outline > 0.0 {','    if cl.image_outline > 0.0 && !(cfg!(target_os="tvos") && resp.has_focus()) {')
edit(p,'    // Play button rises into the corner on hover; on the playing item it stays up','    #[cfg(target_os="tvos")]\n    focus_ring(ui,&resp,img,radius);\n    // Play button rises into the corner on hover; on the playing item it stays up')
# Song rows were drawing a full hover border plus a narrow generic focus border.
edit(p,'        if outline > 0.0 && h > 0.0 {\n            ui.painter().rect_stroke(rect, rl.radius, egui::Stroke::new(1.0, theme::glass(outline * h)), egui::StrokeKind::Inside);','        if !cfg!(target_os="tvos") && outline > 0.0 && h > 0.0 {\n            ui.painter().rect_stroke(rect, rl.radius, egui::Stroke::new(1.0, theme::glass(outline * h)), egui::StrokeKind::Inside);')
edit(p,'    // While selecting, the cover only shows the song (clicks pick) and picked rows are tinted.','    #[cfg(target_os="tvos")]\n    focus_ring(ui,&resp,rect,rl.radius.max(10.0));\n    // While selecting, the cover only shows the song (clicks pick) and picked rows are tinted.')
# Move Daiki Music brand to background only, hidden whenever the timeline is shown.
p='src/ui/tv_navigation.rs'
s=read(p);start=s.index('pub(super) fn cover_mark(');end=s.index('#[derive(Clone,Copy,Default)] struct SettingCursor',start)
s=s[:start]+r'''pub(super) fn background_mark(ui:&Ui,area:Rect){
 if !brand_enabled(){return}
 let t=f64::from_bits(BRAND_CLOCK.load(std::sync::atomic::Ordering::Relaxed));
 let color=Color32::from_white_alpha((136.0+16.0*(t*0.8).sin()) as u8);
 let p=area.right_bottom()-vec2(23.,20.);
 let font=theme::semibold(17.);
 let g=ui.painter().layout_no_wrap("Daiki Music".into(),font,color);
 ui.painter().galley(p-g.size(),g,color);
}
'''+s[end:];write(p,s)
edit('src/ui/nowplaying.rs','    if alpha>0.01 {\n        let mut tools=ui.new_child','    if !controls && alpha<=0.01 {super::tv_navigation::background_mark(ui,area);}\n    if alpha>0.01 {\n        let mut tools=ui.new_child')
# Do not decorate the album cover in iPhone system artwork either.
p='tvos/native-media.m'
s=read(p);start=s.index('static UIImage *daikiBrandArtwork(');end=s.index('void daiki_brand_set(',start);s=s[:start]+'static UIImage *daikiBrandArtwork(UIImage *img) { return img; }\n'+s[end:];write(p,s)
# Native keyboard, ownership and cancellation, no external input capture. User types into UIKit only.
s=read(p);s+=r'''
int daiki_google_reset_pending(void){return ![NSUserDefaults.standardUserDefaults boolForKey:@"DaikiGoogleReset15Applied"];}
void daiki_google_reset_done(void){[NSUserDefaults.standardUserDefaults setBool:YES forKey:@"DaikiGoogleReset15Applied"];}
static BOOL daikiSearchOpen;
static NSData *daikiSearchResult;
static BOOL daikiSearchCancelled;
void daiki_search_open(const char *initial){
 NSString *value=[str(initial) copy];
 dispatch_async(dispatch_get_main_queue(), ^{
   if(daikiSearchOpen)return;
   daikiSearchOpen=YES;
   dispatch_after(dispatch_time(DISPATCH_TIME_NOW,(int64_t)(0.26*NSEC_PER_SEC)),dispatch_get_main_queue(), ^{
     UIViewController *c=daiki_root_controller();
     if(!c){@synchronized([UIApplication class]){daikiSearchOpen=NO;daikiSearchCancelled=YES;}return;}
     while(c.presentedViewController && !c.presentedViewController.isBeingDismissed)c=c.presentedViewController;
     UIAlertController *dialog=[UIAlertController alertControllerWithTitle:@"Buscar música" message:@"Canciones, artistas y álbumes" preferredStyle:UIAlertControllerStyleAlert];
     [dialog addTextFieldWithConfigurationHandler:^(UITextField *field){
       field.placeholder=@"Buscar";field.text=value;field.autocorrectionType=UITextAutocorrectionTypeNo;
       field.returnKeyType=UIReturnKeySearch;
     }];
     [dialog addAction:[UIAlertAction actionWithTitle:@"Buscar" style:UIAlertActionStyleDefault handler:^(UIAlertAction *a){
       NSString *q=[dialog.textFields.firstObject.text stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
       NSData *data=[q dataUsingEncoding:NSUTF8StringEncoding];
       @synchronized([UIApplication class]){daikiSearchResult=data;daikiSearchOpen=NO;daikiSearchCancelled=data.length==0;}
     }]];
     [dialog addAction:[UIAlertAction actionWithTitle:@"Cancelar" style:UIAlertActionStyleCancel handler:^(UIAlertAction *a){
       @synchronized([UIApplication class]){daikiSearchOpen=NO;daikiSearchCancelled=YES;}
     }]];
     [c presentViewController:dialog animated:YES completion:^{[dialog.textFields.firstObject becomeFirstResponder];}];
   });
 });
}
int daiki_search_take(unsigned char *out,size_t capacity){
 @synchronized([UIApplication class]){
   if(daikiSearchCancelled){daikiSearchCancelled=NO;return -1;}
   if(!daikiSearchResult)return 0;
   NSUInteger n=daikiSearchResult.length;
   if(n>capacity){daikiSearchResult=nil;return -1;}
   memcpy(out,daikiSearchResult.bytes,n);daikiSearchResult=nil;return (int)n;
 }
}
'''
write(p,s)
for rel in ['tvos/Info.plist','tvos/DaikiTopShelf.appex/Info.plist']:
 f=root/rel
 if f.exists():
  v=plistlib.loads(f.read_bytes());assert v['CFBundleVersion']=='14';v['CFBundleVersion']='15';f.write_bytes(plistlib.dumps(v,sort_keys=False))
print('Build15 UI: account remote ownership, native search, single focus, background branding')
