//! TV-first navigation: floating sidebar over a full-width content layer.
use egui::{Color32,Rect,Sense,Vec2,Ui,pos2,vec2,Align2,Id};
use super::{Action,App,Page,LibTab,widgets};
use crate::theme::{self,icon};
fn menu_id()->Id{Id::new("tv-floating-navigation")}
pub(super) fn show_menu(ctx:&egui::Context){
 ctx.data_mut(|d|{d.insert_temp(menu_id(),true);d.insert_temp(menu_id().with("first"),true);});
 ctx.request_repaint();
}
pub(super) fn header_button(_app:&mut App,ui:&mut Ui)->egui::Response{
 let (r,resp)=ui.allocate_exact_size(vec2(64.0,44.0),Sense::click());
 if home_cursor(ui.ctx()).zone==HomeZone::Header && home_cursor(ui.ctx()).pending {
    resp.request_focus();clear_home_pending(ui.ctx());
 }
 let focus=resp.has_focus();
 ui.painter().rect_filled(r,22.0,theme::glass(if focus{0.25}else{0.09}));
 if focus{
  ui.painter().rect_stroke(r.shrink(1.0),21.0,egui::Stroke::new(1.0,Color32::from_white_alpha(180)),egui::StrokeKind::Inside);
  ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),resp.id));
 }
 let key=Id::new("daiki-tv-original-logo");
 let tex=ui.ctx().data(|d|d.get_temp::<egui::TextureHandle>(key)).or_else(||{
  let img=image::load_from_memory(include_bytes!("../../tvos/daiki-music.png")).ok()?.to_rgba8();
  let t=ui.ctx().load_texture("daiki-tv-logo",egui::ColorImage::from_rgba_unmultiplied([img.width() as usize,img.height() as usize],&img),egui::TextureOptions::LINEAR);
  ui.ctx().data_mut(|d|d.insert_temp(key,t.clone()));Some(t)
 });
 if let Some(t)=tex{ui.painter().image(t.id(),Rect::from_center_size(pos2(r.left()+22.0,r.center().y),Vec2::splat(28.0)),Rect::from_min_max(pos2(0.,0.),pos2(1.,1.)),Color32::WHITE);}
 widgets::icon_at(ui,pos2(r.right()-13.0,r.center().y),icon::CHEVRON_DOWN,16.0,theme::text());
 if resp.clicked(){show_menu(ui.ctx());}
 if ui.ctx().data_mut(|d|{let k=menu_id().with("return");let b=d.get_temp::<bool>(k).unwrap_or(false);d.remove::<bool>(k);b}){resp.request_focus();}
 resp
}
pub(super) fn page(app:&mut App,ui:&mut Ui,now:f64){
 // Full-bleed root background is drawn before this function. Margins are only for controls.
 if app.queue_open && !app.np_open {
  egui::Panel::right("tv-queue").resizable(false).exact_size(300.0_f32.min(ui.available_width()*0.36))
   .frame(egui::Frame::new().fill(theme::panel(0.62)).corner_radius(20.0).outer_margin(egui::Margin::same(12)).inner_margin(egui::Margin::same(16)))
   .show_separator_line(false).show(ui,|ui|super::shell::queue_drawer(app,ui));
 }
 egui::CentralPanel::default()
  .frame(egui::Frame::new().inner_margin(egui::Margin{left:36,right:36,top:22,bottom:6}))
  .show(ui,|ui|{
   app.page_insets=[0.0,0.0];
   if matches!(app.page,Page::Search(_)) {
       super::shell::top_bar(app,ui);
   } else {
       ui.horizontal(|ui|{
           header_button(app,ui);
           ui.add_space(14.0);
           let title=match &app.page {
               Page::Home|Page::ListenAgain(_)=>"Inicio",
               Page::Explore|Page::NewReleases|Page::Mood(_)=>"Novedades",
               Page::Library(_)=>"Biblioteca",
               _=>""
           };
           if !title.is_empty(){ui.label(egui::RichText::new(title).font(theme::bold(30.0)).color(theme::text()));}
       });
   }
   ui.add_space(16.0);
   ui.scope_builder(egui::UiBuilder::new().scope_id(Id::unique("main-page")),|ui|super::pages::page(app,ui,now));
  });
}
enum Choice{Page(Page),Playing,Mini,Search}
pub(super) fn draw(app:&mut App,ctx:&egui::Context){
 if !ctx.data(|d|d.get_temp::<bool>(menu_id()).unwrap_or(false)){return;}
 let first=ctx.data_mut(|d|{let k=menu_id().with("first");let v=d.get_temp::<bool>(k).unwrap_or(false);d.remove::<bool>(k);v});
 let mut choice=None;
 let area=egui::Modal::default_area(menu_id()).anchor(Align2::LEFT_CENTER,vec2(24.0,0.0)).constrain(false);
 let frame=egui::Frame::new().fill(theme::panel(0.92)).corner_radius(26.0)
  .stroke(egui::Stroke::new(1.0,theme::glass(0.16))).inner_margin(egui::Margin::same(18));
 let modal=egui::Modal::new(menu_id()).area(area).frame(frame).backdrop_color(Color32::from_black_alpha(36)).show(ctx,|ui|{
  ui.set_width(270.0);
  ui.label(egui::RichText::new("Daiki Music").font(theme::bold(25.0)).color(theme::text()));
  ui.add_space(9.0);
  let options=[
   ("Buscar",icon::SEARCH,Choice::Search,matches!(app.page,Page::Search(_))),
   ("Inicio",icon::HOUSE,Choice::Page(Page::Home),matches!(app.page,Page::Home|Page::ListenAgain(_))),
   ("Novedades",icon::COMPASS,Choice::Page(Page::Explore),matches!(app.page,Page::Explore|Page::NewReleases|Page::Mood(_))),
   ("Biblioteca",icon::LIBRARY,Choice::Page(Page::Library(LibTab::Playlists)),matches!(app.page,Page::Library(_))),
   ("En reproducción",icon::PLAY,Choice::Playing,app.np_open),
   ("Mini reproductor",icon::PLAY,Choice::Mini,false),
   ("Ajustes",icon::GEAR,Choice::Page(Page::Settings),app.settings_open),
  ];
  ui.spacing_mut().item_spacing.y=5.0;
  for (i,(label,glyph,action,selected)) in options.into_iter().enumerate(){
   let (r,resp)=ui.allocate_exact_size(vec2(ui.available_width(),43.0),Sense::click());
   if first && (selected || i==1 && app.page==Page::Home){resp.request_focus();}
   let f=resp.has_focus();
   if f||selected{
    ui.painter().rect_filled(r,21.0,theme::glass(if f{0.27}else{0.1}));
    if f{ui.painter().rect_stroke(r.shrink(1.0),20.0,egui::Stroke::new(1.0,Color32::from_white_alpha(180)),egui::StrokeKind::Inside);
     ctx.data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),resp.id));}
   }
   widgets::icon_at(ui,pos2(r.left()+24.0,r.center().y),glyph,19.0,theme::text());
   ui.painter().text(pos2(r.left()+48.0,r.center().y),Align2::LEFT_CENTER,label,theme::semibold(16.0),theme::text());
   if resp.clicked(){choice=Some(action);}
  }
 });
 if modal.should_close() || choice.is_some(){
  ctx.data_mut(|d|{d.insert_temp(menu_id(),false);d.insert_temp(menu_id().with("return"),true);});
 }
 if let Some(c)=choice{match c{
  Choice::Page(p)=>{
      app.np_open=false;
      if p==Page::Home{set_home(ctx,HomeCursor::default());}
      if p==Page::Settings{set_settings(ctx,SettingCursor::default());}
      app.actions.push(Action::Go(p));
  }
  Choice::Search=>{app.np_open=false;app.actions.push(Action::Go(Page::Search(String::new())));app.search_refocus=true;}
  Choice::Playing=>{reset_lyrics(ctx);app.actions.push(Action::OpenNowPlaying(true));}
  Choice::Mini=>{
     app.np_open=false;app.settings_open=false;
     let mut c=home_cursor(ctx);c.zone=HomeZone::Mini;c.pending=true;set_home(ctx,c);
     ctx.data_mut(|d|d.remove::<bool>(menu_id().with("return")));
  }
 }}
}


