from pathlib import Path
import plistlib
root=Path("source")
def edit(rel,old,new,n=1):
 p=root/rel;s=p.read_text(encoding='utf-8-sig');assert s.count(old)==n,(rel,old[:100],s.count(old))
 p.write_text(s.replace(old,new),encoding='utf8',newline='\n')
def block(rel,begin,end,new):
 p=root/rel;s=p.read_text(encoding='utf8');a=s.index(begin);b=s.index(end,a)
 p.write_text(s[:a]+new+s[b:],encoding='utf8',newline='\n')
nav='src/ui/tv_navigation.rs';pages='src/ui/pages.rs';google='src/ui/google_tv.rs';layout='src/tvos_layout.rs'
# Compare 01-menu vs reference 06: native glass must inherit a light trait.
edit('tvos/native-media.m','self.view.backgroundColor=[UIColor colorWithWhite:0 alpha:0.23];','self.overrideUserInterfaceStyle=UIUserInterfaceStyleLight;\n    self.view.backgroundColor=[UIColor colorWithWhite:0 alpha:0.13];')
edit('tvos/native-media.m','effect=[UIBlurEffect effectWithStyle:UIBlurEffectStyleDark];','effect=[UIBlurEffect effectWithStyle:UIBlurEffectStyleLight];')
edit('tvos/native-media.m','UIVisualEffectView *panel=[[UIVisualEffectView alloc] initWithEffect:effect];','UIVisualEffectView *panel=[[UIVisualEffectView alloc] initWithEffect:effect];\n    panel.overrideUserInterfaceStyle=UIUserInterfaceStyleLight;\n    panel.contentView.backgroundColor=[UIColor colorWithWhite:1 alpha:0.24];')
# Header chevron readable against light background. Settings stays dark with white ink.
edit(nav,'icon::CHEVRON_LEFT,h*0.44,Color32::from_gray(220)','icon::CHEVRON_LEFT,h*0.44,Color32::from_gray(35)')
edit('src/ui/mod.rs','let light = (cfg!(target_os="tvos") || self.light_pages(&ctx)) && !self.fullscreen;',
'let light = (if cfg!(target_os="tvos"){!self.settings_open}else{self.light_pages(&ctx)}) && !self.fullscreen;')
# 04-BIBLIOTECA: reliably follow focus, independent right-pane rows and genuine groups.
edit(nav,'ui.available_width()*0.22).resizable(false)','ui.available_width()*0.18).resizable(false)')
block(nav,'fn tv_library_sidebar(app:&mut App,ui:&mut Ui,tab:LibTab){','fn search_header(',r'''fn tv_library_sidebar(app:&mut App,ui:&mut Ui,tab:LibTab){
    ui.spacing_mut().item_spacing.y=6.;
    let categories=[(LibTab::History,"Escuchado recientemente",icon::MUSIC),(LibTab::Playlists,"Playlists",icon::LIBRARY),(LibTab::Artists,"Artistas",icon::CIRCLE_USER),(LibTab::Albums,"Álbumes",icon::MUSIC),(LibTab::Saved,"Canciones",icon::MUSIC),(LibTab::Songs,"Favoritos",icon::HEART),(LibTab::Downloads,"Descargas",icon::MUSIC),(LibTab::Uploads,"Subidas",icon::MUSIC),(LibTab::Podcasts,"Podcasts",icon::MUSIC)];
    let mut change=None;
    for(t,label,glyph) in categories{
        if t==LibTab::Podcasts&&!app.show_podcasts{continue;}
        let(r,resp)=ui.allocate_exact_size(vec2(ui.available_width(),40.),Sense::click());
        let f=resp.has_focus();
        if f{ui.painter().rect_filled(r,20.,Color32::WHITE);ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),resp.id));}
        else if t==tab{ui.painter().rect_filled(r,20.,Color32::from_white_alpha(95));}
        let fg=Color32::from_gray(28);
        widgets::icon_at(ui,r.left_center()+vec2(21.,0.),glyph,18.,fg);
        let g=widgets::galley_wrapped(ui,label,theme::semibold(16.),fg,r.width()-51.,1);
        ui.painter().galley(r.left_center()+vec2(38.,-g.size().y/2.),g,fg);
        if (f||resp.clicked())&&t!=tab{change=Some(t);}
    }
    if let Some(t)=change{app.page=Page::Library(t);app.page_loaded();ui.ctx().request_repaint();}
}
''')
# Force only a genuine artist/album grouping from received metadata, not made-up entries.
helper=r'''fn tv_google_song_rows(app:&mut App,ui:&mut egui::Ui,tracks:&[Track]){
 use egui::{Color32,Rect,Sense,vec2,Align2};
 let w=ui.available_width();let h=(w*0.057).clamp(49.,82.);
 for(i,t)in tracks.iter().enumerate(){
   let(r,resp)=ui.allocate_exact_size(vec2(w,h),Sense::click());
   if resp.gained_focus(){resp.scroll_to_me(Some(egui::Align::Center));}
   if !ui.is_rect_visible(r){continue;}
   let focus=resp.has_focus();let fg=theme::text();
   if focus{ui.painter().rect_filled(r,12.,Color32::WHITE);ui.ctx().data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),resp.id));}
   else{ui.painter().line_segment([r.left_bottom()+vec2(h,0.),r.right_bottom()],egui::Stroke::new(0.8,Color32::from_black_alpha(29)));}
   let cover=Rect::from_min_size(r.min+vec2(5.,5.),egui::Vec2::splat(h-10.));
   super::widgets::paint_song_cover(ui,cover,t,6.);
   let name=super::widgets::galley_wrapped(ui,&t.title,theme::semibold(18.),fg,w-h-120.,1);
   let artist=super::widgets::galley_wrapped(ui,&t.artist_line(),theme::regular(15.),theme::text_dim(),w-h-120.,1);
   ui.painter().galley(r.min+vec2(h+9.,8.),name,fg);
   ui.painter().galley(r.min+vec2(h+9.,h*0.52),artist,theme::text_dim());
   if let Some(s)=t.duration{ui.painter().text(r.right_center()-vec2(18.,0.),Align2::RIGHT_CENTER,format!("{}:{:02}",s/60,s%60),theme::regular(16.),theme::text_dim());}
   if resp.clicked(){app.actions.push(Action::PlayFound(tracks.to_vec(),i));}
 }
}
fn tv_google_groups(app:&mut App,ui:&mut egui::Ui,tracks:Vec<Track>,albums:bool){
 use egui::{Color32,Rect,Sense,vec2};
 let selected=egui::Id::new(("tv-google-group24",albums));
 let mut groups:Vec<(String,Vec<Track>)>=Vec::new();
 for t in tracks{
   let name=if albums{t.album.as_ref().map(|a|a.name.clone()).filter(|x|!x.is_empty())}else{t.artists.first().map(|a|a.name.clone()).filter(|x|!x.is_empty())};
   let Some(name)=name else{continue;};
   if let Some((_,ts))=groups.iter_mut().find(|(n,_)|n==&name){ts.push(t);}else{groups.push((name,vec![t]));}
 }
 groups.sort_by_key(|(n,_)|n.to_lowercase());
 let current=ui.ctx().data(|d|d.get_temp::<String>(selected));
 if let Some(name)=current{
   if let Some((_,ts))=groups.iter().find(|(n,_)|n==&name){
     if super::widgets::pill(ui,"Volver",None,false).clicked(){ui.ctx().data_mut(|d|d.remove::<String>(selected));}
     ui.heading(&name);tv_google_song_rows(app,ui,ts);return;
   }
 }
 if groups.is_empty(){ui.label("No hay metadatos de esta categoría en la biblioteca conectada.");return;}
 let gap=16.;let w=((ui.available_width()-gap*4.)/5.).max(80.);
 ui.horizontal_wrapped(|ui|{
   ui.spacing_mut().item_spacing=vec2(gap,15.);
   for (name,ts) in groups{
    let(r,resp)=ui.allocate_exact_size(vec2(w,w+40.),Sense::click());
    if resp.gained_focus(){resp.scroll_to_me(Some(egui::Align::Center));}
    if !ui.is_rect_visible(r){continue;}
    let art=Rect::from_min_size(r.min,egui::Vec2::splat(w));
    if let Some(t)=ts.first(){super::widgets::paint_song_cover(ui,art,t,if albums{10.}else{w/2.});}
    if resp.has_focus(){ui.painter().rect_stroke(art.expand(2.),12.,egui::Stroke::new(3.,Color32::WHITE),egui::StrokeKind::Outside);ui.ctx().data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),resp.id));}
    let g=super::widgets::galley_wrapped(ui,&name,theme::semibold(16.),theme::text(),w,1);
    ui.painter().galley(r.min+vec2(0.,w+7.),g,theme::text());
    if resp.clicked(){ui.ctx().data_mut(|d|d.insert_temp(selected,name.clone()));}
   }
 });
}
'''
edit(google,'pub(super) fn draw_library(app:&mut App,ui:&mut egui::Ui)->bool{',helper+'pub(super) fn draw_library(app:&mut App,ui:&mut egui::Ui)->bool{')
edit(google,'''  for (i,t) in tracks.iter().enumerate(){let title=format!("{}  ·  {}",t.title,t.artist_line());
   if super::widgets::pill(ui,&title,None,false).clicked(){app.actions.push(Action::PlayFound(tracks.clone(),i));}}''','  tv_google_song_rows(app,ui,&tracks);')
