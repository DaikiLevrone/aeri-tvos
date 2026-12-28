from pathlib import Path
import os,plistlib
root=Path(os.environ.get("DAIKI_SOURCE","source"))
def edit(path,changes):
 p=root/path;s=p.read_text(encoding="utf-8")
 for a,b in changes:
  assert s.count(a)==1,(path,a[:80],s.count(a))
  s=s.replace(a,b)
 p.write_text(s,encoding="utf-8")
edit("src/ui/google_tv.rs",[
 ('channel_name:String, personal:Vec<Track>, last_sync:Option<Instant>, focus:usize,',
  'channel_name:String, personal:Vec<Track>, groups:Vec<(String,Vec<Track>)>, recent:Vec<Track>, cached_home:Option<(u64,std::sync::Arc<Vec<Shelf>>)>, last_sync:Option<Instant>, focus:usize,'),
 ('''pub(super) fn personal_shelf()->Option<Shelf>{
 let s=state().lock().ok()?;if s.account.refresh.is_empty()||s.personal.is_empty(){return None}
 Some(Shelf{title:"Para ti · de tus playlists".into(),strapline:None,strap_thumb:None,own:false,speed_dial:false,more:None,not_interested:Default::default(),kind:ShelfKind::Songs{tracks:s.personal.clone(),rows:1,episodes:false}})
}''',
 '''pub(super) fn connected()->bool{state().lock().is_ok_and(|s|!s.account.refresh.is_empty())}
fn shelf(title:String,tracks:Vec<Track>)->Shelf{
 Shelf{title,strapline:None,strap_thumb:None,own:false,speed_dial:false,more:None,not_interested:Default::default(),kind:ShelfKind::Songs{tracks,rows:1,episodes:false}}
}
// Curate only from authorized account items and locally heard tracks; no public trending filler.
pub(super) fn note_heard(t:&Track){
 if let Ok(mut s)=state().lock(){if s.account.refresh.is_empty(){return}
  if s.recent.first().is_some_and(|x|x.id==t.id){return}
  s.recent.retain(|x|x.id!=t.id);s.recent.insert(0,t.clone());s.recent.truncate(40);s.cached_home=None;
 }
}
pub(super) fn personal_shelves()->std::sync::Arc<Vec<Shelf>>{
 let Ok(mut s)=state().lock()else{return std::sync::Arc::new(vec![])};if s.account.refresh.is_empty(){return std::sync::Arc::new(vec![])}
 let mut out=Vec::new();let day=std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap_or_default().as_secs()/86400;
 if let Some((d,cache))=&s.cached_home{if *d==day{return cache.clone();}}
 let mut recent=s.recent.clone();recent.truncate(20);
 let mut mix=if s.groups.is_empty(){s.personal.clone()}else{mix(s.groups.iter().map(|(_,ts)|{let mut tracks=ts.clone();let n=tracks.len();if n>0{tracks.rotate_left(crate::tvos_layout::mix_rotation(n,day,s.recent.len()*7));}tracks}).collect())};
 if !mix.is_empty(){let count=mix.len();let n=crate::tvos_layout::mix_rotation(count,day,s.recent.len()*3);mix.rotate_left(n);mix.truncate(20);out.push(shelf("Selecciones para ti".into(),mix));}
 if !recent.is_empty(){out.push(shelf("Escuchado recientemente en Daiki Music".into(),recent.clone()));}
 let mut by_artist=std::collections::BTreeMap::<String,Vec<Track>>::new();
 for t in s.recent.iter().chain(s.personal.iter()){let a=t.artist_line();if a.is_empty(){continue}let group=by_artist.entry(a).or_default();if !group.iter().any(|x|x.id==t.id){group.push(t.clone());}}
 let mut artists:Vec<_>=by_artist.into_iter().filter(|(_,ts)|ts.len()>1).collect();artists.sort_by_key(|(_,ts)|std::cmp::Reverse(ts.len()));
 for (name,mut tracks) in artists.into_iter().take(3){tracks.truncate(16);out.push(shelf(format!("Porque escuchas {name}"),tracks));}
 for (name,ts) in &s.groups{if ts.is_empty(){continue}let mut tracks=ts.clone();let n=tracks.len();tracks.rotate_left(crate::tvos_layout::mix_rotation(n,day,s.recent.len()));tracks.truncate(24);out.push(shelf(name.clone(),tracks));}
 let out=std::sync::Arc::new(out);s.cached_home=Some((day,out.clone()));out
}
pub(super) fn library_matches(q:&str)->Vec<Track>{
 let Ok(s)=state().lock()else{return vec![]};if s.account.refresh.is_empty(){return vec![]}
 let q=q.to_lowercase();let mut seen=std::collections::HashSet::new();
 s.groups.iter().flat_map(|(_,tracks)|tracks.iter()).chain(s.recent.iter()).filter(|t|{
  let name=format!("{} {}",t.title,t.artist_line()).to_lowercase();q.split_whitespace().all(|w|name.contains(w))&&seen.insert(t.id.clone())
 }).cloned().take(100).collect()
}'''),
 ('''async fn previews(c:&reqwest::Client,access:&str,lists:&[List],g:u64)->Vec<Track>{
 let mut rows=Vec::new();
 for list in lists.iter().take(12){if !active(g){break}
  let result=c.get(ITEMS).bearer_auth(access).query(&[("part","snippet"),("playlistId",list.id.as_str()),("maxResults","8"),("fields","items(snippet(title,videoOwnerChannelTitle,resourceId(videoId),thumbnails))")]).send().await;
  if let Ok(r)=result{if r.status().is_success(){if let Ok(v)=r.json::<Value>().await{if let Some(a)=v.get("items").and_then(Value::as_array){rows.push(a.iter().filter_map(track).collect());}}}}
 }
 mix(rows)
}''',
 '''fn iso_duration(s:&str)->Option<u32>{
 let mut n=0u32;let mut total=0u32;let mut digits=false;
 for ch in s.strip_prefix("PT")?.chars(){if ch.is_ascii_digit(){n=n.checked_mul(10)?.checked_add(ch.to_digit(10)?)?;digits=true;}else{
 if !digits{return None}let mul=match ch{'H'=>3600,'M'=>60,'S'=>1,_=>return None};total=total.checked_add(n.checked_mul(mul)?)?;n=0;digits=false;}}
 if digits||total==0{None}else{Some(total)}
}
async fn fill_durations(c:&reqwest::Client,access:&str,groups:&mut[(String,Vec<Track>)],g:u64){
 let ids:Vec<String>=groups.iter().flat_map(|(_,ts)|ts.iter()).map(|t|t.id.clone()).collect::<std::collections::BTreeSet<_>>().into_iter().collect();
 let mut durations=std::collections::HashMap::new();
 for chunk in ids.chunks(50){if !active(g){return}let joined=chunk.join(",");
  let result=c.get("https://www.googleapis.com/youtube/v3/videos").bearer_auth(access).query(&[("part","contentDetails"),("id",joined.as_str()),("fields","items(id,contentDetails(duration))")]).send().await;
  if let Ok(r)=result{if r.status().is_success(){if let Ok(v)=r.json::<Value>().await{if let Some(items)=v.get("items").and_then(Value::as_array){for x in items{if let(Some(id),Some(d))=(x.get("id").and_then(Value::as_str),x.pointer("/contentDetails/duration").and_then(Value::as_str).and_then(iso_duration)){durations.insert(id.to_owned(),d);}}}}}}
 }
 for (_,ts) in groups.iter_mut(){for t in ts{if let Some(d)=durations.get(&t.id){t.duration=Some(*d);}}}
}
async fn previews(c:&reqwest::Client,access:&str,lists:&[List],g:u64,ctx:&egui::Context)->(Vec<Track>,Vec<(String,Vec<Track>)>){
 let mut groups:Vec<(String,Vec<Track>)>=Vec::new();
 // The official API exposes the user's rated videos, not the proprietary YTM Home feed.
 let liked=pages(c,access,"https://www.googleapis.com/youtube/v3/videos",&[("part","snippet"),("myRating","like"),("maxResults","50"),("fields","items(id,snippet(title,channelTitle,categoryId,thumbnails))")],g).await.unwrap_or_default();
 let likes:Vec<Track>=liked.iter().filter(|v|v.pointer("/snippet/categoryId").and_then(Value::as_str)==Some("10")).filter_map(|v|{
  let mut p=v.get("snippet")?.clone();p["resourceId"]=serde_json::json!({"videoId":v.get("id")?});p["videoOwnerChannelTitle"]=p.get("channelTitle").cloned().unwrap_or(Value::Null);track(&serde_json::json!({"snippet":p}))
 }).collect();
 if !likes.is_empty(){groups.push(("Tus canciones favoritas".into(),likes));update(g,ctx,|s|{s.personal=mix(groups.iter().map(|(_,ts)|ts.clone()).collect());s.groups=groups.clone();s.cached_home=None;});}
 // Read-only previews, not imported copies. Keep the whole library visible elsewhere.
 for list in lists.iter().take(20){if !active(g){break}
  let result=c.get(ITEMS).bearer_auth(access).query(&[("part","snippet"),("playlistId",list.id.as_str()),("maxResults","50"),("fields","items(snippet(title,videoOwnerChannelTitle,resourceId(videoId),thumbnails))")]).send().await;
  if let Ok(r)=result{if r.status().is_success(){if let Ok(v)=r.json::<Value>().await{if let Some(a)=v.get("items").and_then(Value::as_array){let tracks:Vec<Track>=a.iter().filter_map(track).collect();if !tracks.is_empty(){groups.push((list.title.clone(),tracks));update(g,ctx,|s|{s.personal=mix(groups.iter().map(|(_,ts)|ts.clone()).collect());s.groups=groups.clone();s.cached_home=None;});}}}}}
 }
 fill_durations(c,access,&mut groups,g).await;
 let personal=mix(groups.iter().map(|(_,ts)|ts.clone()).collect());
 (personal,groups)
}'''),
 ('let feed=previews(&c,&access,&lists,g).await;\n      update(g,&ctx,|s|s.personal=feed);',
  'let (feed,groups)=previews(&c,&access,&lists,g,&ctx).await;\n      update(g,&ctx,|s|{s.personal=feed;s.groups=groups;s.cached_home=None;});'),
 ('let items:Vec<Item>=rows.iter().filter_map(track).map(|track|Item{track}).collect();',
  'let mut group=vec![(title.clone(),rows.iter().filter_map(track).collect::<Vec<_>>())];fill_durations(&c,&access,&mut group,g).await;let items:Vec<Item>=group.pop().map(|(_,ts)|ts).unwrap_or_default().into_iter().map(|track|Item{track}).collect();'),
 ('s.personal.clear();s.channel_name.clear();','s.personal.clear();s.groups.clear();s.recent.clear();s.cached_home=None;s.channel_name.clear();')
])
edit("src/ui/pages.rs",[
 ('''    let personal=super::google_tv::personal_shelf();
    // One focus target per tile; no desktop chips, arrow buttons or shelf menus.
    if app.home.as_ref().is_none_or(|h| app.home_loading && h.shelves.is_empty()) {
        placeholder(app, ui, now, 3, CARD);
        return;
    }
    let rows = Rows::new(app, now);
    let Some(h) = &app.home else { return };
    if h.shelves.is_empty() {
        ui.label(RichText::new(crate::tr!("nav-empty")).color(theme::text_dim()));
    }
    // A single oversized discovery shelf followed by more compact square browsing rails.
    let cursor=super::tv_navigation::home_cursor(ui.ctx());
    let mut counts=Vec::new();
    let mut shelves:Vec<_>=h.shelves.iter().enumerate().collect();
    shelves.sort_by_key(|(_,s)|tv_home_rank(&s.title));
    if let Some(s)=&personal{shelves.insert(0,(usize::MAX,s));}''',
 '''    if app.playing() && app.audio.status.position_smooth().as_secs()>=20 {
        if let Some(t)=app.current(){super::google_tv::note_heard(t);}
    }
    let connected=super::google_tv::connected();
    let personal=super::google_tv::personal_shelves();
    if connected && personal.is_empty(){ui.label(RichText::new("Actualizando tus recomendaciones…").font(theme::semibold(24.)));placeholder(app,ui,now,2,CARD);return;}
    if !connected && app.home.as_ref().is_none_or(|h|app.home_loading&&h.shelves.is_empty()){placeholder(app,ui,now,3,CARD);return;}
    let rows=Rows::new(app,now);
    let cursor=super::tv_navigation::home_cursor(ui.ctx());
    let mut counts=Vec::new();
    let mut shelves:Vec<(usize,&crate::model::Shelf)>=if connected{personal.iter().enumerate().collect()}else{app.home.as_ref().map(|h|h.shelves.iter().enumerate().collect()).unwrap_or_default()};
    if !connected{shelves.sort_by_key(|(_,s)|tv_home_rank(&s.title));}'''),
 ('if h.loading_more.is_some(){widgets::skeleton(ui,now,1,CARD);}',
  'if !connected && app.home.as_ref().is_some_and(|h|h.loading_more.is_some()){widgets::skeleton(ui,now,1,CARD);}'),
 ('''    #[cfg(target_os="tvos")]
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
    }''',
 '''    #[cfg(target_os="tvos")]
    if app.xfer.picking.is_none(){tv_search(app,ui,q,now);return;}'''),
 ('// ------------------------------------------------------------------ search\n\nfn search(','''// ------------------------------------------------------------------ search

#[cfg(target_os="tvos")]
fn tv_search(app:&mut App,ui:&mut Ui,q:&str,now:f64){
    let library_id=egui::Id::new("tv-search-library17");
    let mut library=ui.ctx().data(|d|d.get_temp::<bool>(library_id)).unwrap_or(false)&&super::google_tv::connected();
    ui.horizontal(|ui|{
      if pill(ui,"Catálogo",None,!library).clicked(){library=false;}
      if super::google_tv::connected()&&pill(ui,"Tu biblioteca",None,library).clicked(){library=true;}
    });
    ui.ctx().data_mut(|d|d.insert_temp(library_id,library));
    ui.add_space(18.);
    if q.trim().is_empty(){
      let recent=app.recent_searches.clone();
      if !recent.is_empty(){
        ui.label(RichText::new("Búsquedas recientes").font(theme::bold(25.)));
        ui.horizontal_wrapped(|ui|{for item in recent.into_iter().take(8){if pill(ui,&item,Some(icon::SEARCH),false).clicked(){app.actions.push(Action::Go(Page::Search(item)));}}});
        ui.add_space(22.);
      }
      if library {ui.label("Busca títulos o artistas de tus playlists sincronizadas.");return;}
      ui.label(RichText::new("Explorar categorías").font(theme::bold(28.)));
      let categories=[("Pop","pop music",Color32::from_rgb(100,53,130)),("Rock","rock music",Color32::from_rgb(127,56,46)),("Hip-hop","hip hop music",Color32::from_rgb(52,83,126)),("Latina","música latina",Color32::from_rgb(135,70,40)),("R&B","rhythm and blues",Color32::from_rgb(110,57,93)),("Electrónica","electronic music",Color32::from_rgb(42,105,102)),("Relajación","relaxing music",Color32::from_rgb(43,82,109)),("Clásica","música clásica",Color32::from_rgb(109,90,52)),("Década de los 90","90s music",Color32::from_rgb(90,75,137)),("Década de los 2000","2000s music",Color32::from_rgb(126,76,65))];
      let width=((ui.available_width()-45.)/4.).clamp(130.,360.);
      ui.horizontal_wrapped(|ui|{ui.spacing_mut().item_spacing=vec2(12.,12.);
       for (title,query,color) in categories{
        let (r,response)=ui.allocate_exact_size(vec2(width,108.),Sense::click());
        let active=response.has_focus();ui.painter().rect_filled(r,17.,color);
        if active{ui.painter().rect_stroke(r.shrink(2.),15.,egui::Stroke::new(3.,Color32::WHITE),egui::StrokeKind::Inside);ui.ctx().data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),response.id));}
        ui.painter().text(r.left_bottom()+vec2(13.,-15.),Align2::LEFT_BOTTOM,title,theme::bold(22.),Color32::WHITE);
        if response.clicked(){app.search_text=query.into();app.actions.push(Action::Go(Page::Search(query.into())));}
       }
      });
      return;
    }
    let rows=Rows::new(app,now);
    if library{
      let tracks=super::google_tv::library_matches(q);
      ui.label(RichText::new("Resultados en tus playlists").font(theme::bold(27.)));
      if tracks.is_empty(){ui.label("No hay coincidencias en las canciones sincronizadas.");}
      for t in &tracks{
        let o=rows.opts(&app.liked,t,None,false);
        let response=track_row(ui,t,&o,&mut app.actions);
        if widgets::row_activated(ui,&response,false){app.actions.push(Action::Open(Target::Song(t.clone())));app.actions.push(Action::OpenNowPlaying(true));}
      }return;
    }
    let Some(r)=shown_results(&app.search,&app.scoped,q,Scope::Everywhere)else{placeholder(app,ui,now,2,CARD);return};
    let track_list:Vec<&Track>=r.tracks.iter().filter(|t|rows.shows(t)).collect();
    let mut tops:Vec<Card>=Vec::new();
    if let Some(c)=r.top.as_ref(){tops.push(c.clone());}
    for t in track_list.iter().take(6){
      if tops.iter().any(|c|matches!(&c.target,Target::Song(s) if s.id==t.id)){continue;}
      tops.push(Card{title:t.title.clone(),subtitle:t.artist_line(),thumbs:t.thumbs.clone(),target:Target::Song((**t).clone()),round:false,links:Vec::new(),album:None});
    }
    if tops.is_empty()&&r.artists.is_empty()&&r.albums.is_empty()&&r.playlists.is_empty(){ui.label(RichText::new("No se encontraron resultados").font(theme::bold(24.)));return;}
    let width=((ui.available_width()-60.)/5.).clamp(105.,235.);
    for (title,cards) in [("Resultados principales",tops.as_slice()),("Artistas",r.artists.as_slice()),("Álbumes",r.albums.as_slice()),("Playlists",r.playlists.as_slice())]{
      if cards.is_empty(){continue}
      ui.label(RichText::new(title).font(theme::bold(25.)));ui.add_space(8.);
      ui.horizontal_wrapped(|ui|{for c in cards.iter().take(10){widgets::tv_home_card(ui,c,width,false,false,false,&mut app.actions);}});
      ui.add_space(20.);
    }
    if !track_list.is_empty(){
      ui.label(RichText::new("Canciones").font(theme::bold(25.)));ui.add_space(6.);
      for t in track_list{
        let o=rows.opts(&app.liked,t,None,false);
        let response=track_row(ui,t,&o,&mut app.actions);
        if widgets::row_activated(ui,&response,false){app.actions.push(Action::Open(Target::Song(t.clone())));app.actions.push(Action::OpenNowPlaying(true));}
      }
    }
}

fn search(''')
])
edit("src/ui/playback.rs",[
 ('let tv_lyrics_eager=cfg!(target_os="tvos") && self.playing() && !self.window_hidden;',
  'let tv_lyrics_eager=cfg!(target_os="tvos") && self.current().is_some() && !self.window_hidden;\n        #[cfg(target_os="tvos")]\n        if self.playing() && self.audio.status.position_smooth().as_secs()>=20 { if let Some(t)=self.current(){super::google_tv::note_heard(t);} }'),
 ('''        // As the music video it will start as, once that's known (''' ,
 '''        #[cfg(target_os="tvos")]
        if t.duration.is_some() && super::integrations::can_be_named(&t) {
            static ASKED:std::sync::OnceLock<std::sync::Mutex<std::collections::HashMap<String,std::time::Instant>>>=std::sync::OnceLock::new();
            if let Ok(mut asked)=ASKED.get_or_init(||std::sync::Mutex::new(std::collections::HashMap::new())).lock(){
                let now=std::time::Instant::now();asked.retain(|_,when|now.duration_since(*when)<std::time::Duration::from_secs(120));
                if !asked.contains_key(&t.id){asked.insert(t.id.clone(),now);let edit=self.lyric_edits.of(&t.id);self.backend.request(Req::Lyrics{track:t.clone(),edit});}
            }
        }
        // As the music video it will start as, once that's known (''')
])
edit("src/ui/tv_navigation.rs",[
 ('let p=area.right_bottom()-vec2(23.,20.);','let p=area.left_bottom()+vec2(23.,-20.);'),
 ('ui.painter().galley(p-g.size(),g,color);','ui.painter().galley(p-vec2(0.,g.size().y),g,color);')
])

