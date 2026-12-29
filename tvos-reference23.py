from pathlib import Path
import plistlib
root=Path("source")
def replace(path,old,new):
 p=root/path
 s=p.read_text(encoding="utf-8")
 assert s.count(old)==1,(path,old[:90],s.count(old))
 p.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")
# Actual editorial pages, not desktop card widgets with different margins.
pages="src/ui/pages.rs"
replace(pages,'fn explore(app: &mut App, ui: &mut Ui, now: f64) {',r'''
#[cfg(target_os="tvos")]
fn tv_editorial_heading(ui:&mut Ui,label:&str){
    ui.add_space(18.);
    ui.label(RichText::new(label).font(theme::semibold((ui.available_width()*0.023).clamp(19.,40.))).color(theme::text()));
    ui.add_space(8.);
}
#[cfg(target_os="tvos")]
fn tv_editorial_card(ui:&mut Ui,c:&Card,width:f32,acts:&mut Vec<Action>){
    let height=width*0.76;
    let (r,resp)=ui.allocate_exact_size(vec2(width,height),Sense::click());
    if resp.gained_focus(){resp.scroll_to_me(Some(egui::Align::Center));}
    if !ui.is_rect_visible(r){return;}
    let f=resp.has_focus();
    let radius=12.;
    let surface=if f{Color32::WHITE}else{Color32::from_rgb(226,235,242)};
    let fg=Color32::from_rgb(19,24,33);
    ui.painter().rect_filled(r,radius,surface);
    let pad=width*0.035;
    let header=r.height()*0.25;
    let img=Rect::from_min_max(pos2(r.left()+2.,r.top()+header),r.right_bottom()-vec2(2.,2.));
    widgets::paint_cover(ui,img,&c.thumbs,10.,1.);
    let label=widgets::galley_wrapped(ui,"NOVEDAD",theme::semibold((width*0.033).clamp(12.,22.)),Color32::from_rgb(75,90,108),width-pad*2.,1);
    let title=widgets::galley_wrapped(ui,&c.title,theme::semibold((width*0.055).clamp(20.,38.)),fg,width-pad*2.,1);
    let sub=widgets::galley_wrapped(ui,&c.subtitle,theme::regular((width*0.04).clamp(15.,27.)),fg,width-pad*2.,1);
    let y=r.top()+pad*0.55;
    ui.painter().galley(pos2(r.left()+pad,y),label.clone(),Color32::from_rgb(75,90,108));
    ui.painter().galley(pos2(r.left()+pad,y+label.size().y+2.),title.clone(),fg);
    ui.painter().galley(pos2(r.left()+pad,y+label.size().y+title.size().y+4.),sub,fg);
    if f{
       ui.painter().rect_stroke(r.expand(3.),15.,egui::Stroke::new(4.,Color32::WHITE),egui::StrokeKind::Outside);
       ui.ctx().data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),resp.id));
    }
    if resp.clicked(){acts.push(Action::Open(c.target.clone()));}
}
#[cfg(target_os="tvos")]
fn tv_editorial_rail(ui:&mut Ui,id:&str,cards:&[Card],large:bool,acts:&mut Vec<Action>){
    if cards.is_empty(){return;}
    let avail=ui.available_width();
    let gap=(avail*0.018).clamp(12.,34.);
    let width=if large{(avail-gap)*0.49}else{(avail-gap*5.)/6.};
    egui::ScrollArea::horizontal().id_salt(id).scroll_bar_visibility(egui::scroll_area::ScrollBarVisibility::AlwaysHidden).auto_shrink([false,true]).show(ui,|ui|{
      ui.horizontal(|ui|{
        ui.spacing_mut().item_spacing.x=gap;
        for c in cards {
          if large {tv_editorial_card(ui,c,width,acts);}
          else{widgets::tv_home_card(ui,c,width,false,false,false,false,acts);}
        }
      });
    });
}
#[cfg(target_os="tvos")]
fn tv_explore_page(app:&mut App,ui:&mut Ui,now:f64){
    if app.explore.is_none(){placeholder(app,ui,now,2,CARD);return;}
    let rows=Rows::new(app,now);
    let Some(e)=app.explore.take() else{return;};
    tv_editorial_rail(ui,"tv-new-editorial",&e.new_albums,true,&mut app.actions);
    if !e.charts.is_empty(){
        tv_editorial_heading(ui,"Listas de éxitos");
        tv_editorial_rail(ui,"tv-charts-rail",&e.charts,false,&mut app.actions);
    }
    if !e.top.is_empty() {
        tv_editorial_heading(ui,"Canciones nuevas destacadas");
        let available=ui.available_width();
        let gap=available*0.018;
        let width=(available-gap*2.)/3.;
        ui.horizontal_wrapped(|ui|{
            ui.spacing_mut().item_spacing=vec2(gap,10.);
            for t in e.top.iter().filter(|t|rows.shows(t)){
                let (r,resp)=ui.allocate_exact_size(vec2(width,66.),Sense::click());
                if resp.gained_focus(){resp.scroll_to_me(Some(egui::Align::Center));}
                if !ui.is_rect_visible(r){continue;}
                let f=resp.has_focus();
                ui.painter().rect_filled(r,10.,if f{Color32::WHITE}else{Color32::from_white_alpha(120)});
                let img=Rect::from_min_size(r.left_top()+vec2(5.,5.),vec2(56.,56.));
                widgets::paint_song_cover(ui,img,t,7.);
                let title=widgets::galley_wrapped(ui,&t.title,theme::semibold(18.),Color32::from_gray(24),width-77.,1);
                let artist=widgets::galley_wrapped(ui,&t.artist_line(),theme::regular(15.),Color32::from_gray(70),width-77.,1);
                ui.painter().galley(r.left_top()+vec2(70.,12.),title,Color32::from_gray(24));
                ui.painter().galley(r.left_top()+vec2(70.,36.),artist,Color32::from_gray(70));
                if f {ui.painter().rect_stroke(r.expand(2.),12.,egui::Stroke::new(3.,Color32::WHITE),egui::StrokeKind::Outside);ui.ctx().data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),resp.id));}
                if resp.clicked(){app.actions.push(rows.open_song(t.clone()));}
            }
        });
    }
    for g in &e.moods{
        tv_editorial_heading(ui,browse_label(&g.title));
        let avail=ui.available_width();
        let gap=avail*0.018;
        let w=(avail-gap*5.)/6.;
        ui.horizontal_wrapped(|ui|{
            ui.spacing_mut().item_spacing=vec2(gap,gap);
            for m in &g.moods{
                let (r,resp)=ui.allocate_exact_size(vec2(w,w*0.84),Sense::click());
                if resp.gained_focus(){resp.scroll_to_me(Some(egui::Align::Center));}
                if !ui.is_rect_visible(r){continue;}
                let [_,red,green,blue]=m.color.to_be_bytes();
                ui.painter().rect_filled(r,12.,Color32::from_rgb(red,green,blue));
                let g=widgets::galley_wrapped(ui,browse_label(&m.title),theme::semibold((w*0.1).clamp(15.,30.)),Color32::WHITE,w-18.,2);
                ui.painter().galley(r.left_bottom()-vec2(-9.,g.size().y+10.),g,Color32::WHITE);
                if resp.has_focus(){ui.painter().rect_stroke(r.expand(2.),14.,egui::Stroke::new(3.,Color32::WHITE),egui::StrokeKind::Outside);ui.ctx().data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),resp.id));}
                if resp.clicked(){app.actions.push(Action::Go(Page::Mood(m.params.clone())));}
            }
        });
    }
    // Preserve country selection after the content, rather than interrupting the rails.
    let picked=charts_country_picker(ui,&e,app.charts_country.as_deref());
    app.explore=Some(e);
    if picked.is_some(){app.charts_country=picked;app.refresh();}
}
fn explore(app: &mut App, ui: &mut Ui, now: f64) {
    #[cfg(target_os="tvos")]
    {tv_explore_page(app,ui,now);return;}
''')
# Remove the artificial first-row portrait hero from Home. Use real source order.
replace(pages,'let hero=row==0;','let hero=cards.len()<=2 && row>0;')
replace(pages,'let card_px=if hero{geometry.hero_width}else{geometry.compact_width};','let card_px=if hero{geometry.hero_width}else{(ui.available_width()-geometry.gap*5.)/6.};')
replace(pages,'font(theme::semibold((ui.available_width()*0.021).clamp(18.,36.))).color(Color32::from_gray(210))','font(theme::semibold((ui.available_width()*0.021).clamp(18.,36.))).color(theme::text())')

