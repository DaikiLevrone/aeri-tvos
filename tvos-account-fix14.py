from pathlib import Path
import sys,plistlib,hashlib,shutil
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
def edit(rel,a,b):
 p=root/rel;s=p.read_text(encoding='utf-8');n=s.count(a);assert n==1,(rel,a[:100],n);p.write_text(s.replace(a,b,1),encoding='utf-8',newline='\n')
# Offline MIT QR generator, pinned upstream source; user code is shown, never embedded in URL.
qr=Path(__file__).with_name('qrcodegen14.rs');assert hashlib.sha256(qr.read_bytes()).hexdigest()=='a4546464799faaea27393dd60a24be08349618fb98333decbaf686d4c98ca410';shutil.copyfile(qr,root/'src/ui/qrcodegen14.rs')
p='src/ui/google_tv.rs'
edit(p,'use super::App;', '''use super::{App,Action};
use crate::{model::{Track,Link,Thumb,Shelf,ShelfKind},theme};
#[path="qrcodegen14.rs"] mod qrgen;
use qrgen::{QrCode,QrCodeEcc};''')
edit(p,'const ITEMS:&str="https://www.googleapis.com/youtube/v3/playlistItems";', '''const ITEMS:&str="https://www.googleapis.com/youtube/v3/playlistItems";
const CHANNELS:&str="https://www.googleapis.com/youtube/v3/channels";''')
edit(p,'struct Item {title:String,artist:String}', 'struct Item {track:Track}')
edit(p,'lists:Vec<List>, items:Vec<Item>, selected:Option<String>, status:String, configured:bool,','lists:Vec<List>, items:Vec<Item>, selected:Option<String>, status:String, configured:bool,\n channel_name:String, personal:Vec<Track>, last_sync:Option<Instant>,')
edit(p,'pub(super) fn open(dir:&Path,ctx:&egui::Context){', '''fn configure(s:&mut State,dir:&Path){if !s.configured {if let Some(a)=load(dir).or_else(bundled_client){s.account=a;}s.configured=true;}}
pub(super) fn account_label()->String {state().lock().map(|s|s.channel_name.clone()).unwrap_or_default()}
// Account data is a live view, never copied into public files or a second local playlist.
pub(super) fn ensure(dir:&Path,ctx:&egui::Context){
 let ready=if let Ok(mut s)=state().lock(){configure(&mut s,dir);
  if !s.busy && s.selected.is_none() && !s.account.refresh.is_empty() && s.last_sync.is_none_or(|t|t.elapsed()>=Duration::from_secs(900)){
   s.last_sync=Some(Instant::now());Some(s.account.clone())
  }else{None}
 }else{None};
 if let Some(a)=ready{start(ctx,dir.to_path_buf(),a,Job::Connect);}
}
pub(super) fn personal_shelf()->Option<Shelf>{
 let s=state().lock().ok()?;if s.account.refresh.is_empty()||s.personal.is_empty(){return None}
 Some(Shelf{title:"Para ti · de tus playlists".into(),strapline:None,strap_thumb:None,own:false,speed_dial:false,more:None,not_interested:Default::default(),kind:ShelfKind::Songs{tracks:s.personal.clone(),rows:1,episodes:false}})
}
pub(super) fn open(dir:&Path,ctx:&egui::Context){
 ensure(dir,ctx);''')
