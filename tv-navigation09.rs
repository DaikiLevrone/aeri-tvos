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
enum Choice{Page(Page),Playing,Search}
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
  Choice::Page(p)=>{app.np_open=false;app.actions.push(Action::Go(p));}
  Choice::Search=>{app.np_open=false;app.actions.push(Action::Go(Page::Search(String::new())));app.search_refocus=true;}
  Choice::Playing=>{app.actions.push(Action::OpenNowPlaying(true));}
 }}
}

