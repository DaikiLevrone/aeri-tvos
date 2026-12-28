from pathlib import Path
import plistlib, sys
root=Path("source")
def edit(name,old,new):
 p=root/name
 s=p.read_text(encoding="utf-8")
 assert s.count(old)==1,(name,old[:100],s.count(old))
 p.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")
p=root/"src/tvos_layout.rs"
p.write_text(p.read_text(encoding="utf-8")+'''
// TV playback overlay: inactivity never changes playback, only its presentation.
pub const TV_CONTROLS_LINGER:f64=3.4;
pub fn overlay_visible(last:f64,now:f64)->bool{
    last.is_finite() && now>=last && now-last<TV_CONTROLS_LINGER
}
pub fn overlay_move(i:usize,d:Direction)->Option<usize>{
    match (i,d){
        (0..=6,Direction::Left)=>Some(i.saturating_sub(1)),
        (0..=6,Direction::Right)=>Some((i+1).min(6)),
        (0..=6,Direction::Up)=>None,
        (0..=6,Direction::Down)=>Some(7),
        (7,Direction::Up)=>Some(1),
        (7,Direction::Down)=>Some(10),
        (8..=11,Direction::Left)=>Some(i.saturating_sub(1).max(8)),
        (8..=11,Direction::Right)=>Some((i+1).min(11)),
        (8..=11,Direction::Up)=>Some(7),
        _=>Some(i),
    }
}
pub fn queue_to_lyrics(t:f64)->(f32,f32){
    let ease=|x:f32| {let x=x.clamp(0.,1.); x*x*(3.-2.*x)};
    (ease(((t-0.35)/0.45) as f32),ease(((t-0.85)/0.30) as f32))
}
#[cfg(test)] mod tv10_tests{
 use super::*;
 #[test]fn idle_then_reveal_then_hide(){assert!(!overlay_visible(f64::NEG_INFINITY,0.));assert!(overlay_visible(5.,5.));assert!(overlay_visible(5.,8.39));assert!(!overlay_visible(5.,8.4));assert!(overlay_visible(8.3,10.));}
 #[test]fn every_control_reachable(){assert_eq!(overlay_move(6,Direction::Down),Some(7));assert_eq!(overlay_move(7,Direction::Down),Some(10));assert_eq!(overlay_move(10,Direction::Left),Some(9));assert_eq!(overlay_move(10,Direction::Right),Some(11));assert_eq!(overlay_move(11,Direction::Up),Some(7));assert_eq!(overlay_move(1,Direction::Up),None);}
 #[test]fn queue_choreography(){assert_eq!(queue_to_lyrics(0.),(0.,0.));let (x,a)=queue_to_lyrics(0.6);assert!(x>0. && x<1. && a==0.);assert_eq!(queue_to_lyrics(1.2),(1.,1.));}
}
''',encoding="utf-8",newline="\n")
p=root/"src/ui/tv_navigation.rs"
s=p.read_text(encoding="utf-8")
a=s.index("pub(super) fn playback_controls")
b=s.index("fn key_of",a)
s=s[:a]+'''
fn control_time(ctx:&egui::Context)->f64 {ctx.input(|i|i.time)}
fn overlay_id()->Id{lyr_id().with("overlay")}
fn last_controls(ctx:&egui::Context)->f64{ctx.data(|d|d.get_temp::<f64>(overlay_id())).unwrap_or(f64::NEG_INFINITY)}
pub(super) fn controls_visible(ctx:&egui::Context,now:f64)->bool{
    let visible=crate::tvos_layout::overlay_visible(last_controls(ctx),now) || overlay_menu(ctx)!=0;
    if visible {ctx.request_repaint_after(std::time::Duration::from_millis(100));}
    visible
}
fn wake_controls(ctx:&egui::Context,now:f64){ctx.data_mut(|d|d.insert_temp(overlay_id(),now));ctx.request_repaint();}
fn hide_controls(ctx:&egui::Context){ctx.data_mut(|d|{d.remove::<f64>(overlay_id());d.remove::<u8>(overlay_id().with("menu"));});ctx.request_repaint();}
fn overlay_menu(ctx:&egui::Context)->u8{ctx.data(|d|d.get_temp::<u8>(overlay_id().with("menu"))).unwrap_or(0)}
fn set_overlay_menu(ctx:&egui::Context,m:u8){ctx.data_mut(|d|{d.insert_temp(overlay_id().with("menu"),m);d.insert_temp(overlay_id().with("item"),0usize);});ctx.request_repaint();}
fn browse_lyrics(ctx:&egui::Context,on:bool){ctx.data_mut(|d|d.insert_temp(overlay_id().with("browse"),on));}
fn browsing(ctx:&egui::Context)->bool{ctx.data(|d|d.get_temp::<bool>(overlay_id().with("browse"))).unwrap_or(false)}
pub(super) fn queue_choice(app:&App,ctx:&egui::Context)->usize {
    ctx.data(|d|d.get_temp::<usize>(overlay_id().with("queue"))).unwrap_or(app.queue.index.unwrap_or(0)).min(app.queue.entries.len().saturating_sub(1))
}
fn set_queue_choice(ctx:&egui::Context,n:usize){ctx.data_mut(|d|d.insert_temp(overlay_id().with("queue"),n));ctx.request_repaint();}
fn control_action(app:&mut App,ctx:&egui::Context,i:usize){
    use super::NpTab;
    match i {
        0=>app.prev(),1=>app.toggle(),2=>app.next(),
        3=>set_overlay_menu(ctx,1),
        4=>{if crate::sing::supported(){set_overlay_menu(ctx,3)}else{app.toast("Reducción de voz no disponible en tvOS con el motor actual");}},
        5=>{if let Some(a)=app.heard_like_action(!app.heard_liked()){app.actions.push(a);}else{app.toast("Favorito no disponible para esta canción");}},
        6=>set_overlay_menu(ctx,2),
        7=>app.toast("Desliza izquierda o derecha para buscar"),
        8=>app.toast("Micrófono del iPhone no disponible: requiere una integración de audio independiente"),
        9=>{app.np_open=false;app.actions.push(Action::Go(Page::Jam));},
        10=>{app.np_tab=if app.np_tab==NpTab::Lyrics{NpTab::Art}else{NpTab::Lyrics};reset_lyrics(ctx);hide_controls(ctx);},
        11=>{app.np_tab=NpTab::UpNext;app.queue_open=false;set_queue_choice(ctx,app.queue.index.unwrap_or(0));set_lyric_zone(ctx,LyricZone::Lyrics);wake_controls(ctx,control_time(ctx));},
        _=>{}
    }
}
fn overlay_items(app:&App,m:u8)->Vec<String>{
    match m {
       1=>vec![format!("Traducción  {}",yes(app.show_trans)),format!("Pronunciación  {}",yes(app.show_roman)),"Volver".into()],
       2=>vec!["Información de la canción".into(),"Añadir a playlist".into(),"Reproducir después".into(),"Iniciar radio".into(),"Volver".into()],
       3=>vec!["Cambiar nivel de voz".into(),"Volver".into()],
       _=>vec![]
    }
}
fn activate_menu(app:&mut App,ctx:&egui::Context,m:u8,i:usize){
    match (m,i){
      (1,0)=>app.show_trans=!app.show_trans,
      (1,1)=>app.show_roman=!app.show_roman,
      (2,0..=3)=>{if let Some(t)=app.current().cloned(){app.actions.push(match i{0=>Action::SongInfo(t),1=>Action::AddToPlaylist(vec![t]),2=>Action::PlayNext(t),_=>Action::Radio(t)});}set_overlay_menu(ctx,0);},
      (3,0)=>{app.toast("El motor de separación de voz aún no está disponible en tvOS");set_overlay_menu(ctx,0);},
      _=>set_overlay_menu(ctx,0)
    }
    ctx.request_repaint();
}
fn tv_button(ui:&mut Ui,app:&mut App,i:usize,r:Rect,enabled:bool,active:bool,glyph:char,label:&str){
    let selected=lyric_zone(ui.ctx())==LyricZone::Controls(i);
    let resp=ui.interact(r,overlay_id().with(i),Sense::click()).on_hover_text(label);
    let p=ui.painter();
    let fill=if selected{Color32::from_rgb(239,239,242)}else{theme::glass(if active{0.31}else{0.13})};
    p.rect_filled(r, r.height()*0.5, fill);
    if selected {
        resp.request_focus();
        p.rect_stroke(r.shrink(1.),r.height()*0.5,egui::Stroke::new(1.,Color32::from_white_alpha(210)),egui::StrokeKind::Inside);
        ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),resp.id));
    }
    let color=if selected{Color32::from_rgb(30,30,34)}else if enabled{theme::text()}else{Color32::from_white_alpha(95)};
    match i {
      3=>{p.text(r.center(),Align2::CENTER_CENTER,"A↔",theme::bold(20.),color);},
      5=>{let points=(0..10).map(|n|{let a=std::f32::consts::TAU*n as f32/10.-std::f32::consts::FRAC_PI_2;r.center()+vec2(a.cos(),a.sin())*if n%2==0{13.}else{6.}}).collect();p.add(egui::Shape::convex_polygon(points,color,egui::Stroke::NONE));},
      6=>{for x in [-7.,0.,7.]{p.circle_filled(r.center()+vec2(x,0.),2.1,color);}},
      10=>{let b=r.shrink2(vec2(16.,18.));p.rect_filled(b,5.,color);p.text(b.center(),Align2::CENTER_CENTER,"••",theme::bold(13.),fill);},
      _=>widgets::icon_at(ui,r.center(),glyph,24.,color),
    }
    if resp.clicked(){control_action(app,ui.ctx(),i);}
}
pub(super) fn playback_controls(app:&mut App,ui:&mut Ui,area:Rect,total:f32,heard:f32){
    let has_sing=crate::sing::supported() && crate::sing::track_ok();
    let more=overlay_menu(ui.ctx());
    let labels=["Anterior","Reproducir / pausa","Siguiente","Traducción y pronunciación","Reducir voz","Favorito","Más opciones","Timeline","Micrófono del iPhone","Escuchar juntos","Letras","Cola"];
    let r=area.shrink2(vec2(28.,0.));
    let panel=Rect::from_min_max(pos2(r.left(),r.bottom()-168.),pos2(r.right(),r.bottom()-12.));
    ui.painter().rect_filled(panel,23.,Color32::from_black_alpha(74));
    let center=|x:f32,y:f32|pos2(panel.left()+panel.width()*x,panel.top()+y);
    let size=vec2(49.,49.);
    let icons=[icon::SKIP_BACK,if app.playing(){icon::PAUSE}else{icon::PLAY},icon::SKIP_FORWARD,icon::MUSIC,icon::MIC_VOCAL,icon::HEART,icon::ELLIPSIS_VERTICAL];
    let liked=app.heard_liked();let trans=app.show_trans||app.show_roman;
    for i in 0..7 {
      let x=if i<3{0.26+(i as f32-1.)*0.055}else{0.69+(i as f32-4.5)*0.055};
      tv_button(ui,app,i,Rect::from_center_size(center(x,30.),size),i!=4||has_sing,(i==5&&liked)||(i==3&&trans),icons[i],labels[i]);
    }
    let bar=Rect::from_min_max(pos2(panel.left()+52.,panel.top()+64.),pos2(panel.right()-52.,panel.top()+72.));
    let frac=if total>0.{(heard/total).clamp(0.,1.)}else{0.};
    let bsel=lyric_zone(ui.ctx())==LyricZone::Controls(7);
    let br=ui.interact(bar.expand(12.),overlay_id().with(7),Sense::click_and_drag());
    if bsel {br.request_focus();ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),br.id));}
    ui.painter().rect_filled(bar,4.,Color32::from_white_alpha(65));
    ui.painter().rect_filled(bar.with_max_x(bar.left()+bar.width()*frac),4.,Color32::from_white_alpha(224));
    if bsel{ui.painter().circle_filled(pos2(bar.left()+bar.width()*frac,bar.center().y),7.,Color32::WHITE);}
    if (br.clicked()||br.dragged())&&total>0.{if let Some(p)=br.interact_pointer_pos(){app.actions.push(Action::Seek(((p.x-bar.left())/bar.width()).clamp(0.,1.)*total));}}
    let time=|v:f32|format!("{:02}:{:02}",v.max(0.) as u32/60,v.max(0.) as u32%60);
    ui.painter().text(pos2(bar.left(),bar.bottom()+6.),Align2::LEFT_TOP,time(heard),theme::regular(13.),theme::text_dim());
    ui.painter().text(pos2(bar.right(),bar.bottom()+6.),Align2::RIGHT_TOP,format!("-{}",time(total-heard)),theme::regular(13.),theme::text_dim());
    let lower=[(8,icon::MIC_VOCAL,false,false),(9,icon::USERS,true,false),(10,icon::MUSIC,true,app.np_tab==super::NpTab::Lyrics),(11,icon::LIST_MUSIC,true,app.np_tab==super::NpTab::UpNext)];
    let pill=Rect::from_center_size(center(0.855,123.),vec2(panel.width()*0.12,52.));
    ui.painter().rect_filled(pill,26.,theme::glass(0.12));
    for(i,g,ok,active)in lower{let x=match i{8=>0.65,9=>0.71,10=>0.825,_=>0.885};tv_button(ui,app,i,Rect::from_center_size(center(x,123.),size),ok,active,g,labels[i]);}
    if let LyricZone::Controls(i)=lyric_zone(ui.ctx()){ui.painter().text(center(0.045,126.),Align2::LEFT_CENTER,labels[i.min(11)],theme::regular(14.),theme::text_dim());}
    if more!=0 {
      let items=overlay_items(app,more);
      let idx=ui.ctx().data(|d|d.get_temp::<usize>(overlay_id().with("item"))).unwrap_or(0);
      let menu=Rect::from_min_size(pos2(panel.right()-410.,panel.top()-(items.len() as f32*43.+20.)),vec2(390.,items.len() as f32*43.+14.));
      ui.painter().rect_filled(menu,18.,Color32::from_rgb(32,33,38));
      for(i,label)in items.iter().enumerate(){
        let rr=Rect::from_min_size(menu.min+vec2(7.,7.+i as f32*43.),vec2(menu.width()-14.,40.));
        let response=ui.interact(rr,overlay_id().with("item").with(i),Sense::click());
        let selected=i==idx;if selected{response.request_focus();ui.painter().rect_filled(rr,10.,Color32::WHITE);ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),response.id));}
        ui.painter().text(rr.left_center()+vec2(12.,0.),Align2::LEFT_CENTER,label,theme::regular(18.),if selected{Color32::BLACK}else{theme::text()});
        if response.clicked(){activate_menu(app,ui.ctx(),more,i);}
      }
    }
}
'''+s[b:]
s=s.replace("held_down:bool){\n let lyrics_active=app.np_open&&app.np_tab==super::NpTab::Lyrics;",'''held_down:bool,remote_activity:bool){
 let lyrics_active=app.np_open&&matches!(app.np_tab,super::NpTab::Lyrics|super::NpTab::UpNext|super::NpTab::Art);
 let now=raw.time.unwrap_or_else(||control_time(ctx));''',1)