edit(p,'s.status="Abre la dirección en el iPhone e introduce el código.".into();','s.status="Escanea el QR con tu teléfono e introduce el código en Google.".into();')
edit(p,'enum Job{Connect,Items(String,String)}', '''fn track(v:&Value)->Option<Track>{
 let id=value(v,"/snippet/resourceId/videoId");let title=value(v,"/snippet/title");
 if id.len()!=11||!id.bytes().all(|c|c.is_ascii_alphanumeric()||c==b'-'||c==b'_')||title.is_empty()||title=="Deleted video"||title=="Private video"{return None}
 let artist=value(v,"/snippet/videoOwnerChannelTitle");
 let mut thumbs=Vec::new();for k in ["default","medium","high","standard","maxres"]{
  if let Some(t)=v.pointer(&format!("/snippet/thumbnails/{k}")){
   if let Some(u)=t.get("url").and_then(Value::as_str).filter(|u|u.starts_with("https://")){
    thumbs.push(Thumb{url:u.to_owned(),width:t.get("width").and_then(Value::as_u64).unwrap_or(320) as u32,height:t.get("height").and_then(Value::as_u64).unwrap_or(180) as u32});
   }
  }
 }
 let artists=if artist.is_empty(){vec![]}else{vec![Link{name:artist,id:None}]};
 Some(Track{id,title,artists,thumbs,..Default::default()})
}
// Interleave playlists rather than flooding the feed with songs from one list.
fn mix(rows:Vec<Vec<Track>>)->Vec<Track>{
 let mut seen=std::collections::HashSet::new();let mut out=Vec::new();
 for i in 0..8{for r in &rows{if let Some(t)=r.get(i){if seen.insert(t.id.clone())&&out.len()<36{out.push(t.clone())}}}}
 out
}
async fn previews(c:&reqwest::Client,access:&str,lists:&[List],g:u64)->Vec<Track>{
 let mut rows=Vec::new();
 for list in lists.iter().take(12){if !active(g){break}
  let result=c.get(ITEMS).bearer_auth(access).query(&[("part","snippet"),("playlistId",list.id.as_str()),("maxResults","8"),("fields","items(snippet(title,videoOwnerChannelTitle,resourceId(videoId),thumbnails))")]).send().await;
  if let Ok(r)=result{if r.status().is_success(){if let Ok(v)=r.json::<Value>().await{if let Some(a)=v.get("items").and_then(Value::as_array){rows.push(a.iter().filter_map(track).collect());}}}}
 }
 mix(rows)
}
enum Job{Connect,Items(String,String)}''')
edit(p,'let rows=pages(&c,&access,LISTS,&[("part","snippet,contentDetails")', '''let channels=pages(&c,&access,CHANNELS,&[("part","snippet"),("mine","true"),("maxResults","50"),("fields","nextPageToken,items(snippet(title))")],g).await.unwrap_or_default();
      let channel_name=channels.first().map(|v|value(v,"/snippet/title")).unwrap_or_default();
      let rows=pages(&c,&access,LISTS,&[("part","snippet,contentDetails")''')
edit(p,'update(g,&ctx,|s|{s.account=a;s.code=None;s.selected=None;s.items.clear();s.status=format!("{} playlists importadas de YouTube.",lists.len());s.lists=lists;});','''update(g,&ctx,|s|{s.account=a;s.channel_name=channel_name;s.code=None;s.selected=None;s.items.clear();s.status=format!("{} playlists sincronizadas.",lists.len());s.lists=lists.clone();s.last_sync=Some(Instant::now());});
      let feed=previews(&c,&access,&lists,g).await;
      update(g,&ctx,|s|s.personal=feed);''')