edit("src/ui/tv_navigation.rs",[
 ('fn control_action(app:&mut App,ctx:&egui::Context,i:usize){',
 '''// Timeline preview is not an audio seek until confirmed. Store only the current track id.
static SCRUB:std::sync::OnceLock<std::sync::Mutex<Option<(String,f32)>>>=std::sync::OnceLock::new();
fn scrub_state()->&'static std::sync::Mutex<Option<(String,f32)>>{SCRUB.get_or_init(||std::sync::Mutex::new(None))}
fn scrub_pos(app:&App)->Option<f32>{let id=app.current()?.id.clone();scrub_state().lock().ok()?.as_ref().filter(|(track,_)|track==&id).map(|(_,p)|*p)}
pub(super) fn take_scrub(app:&App)->Option<f32>{let id=app.current()?.id.clone();scrub_state().lock().ok()?.take().filter(|(track,_)|track==&id).map(|(_,p)|p)}
fn cancel_scrub(){if let Ok(mut s)=scrub_state().lock(){*s=None;}}
fn preview_scrub(app:&App,p:f32,total:f32){if let Some(t)=app.current(){if let Ok(mut s)=scrub_state().lock(){*s=Some((t.id.clone(),p.clamp(0.,total.max(0.))));}}}
// The paused Siri Remote timeline uses continuous horizontal displacement, not 5s jumps.
pub(super) fn scrub_touch(app:&mut App,ctx:&egui::Context,raw:&mut egui::RawInput)->bool{
 if !app.np_open||app.playing()||lyric_zone(ctx)!=LyricZone::Controls(7){return false;}
 let total=app.audio.status.duration().map_or(0.,|d|d.as_secs_f32());if total<=0.{return false}
 let key=overlay_id().with("scrub-touch");let mut anchor=ctx.data(|d|d.get_temp::<f32>(key));let mut handled=false;
 for event in &raw.events{
  if let egui::Event::Touch{phase,pos,..}=event{
   handled=true;
   match phase{
    egui::TouchPhase::Start=>anchor=Some(pos.x),
    egui::TouchPhase::Move|egui::TouchPhase::End=>{
     if let Some(x)=anchor{let delta=pos.x-x;if delta.abs()>0.3{let p=scrub_pos(app).unwrap_or_else(||app.audio.status.position_smooth().as_secs_f32());preview_scrub(app,p+delta*total/600.,total);wake_controls(ctx,raw.time.unwrap_or_else(||control_time(ctx)));}}
     anchor=if *phase==egui::TouchPhase::End{None}else{Some(pos.x)};
    },
    egui::TouchPhase::Cancel=>{anchor=None;cancel_scrub();},
   }
  }
 }
 ctx.data_mut(|d|{if let Some(x)=anchor{d.insert_temp(key,x);}else{d.remove::<f32>(key);}});
 handled
}
#[derive(Clone,Copy)]struct SeekRepeat{direction:i32,started:f64,last:f64,target:f32}
fn timeline_arrow(app:&mut App,ctx:&egui::Context,raw:&egui::RawInput,key:egui::Key,now:f64){
 let total=app.audio.status.duration().map_or(0.,|d|d.as_secs_f32());if total<=0.{return}
 let dir=if key==egui::Key::ArrowLeft{-1}else{1};
 let pos=app.audio.status.position_smooth().as_secs_f32();
 let repeat=raw.events.iter().any(|e|matches!(e,egui::Event::Key{key:k,pressed:true,repeat:true,..} if *k==key));
 let id=overlay_id().with("seek-repeat");
 let prior=ctx.data(|d|d.get_temp::<SeekRepeat>(id)).filter(|r|r.direction==dir&&now-r.last<0.8);
 let start=prior.map_or(now,|r|r.started);
 let step=crate::tvos_layout::timeline_delta(repeat,now-start,prior.map_or(0.15,|r|now-r.last));
 let base=if app.playing(){prior.map_or(pos,|r|r.target)}else{scrub_pos(app).unwrap_or(pos)};
 let target=(base+dir as f32*step).clamp(0.,total);
 ctx.data_mut(|d|d.insert_temp(id,SeekRepeat{direction:dir,started:start,last:now,target}));
 if app.playing(){app.actions.push(Action::Seek(target));}else{preview_scrub(app,target,total);}
 ctx.request_repaint();
}
fn control_action(app:&mut App,ctx:&egui::Context,i:usize){'''),
 ('7=>app.toast("Desliza izquierda o derecha para buscar"),',
  '7=>{if let Some(p)=take_scrub(app){app.seek_to(std::time::Duration::from_secs_f32(p));if !app.playing(){app.toggle();}}else if app.playing(){app.toggle();}},'),
 ('let frac=if total>0.{(heard/total).clamp(0.,1.)}else{0.};',
  'let preview=scrub_pos(app);let shown=preview.unwrap_or(heard);let frac=if total>0.{(shown/total).clamp(0.,1.)}else{0.};'),
 ('time(heard),theme::regular(13.)','time(shown),theme::regular(13.)'),
 ('time(total-heard)),theme::regular(13.)','time(total-shown)),theme::regular(13.)'),
 ('if key==egui::Key::Escape {hide_controls(ctx);reset_lyrics(ctx);browse_lyrics(ctx,true);consume(raw,key);return;}',
  'if key==egui::Key::Escape {if scrub_pos(app).is_some(){cancel_scrub();ctx.request_repaint();consume(raw,key);return;}hide_controls(ctx);reset_lyrics(ctx);browse_lyrics(ctx,true);consume(raw,key);return;}'),
 ('''            let total=app.audio.status.duration().map_or(0.,|d|d.as_secs_f32());
            if total>0.{let pos=app.audio.status.position_smooth().as_secs_f32();app.actions.push(Action::Seek((pos+if key==egui::Key::ArrowLeft{-5.}else{5.}).clamp(0.,total)));}''',
  '            timeline_arrow(app,ctx,raw,key,now);'),
 ('if lyrics_active!=prev{reset_lyrics(ctx);','if lyrics_active!=prev{cancel_scrub();reset_lyrics(ctx);'),
 ('''     wake_controls(ctx,now);set_lyric_zone(ctx,LyricZone::Controls(1));if let Some(k)=key{consume(raw,k);}return;''',
  '''     wake_controls(ctx,now);
     if let Some(k)=key.filter(|k|matches!(k,egui::Key::ArrowLeft|egui::Key::ArrowRight)&&!remote_activity){
        set_lyric_zone(ctx,LyricZone::Controls(7));timeline_arrow(app,ctx,raw,k,now);consume(raw,k);
     }else{set_lyric_zone(ctx,LyricZone::Controls(1));if let Some(k)=key{consume(raw,k);}}
     return;''')
])
edit("src/ui/mod.rs",[
 ('let remote_activity=raw.events.iter().any(|e|matches!(e,egui::Event::Touch{phase:egui::TouchPhase::Start|egui::TouchPhase::Move,..}));',
  'let scrubbed=tv_navigation::scrub_touch(self,ctx,raw);\n            if scrubbed{raw.events.retain(|e|!matches!(e,egui::Event::Touch{..}));}\n            let remote_activity=raw.events.iter().any(|e|matches!(e,egui::Event::Touch{phase:egui::TouchPhase::Start|egui::TouchPhase::Move,..}));')
])
edit("src/ui/playback.rs",[
 ('''        if self.toggle_phone() {
            return;
        }
        if let Some(at) = self.resume_at {''',
  '''        if self.toggle_phone() {
            return;
        }
        #[cfg(target_os="tvos")]
        if !self.playing(){if let Some(at)=super::tv_navigation::take_scrub(self){self.seek_to(Duration::from_secs_f32(at));}}
        if let Some(at) = self.resume_at {''')
])