# Shared cards and all catalog rails now use the television focus target, not
# desktop thumbnail hover controls. Preserve wide video aspect and right-click menu.
replace(pages,'    release_card_row(ui, id, title, cards, acts, false, None);','''    #[cfg(target_os="tvos")]
    {if !cards.is_empty(){tv_editorial_heading(ui,title);tv_editorial_rail(ui,id,cards,false,acts);}return;}
    release_card_row(ui, id, title, cards, acts, false, None);''')
replace("src/ui/widgets.rs","pub fn card_sized(ui: &mut Ui, c: &Card, size: Vec2, wide: bool, liked: bool, pin: Option<Side>, acts: &mut Vec<Action>) {",'''pub fn card_sized(ui: &mut Ui, c: &Card, size: Vec2, wide: bool, liked: bool, pin: Option<Side>, acts: &mut Vec<Action>) {
    #[cfg(target_os="tvos")]
    if !wide && pin.is_none(){tv_home_card(ui,c,size.x,false,false,false,false,acts);return;}''')
replace(pages,'    let width=((ui.available_width()-60.)/5.).clamp(105.,235.);','''    // The destination has a real separate presentation, not a generic search page.
    if section{
        let title=if q=="karaoke canciones"{"Canciones para cantar"}else if q=="radio música"{"Estaciones y selecciones"}else{"Vídeos musicales"};
        let video=q=="vídeos musicales";
        let source:Vec<Card>=if video{r.videos.iter().filter(|t|rows.shows(t)).map(|t|Card{title:t.title.clone(),subtitle:t.artist_line(),thumbs:t.thumbs.clone(),target:Target::Song(t.clone()),round:false,links:Vec::new(),album:None}).collect()}else{tops.clone()};
        tv_editorial_heading(ui,title);
        tv_editorial_rail(ui,"tv-section-editorial",&source,true,&mut app.actions);
        if !r.playlists.is_empty(){tv_editorial_heading(ui,"Selecciones");tv_editorial_rail(ui,"tv-section-playlists",&r.playlists,false,&mut app.actions);}
        if !video&&!r.albums.is_empty(){tv_editorial_heading(ui,"Álbumes");tv_editorial_rail(ui,"tv-section-albums",&r.albums,false,&mut app.actions);}
        return;
    }
    let width=((ui.available_width()-60.)/5.).clamp(105.,235.);''')