edit(p,'("fields","nextPageToken,items(snippet(title,videoOwnerChannelTitle))")','("fields","nextPageToken,items(snippet(title,videoOwnerChannelTitle,resourceId(videoId),thumbnails))")')
edit(p,'let items:Vec<Item>=rows.iter().map(|v|Item{title:value(v,"/snippet/title"),artist:value(v,"/snippet/videoOwnerChannelTitle")}).collect();','let items:Vec<Item>=rows.iter().filter_map(track).map(|track|Item{track}).collect();')
edit(p,'pub(super) fn draw(app:&mut App,ctx:&egui::Context){','''fn qr(ui:&mut egui::Ui,uri:&str,side:f32){
 let id=egui::Id::new(("google-tv-qr",uri));
 let tex=ui.ctx().data(|d|d.get_temp::<egui::TextureHandle>(id)).or_else(||{
  let code=QrCode::encode_text(uri,QrCodeEcc::Medium).ok()?;let quiet=4_i32;
  let size=(code.size()+quiet*2) as usize;
  let mut pixels=vec![egui::Color32::WHITE;size*size];
  for y in 0..code.size(){for x in 0..code.size(){if code.get_module(x,y){pixels[(y+quiet) as usize*size+(x+quiet) as usize]=egui::Color32::BLACK;}}}
  let image=egui::ColorImage::new([size,size],pixels);
  let t=ui.ctx().load_texture("google official login QR",image,egui::TextureOptions::NEAREST);
  ui.ctx().data_mut(|d|d.insert_temp(id,t.clone()));Some(t)
 });
 if let Some(t)=tex{ui.image((t.id(),egui::Vec2::splat(side)));}
}
// Library UI uses the original theme and directly displays live Google playlists.
pub(super) fn draw_library(app:&mut App,ui:&mut egui::Ui)->bool{
 let dir=app.backend.data_dir().to_path_buf();ensure(&dir,ui.ctx());
 let Ok(mut s)=state().lock()else{return false};if s.account.refresh.is_empty(){return false}
 let mut job=None;let mut open_account=false;
 ui.horizontal(|ui|{ui.label(egui::RichText::new(if s.channel_name.is_empty(){"Mi cuenta"}else{&s.channel_name}).font(theme::semibold(22.0)).color(theme::text()));
 if super::widgets::pill(ui,"Cuenta",Some(theme::icon::CIRCLE_USER),false).clicked(){open_account=true;}});
 ui.add_space(12.0);
 if s.busy&&s.lists.is_empty(){ui.spinner();ui.label("Sincronizando tu biblioteca…");}
 if let Some(title)=s.selected.clone(){
  if super::widgets::pill(ui,"Todas las playlists",None,false).clicked(){s.selected=None;s.items.clear();}
  ui.label(egui::RichText::new(title).font(theme::bold(28.0)).color(theme::text()));
  let tracks:Vec<_>=s.items.iter().map(|i|i.track.clone()).collect();
  if !tracks.is_empty()&&super::widgets::pill(ui,"Reproducir",Some(theme::icon::PLAY),true).clicked(){app.actions.push(Action::PlayFound(tracks.clone(),0));}
  for (i,t) in tracks.iter().enumerate(){let title=format!("{}  ·  {}",t.title,t.artist_line());
   if super::widgets::pill(ui,&title,None,false).clicked(){app.actions.push(Action::PlayFound(tracks.clone(),i));}}
 }else{
  ui.label(egui::RichText::new("Tus playlists").font(theme::bold(28.0)).color(theme::text()));
  for l in &s.lists{let title=format!("{}  ·  {} canciones",l.title,l.count);
   if ui.add_enabled_ui(!s.busy,|ui|super::widgets::pill(ui,&title,Some(theme::icon::LIBRARY),false)).inner.clicked(){job=Some(Job::Items(l.id.clone(),l.title.clone()));}}
  if s.lists.is_empty()&&!s.busy&&!s.status.is_empty(){ui.label(&s.status);}
 }
 let a=s.account.clone();drop(s);
 if open_account{open(&dir,ui.ctx());}else if let Some(j)=job{start(ui.ctx(),dir,a,j);}
 true
}
pub(super) fn draw(app:&mut App,ctx:&egui::Context){''')
edit(p,'let modal=egui::Modal::new(egui::Id::new("google-tv-oauth-dialog")).backdrop_color(egui::Color32::from_black_alpha(100)).show(ctx,|ui|{\n  ui.set_width(640.0_f32.min(ctx.content_rect().width()-100.0));\n  ui.heading("Biblioteca de Google");\n  ui.label("Acceso oficial de solo lectura a las playlists de YouTube. No inicia la sesión web de YouTube Music ni activa Premium.");','''let modal=egui::Modal::new(egui::Id::new("google-tv-oauth-dialog")).frame(egui::Frame::new().fill(theme::surface_fill()).corner_radius(egui::CornerRadius::same(24)).stroke(egui::Stroke::new(1.0,theme::glass(0.16))).inner_margin(egui::Margin::same(24))).backdrop_color(egui::Color32::from_black_alpha(72)).show(ctx,|ui|{
  ui.set_width((ctx.content_rect().width()*0.78).clamp(280.0,850.0));
  ui.label(egui::RichText::new("Daiki Music · Cuenta").font(theme::bold(30.0)).color(theme::text()));
  if !s.channel_name.is_empty(){ui.label(egui::RichText::new(&s.channel_name).font(theme::semibold(24.0)).color(theme::text()));}
  super::widgets::note(ui,"Conecta tu cuenta de Google para ver tus playlists y selecciones personales. Acceso oficial de lectura.",theme::regular(17.0),theme::text_dim());''')