s=s.replace("if lyrics_active!=prev{reset_lyrics(ctx);ctx.data_mut(|d|d.insert_temp(lyr_id().with(\"active\"),lyrics_active));}","if lyrics_active!=prev{reset_lyrics(ctx);hide_controls(ctx);browse_lyrics(ctx,false);ctx.data_mut(|d|d.insert_temp(lyr_id().with(\"active\"),lyrics_active));}",1)
a=s.index(" if app.np_open && app.np_tab==super::NpTab::Lyrics && app.shown_video().is_none(){")
b=s.index(" if !matches!(app.page,Page::Home)",a)
s=s[:a]+'''
 if lyrics_active && app.shown_video().is_none(){
  use crate::tvos_layout::Direction;
  use super::NpTab;
  let key=key_of(raw);
  let visible=controls_visible(ctx,now);
  let manual=browsing(ctx);
  if !visible && !manual && (remote_activity||key.is_some_and(|k|k!=egui::Key::Escape)){
     wake_controls(ctx,now);set_lyric_zone(ctx,LyricZone::Controls(1));if let Some(k)=key{consume(raw,k);}return;
  }
  let Some(key)=key else{if visible&&remote_activity{wake_controls(ctx,now);}return};
  let m=overlay_menu(ctx);
  if m!=0{
     let n=overlay_items(app,m).len();
     let mut i=ctx.data(|d|d.get_temp::<usize>(overlay_id().with("item"))).unwrap_or(0);
     match key{egui::Key::ArrowUp=>i=i.saturating_sub(1),egui::Key::ArrowDown=>i=(i+1).min(n.saturating_sub(1)),egui::Key::Enter=>activate_menu(app,ctx,m,i),egui::Key::Escape=>set_overlay_menu(ctx,0),_=>{}}
     ctx.data_mut(|d|d.insert_temp(overlay_id().with("item"),i));wake_controls(ctx,now);consume(raw,key);return;
  }
  if visible {
     wake_controls(ctx,now);
     if key==egui::Key::Escape {hide_controls(ctx);reset_lyrics(ctx);browse_lyrics(ctx,true);consume(raw,key);return;}
     let z=lyric_zone(ctx);
     match z{
       LyricZone::Controls(i)=>{
         if key==egui::Key::Enter {control_action(app,ctx,i);}
         else if i==7 && matches!(key,egui::Key::ArrowLeft|egui::Key::ArrowRight){
            let total=app.audio.status.duration().map_or(0.,|d|d.as_secs_f32());
            if total>0.{let pos=app.audio.status.position_smooth().as_secs_f32();app.actions.push(Action::Seek((pos+if key==egui::Key::ArrowLeft{-5.}else{5.}).clamp(0.,total)));}
         }else{
           let dir=match key{egui::Key::ArrowUp=>Direction::Up,egui::Key::ArrowDown=>Direction::Down,egui::Key::ArrowLeft=>Direction::Left,egui::Key::ArrowRight=>Direction::Right,_=>return};
           match crate::tvos_layout::overlay_move(i,dir){Some(n)=>set_lyric_zone(ctx,LyricZone::Controls(n)),None=>{set_lyric_zone(ctx,LyricZone::Lyrics);if app.np_tab!=NpTab::UpNext{hide_controls(ctx);browse_lyrics(ctx,true);}}}
         }
       }
       LyricZone::Lyrics if app.np_tab==NpTab::UpNext=>{
          let i=queue_choice(app,ctx);
          match key{egui::Key::ArrowLeft=>set_queue_choice(ctx,i.saturating_sub(1)),egui::Key::ArrowRight=>set_queue_choice(ctx,(i+1).min(app.queue.entries.len().saturating_sub(1))),egui::Key::ArrowDown=>set_lyric_zone(ctx,LyricZone::Controls(1)),egui::Key::Enter if !app.queue.entries.is_empty()=>app.actions.push(Action::QueueJump(i)),_=>{}}
       }
       _=>set_lyric_zone(ctx,LyricZone::Controls(1)),
     }
     consume(raw,key);return;
  }
  if manual && app.np_tab==NpTab::Lyrics{
     match key{egui::Key::ArrowUp=>lyric_command(ctx,LyricCommand{step:-1,..Default::default()}),egui::Key::ArrowDown=>lyric_command(ctx,LyricCommand{step:1,..Default::default()}),egui::Key::Enter=>lyric_command(ctx,LyricCommand{seek:true,..Default::default()}),egui::Key::Escape=>{reset_lyrics(ctx);browse_lyrics(ctx,false);},egui::Key::ArrowLeft|egui::Key::ArrowRight=>{reset_lyrics(ctx);browse_lyrics(ctx,false);wake_controls(ctx,now);set_lyric_zone(ctx,LyricZone::Controls(1));},_=>return}
     consume(raw,key);return;
  }
  if manual{browse_lyrics(ctx,false);}
  return;
 }
'''+s[b:]
p.write_text(s,encoding="utf-8",newline="\n")
edit("src/ui/mod.rs","            let held_down=raw.events.iter().any(","            let remote_activity=raw.events.iter().any(|e|matches!(e,egui::Event::Touch{phase:egui::TouchPhase::Start|egui::TouchPhase::Move,..}));\n            let held_down=raw.events.iter().any(")
edit("src/ui/mod.rs","tv_navigation::route_remote(self,ctx,raw,held_down);","tv_navigation::route_remote(self,ctx,raw,held_down,remote_activity);")
edit("src/ui/mod.rs","!(self.np_open && self.np_tab==NpTab::Lyrics)","!(self.np_open && matches!(self.np_tab,NpTab::Lyrics|NpTab::UpNext|NpTab::Art))")
p=root/"src/ui/nowplaying.rs"
s=p.read_text(encoding="utf-8")
a=s.index('#[cfg(target_os = "tvos")]\nfn tv_lyrics_body')
b=s.index("fn body(",a)
s=s[:a]+'''
#[cfg(target_os = "tvos")]
fn tv_lyrics_body(app:&mut App,ui:&mut Ui,now:f64){
    let Some(track)=app.current().cloned() else{return};
    let area=ui.max_rect().shrink2(vec2(18.0,8.0));
    let ctx=ui.ctx().clone();
    let controls=super::tv_navigation::controls_visible(&ctx,now);
    let transition=egui::Id::new("daiki-tv-queue-transition");
    if app.np_tab==NpTab::UpNext && !controls {
        app.np_tab=if app.no_lyrics(){NpTab::Art}else{NpTab::Lyrics};
        ctx.data_mut(|d|d.insert_temp(transition,now));
    }
    let started=ctx.data(|d|d.get_temp::<f64>(transition));
    let (art_move,words)=started.map_or((1.,1.),|t|crate::tvos_layout::queue_to_lyrics(now-t));
    if started.is_some()&&(art_move<1.||words<1.){ctx.request_repaint_after(Duration::from_secs_f64(1./60.));}else if started.is_some(){ctx.data_mut(|d|d.remove::<f64>(transition));}
    let alpha=theme::anim_bool(&ctx,egui::Id::new("tv-overlay-opacity"),controls,0.18);
    let total=app.audio.status.duration().map_or(0.0,|d|d.as_secs_f32());
    let heard=(app.audio.status.position_smooth().as_secs_f32()-app.audio.status.lyric_latency().as_secs_f32()).clamp(0.0,total.max(0.0));
    let mid=area.center();
    if app.np_tab==NpTab::UpNext && controls {
       let idx=super::tv_navigation::queue_choice(app,&ctx);
       let side=(area.height()*0.46).min(area.width()*0.29);
       let y=area.top()+(area.height()-168.)*0.47;
       for shift in -2i32..=2 {
         let ni=idx as i32+shift;if ni<0{continue} let Some(e)=app.queue.entries.get(ni as usize)else{continue};
         let size=side*if shift==0{1.0}else{0.84};
         let art=Rect::from_center_size(pos2(mid.x+shift as f32*side*1.00,y),Vec2::splat(size));
         widgets::paint_song_cover(ui,art,&e.track,12.);
         if shift==0 && super::tv_navigation::lyric_zone(&ctx)==super::tv_navigation::LyricZone::Lyrics {
            ui.painter().rect_stroke(art.expand(3.),14.,egui::Stroke::new(2.,Color32::WHITE),egui::StrokeKind::Outside);
         }
         let title=widgets::galley_wrapped(ui,&e.track.title,theme::bold(17.),theme::text(),size,2);
         ui.painter().galley(pos2(art.center().x-title.size().x*0.5,art.bottom()+9.),title,theme::text());
       }
    }else{
      let left=area.with_max_x(area.left()+area.width()*0.43);
      let lyrics_mode=app.np_tab==NpTab::Lyrics && !app.no_lyrics();
      let target_x=if lyrics_mode{left.center().x}else{mid.x};
      let x=mid.x+(target_x-mid.x)*art_move;
      let side=(left.width()*0.88).min((area.height()-180.).max(120.)*0.79);
      let y=area.top()+(area.height()-if alpha>0.01{120.0*alpha}else{0.})*0.43;
      let art=Rect::from_center_size(pos2(x,y),Vec2::splat(side));
      widgets::paint_song_cover(ui,art,&track,15.);
      let title=widgets::galley_wrapped(ui,&track.title,theme::bold(24.),theme::text(),left.width()-22.,2);
      let y=art.bottom()+16.;
      ui.painter().galley(pos2(x-title.size().x*0.5,y),title.clone(),theme::text());
      let artist=track.artist_line();
      let ag=widgets::galley_wrapped(ui,&artist,theme::regular(18.),theme::text_dim(),left.width()-22.,1);
      ui.painter().galley(pos2(x-ag.size().x*0.5,y+title.size().y+5.),ag,theme::text_dim());
      if lyrics_mode&&words>0.01{
        let right=area.with_min_x(left.right()+46.).with_max_y(area.bottom()-164.*alpha);
        let mut lyrics=ui.new_child(egui::UiBuilder::new().max_rect(right));
        lyrics.multiply_opacity(words);
        lyrics.set_clip_rect(right.intersect(ui.clip_rect()));
        lyrics_panel(app,&mut lyrics,right,now,false);
      }
    }
    if alpha>0.01 {
        let mut tools=ui.new_child(egui::UiBuilder::new().max_rect(area));
        tools.multiply_opacity(alpha);
        if controls{super::tv_navigation::playback_controls(app,&mut tools,area,total,heard);}else{tools.disable();super::tv_navigation::playback_controls(app,&mut tools,area,total,heard);}
    }
}
'''+s[b:]
s=s.replace("if app.np_tab==NpTab::Lyrics && app.shown_video().is_none(){tv_lyrics_body(app,ui,now);return;}","if matches!(app.np_tab,NpTab::Lyrics|NpTab::UpNext|NpTab::Art) && app.shown_video().is_none(){tv_lyrics_body(app,ui,now);return;}",1)
p.write_text(s,encoding="utf-8",newline="\n")
p=root/"tvos/Info.plist";v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="9";v["CFBundleVersion"]="10";p.write_bytes(plistlib.dumps(v,sort_keys=False))
if sys.platform=="darwin":
 p=root/"tvos/DaikiTopShelf.appex/Info.plist";v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="9";v["CFBundleVersion"]="10";p.write_bytes(plistlib.dumps(v,sort_keys=False))