edit(google,'  super::LibTab::History=>s.recent.clone(),\n  _=>vec![],','  super::LibTab::History=>s.recent.clone(),\n  super::LibTab::Artists|super::LibTab::Albums=>s.groups.iter().flat_map(|(_,ts)|ts.iter().cloned()).collect(),\n  _=>vec![],')
edit(google,'  super::LibTab::History=>"Escuchado recientemente en Daiki Music",\n  _=>"Biblioteca conectada",','  super::LibTab::History=>"Escuchado recientemente",\n  super::LibTab::Artists=>"Artistas",super::LibTab::Albums=>"Álbumes",\n  _=>"Biblioteca conectada",')
edit(google,'''   for (i,t) in tracks.iter().enumerate(){
     let label=format!("{}  ·  {}",t.title,t.artist_line());
     if super::widgets::pill(ui,&label,None,false).clicked(){app.actions.push(Action::PlayFound(tracks.clone(),i));}
   }
 }else{''','''   tv_google_song_rows(app,ui,&tracks);
 }else if matches!(tab,super::LibTab::Artists|super::LibTab::Albums){
   tv_google_groups(app,ui,tracks,tab==super::LibTab::Albums);
 }else{''')
# Search 10-BUSCAR: field under badge; native input still available on activation.
edit(nav,''' ui.horizontal(|ui|{
   header_button(app,ui);ui.add_space(12.);
   let (r,resp)=ui.allocate_exact_size(vec2((ui.available_width()-205.).max(160.),48.),Sense::click());''',''' header_button(app,ui);ui.add_space(9.);
 ui.horizontal(|ui|{
   let (r,resp)=ui.allocate_exact_size(vec2(ui.available_width().max(160.),48.),Sense::click());''')