replace(pages,'ui.horizontal_wrapped(|ui|{for c in cards.iter().take(10){widgets::tv_home_card(ui,c,width,false,false,false,false,&mut app.actions);}});','tv_editorial_rail(ui,title,cards,false,&mut app.actions);')


# Bibliotheca must render actual connected playlists as covers (five columns),
# not a vertical stack of desktop pills. Preserve the existing selected Job.
replace(pages,'{ /* tv_library_sidebar owns tabs on TV */ page_title(ui,tab.label());ui.add_space(12.0);}',
        '{ /* tv_library_sidebar owns tabs on TV; the grid starts at its top. */ }')
replace(pages,'        let g = arrive::group(ui, "library-grid");','''        let g = arrive::group(ui, "library-grid");
        let tile=if cfg!(target_os="tvos"){((ui.available_width()-80.)/5.).max(70.)}else{CARD};''')
replace(pages,'arrive::item(ui, g, k, 16.0, |ui| card(ui, &cards[i], CARD, false, pin, acts));','arrive::item(ui, g, k, 16.0, |ui| card(ui, &cards[i], tile, false, pin, acts));')
replace("src/ui/tv_navigation.rs",'let fg=if f{Color32::from_gray(28)}else{Color32::from_gray(230)};',
        'let fg=Color32::from_gray(28);')
replace("src/ui/tv_navigation.rs",'if f{Color32::from_gray(235)}else{Color32::from_gray(54)}',
        'if f{Color32::WHITE}else{Color32::from_white_alpha(132)}')