print("Build10: contextual TV controls and queue-to-art-to-lyrics transition")

# Final Apple TV shell changes: no persistent desktop player on browsing pages.
edit("src/ui/mod.rs",'if !self.settings_open && !(self.np_open && matches!(self.np_tab,NpTab::Lyrics|NpTab::UpNext|NpTab::Art)) {','if self.np_open && (!matches!(self.np_tab,NpTab::Lyrics|NpTab::UpNext|NpTab::Art) || self.shown_video().is_some()) {')
edit("src/ui/nowplaying.rs",'if app.fullscreen || (cfg!(target_os = "tvos")&&app.np_tab==NpTab::Lyrics) { screen.height() }','if app.fullscreen || cfg!(target_os = "tvos") { screen.height() }')
p=root/"src/ui/tv_navigation.rs"
s=p.read_text(encoding="utf-8")
s=s.replace("enum Choice{Page(Page),Playing,Mini,Search}","enum Choice{Page(Page),Playing,Search}")
s=s.replace('   ("Mini reproductor",icon::PLAY,Choice::Mini,false),\n','')
a=s.index('  Choice::Playing=>')
b=s.index('\n }}',a)
s=s[:a]+'''  Choice::Playing=>{reset_lyrics(ctx);app.np_tab=super::NpTab::UpNext;set_queue_choice(ctx,app.queue.index.unwrap_or(0));wake_controls(ctx,control_time(ctx));app.actions.push(Action::OpenNowPlaying(true));}'''+s[b:]
s=s.replace('if lyrics_active!=prev{reset_lyrics(ctx);hide_controls(ctx);browse_lyrics(ctx,false);ctx.data_mut(|d|d.insert_temp(lyr_id().with("active"),lyrics_active));}','if lyrics_active!=prev{reset_lyrics(ctx);hide_controls(ctx);browse_lyrics(ctx,false);if lyrics_active&&app.np_tab==super::NpTab::UpNext{wake_controls(ctx,now);set_queue_choice(ctx,app.queue.index.unwrap_or(0));}ctx.data_mut(|d|d.insert_temp(lyr_id().with("active"),lyrics_active));}')
s=s.replace('c.zone=HomeZone::Mini;c.pending=true;set_home(ctx,c);consume(raw,egui::Key::ArrowDown);return;','c.zone=HomeZone::Header;c.pending=true;set_home(ctx,c);show_menu(ctx);consume(raw,egui::Key::ArrowDown);return;')
s=s.replace('c=crate::tvos_layout::move_home(c,dir,&counts);set_home(ctx,c);consume(raw,key);','let prior=c;c=crate::tvos_layout::move_home(c,dir,&counts);if c.zone==HomeZone::Mini{c=prior;c.pending=true;}set_home(ctx,c);consume(raw,key);')
# No focus can jump to a nonexistent mini player.
s=s.replace('HomeZone::Mini=>return,','HomeZone::Mini=>{show_menu(ctx);},')
s=s.replace('let points=(0..10).map(|n|{let a=std::f32::consts::TAU*n as f32/10.-std::f32::consts::FRAC_PI_2;r.center()+vec2(a.cos(),a.sin())*if n%2==0{13.}else{6.}}).collect();p.add(egui::Shape::convex_polygon(points,color,egui::Stroke::NONE));','for n in 0..10{let a=std::f32::consts::TAU*n as f32/10.-std::f32::consts::FRAC_PI_2;let b=std::f32::consts::TAU*(n+1) as f32/10.-std::f32::consts::FRAC_PI_2;let q=r.center()+vec2(a.cos(),a.sin())*if n%2==0{13.}else{6.};let z=r.center()+vec2(b.cos(),b.sin())*if n%2==0{6.}else{13.};p.add(egui::Shape::convex_polygon(vec![r.center(),q,z],color,egui::Stroke::NONE));}')
p.write_text(s,encoding="utf-8",newline="\n")
print("No persistent mini in Home; En reproducción opens the centered queue")