edit(p,'if let Some((uri,code))=&s.code {\n   ui.label(format!("En el iPhone: {uri}"));\n   ui.label(egui::RichText::new(code).size(36.0).strong());\n  }','''if let Some((uri,code))=&s.code {
   let side=(ctx.content_rect().height()*0.39).clamp(116.0,260.0);
   ui.horizontal(|ui|{qr(ui,uri,side);ui.add_space(24.0);ui.vertical(|ui|{
    ui.label(egui::RichText::new("Escanea desde tu celular").font(theme::semibold(22.0)).color(theme::text()));
    ui.label(egui::RichText::new(uri).font(theme::regular(16.0)).color(theme::text_dim()));
    ui.add_space(15.0);ui.label(egui::RichText::new("Introduce este código").font(theme::regular(18.0)).color(theme::text_dim()));
    ui.label(egui::RichText::new(code).font(theme::bold(38.0)).color(theme::text()));
   });});
  }''')
edit(p,'if ui.button("Actualizar mis playlists").clicked(){job=Some(Job::Connect);}','if super::widgets::pill(ui,"Actualizar cuenta",None,false).clicked(){job=Some(Job::Connect);}')
edit(p,'if ui.button("Desconectar cuenta local").clicked(){disconnect=true;}','if super::widgets::pill(ui,"Cerrar sesión",None,false).clicked(){disconnect=true;}')
# Account dialog is account-only. Direct library handles results (not a separate import panel).
a='  if let Some(title)=s.selected.clone(){';b='  if ui.button("Cerrar").clicked(){close=true;}'
f=root/p;s=f.read_text(encoding='utf-8');start=s.index(a,s.index('pub(super) fn draw(app:'));end=s.index(b,start);s=s[:start]+s[end:];f.write_text(s,encoding='utf-8',newline='\n')
edit(p,'s.lists.clear();s.items.clear();s.selected=None;s.busy=false;', 's.lists.clear();s.items.clear();s.personal.clear();s.channel_name.clear();s.last_sync=None;s.selected=None;s.busy=false;')
# Native home uses exactly the same rail renderer and focus accounting as existing shelves.
p='src/ui/pages.rs'
edit(p,'fn tv_home(app: &mut App, ui: &mut Ui, now: f64) {','''fn tv_home(app: &mut App, ui: &mut Ui, now: f64) {
    super::google_tv::ensure(app.backend.data_dir(),ui.ctx());
    let channel=super::google_tv::account_label();
    if !channel.is_empty(){ui.label(RichText::new(format!("Hola, {channel}")).font(theme::semibold(19.0)).color(theme::text_dim()));}
    let personal=super::google_tv::personal_shelf();''')