layout=root/"src/tvos_layout.rs"
with layout.open("a",encoding="utf-8") as f:
 f.write("""
/// Ten-second direct taps; repeat presses select 2x, 3x and 4x seeking.
pub fn timeline_delta(repeat:bool,held:f64,delta:f64)->f32{
 if !repeat{return 10.;}
 let speed=if held>=2.5{4.}else if held>=1.2{3.}else{2.};
 speed*delta.clamp(0.08,0.5) as f32
}
pub fn mix_rotation(count:usize,day:u64,heard:usize)->usize{
 if count==0{0}else{((day%(count as u64)) as usize+heard%count)%count}
}
#[cfg(test)]
mod tv_personal17_tests{
 use super::*;
 #[test]fn tap_exact_ten(){assert_eq!(timeline_delta(false,0.,0.),10.);}
 #[test]fn repeats_accelerate(){assert_eq!(timeline_delta(true,0.4,0.5),1.);assert_eq!(timeline_delta(true,1.4,0.5),1.5);assert_eq!(timeline_delta(true,3.,0.5),2.);}
 #[test]fn stale_input_is_bounded(){assert_eq!(timeline_delta(true,3.,50.),2.);}
 #[test]fn no_mix_empty(){assert_eq!(mix_rotation(0,10,9),0);}
 #[test]fn mix_varies_by_day_and_heard(){assert_ne!(mix_rotation(11,100,0),mix_rotation(11,101,0));assert_ne!(mix_rotation(11,100,0),mix_rotation(11,100,3));}
}
""")
for f in [root/"tvos/Info.plist", root/"tvos/DaikiTopShelf.appex/Info.plist"]:
 if f.exists():
  p=plistlib.loads(f.read_bytes());assert p["CFBundleVersion"]=="16";p["CFBundleVersion"]="17";f.write_bytes(plistlib.dumps(p))
print("Build17: account-only personalized rails, tvOS search, eager and next-in-queue lyrics, bottom-left brand")