edit(nav,'if resp.has_focus(){Color32::from_gray(238)}else{theme::glass(0.11)}','if resp.has_focus(){Color32::from_white_alpha(160)}else{Color32::TRANSPARENT}')
edit(nav,'theme::semibold(21.),fg,r.width()-60.,1','theme::semibold(27.),fg,r.width()-60.,1')
edit(nav,'   if widgets::pill(ui,"Teclado del iPhone",None,false).clicked(){native=true;}','')
edit(nav,'if resp.gained_focus()||resp.clicked()', 'if resp.gained_focus()||resp.clicked()') if False else None
edit(pages,'if matches!(page,Page::Explore|Page::NewReleases|Page::Mood(_)){','if matches!(page,Page::Explore|Page::NewReleases|Page::Mood(_)|Page::Search(_)|Page::Library(_)){')
edit(pages,'let recent=app.recent_searches.clone();','let recent:Vec<String>=app.recent_searches.iter().filter(|q|!matches!(q.as_str(),"radio música"|"vídeos musicales"|"karaoke canciones")).cloned().collect();')
edit(pages,'let active=response.has_focus();let r=if active{slot}else{slot.shrink(5.)};','if response.gained_focus(){response.scroll_to_me(Some(egui::Align::Center));}\n        let active=response.has_focus();let r=if active{slot}else{slot.shrink(5.)};')
# Real section presentation, remove redundant heading and desktop chips above editorial rail.
block(pages,'    let reference_section=match q{','    let rows=Rows::new(app,now);','''    let reference_section=if section{Some(q)}else{None};
''')
edit(pages,'widgets::paint_cover(ui,img,&c.thumbs,10.,1.);','widgets::paint_cover_wide(ui,img,&c.thumbs,10.,1.);')
edit('src/ui/widgets.rs','fn paint_cover_wide(ui: &Ui, rect: Rect, thumbs: &[Thumb], radius: f32, zoom: f32) {','pub(super) fn paint_cover_wide(ui: &Ui, rect: Rect, thumbs: &[Thumb], radius: f32, zoom: f32) {')
edit(pages,'let label=widgets::galley_wrapped(ui,"NOVEDAD",','let label=widgets::galley_wrapped(ui,match &c.target{Target::Album(_)=>"ÁLBUM",Target::Playlist(_)=>"PLAYLIST",Target::Artist(_)=>"ARTISTA",Target::Song(_)=>"CANCIÓN"},')
edit(pages,'let width=if large{(avail-gap)*0.49}else{(avail-gap*5.)/6.};','let width=if large{if id=="tv-radio-editorial"{(avail-gap*2.)/3.}else{(avail-gap)*0.49}}else{(avail-gap*5.)/6.};')
edit(pages,'''        tv_editorial_heading(ui,title);
        tv_editorial_rail(ui,"tv-section-editorial",&source,true,&mut app.actions);
        if !r.playlists.is_empty(){tv_editorial_heading(ui,"Selecciones");tv_editorial_rail(ui,"tv-section-playlists",&r.playlists,false,&mut app.actions);}
        if !video&&!r.albums.is_empty(){tv_editorial_heading(ui,"Álbumes");tv_editorial_rail(ui,"tv-section-albums",&r.albums,false,&mut app.actions);}
        return;''','''        let radio=q=="radio música";
        if radio{
          let stations=if r.playlists.is_empty(){source.as_slice()}else{r.playlists.as_slice()};
          tv_editorial_rail(ui,"tv-radio-stations",stations,false,&mut app.actions);
          tv_editorial_heading(ui,"Selecciones de radio");
          tv_editorial_rail(ui,"tv-radio-editorial",&source,true,&mut app.actions);
        }else{
          tv_editorial_rail(ui,"tv-section-editorial",&source,true,&mut app.actions);
        }
        let grid_title=if video{"Más vídeos musicales"}else if radio{"Más selecciones"}else{"Hecho para cantar"};
        tv_editorial_heading(ui,grid_title);
        let cards=if video{source.as_slice()}else if !r.playlists.is_empty(){r.playlists.as_slice()}else{source.as_slice()};
        let gap=ui.available_width()*0.018;let w=(ui.available_width()-gap*5.)/6.;
        ui.horizontal_wrapped(|ui|{ui.spacing_mut().item_spacing=vec2(gap,14.);for c in cards{widgets::tv_home_card(ui,c,w,false,false,false,false,&mut app.actions);}});
        if !video&&!r.albums.is_empty(){tv_editorial_heading(ui,"Álbumes");tv_editorial_rail(ui,"tv-section-albums",&r.albums,false,&mut app.actions);}
        return;''')