edit(p,'    shelves.sort_by_key(|(_,s)|tv_home_rank(&s.title));\n    for (i,s) in shelves {','    shelves.sort_by_key(|(_,s)|tv_home_rank(&s.title));\n    if let Some(s)=&personal{shelves.insert(0,(usize::MAX,s));}\n    for (i,s) in shelves {')
edit(p,'    #[cfg(target_os = "tvos")]\n    if pill(ui,"Mis playlists de Google",Some(icon::LIBRARY),false).clicked() {\n        super::google_tv::open(app.backend.data_dir(),ui.ctx());\n    }\n','')
edit(p,'    // Downloads are on this computer; the rest is the account\'s.','''    #[cfg(target_os = "tvos")]
    if !app.logged_in && tab==LibTab::Playlists && super::google_tv::draw_library(app,ui){return;}
    // Downloads are on this computer; the rest is the account's.''')
edit('src/ui/tv_navigation.rs','row("Mis playlists de Google","Conectar / importar".into(),SettingAction::Google)','row("Cuenta de Google",{let n=super::google_tv::account_label();if n.is_empty(){"Conectar".into()}else{n}},SettingAction::Google)')
# One scrolling owner per Home rail: no drag/inertia or second card scroll request.
edit('src/ui/pages.rs','''let mut strip=egui::ScrollArea::horizontal().id_salt(id)
            .scroll_bar_visibility(egui::scroll_area::ScrollBarVisibility::AlwaysHidden).auto_shrink([false,true]);
        if selected&&cursor.pending{
            let x=cursor.col as f32*(card_px+18.0)-(ui.available_width()-card_px)*0.5;
            strip=strip.horizontal_scroll_offset(x.max(0.0));
        }''','''let mut strip=egui::ScrollArea::horizontal().id_salt(id)
            .scroll_source(egui::scroll_area::ScrollSource::NONE)
            .scroll_bar_visibility(egui::scroll_area::ScrollBarVisibility::AlwaysHidden).auto_shrink([false,true]);
        if selected{
            let max=(cards.len() as f32*(card_px+18.0)-18.0-ui.available_width()).max(0.0);
            let target=(cursor.col as f32*(card_px+18.0)-(ui.available_width()-card_px)*0.5).clamp(0.0,max);
            let offset=ui.ctx().animate_value_with_time(egui::Id::new(id).with("rail-focus-offset"),target,0.16);
            strip=strip.horizontal_scroll_offset(offset);
        }''')
