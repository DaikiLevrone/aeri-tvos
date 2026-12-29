//! Native tvOS catalogue: a UIKit collection presents the same in-memory Aeri metadata.
//! The Rust player remains authoritative. No second account, audio resolver or media network client.
use super::{Action,App,Page,LibTab};
use crate::model::{Card,Shelf,ShelfKind,Target,Track,Thumb};
use egui::{Context,Id};
use serde_json::{json,Value};
use std::{ffi::CString,time::Duration};
#[path="native_browse_protocol.rs"] mod protocol;
use protocol::accepted_index;
unsafe extern "C" {
    fn daiki_browse_sync(payload:*const std::ffi::c_char, revision:u64);
    fn daiki_browse_hide();
    fn daiki_browse_visible()->i32;
    fn daiki_browse_take(rev:*mut u64,action:*mut i32)->i32;
    fn daiki_search_open(initial:*const std::ffi::c_char);
    fn daiki_search_take(out:*mut u8,capacity:usize)->i32;
}
pub(super) fn owns_input()->bool { unsafe { daiki_browse_visible()!=0 } }
#[derive(Clone)]
enum Intent { Menu, Search, Account, Playing, Legacy, Refresh, HomeMore, HistoryMore, GooglePlaylist(String), GoogleBack, Navigate(Page), Open(Target), Local(Track) }
#[derive(Clone,Default)]
struct Snapshot { revision:u64, payload:String, intents:Vec<Intent> }
struct Builder { intents:Vec<Intent>, sections:Vec<Value> }
impl Builder {
    fn new()->Self{Self{intents:Vec::new(),sections:Vec::new()}}
    fn action(&mut self, action:Intent)->usize{let i=self.intents.len();self.intents.push(action);i}
    fn item(&mut self,title:&str,subtitle:&str,thumbs:&[Thumb],round:bool,action:Intent)->Value{
        json!({"title":title,"subtitle":subtitle,"art":crate::model::pick_thumb(thumbs,448).map(|t|t.url.as_str()).unwrap_or(""),"round":round,"action":self.action(action)})
    }
    fn section(&mut self,title:&str,mode:&str,items:Vec<Value>){
        if !items.is_empty(){self.sections.push(json!({"title":title,"mode":mode,"items":items}));}
    }
    fn cards(&mut self,app:&App,title:&str,mode:&str,cards:&[Card]){
        let mut items=Vec::new();
        for c in cards {
            if let Target::Song(t)=&c.target {
                if !visible(app,t){continue}
            }
            items.push(self.item(&c.title,&c.subtitle,&c.thumbs,c.round,Intent::Open(c.target.clone())));
        }
        self.section(title,mode,items);
    }
    fn tracks(&mut self,app:&App,title:&str,mode:&str,tracks:&[Track]){
        let mut items=Vec::new();
        for t in tracks {
            if visible(app,t) {
                items.push(self.item(&t.title,&t.artist_line(),&t.thumbs,false,Intent::Local(t.clone())));
            }
        }
        self.section(title,mode,items);
    }
    fn shelves(&mut self,app:&App,shelves:&[Shelf]){
        for shelf in shelves {
            if app.hidden_home.iter().any(|t|t.eq_ignore_ascii_case(&shelf.title)){continue;}
            match &shelf.kind {
                ShelfKind::Cards(cards)=>self.cards(app,&shelf.title,if cards.len()<=2{"hero"}else{"rail"},cards),
                ShelfKind::Songs{tracks,..}=>self.tracks(app,&shelf.title,"rail",tracks),
            }
        }
    }
}
fn visible(app:&App,t:&Track)->bool { !(app.hide_explicit && t.explicit) && !app.hiding.by_artist(t) }
fn supported(p:&Page)->bool{matches!(p,Page::Home|Page::Explore|Page::NewReleases|Page::Search(_)|Page::Library(_)|Page::Album(_)|Page::Playlist(_)|Page::Artist(_)|Page::ListenAgain(_))}
fn title(p:&Page)->&'static str{
    match p{
        Page::Home|Page::ListenAgain(_)=>"Inicio",Page::Explore|Page::NewReleases=>"Novedades",
        Page::Search(q) if q=="karaoke canciones"=>"A cantar",
        Page::Search(q) if q=="vídeos musicales"=>"Vídeos musicales",
        Page::Search(q) if q=="radio música"=>"Radio",
        Page::Search(_)=>"Buscar",Page::Library(_)=>"Biblioteca",Page::Album(_)=>"Álbum",Page::Playlist(_)=>"Playlist",Page::Artist(_)=>"Artista",_=>"Daiki Music"
    }
}
fn nav_tabs(app:&App,b:&mut Builder,tab:LibTab)->Vec<Value>{
    [(LibTab::History,"Escuchado recientemente","clock"),(LibTab::Playlists,"Playlists","music.note.list"),
     (LibTab::Artists,"Artistas","music.mic"),(LibTab::Albums,"Álbumes","square.stack"),
     (LibTab::Saved,"Canciones","music.note"),(LibTab::Songs,"Favoritos","star"),
     (LibTab::Downloads,"Descargas","arrow.down.circle"),(LibTab::Uploads,"Subidas","arrow.up.circle"),
     (LibTab::Podcasts,"Podcasts","waveform")]
     .into_iter().filter(|(t,_,_)|*t!=LibTab::Podcasts||app.show_podcasts)
     .map(|(t,label,icon)|json!({"title":label,"icon":icon,"selected":t==tab,"action":b.action(Intent::Navigate(Page::Library(t)))})).collect()
}
fn native_library(app:&App,b:&mut Builder,tab:LibTab,google:bool){
    if tab==LibTab::Downloads {
        if let Some(tracks)=&app.downloads {b.tracks(app,"Descargas","list",tracks);}
        return
    }
    if google{
        // The official account only exposes the groups actually returned to Aeri.
        match tab {
            LibTab::Playlists=>{
                let (selected,tracks,lists)=super::google_tv::native_library_lists();
                if let Some(name)=selected {
                    let back=b.item("Todas las playlists","Volver",&[],false,Intent::GoogleBack);
                    b.section("Biblioteca","categories",vec![back]);b.tracks(app,&name,"list",&tracks);
                }else{
                    let items=lists.into_iter().map(|(id,title,count,thumbs)|b.item(&title,&format!("{count} canciones"),&thumbs,false,Intent::GooglePlaylist(id))).collect();
                    b.section("Tus playlists","grid",items);
                }
            },
            LibTab::Artists|LibTab::Albums=>{
                let mut groups=std::collections::BTreeMap::<String,Vec<Track>>::new();
                for t in super::google_tv::native_library_tracks(LibTab::Saved){
                    let name=if tab==LibTab::Artists{t.artists.first().map(|a|a.name.clone())}else{t.album.as_ref().map(|a|a.name.clone())};
                    if let Some(name)=name.filter(|n|!n.is_empty()){groups.entry(name).or_default().push(t);}
                }
                for (name,tracks) in groups{b.tracks(app,&name,"rail",&tracks);}
            }
            LibTab::Saved|LibTab::Songs|LibTab::History=>b.tracks(app,tab.label(),"list",&super::google_tv::native_library_tracks(tab)),
            _=>{}
        }
        return
    }
    match tab {
        LibTab::History=>if let Some(h)=&app.history{b.tracks(app,"Escuchado recientemente","list",&h.tracks);},
        LibTab::Uploads=>if let Some(t)=&app.uploads{b.tracks(app,"Subidas","list",t);},
        LibTab::Saved|LibTab::Songs=>if let Some(o)=app.opened(if tab==LibTab::Saved{super::LIBRARY_SONGS}else{super::LIKED_MUSIC}){b.tracks(app,tab.label(),"list",&o.c.tracks);},
        _=>if let Some(lib)=&app.library{
            let cards=match tab{LibTab::Playlists=>&lib.playlists,LibTab::Artists=>&lib.artists,LibTab::Albums=>&lib.albums,LibTab::Podcasts=>&lib.podcasts,_=>return};
            b.cards(app,tab.label(),"grid",cards);
        }
    }
}
fn build(app:&App)->(Value,Vec<Intent>){
    let mut b=Builder::new();
    let section=title(&app.page);
    let menu=b.action(Intent::Menu);let legacy=b.action(Intent::Legacy);let refresh=b.action(Intent::Refresh);
    let account=b.action(Intent::Account);let playing=b.action(Intent::Playing);
    let search=b.action(Intent::Search);
    let google=super::google_tv::connected()&&!app.logged_in;
    let mut label=section.to_owned();let mut status=String::new();let mut sidebar=Vec::new();let mut more:Option<usize>=None;
    let mut is_search=false;let mut query=String::new();
    match &app.page {
        Page::Home=>{
            if google {
                let shelves=super::google_tv::account_shelves();
                status=if shelves.is_empty(){super::google_tv::account_status().1}else{"Tu biblioteca de Google".into()};
                b.shelves(app,&shelves);
            } else if let Some(h)=app.home.as_ref(){
                b.shelves(app,&h.shelves);
                if h.continuation.is_some() && h.loading_more.is_none(){more=Some(b.action(Intent::HomeMore));}
            }
        }
        Page::Explore=>if let Some(e)=&app.explore{
            b.cards(app,"Novedades destacadas","hero",&e.new_albums);
            b.cards(app,"Listas de éxitos","rail",&e.charts);
            b.tracks(app,"Canciones nuevas destacadas","list",&e.top);
            for g in &e.moods {
                let items=g.moods.iter().map(|m|b.item(&m.title,"", &[],false,Intent::Navigate(Page::Mood(m.params.clone())))).collect();
                b.section(&g.title,"categories",items);
            }
        },
        Page::NewReleases=>if let Some(e)=&app.explore{b.cards(app,"Nuevos álbumes","grid",&e.new_all);},
        Page::Search(q)=>{
            is_search=true;query=q.clone();
            if q.trim().is_empty(){
                let items=[("Éxitos","éxitos"),("Pop","pop"),("Latina","música latina"),("Hip-hop","hip hop"),("Rock","rock"),("Electrónica","electrónica"),("Jazz","jazz"),("Música clásica","música clásica")]
                    .into_iter().map(|(name,query)|b.item(name,"",&[],false,Intent::Navigate(Page::Search(query.into())))).collect();
                b.section("Explorar categorías","categories",items);
            }else{
                if google{
                    let tracks=super::google_tv::library_matches(q);
                    b.tracks(app,"En tu biblioteca","list",&tracks);
                }
                if let Some(s)=app.search.as_ref().filter(|s|s.query==*q){
                    if let Some(top)=s.top.as_ref(){b.cards(app,"Resultado principal","rail",std::slice::from_ref(top));}
                    b.tracks(app,"Canciones","list",&s.tracks);
                    b.cards(app,"Artistas","rail",&s.artists);
                    b.cards(app,"Álbumes","rail",&s.albums);
                    b.cards(app,"Playlists","rail",&s.playlists);
                }
            }
        }
        Page::Library(tab)=>{
            sidebar=nav_tabs(app,&mut b,*tab);label=tab.label().to_owned();
            native_library(app,&mut b,*tab,google);
            if *tab==LibTab::History&&!google&&app.history.as_ref().is_some_and(|h|h.pages.more()){more=Some(b.action(Intent::HistoryMore));}
            if !google&&!app.logged_in&&*tab!=LibTab::Downloads{status="Inicia sesión para consultar tu biblioteca.".into();}
            if google&&matches!(tab,LibTab::Uploads|LibTab::Podcasts){status="Esta categoría no está disponible en la API de Google.".into();}
        }
        Page::Album(id)|Page::Playlist(id)=>if let Some(o)=app.opened(id){
            label=o.c.title.clone();status=o.c.subtitle.clone();b.tracks(app,"Canciones","list",&o.c.tracks);
        },
        Page::Artist(id)=>if let Some(a)=app.artist.as_ref().filter(|a|a.id==*id){
            label=a.name.clone();b.tracks(app,"Canciones principales","list",&a.top);b.cards(app,"Playlists","rail",&a.playlists);b.cards(app,"Artistas similares","rail",&a.similar);
        },
        Page::ListenAgain(params)=>if let Some(h)=app.listen_again.as_ref().filter(|h|&h.params==params){b.cards(app,"Vuelve a escuchar","grid",&h.cards);},
        _=>{}
    }
    if b.sections.is_empty()&&status.is_empty() {
        status=if app.loading||app.home_loading{"Cargando…"}else if app.load_failed{"No se pudo cargar. Elige Actualizar."}else if is_search{"No hay resultados disponibles."}else{"No hay elementos disponibles todavía."}.into();
    }
    let current=app.current().map(|t|json!({"title":t.title,"artist":t.artist_line(),"playing":app.playing(),"art":crate::model::pick_thumb(&t.thumbs,160).map(|t|t.url.as_str()).unwrap_or("")}));
    let data=json!({"page":format!("{:?}",app.page),"title":label,"section":section,"status":status,"sections":b.sections,
      "sidebar":sidebar,"menu":menu,"legacy":legacy,"refresh":refresh,"account":account,"playing":playing,"search":search,"search_mode":is_search,"query":query,"more":more,"current":current});
    (data,b.intents)
}
fn open_track(app:&mut App,t:Track){
    // Existing authorized local files are playable without resolving protected media.
    if crate::downloads::path(&t.id).is_some(){
        app.actions.push(Action::PlayOffline(vec![t],0));app.actions.push(Action::OpenNowPlaying(true));
    }else{
        app.actions.push(Action::SongInfo(t));
        app.toast("No se encontró un archivo de audio autorizado en la biblioteca local.");
    }
}
fn perform(app:&mut App,ctx:&Context,intent:Intent,now:f64,legacy:Id){
    match intent{
        Intent::Menu=>super::tv_navigation::show_menu(ctx),
        Intent::Search=>if let Ok(q)=CString::new(app.search_text.as_str()){
            ctx.data_mut(|d|d.insert_temp(Id::new("daiki-native-search27"),true));
            unsafe{daiki_search_open(q.as_ptr())};
        },
        Intent::Account=>super::google_tv::open(app.backend.data_dir(),ctx),
        Intent::Playing=>if app.current().is_some(){app.np_tab=super::NpTab::Lyrics;app.actions.push(Action::OpenNowPlaying(true));},
        Intent::Legacy=>{ctx.data_mut(|d|d.insert_temp(legacy,app.page.clone()));},
        Intent::Refresh=>app.refresh(),
        Intent::HomeMore=>if let Some(h)=&mut app.home{
            if h.loading_more.is_none(){if let Some(token)=h.continuation.clone(){h.loading_more=Some(now);app.backend.request(crate::backend::Req::HomeMore(token,app.home_videos));}}
        },
        Intent::HistoryMore=>app.request_history_more(),
        Intent::GooglePlaylist(id)=>super::google_tv::native_select_list(&id,app.backend.data_dir(),ctx),
        Intent::GoogleBack=>super::google_tv::native_close_list(),
        Intent::Navigate(page)=>{app.actions.push(Action::Go(page));},
        Intent::Open(Target::Song(t))|Intent::Local(t)=>open_track(app,t),
        Intent::Open(target)=>app.actions.push(Action::Open(target)),
    }
    ctx.request_repaint();
}
pub(super) fn frame(app:&mut App,ctx:&Context,now:f64){
    let key=Id::new("daiki-native-catalogue27");let legacy=key.with("legacy");
    let snap=ctx.data(|d|d.get_temp::<Snapshot>(key)).unwrap_or_default();
    for _ in 0..16{let(mut revision,mut index)=(0u64,-1i32);
        if unsafe{daiki_browse_take(&mut revision,&mut index)}==0{break;}
        if let Some(intent)=accepted_index(snap.revision,revision,index,snap.intents.len()).and_then(|i|snap.intents.get(i)).cloned(){perform(app,ctx,intent,now,legacy);}
    }
    let pending=Id::new("daiki-native-search27");
    if ctx.data(|d|d.get_temp::<bool>(pending)).unwrap_or(false){
        let mut buf=[0u8;1024];let n=unsafe{daiki_search_take(buf.as_mut_ptr(),buf.len())};
        if n!=0{ctx.data_mut(|d|d.remove::<bool>(pending));}
        if n>0 && n as usize<=buf.len(){if let Ok(q)=std::str::from_utf8(&buf[..n as usize]){app.actions.push(Action::Go(Page::Search(q.trim().to_owned())));}}
        ctx.request_repaint_after(Duration::from_millis(90));
    }
    let old=ctx.data(|d|d.get_temp::<Page>(legacy));
    if old.as_ref().is_some_and(|p|p!=&app.page){ctx.data_mut(|d|d.remove::<Page>(legacy));}
    let fallback=ctx.data(|d|d.get_temp::<bool>(Id::new("tv-floating-navigation").with("fallback"))).unwrap_or(false);
    let show=supported(&app.page)&&old.as_ref()!=Some(&app.page)&&!app.np_open&&!app.fullscreen&&!app.settings_open&&!app.queue_open&&!super::google_tv::is_open()&&app.dialog.is_none()&&app.notes_dialog.is_none()&&!fallback;
    if !show{
        unsafe{daiki_browse_hide();}
        if owns_input(){ctx.request_repaint_after(Duration::from_millis(60));}
        return
    }
    super::google_tv::ensure(app.backend.data_dir(),ctx);
    if matches!(app.page,Page::Library(LibTab::Playlists)){super::google_tv::native_pump_list(app.backend.data_dir(),ctx);}
    if app.playing()&&app.audio.status.position_smooth().as_secs()>=20{if let Some(t)=app.current(){super::google_tv::note_heard(t);}}
    // Keep input responsive while the Rust event loop is otherwise idle. Rebuild only on
    // a 250 ms budget or a page transition, and never recreate focus for unchanged data.
    let lastkey=key.with("last");let last=ctx.data(|d|d.get_temp::<f64>(lastkey)).unwrap_or(-100.);
    if now-last>=0.25 || !owns_input(){
        ctx.data_mut(|d|d.insert_temp(lastkey,now));
        let(data,intents)=build(app);
        let payload=data.to_string();
        if payload!=snap.payload || !owns_input(){
            let revision=snap.revision.wrapping_add(1).max(1);
            if let Ok(c)=CString::new(payload.as_str()){
                unsafe{daiki_browse_sync(c.as_ptr(),revision);}
                ctx.data_mut(|d|d.insert_temp(key,Snapshot{revision,payload,intents}));
            }
        }
    }
    ctx.request_repaint_after(Duration::from_millis(90));
}