# Timeline 03: use measured reference proportions, neutral controls on remote activity.
edit(nav,'let visible_top=[3usize,4,5,6];','let visible_top=[4usize,5,6];')
edit(nav,'let x=match i{3=>0.75,4=>0.81,5=>0.87,_=>0.93};','let x=match i{4=>0.842,5=>0.892,_=>0.942};')
edit(nav,'let d=(area.height()*0.067).clamp(29.,80.);let size=vec2(d,d);','let d=(area.height()*0.067).clamp(29.,80.);let size=vec2(d,d);')
edit(nav,'crate::tvos_layout::reference_timeline_v21(area.width(),area.height(),bsel)','crate::tvos_layout::reference_timeline_v24(area.width(),area.height(),bsel)')
edit(nav,'Color32::from_white_alpha(224));','Color32::from_white_alpha(if bsel{230}else{150}));')
edit(nav,'if bsel{ui.painter().line_segment([pos2(marker,bar.top()-1.),pos2(marker,bar.bottom()+1.)],egui::Stroke::new(2.,Color32::WHITE));}','ui.painter().line_segment([pos2(marker,bar.top()-1.),pos2(marker,bar.bottom()+1.)],egui::Stroke::new(1.2,Color32::from_white_alpha(if bsel{255}else{160})));')
edit(nav,'let fill=if selected{Color32::from_rgb(239,239,242)}else{theme::glass(if active{0.31}else{0.13})};','let toggled=active&&matches!(i,10|11);let fill=if selected||toggled{Color32::from_rgb(239,239,242)}else{Color32::from_white_alpha(if active{64}else{34})};')
edit(nav,'let color=if selected{Color32::from_rgb(30,30,34)}else if enabled{theme::text()}else{Color32::from_white_alpha(95)};','let color=if selected||toggled{Color32::from_rgb(30,30,34)}else if enabled{Color32::WHITE}else{Color32::from_white_alpha(95)};')
# Replace faux microphone/phone and lyric glyphs with compact symbol shapes.
block(nav,'      8=>{let phone=Rect::from_center_size','      _=>widgets::icon_at',r'''      4=>{widgets::icon_at(ui,r.center(),icon::MIC_VOCAL,r.height()*0.46,color);
         let a=r.center()+vec2(r.width()*0.25,-r.height()*0.22);let l=r.width()*0.08;
         p.line_segment([a-vec2(l,0.),a+vec2(l,0.)],egui::Stroke::new(1.5,color));
         p.line_segment([a-vec2(0.,l),a+vec2(0.,l)],egui::Stroke::new(1.5,color));},
      8=>{widgets::icon_at(ui,r.center(),icon::MIC_VOCAL,r.height()*0.52,color);},
      9=>{let c=r.center();let z=r.height()*0.083;
         p.circle_filled(c-vec2(r.width()*0.12,z),z,color);p.circle_filled(c+vec2(r.width()*0.12,-z),z,color);
         p.rect_filled(Rect::from_center_size(c+vec2(0.,z*1.7),vec2(r.width()*0.43,z*1.5)),z,color);},
      10=>{let b=Rect::from_center_size(r.center(),vec2(r.width()*0.49,r.height()*0.35));
         p.rect_filled(b,5.,color);
         p.add(egui::Shape::convex_polygon(vec![b.left_bottom()+vec2(4.,-1.),b.left_bottom()+vec2(4.,5.),b.left_bottom()+vec2(11.,-1.)],color,egui::Stroke::NONE));
         p.circle_filled(b.center()-vec2(4.,0.),1.4,fill);p.circle_filled(b.center()+vec2(4.,0.),1.4,fill);},
''')
edit(nav,'"Cantar con cámara".into(),"Volver".into()','"Cantar con cámara".into(),"Traducción y pronunciación".into(),"Volver".into()')
edit(nav,'(2,7)=>set_overlay_menu(ctx,5),','(2,7)=>set_overlay_menu(ctx,5),\n      (2,8)=>set_overlay_menu(ctx,1),')
edit(nav,'}else{set_lyric_zone(ctx,LyricZone::Controls(1));if let Some(k)=key{consume(raw,k);}}','}else{set_lyric_zone(ctx,LyricZone::Controls(12));if let Some(k)=key{consume(raw,k);}}')
edit(nav,'if key==egui::Key::Enter {control_action(app,ctx,i);}','if key==egui::Key::Enter {if i==12{set_lyric_zone(ctx,LyricZone::Controls(7));}else{control_action(app,ctx,i);}}')
edit(nav,'crate::tvos_layout::overlay_move(i,dir)','crate::tvos_layout::overlay_move_v24(i,dir)')
p=root/layout;s=p.read_text(encoding='utf8')
s+='''
pub fn reference_timeline_v24(w:f32,h:f32,focused:bool)->(f32,f32,f32,f32){
 (w*0.026,w*0.974,h*0.85,h*if focused{0.014}else{0.010})
}
pub fn tv_lyrics_geometry_v24(w:f32,h:f32,overlay:f32,lyrics:bool)->(f32,f32,f32){
 let t=overlay.clamp(0.,1.);
 let side=if lyrics{(w*(0.28-0.018*t)).min(h*0.50)}else{(w*0.35).min(h*0.60)};
 (if lyrics{w*0.214}else{w*0.5},h*(0.44-0.027*t),side)
}
pub fn overlay_move_v24(i:usize,d:Direction)->Option<usize>{
 match(i,d){
 (12,Direction::Up)=>Some(5),(12,Direction::Down)=>Some(7),(12,Direction::Left|Direction::Right)=>Some(7),
 (4..=6,Direction::Left)=>Some(i.saturating_sub(1).max(4)),
 (4..=6,Direction::Right)=>Some((i+1).min(6)),
 _=>overlay_move(i,d)
 }
}
#[cfg(test)] mod reference24_checks {
 use super::*;
 #[test]fn measured_cover_and_timeline(){
  for(w,h)in[(960.,540.),(1280.,720.),(1920.,1080.),(3840.,2160.)]{
   let(x,y,s)=tv_lyrics_geometry_v24(w,h,1.,true);
   assert!((x/w-0.214).abs()<0.001);assert!((y/h-0.413).abs()<0.001);assert!(s/w<=0.263);
   let(l,r,b,t)=reference_timeline_v24(w,h,false);
   assert!((r-l)/w>0.94);assert!((b/h-0.85).abs()<0.001);assert!(t/h>=0.009);
   assert_eq!(overlay_move_v24(4,Direction::Left),Some(4));
   assert_eq!(overlay_move_v24(12,Direction::Down),Some(7));
  }
 }
}
'''
p.write_text(s,encoding='utf8',newline='\n')
edit('src/ui/nowplaying.rs','let (tx,ty,side)=crate::tvos_layout::tv_lyrics_geometry_v20(area.width(),area.height(),alpha,lyrics_mode);','let (tx,ty,side)=crate::tvos_layout::tv_lyrics_geometry_v24(area.width(),area.height(),alpha,lyrics_mode);')
edit('src/ui/nowplaying.rs','area.with_min_x(area.left()+area.width()*0.46).with_max_x(area.right()-area.width()*0.035).with_max_y(area.bottom()-164.*alpha)','area.with_min_x(area.left()+area.width()*0.445).with_max_x(area.right()-area.width()*0.035).with_min_y(area.top()+area.height()*0.075*alpha).with_max_y(area.bottom()-164.*alpha)')