edit('src/ui/widgets.rs','if jump{resp.request_focus();resp.scroll_to_me(None);}', 'if jump{resp.request_focus();}')
# Lyrics are requested when playback begins, using original scheduler and cache (once per track).
edit('src/ui/playback.rs','let seen = super::lyrics_ask::Seen { on_screen: self.lyrics_on_screen(), hidden: self.window_hidden, playing: heard };','let tv_lyrics_eager=cfg!(target_os="tvos") && self.playing() && !self.window_hidden;\n        let seen = super::lyrics_ask::Seen { on_screen: self.lyrics_on_screen() || tv_lyrics_eager, hidden: self.window_hidden, playing: heard };')
# System Now Playing receives branded artwork; retain image and dynamically choose a translucent contrasting label.
edit('tvos/native-media.m','static NSString *str(const char *p)', '''static UIImage *daikiBrandArtwork(UIImage *img) {
    if(!img||img.size.width<1||img.size.height<1)return img;
    CGFloat k=MIN(1.0,900.0/MAX(img.size.width,img.size.height));CGSize dims=CGSizeMake(img.size.width*k,img.size.height*k);
    UIGraphicsImageRendererFormat *fmt=[UIGraphicsImageRendererFormat defaultFormat];fmt.scale=1;fmt.opaque=YES;
    UIGraphicsImageRenderer *renderer=[[UIGraphicsImageRenderer alloc] initWithSize:dims format:fmt];
    UIImage *logo=[UIImage imageWithContentsOfFile:[NSBundle.mainBundle pathForResource:@"daiki-music" ofType:@"png"]];
    return [renderer imageWithActions:^(UIGraphicsImageRendererContext *context){
        [img drawInRect:(CGRect){CGPointZero,dims}];
        CGFloat h=MAX(16,MIN(dims.width,dims.height)*0.068), pad=h*0.26;
        UIFont *font=[UIFont systemFontOfSize:h*0.47 weight:UIFontWeightSemibold];
        NSDictionary *attrs=@{NSFontAttributeName:font,NSForegroundColorAttributeName:UIColor.whiteColor};
        NSString *label=@"Daiki Music";CGSize text=[label sizeWithAttributes:attrs];
        CGRect box=CGRectMake(dims.width-text.width-h-pad*3-h*0.24,dims.height-h-pad,h+text.width+pad*2,h);
        [[UIColor colorWithWhite:0 alpha:0.32] setFill];[[UIBezierPath bezierPathWithRoundedRect:box cornerRadius:h*0.28] fill];
        if(logo)[logo drawInRect:CGRectMake(box.origin.x+pad*0.5,box.origin.y+h*0.12,h*0.76,h*0.76)];
        [label drawAtPoint:CGPointMake(box.origin.x+h,box.origin.y+(h-text.height)*0.5) withAttributes:attrs];
    }];
}
static NSString *str(const char *p)''')
edit('tvos/native-media.m','UIImage *img=[UIImage imageWithContentsOfFile:path];','UIImage *img=daikiBrandArtwork([UIImage imageWithContentsOfFile:path]);')
edit('tvos/build-ipa.sh','cp LICENSE "$app/LICENSE"','cp LICENSE "$app/LICENSE"\ncp tvos/daiki-music.png "$app/daiki-music.png"')
# Match the artwork-side label to the original theme and album contrast, instead of a fixed opaque stamp.
edit('src/ui/tv_navigation.rs','ui.painter().rect_filled(r,side*0.23,Color32::from_black_alpha(160));\n    ui.painter().image(tex.id(),r.shrink(2.0),Rect::from_min_max(pos2(0.,0.),pos2(1.,1.)),Color32::from_white_alpha(220));','''let font=theme::semibold((side*0.33).clamp(10.0,17.0));
    let text=ui.painter().layout_no_wrap("Daiki Music".into(),font,Color32::from_white_alpha(235));
    let box_r=Rect::from_min_max(pos2(r.left()-text.size().x-10.0,r.top()),r.max);
    ui.painter().rect_filled(box_r,side*0.23,Color32::from_black_alpha(78));
    ui.painter().galley(pos2(box_r.left()+5.0,box_r.center().y-text.size().y*0.5),text,Color32::WHITE);
    ui.painter().image(tex.id(),r.shrink(2.0),Rect::from_min_max(pos2(0.,0.),pos2(1.,1.)),Color32::from_white_alpha(220));''')