// Explicit TV navigation zones. The cursor can reach an offscreen shelf before egui
// has a visible widget for it; the destination then scrolls both axes independently.
use crate::tvos_layout::{HomeCursor,HomeZone,Direction};
fn cursor_id()->Id{Id::new("daiki-tv-home-cursor")}
pub(super) fn home_cursor(ctx:&egui::Context)->HomeCursor{ctx.data(|d|d.get_temp::<HomeCursor>(cursor_id())).unwrap_or_default()}
fn set_home(ctx:&egui::Context,c:HomeCursor){ctx.data_mut(|d|d.insert_temp(cursor_id(),c));ctx.request_repaint();}
pub(super) fn clear_home_pending(ctx:&egui::Context){let mut c=home_cursor(ctx);c.pending=false;set_home(ctx,c);}
pub(super) fn home_counts(ctx:&egui::Context,counts:Vec<usize>){ctx.data_mut(|d|d.insert_temp(cursor_id().with("counts"),counts));}
pub(super) fn take_home_activate(ctx:&egui::Context)->bool{ctx.data_mut(|d|d.remove_temp::<bool>(cursor_id().with("activate")).unwrap_or(false))}
pub(super) fn focus_mini(ctx:&egui::Context,resp:&egui::Response){
 let mut c=home_cursor(ctx);
 if c.zone==HomeZone::Mini && c.pending {resp.request_focus();c.pending=false;set_home(ctx,c);}
}
fn note_texture(ctx:&egui::Context)->Option<egui::TextureHandle>{
 let id=Id::new("daiki-tv-original-logo");
 ctx.data(|d|d.get_temp::<egui::TextureHandle>(id)).or_else(||{
   let img=image::load_from_memory(include_bytes!("../../tvos/daiki-music.png")).ok()?.to_rgba8();
   let tex=ctx.load_texture("daiki-tv-logo",egui::ColorImage::from_rgba_unmultiplied([img.width() as usize,img.height() as usize],&img),egui::TextureOptions::LINEAR);
   ctx.data_mut(|d|d.insert_temp(id,tex.clone()));Some(tex)
 })
}
pub(super) fn cover_mark(ui:&Ui,cover:Rect){
 if let Some(tex)=note_texture(ui.ctx()){
    let side=(cover.width().min(cover.height())*0.13).clamp(18.0,43.0);
    let r=Rect::from_min_size(pos2(cover.right()-side-9.0,cover.bottom()-side-9.0),Vec2::splat(side));
    ui.painter().rect_filled(r,side*0.23,Color32::from_black_alpha(160));
    ui.painter().image(tex.id(),r.shrink(2.0),Rect::from_min_max(pos2(0.,0.),pos2(1.,1.)),Color32::from_white_alpha(220));
 }
}
#[derive(Clone,Copy,Default)] struct SettingCursor{page:u8,index:usize,pending:bool}
fn setting_id()->Id{Id::new("daiki-tv-settings")}
fn settings_cursor(ctx:&egui::Context)->SettingCursor{ctx.data(|d|d.get_temp::<SettingCursor>(setting_id())).unwrap_or_default()}
fn set_settings(ctx:&egui::Context,c:SettingCursor){ctx.data_mut(|d|d.insert_temp(setting_id(),c));ctx.request_repaint();}
#[derive(Clone,Copy)] enum SettingAction{Page(u8),Back,Google,Auto,Quality,Background,Pulse,SpeedUp,SpeedDown,BrightUp,BrightDown,LyricSizeUp,LyricSizeDown,Roman,Translate,OffsetEarlier,OffsetLater,OffsetReset,Rate,Close}
fn yes(b:bool)->String{if b{"Activado"}else{"Desactivado"}.into()}
pub(super) fn settings(app:&mut App,ctx:&egui::Context){
 if !app.settings_open{return}
 let mut c=settings_cursor(ctx);
 let screen=ctx.content_rect();
 let layer=egui::LayerId::new(egui::Order::Foreground,setting_id());
 ctx.move_to_top(layer);
 let row=|label:&'static str,value:String,a:SettingAction|(label,value,a);
 let val=|v:f32|format!("{:.0}%",v*100.0);
 let delta=format!("{:+.1} s",app.lyric_prefs.global_offset);
 let list=match c.page{
  1=>vec![row("Volver",String::new(),SettingAction::Back),row("Mis playlists de Google","Conectar / importar".into(),SettingAction::Google)],
  2=>vec![row("Volver",String::new(),SettingAction::Back),row("Reproducción automática",yes(app.autoplay),SettingAction::Auto),row("Audio de alta calidad",yes(app.high_quality),SettingAction::Quality)],
  3=>vec![row("Volver",String::new(),SettingAction::Back),row("Aumentar tamaño de letra",val(app.lyric_prefs.text_scale),SettingAction::LyricSizeUp),row("Reducir tamaño de letra",val(app.lyric_prefs.text_scale),SettingAction::LyricSizeDown),row("Romanización",yes(app.show_roman),SettingAction::Roman),row("Traducción",yes(app.show_trans),SettingAction::Translate),row("Adelantar letras 0,1 s",delta.clone(),SettingAction::OffsetEarlier),row("Retrasar letras 0,1 s",delta,SettingAction::OffsetLater),row("Restablecer sincronización","Automática".into(),SettingAction::OffsetReset)],
  4=>vec![row("Volver",String::new(),SettingAction::Back),row("Fondo animado",yes(app.anim_bg),SettingAction::Background),row("Pulso con la música",yes(app.reactive_bg),SettingAction::Pulse),row("Aumentar velocidad",val(app.bg_speed),SettingAction::SpeedUp),row("Reducir velocidad",val(app.bg_speed),SettingAction::SpeedDown),row("Aumentar brillo",val(app.bg_brightness),SettingAction::BrightUp),row("Reducir brillo",val(app.bg_brightness),SettingAction::BrightDown),row("Alta frecuencia también al navegar",yes(app.high_refresh),SettingAction::Rate)],
  _=>vec![row("Cuenta y biblioteca",String::new(),SettingAction::Page(1)),row("Reproducción",String::new(),SettingAction::Page(2)),row("Letras y sincronización",String::new(),SettingAction::Page(3)),row("Apariencia",String::new(),SettingAction::Page(4)),row("Cerrar ajustes",String::new(),SettingAction::Close)],
 };
 c.index=c.index.min(list.len().saturating_sub(1));
 ctx.data_mut(|d|d.insert_temp(setting_id().with("count"),list.len()));
 let mut picked=None;
 egui::Area::new(setting_id()).order(egui::Order::Foreground).fixed_pos(screen.min).constrain(false).show(ctx,|ui|{
  ui.set_min_size(screen.size());
  ui.painter().rect_filled(screen,0.0,Color32::from_rgb(12,12,14));
  let r=screen.shrink2(vec2((screen.width()*0.16).clamp(28.0,180.0),32.0));
  let mut child=ui.new_child(egui::UiBuilder::new().max_rect(r).layout(egui::Layout::top_down(egui::Align::Min)));
  child.set_clip_rect(r);
  child.label(egui::RichText::new(match c.page{1=>"Cuenta y biblioteca",2=>"Reproducción",3=>"Letras y sincronización",4=>"Apariencia",_=>"Ajustes"}).font(theme::bold(32.0)).color(theme::text()));
  child.add_space(15.0);
  egui::ScrollArea::vertical().id_salt(("tv-settings",c.page)).auto_shrink([false,false]).show(&mut child,|ui|{
   ui.spacing_mut().item_spacing.y=7.0;
   for(i,(label,value,act))in list.iter().enumerate(){
    let(r,resp)=ui.allocate_exact_size(vec2(ui.available_width(),55.0),Sense::click());
    if i==c.index{
      if c.pending||!resp.has_focus(){resp.request_focus();resp.scroll_to_me(None);}
      ui.painter().rect_filled(r,14.0,theme::glass(0.21));
      ui.painter().rect_stroke(r.shrink(1.0),14.0,egui::Stroke::new(1.0,Color32::from_white_alpha(155)),egui::StrokeKind::Inside);
      ctx.data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),resp.id));
      if ctx.data_mut(|d|d.remove_temp::<bool>(setting_id().with("activate")).unwrap_or(false)){picked=Some(*act);}
    }else{ui.painter().rect_filled(r,14.0,theme::glass(0.045));}
    ui.painter().text(pos2(r.left()+20.0,r.center().y),Align2::LEFT_CENTER,*label,theme::semibold(19.0),theme::text());
    ui.painter().text(pos2(r.right()-38.0,r.center().y),Align2::RIGHT_CENTER,value,theme::regular(16.0),theme::text_dim());
    widgets::icon_at(ui,pos2(r.right()-17.0,r.center().y),icon::CHEVRON_RIGHT,17.0,theme::text_dim());
    if resp.clicked(){picked=Some(*act);}
   }
  });
 });
 c.pending=false;
 if let Some(a)=picked {
  use SettingAction::*;
  match a{
   Page(p)=>{c=SettingCursor{page:p,index:0,pending:true};},
   Back=>{c=SettingCursor{page:0,index:c.page.saturating_sub(1) as usize,pending:true};},
   Close=>app.settings_open=false,
   Google=>super::google_tv::open(app.backend.data_dir(),ctx),
   Auto=>app.autoplay=!app.autoplay,
   Quality=>{app.high_quality=!app.high_quality;app.backend.set_high_quality(app.high_quality);},
   Background=>app.anim_bg=!app.anim_bg,Pulse=>app.reactive_bg=!app.reactive_bg,
   SpeedUp=>app.bg_speed=(app.bg_speed+0.25).min(3.0),SpeedDown=>app.bg_speed=(app.bg_speed-0.25).max(0.25),
   BrightUp=>app.bg_brightness=(app.bg_brightness+0.1).min(2.0),BrightDown=>app.bg_brightness=(app.bg_brightness-0.1).max(0.5),
   LyricSizeUp=>app.lyric_prefs.text_scale=(app.lyric_prefs.text_scale+0.1).min(1.8),
   LyricSizeDown=>app.lyric_prefs.text_scale=(app.lyric_prefs.text_scale-0.1).max(0.6),
   Roman=>app.show_roman=!app.show_roman,Translate=>app.show_trans=!app.show_trans,
   OffsetEarlier=>app.lyric_prefs.global_offset=(app.lyric_prefs.global_offset-0.1).max(-5.0),
   OffsetLater=>app.lyric_prefs.global_offset=(app.lyric_prefs.global_offset+0.1).min(5.0),
   OffsetReset=>{app.lyric_prefs.global_offset=0.0;app.lyric_clock=Default::default();},
   Rate=>app.high_refresh=!app.high_refresh,
  }
 }
 ctx.data_mut(|d|d.insert_temp(setting_id(),c));
}
#[derive(Clone,Copy,Default,PartialEq)] pub(super) enum LyricZone{#[default] Lyrics,Controls(usize)}
#[derive(Clone,Copy,Default)] pub(super) struct LyricCommand{pub step:i32,pub seek:bool,pub resume:bool}
fn lyr_id()->Id{Id::new("daiki-tv-lyrics-zone")}
pub(super) fn lyric_zone(ctx:&egui::Context)->LyricZone{ctx.data(|d|d.get_temp::<LyricZone>(lyr_id())).unwrap_or_default()}
fn set_lyric_zone(ctx:&egui::Context,z:LyricZone){ctx.data_mut(|d|d.insert_temp(lyr_id(),z));ctx.request_repaint();}
pub(super) fn reset_lyrics(ctx:&egui::Context){set_lyric_zone(ctx,LyricZone::Lyrics);ctx.data_mut(|d|{d.insert_temp(lyr_id().with("command"),LyricCommand{resume:true,..Default::default()});d.insert_temp(lyr_id().with("manual"),false);});}
pub(super) fn take_lyric_command(ctx:&egui::Context)->LyricCommand{ctx.data_mut(|d|d.remove_temp::<LyricCommand>(lyr_id().with("command")).unwrap_or_default())}
pub(super) fn tvar_manual(ctx:&egui::Context,on:bool){ctx.data_mut(|d|d.insert_temp(lyr_id().with("manual"),on));}
fn lyric_command(ctx:&egui::Context,c:LyricCommand){ctx.data_mut(|d|d.insert_temp(lyr_id().with("command"),c));ctx.request_repaint();}
pub(super) fn playback_controls(app:&mut App,ui:&mut Ui){
 let zone=lyric_zone(ui.ctx());
 let actions=[(icon::SKIP_BACK,"Anterior"),(if app.playing(){icon::PAUSE}else{icon::PLAY},"Pausa o reproducir"),(icon::SKIP_FORWARD,"Siguiente"),(icon::X,"Cerrar letras")];
 ui.horizontal_centered(|ui|{
  ui.spacing_mut().item_spacing.x=14.;
  for(i,(g,_))in actions.into_iter().enumerate(){
   let(r,resp)=ui.allocate_exact_size(vec2(52.0,48.0),Sense::click());
   let selected=zone==LyricZone::Controls(i);
   ui.painter().rect_filled(r,24.0,theme::glass(if selected{0.25}else{0.08}));
   if selected {resp.request_focus();ui.painter().rect_stroke(r.shrink(1.),24.0,egui::Stroke::new(1.,Color32::from_white_alpha(150)),egui::StrokeKind::Inside);ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),resp.id));}
   widgets::icon_at(ui,r.center(),g,24.0,theme::text());
   if resp.clicked(){match i{0=>app.prev(),1=>app.toggle(),2=>app.next(),_=>{app.np_tab=super::NpTab::Art;reset_lyrics(ui.ctx());}}}
  }
 });
}
fn key_of(raw:&egui::RawInput)->Option<egui::Key>{
 raw.events.iter().find_map(|e|match e{egui::Event::Key{key,pressed:true,..} if matches!(key,egui::Key::ArrowUp|egui::Key::ArrowDown|egui::Key::ArrowLeft|egui::Key::ArrowRight|egui::Key::Enter|egui::Key::Escape)=>Some(*key),_=>None})
}
fn consume(raw:&mut egui::RawInput,key:egui::Key){raw.events.retain(|e|!matches!(e,egui::Event::Key{key:k,..} if *k==key));}
pub(super) fn route_remote(app:&mut App,ctx:&egui::Context,raw:&mut egui::RawInput,held_down:bool){
 let lyrics_active=app.np_open&&app.np_tab==super::NpTab::Lyrics;
 let prev=ctx.data(|d|d.get_temp::<bool>(lyr_id().with("active"))).unwrap_or(false);
 if lyrics_active!=prev{reset_lyrics(ctx);ctx.data_mut(|d|d.insert_temp(lyr_id().with("active"),lyrics_active));}
 if ctx.data(|d|d.get_temp::<bool>(menu_id()).unwrap_or(false)) || egui::Popup::is_any_open(ctx) || ctx.memory(|m|m.top_modal_layer()).is_some(){return;}
 if app.settings_open && !app.np_open {
  let Some(key)=key_of(raw)else{return};
  let mut c=settings_cursor(ctx);let count=ctx.data(|d|d.get_temp::<usize>(setting_id().with("count"))).unwrap_or(5);
  match key{
   egui::Key::ArrowUp=>c.index=c.index.saturating_sub(1),
   egui::Key::ArrowDown=>c.index=(c.index+1).min(count.saturating_sub(1)),
   egui::Key::Enter=>{ctx.data_mut(|d|d.insert_temp(setting_id().with("activate"),true));},
   egui::Key::Escape if c.page!=0=>{c=SettingCursor{page:0,index:c.page.saturating_sub(1) as usize,pending:true};},
   _=>return
  }
  c.pending=true;set_settings(ctx,c);consume(raw,key);return;
 }
 if app.np_open && app.np_tab==super::NpTab::Lyrics && app.shown_video().is_none(){
  let Some(key)=key_of(raw)else{return};
  let z=lyric_zone(ctx);
  match(z,key){
   (LyricZone::Lyrics,egui::Key::ArrowUp)=>lyric_command(ctx,LyricCommand{step:-1,..Default::default()}),
   (LyricZone::Lyrics,egui::Key::ArrowDown)=>lyric_command(ctx,LyricCommand{step:1,..Default::default()}),
   (LyricZone::Lyrics,egui::Key::Enter)=>lyric_command(ctx,LyricCommand{seek:true,..Default::default()}),
   (LyricZone::Lyrics,egui::Key::ArrowLeft)=>{reset_lyrics(ctx);set_lyric_zone(ctx,LyricZone::Controls(1));},
   (LyricZone::Lyrics,egui::Key::Escape) if ctx.data(|d|d.get_temp::<bool>(lyr_id().with("manual")).unwrap_or(false))=>reset_lyrics(ctx),
   (LyricZone::Controls(i),egui::Key::ArrowLeft)=>set_lyric_zone(ctx,LyricZone::Controls(i.saturating_sub(1))),
   (LyricZone::Controls(i),egui::Key::ArrowRight) if i<3=>set_lyric_zone(ctx,LyricZone::Controls(i+1)),
   (LyricZone::Controls(_),egui::Key::ArrowRight|egui::Key::ArrowDown)=>{set_lyric_zone(ctx,LyricZone::Lyrics);},
   _=>return
  }
  consume(raw,key);return;
 }
 if !matches!(app.page,Page::Home)||app.np_open||app.queue_open{return;}
 let mut c=home_cursor(ctx);
 if held_down && c.zone!=HomeZone::Mini{
   c.zone=HomeZone::Mini;c.pending=true;set_home(ctx,c);consume(raw,egui::Key::ArrowDown);return;
 }
 let Some(key)=key_of(raw)else{return};
 let dir=match key{egui::Key::ArrowUp=>Direction::Up,egui::Key::ArrowDown=>Direction::Down,egui::Key::ArrowLeft=>Direction::Left,egui::Key::ArrowRight=>Direction::Right,
  egui::Key::Enter=>{match c.zone{
   HomeZone::Header=>show_menu(ctx),
   HomeZone::Cards=>{ctx.data_mut(|d|d.insert_temp(cursor_id().with("activate"),true));},
   HomeZone::Mini=>return,
  }consume(raw,key);ctx.request_repaint();return;},_=>return};
 if c.zone==HomeZone::Mini&&!matches!(dir,Direction::Up){return;}
 let counts=ctx.data(|d|d.get_temp::<Vec<usize>>(cursor_id().with("counts"))).unwrap_or_default();
 if c.zone==HomeZone::Cards&&c.col==0&&dir==Direction::Left{c.zone=HomeZone::Header;c.pending=true;set_home(ctx,c);show_menu(ctx);consume(raw,key);return;}
 c=crate::tvos_layout::move_home(c,dir,&counts);set_home(ctx,c);consume(raw,key);
}