# Move keyboard focus into real category rail, not scroll invisibly.
edit(nav,'let focused=resp.has_focus();\n      if focused{ui.painter().rect_filled(r,13.,Color32::from_gray(238));','''let focused=resp.has_focus();
      if focused&&ui.input(|i|i.key_pressed(egui::Key::ArrowDown)){ui.ctx().data_mut(|d|d.insert_temp(Id::new("tv-search-enter-grid24"),true));}
      if focused{ui.painter().rect_filled(r,13.,Color32::from_gray(238));''')
edit(pages,'if response.gained_focus(){response.scroll_to_me(Some(egui::Align::Center));}\n        let active=response.has_focus();','''if title=="DJ Mixes"&&ui.ctx().data_mut(|d|{let id=egui::Id::new("tv-search-enter-grid24");let a=d.get_temp::<bool>(id).unwrap_or(false);d.remove::<bool>(id);a}){response.request_focus();}
        if response.gained_focus(){response.scroll_to_me(Some(egui::Align::Center));}
        let active=response.has_focus();''')
edit(pages,'else{widgets::tv_home_card(ui,c,width,false,false,false,false,acts);}',
'''else{let jump=ui.ctx().data_mut(|d|{let id=egui::Id::new("tv-search-enter-grid24");let v=d.get_temp::<bool>(id).unwrap_or(false);d.remove::<bool>(id);v});widgets::tv_home_card(ui,c,width,false,false,jump,false,acts);}''')
edit(pages,'''           if let ShelfKind::Cards(cards)=&s.kind {
              cards.iter().find(|c|!c.thumbs.is_empty()&&terms.iter().any(|t|shelf.contains(t)||c.title.to_lowercase().contains(t)))
           }else{None}''','''           match &s.kind{
            ShelfKind::Cards(cards)=>cards.iter().find(|c|!c.thumbs.is_empty()&&terms.iter().any(|t|shelf.contains(t)||c.title.to_lowercase().contains(t))).map(|c|c.thumbs.as_slice()),
            ShelfKind::Songs{tracks,..}=>tracks.iter().find(|t|!t.thumbs.is_empty()&&terms.iter().any(|term|shelf.contains(term)||t.title.to_lowercase().contains(term))).map(|t|t.thumbs.as_slice()),
           }''')