# Persistent opt-out applies to both tvOS UI and system artwork sent to iPhone.
edit('tvos/native-media.m','static NSMutableDictionary *metadata;','static NSMutableDictionary *metadata;\nstatic UIImage *lastOriginalArtwork;\nint daiki_brand_enabled(void) { NSUserDefaults *d=NSUserDefaults.standardUserDefaults; return [d objectForKey:@"DaikiShowBrand"]==nil || [d boolForKey:@"DaikiShowBrand"]; }')
edit('tvos/native-media.m','if(!img||img.size.width<1||img.size.height<1)return img;','if(!daiki_brand_enabled()||!img||img.size.width<1||img.size.height<1)return img;')
edit('tvos/native-media.m','UIImage *img=daikiBrandArtwork([UIImage imageWithContentsOfFile:path]);','lastOriginalArtwork=[UIImage imageWithContentsOfFile:path];\n            UIImage *img=daikiBrandArtwork(lastOriginalArtwork);')
edit('tvos/native-media.m','static NSString *str(const char *p)', '''void daiki_brand_set(int enabled) {
    [NSUserDefaults.standardUserDefaults setBool:enabled!=0 forKey:@"DaikiShowBrand"];
    dispatch_async(dispatch_get_main_queue(), ^{
        if(metadata && lastOriginalArtwork){
            UIImage *img=daikiBrandArtwork(lastOriginalArtwork);
            metadata[MPMediaItemPropertyArtwork]=[[MPMediaItemArtwork alloc] initWithBoundsSize:img.size requestHandler:^UIImage *(CGSize size){return img;}];
            MPNowPlayingInfoCenter.defaultCenter.nowPlayingInfo=metadata;
        }
    });
}
static NSString *str(const char *p)''')
edit('tvos/native-media.m','metadata=[NSMutableDictionary dictionary];','metadata=[NSMutableDictionary dictionary]; lastOriginalArtwork=nil;')
edit('src/ui/tv_navigation.rs','unsafe extern "C"{','unsafe extern "C"{\n fn daiki_brand_enabled()->i32;\n fn daiki_brand_set(enabled:i32);')
edit('src/ui/tv_navigation.rs','pub(super) fn cover_mark(ui:&Ui,cover:Rect){', '''static BRAND:std::sync::OnceLock<std::sync::atomic::AtomicBool>=std::sync::OnceLock::new();
static BRAND_CLOCK:std::sync::atomic::AtomicU64=std::sync::atomic::AtomicU64::new(0);
fn brand_enabled()->bool{BRAND.get_or_init(||std::sync::atomic::AtomicBool::new(unsafe{daiki_brand_enabled()}!=0)).load(std::sync::atomic::Ordering::Relaxed)}
fn toggle_brand(){let on=!brand_enabled();BRAND.get().unwrap().store(on,std::sync::atomic::Ordering::Relaxed);unsafe{daiki_brand_set(on as i32);}}
pub(super) fn set_brand_clock(t:f64){BRAND_CLOCK.store(t.to_bits(),std::sync::atomic::Ordering::Relaxed);}
pub(super) fn cover_mark(ui:&Ui,cover:Rect){
 if !brand_enabled(){return}
 let t=f64::from_bits(BRAND_CLOCK.load(std::sync::atomic::Ordering::Relaxed));
 let alpha=(78.0+13.0*(t*0.8).sin()) as u8;''')
edit('src/ui/tv_navigation.rs','Color32::from_black_alpha(78)','Color32::from_black_alpha(alpha)')
edit('src/ui/tv_navigation.rs','Quality,Spatial,Background','Quality,Spatial,Brand,Background')
edit('src/ui/tv_navigation.rs','row("Audio espacial","AetherEngine".into(),SettingAction::Spatial)]','row("Audio espacial","AetherEngine".into(),SettingAction::Spatial),row("Mostrar marca Daiki Music",yes(brand_enabled()),SettingAction::Brand)]')
edit('src/ui/tv_navigation.rs','Spatial=>{show_spatial(app);},','Spatial=>{show_spatial(app);},\n   Brand=>{toggle_brand();ctx.request_repaint();},')
edit('src/ui/shell.rs','app.bg_time += dt * (speed * app.bg_speed) as f64 * boost as f64;','app.bg_time += dt * (speed * app.bg_speed) as f64 * boost as f64;\n        #[cfg(target_os = "tvos")] super::tv_navigation::set_brand_clock(app.bg_time);')
for rel in ['tvos/Info.plist','tvos/DaikiTopShelf.appex/Info.plist']:
 f=root/rel
 if f.exists():
  v=plistlib.loads(f.read_bytes());assert v['CFBundleVersion']=='13';v['CFBundleVersion']='14';f.write_bytes(plistlib.dumps(v,sort_keys=False))
print('Build14: direct Google account and playlists, personal feed, offline QR, eager lyrics, system cover branding')