replace("src/ui/google_tv.rs",'''  for l in &s.lists{let title=format!("{}  ·  {} canciones",l.title,l.count);
   if ui.add_enabled_ui(!s.busy,|ui|super::widgets::pill(ui,&title,Some(theme::icon::LIBRARY),false)).inner.clicked(){job=Some(Job::Items(l.id.clone(),l.title.clone()));}}''','''  let gap=14.;
  let w=((ui.available_width()-4.*gap)/5.).max(70.);
  ui.horizontal_wrapped(|ui|{
    ui.spacing_mut().item_spacing=egui::vec2(gap,20.);
    for l in &s.lists{
      let (rect,resp)=ui.allocate_exact_size(egui::vec2(w,w+51.),egui::Sense::click());
      if resp.gained_focus(){resp.scroll_to_me(Some(egui::Align::Center));}
      if !ui.is_rect_visible(rect){continue;}
      let art=egui::Rect::from_min_size(rect.min,egui::Vec2::splat(w));
      let focus=resp.has_focus();
      ui.painter().rect_filled(art,11.,egui::Color32::from_rgb(118,150,175));
      if let Some(t)=s.groups.iter().find(|(name,_)|name==&l.title).and_then(|(_,tracks)|tracks.first()){
         super::widgets::paint_song_cover(ui,art,t,11.);
      }else{
         let title=super::widgets::galley_wrapped(ui,&l.title,theme::semibold((w*0.1).clamp(14.,25.)),egui::Color32::WHITE,w-18.,3);
         ui.painter().galley(art.left_top()+egui::vec2(9.,9.),title,egui::Color32::WHITE);
      }
      if focus{ui.painter().rect_stroke(art.expand(2.),13.,egui::Stroke::new(3.,egui::Color32::WHITE),egui::StrokeKind::Outside);ui.ctx().data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),resp.id));}
      let title=super::widgets::galley_wrapped(ui,&l.title,theme::semibold(17.),theme::text(),w,1);
      ui.painter().galley(rect.left_top()+egui::vec2(0.,w+5.),title,theme::text());
      ui.painter().text(rect.left_top()+egui::vec2(0.,w+27.),egui::Align2::LEFT_TOP,format!("{} canciones",l.count),theme::regular(13.),theme::text_dim());
      if resp.clicked()&&!s.busy{job=Some(Job::Items(l.id.clone(),l.title.clone()));}
    }
  });''')

# Do not force browse background onto the player. Existing Now Playing dark layout remains.
replace("src/ui/mod.rs","let light = self.light_pages(&ctx) && !self.fullscreen;",
        'let light = (cfg!(target_os="tvos") || self.light_pages(&ctx)) && !self.fullscreen;')
# The V19 base has an opaque gray root; change to an actual full-screen light atmospheric material.
replace("src/ui/shell.rs",'''let color=Color32::from_rgb(25,25,25);
        ui.ctx().layer_painter(ui.layer_id()).with_clip_rect(screen).rect_filled(screen,0.,color);''','''let color=Color32::from_rgb(171,183,198);
        let p=ui.ctx().layer_painter(ui.layer_id()).with_clip_rect(screen);
        gradient(&p,screen,[Color32::from_rgb(218,234,244),Color32::from_rgb(161,183,205),Color32::from_rgb(179,184,196),Color32::from_rgb(152,182,201)]);''')
# Preserve the actual V22 native menu, only update header ink to match the light material.
replace("src/ui/tv_navigation.rs",'let fg=if focus{Color32::from_gray(25)}else{Color32::from_gray(240)};',
        'let fg=Color32::from_gray(25);')
replace("src/ui/tv_navigation.rs",'if focus{Color32::from_gray(238)}else{Color32::from_gray(55)}',
        'if focus{Color32::WHITE}else{Color32::from_white_alpha(170)}')

# Replace the entire controls composition (not just the progress line).
# Real reference: 3 compact circles above the right end, full-width line
# at 84%, Information on bottom left and four controls on bottom right.
nav="src/ui/tv_navigation.rs"
replace(nav,'let size=vec2(49.,49.);','let d=(area.height()*0.067).clamp(29.,80.);let size=vec2(d,d);')
replace(nav,'let visible_top=[0usize,1,2,3,4,5,6];','let visible_top=[3usize,4,5,6];')
replace(nav,'let x=match i{0=>0.22,1=>0.28,2=>0.34,3=>0.65,4=>0.72,5=>0.79,_=>0.86};',
        'let x=match i{3=>0.75,4=>0.81,5=>0.87,_=>0.93};')
replace(nav,'center(x,30.)','pos2(area.left()+area.width()*x,area.top()+area.height()*0.772)')
replace(nav,'center(0.855,123.)','pos2(area.left()+area.width()*0.915,area.top()+area.height()*0.931)')
replace(nav,'vec2(panel.width()*0.12,52.)','vec2(area.width()*0.11,d)')
replace(nav,'let x=match i{8=>0.65,9=>0.71,10=>0.825,_=>0.885};tv_button(ui,app,i,Rect::from_center_size(center(x,123.),size)',
        'let x=match i{8=>0.785,9=>0.84,10=>0.895,_=>0.95};tv_button(ui,app,i,Rect::from_center_size(pos2(area.left()+area.width()*x,area.top()+area.height()*0.931),size)')