edit(pages,'if let Some(card)=found{\n          widgets::paint_cover(ui,r,&card.thumbs,14.,1.0);','if let Some(thumbs)=found{\n          widgets::paint_cover(ui,r,thumbs,14.,1.0);')
edit(pages,'''          draw.circle_filled(r.right_center()-vec2(r.width()*0.23,0.),r.height()*0.41,Color32::from_white_alpha(35));
          draw.circle_stroke(r.right_center()-vec2(r.width()*0.23,0.),r.height()*0.29,egui::Stroke::new(5.,Color32::from_white_alpha(65)));
          widgets::icon_at(ui,r.right_center()-vec2(r.width()*0.23,0.),icon::MUSIC,r.height()*0.44,Color32::from_white_alpha(185));''','''          let seed=title.as_bytes().iter().fold(0u32,|h,b|h.wrapping_mul(31).wrapping_add(*b as u32));
          let c=r.right_center()-vec2(r.width()*0.23,0.);
          match seed%4{
           0=>{for n in 0..5{draw.circle_stroke(c,(n as f32+1.)*r.height()*0.1,egui::Stroke::new(5.,Color32::from_white_alpha(60)));}},
           1=>{for n in 0..7{let h=r.height()*(0.2+0.6*((seed.wrapping_add(n*31)%100) as f32/100.));let bar=Rect::from_center_size(c+vec2((n as f32-3.)*r.width()*0.055,0.),vec2(r.width()*0.036,h));draw.rect_filled(bar,6.,Color32::from_white_alpha(85));}},
           2=>{for n in 0..5{let x=r.left()+r.width()*(0.46+n as f32*0.12);draw.line_segment([pos2(x,r.bottom()),pos2(x+r.width()*0.25,r.top())],egui::Stroke::new(r.height()*0.07,Color32::from_white_alpha(61)));}},
           _=>{for n in 0..5{let pos=c+vec2((n as f32-2.)*r.width()*0.055,(n as f32-2.)*r.height()*0.12);draw.circle_filled(pos,r.height()*(0.11+n as f32*0.045),Color32::from_white_alpha(45));}}
          }''')


for p in (root/'tvos').rglob('*.plist'):
 try:d=plistlib.loads(p.read_bytes())
 except Exception:continue
 if d.get('CFBundleVersion')=='23':
  d['CFBundleVersion']='24';p.write_bytes(plistlib.dumps(d))
print('V24 E2E visual corrections applied')