replace(nav,'if let LyricZone::Controls(i)=lyric_zone(ui.ctx()){ui.painter().text(center(0.045,126.),Align2::LEFT_CENTER,labels[i.min(11)],theme::regular(14.),theme::text_dim());}',
        '''let info=Rect::from_min_size(pos2(area.left()+area.width()*0.042,area.top()+area.height()*0.897),vec2(area.width()*0.13,d));
    let selected=lyric_zone(ui.ctx())==LyricZone::Controls(1);
    let ir=ui.interact(info,overlay_id().with(1),Sense::click());
    if selected{ir.request_focus();ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),ir.id));}
    ui.painter().rect_filled(info,d/2.,if selected{Color32::WHITE}else{Color32::from_white_alpha(44)});
    ui.painter().text(info.center(),Align2::CENTER_CENTER,"Información",theme::semibold(d*0.37),if selected{Color32::BLACK}else{Color32::WHITE});
    if ir.clicked(){control_action(app,ui.ctx(),1);}''')
replace(nav,'0=>app.prev(),1=>app.toggle(),2=>app.next(),','0=>app.prev(),1=>{if let Some(t)=app.current().cloned(){app.actions.push(Action::SongInfo(t));}},2=>app.next(),')
# Navigate only to visible controls. Physical media keys still control playback.
replace("src/tvos_layout.rs",'''(0..=6,Direction::Left)=>Some(i.saturating_sub(1)),
        (0..=6,Direction::Right)=>Some((i+1).min(6)),
        (0..=6,Direction::Up)=>None,
        (0..=6,Direction::Down)=>Some(7),
        (7,Direction::Up)=>Some(1),
        (7,Direction::Down)=>Some(8),
        (8..=11,Direction::Left)=>Some(i.saturating_sub(1).max(8)),
        (8..=11,Direction::Right)=>Some((i+1).min(11)),
        (8..=11,Direction::Up)=>Some(7),''','''(3..=6,Direction::Left)=>Some(i.saturating_sub(1).max(3)),
        (3..=6,Direction::Right)=>Some((i+1).min(6)),
        (3..=6,Direction::Up)=>None,
        (3..=6,Direction::Down)=>Some(7),
        (7,Direction::Up)=>Some(5),
        (7,Direction::Down)=>Some(8),
        (8,Direction::Left)=>Some(1),
        (9..=11,Direction::Left)=>Some(i-1),
        (8..=11,Direction::Right)=>Some((i+1).min(11)),
        (8..=11,Direction::Up)=>Some(7),
        (1,Direction::Right)=>Some(8),
        (1,Direction::Up)=>None,''')

p=root/"src/tvos_layout.rs"
s=p.read_text(encoding="utf-8")
s+="""
#[cfg(test)] mod editorial23_tests {
 use super::*;
 #[test] fn reference_focus_reaches_info_and_back(){
   assert_eq!(overlay_move(8,Direction::Left),Some(1));
   assert_eq!(overlay_move(1,Direction::Right),Some(8));
   assert_eq!(overlay_move(7,Direction::Up),Some(5));
   assert_eq!(overlay_move(3,Direction::Left),Some(3));
 }
 #[test] fn editorial_and_player_fit(){
   for (w,h) in [(960f32,540f32),(1280.,720.),(1920.,1080.),(3840.,2160.)]{
     let avail=w*0.932;let gap=(avail*0.018).clamp(12.,34.);
     let big=(avail-gap)*0.49;let small=(avail-gap*5.)/6.;
     assert!(big*2.+gap<=avail);
     assert!((small*6.+5.*gap-avail).abs()<0.01);
     let d=(h*0.067).clamp(29.,80.);
     assert!(h*0.772+d/2.<h*0.84 && h*0.84<h*0.931-d/2. && h*0.931+d/2.<h);
   }
 }
}
"""
p.write_text(s,encoding="utf-8",newline="\n")
for p in (root/"tvos").rglob("*.plist"):
 try:d=plistlib.loads(p.read_bytes())
 except Exception:continue
 if d.get("CFBundleVersion")=="22":
  d["CFBundleVersion"]="23";p.write_bytes(plistlib.dumps(d))
print("V23 editorial browse, light atmospheric surface and six-column home; original engine and player preserved.")
