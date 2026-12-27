//! Official Google device authorization. Separate from Aeri's web-cookie session.
//! Metadata only, read-only YouTube Data API. No credentials or tokens in logs.
use std::{path::{Path,PathBuf},sync::{Mutex,OnceLock,atomic::{AtomicU64,Ordering}},time::{Duration,Instant}};
use serde::{Deserialize,Serialize};
use serde_json::Value;
use super::App;
use super::google_protocol::{self,Poll};
const STORE:&str="google-tv-oauth";
const SCOPE:&str="https://www.googleapis.com/auth/youtube.readonly";
const DEVICE:&str="https://oauth2.googleapis.com/device/code";
const TOKEN:&str="https://oauth2.googleapis.com/token";
const LISTS:&str="https://www.googleapis.com/youtube/v3/playlists";
const ITEMS:&str="https://www.googleapis.com/youtube/v3/playlistItems";
#[derive(Clone,Default,Serialize,Deserialize)]
struct Account {id:String,secret:String,refresh:String}
#[derive(Clone)]
struct List {id:String,title:String,count:u64}
#[derive(Clone)]
struct Item {title:String,artist:String}
#[derive(Default)]
struct State {
 open:bool, busy:bool, account:Account, code:Option<(String,String)>,
 lists:Vec<List>, items:Vec<Item>, selected:Option<String>, status:String, configured:bool,
}
static STATE:OnceLock<Mutex<State>>=OnceLock::new();
static GENERATION:AtomicU64=AtomicU64::new(0);
fn state()->&'static Mutex<State>{STATE.get_or_init(||Mutex::new(State::default()))}
fn active(g:u64)->bool{GENERATION.load(Ordering::Acquire)==g}
fn update(g:u64,ctx:&egui::Context,f:impl FnOnce(&mut State)){
 if let Ok(mut s)=state().lock(){if active(g){f(&mut s);ctx.request_repaint();}}
}
fn valid_client(id:&str,secret:&str)->bool{
 id.ends_with(".apps.googleusercontent.com") && id.len()<250 && !secret.trim().is_empty() && secret.len()<250
}
fn load(dir:&Path)->Option<Account>{crate::vault::read(STORE,dir).ok().flatten().and_then(|v|serde_json::from_slice(&v).ok())}
fn save(dir:&Path,a:&Account)->Result<(),String>{
 let bytes=serde_json::to_vec(a).map_err(|_|"No se pudo preparar la configuración.".to_owned())?;
 crate::vault::set(STORE,dir,&bytes).map_err(|_|"No se pudo guardar de forma segura en el llavero.".to_owned())
}
pub(super) fn open(dir:&Path,ctx:&egui::Context){
 if let Ok(mut s)=state().lock(){
  if !s.configured { if let Some(a)=load(dir){s.account=a;} s.configured=true; }
  s.open=true;
 }
 ctx.request_repaint();
}
fn error(v:&Value)->String{
 match v.get("error").and_then(Value::as_str).unwrap_or("") {
 "access_denied"=>"Acceso denegado en Google.",
 "invalid_client"=>"Cliente OAuth incorrecto. Debe ser de TV y dispositivos de entrada limitada.",
 "invalid_grant"|"expired_token"=>"La autorización venció. Solicita un código nuevo.",
 "admin_policy_enforced"|"org_internal"=>"Google no permite este acceso con la cuenta seleccionada.",
 _=>"Google rechazó la solicitud. Revisa el cliente y la API de YouTube.",
 }.into()
}
async fn post(c:&reqwest::Client,url:&str,fields:&[(&str,&str)])->Result<Value,String>{
 let body=c.post(url).form(fields).send().await.map_err(|_|"No se pudo conectar con Google.".to_owned())?;
 body.json::<Value>().await.map_err(|_|"Respuesta no válida de Google.".to_owned())
}
fn field(v:&Value,k:&str)->Result<String,String>{v.get(k).and_then(Value::as_str).filter(|s|!s.is_empty()).map(str::to_owned).ok_or_else(||"Faltan datos en la respuesta de Google.".to_owned())}
fn token(v:&Value)->Result<String,String>{
 if v.get("error").is_some(){return Err(error(v));}
 if !google_protocol::granted_scope(v.get("scope").and_then(Value::as_str),SCOPE){return Err("No se concedió el permiso de lectura.".into());}
 if v.get("token_type").and_then(Value::as_str)!=Some("Bearer"){return Err("Tipo de autorización no válido.".into())}
 field(v,"access_token")
}
async fn authenticate(c:&reqwest::Client,a:&mut Account,g:u64,ctx:&egui::Context)->Result<String,String>{
 let v=post(c,DEVICE,&[("client_id",&a.id),("scope",SCOPE)]).await?;
 if v.get("error").is_some(){return Err(error(&v));}
 let device=field(&v,"device_code")?;
 let code=field(&v,"user_code")?;
 let uri=field(&v,"verification_url").or_else(|_|field(&v,"verification_uri"))?;
 let u=url::Url::parse(&uri).map_err(|_|"URL de verificación no válida.".to_owned())?;
 if !google_protocol::allowed_verification(u.scheme(),u.host_str()){return Err("La URL de verificación no es de Google.".into());}
 let expires=v.get("expires_in").and_then(Value::as_u64).unwrap_or(600).min(1800);
 let mut delay=v.get("interval").and_then(Value::as_u64).unwrap_or(5).max(5);
 let end=Instant::now()+Duration::from_secs(expires);
 update(g,ctx,|s|{s.code=Some((uri,code));s.status="Abre la dirección en el iPhone e introduce el código.".into();});
 while active(g) && Instant::now()<end {
  tokio::time::sleep(Duration::from_secs(delay)).await;
  if !active(g)||Instant::now()>=end{break}
  let v=post(c,TOKEN,&[("client_id",&a.id),("client_secret",&a.secret),("device_code",&device),("grant_type","urn:ietf:params:oauth:grant-type:device_code")]).await?;
  match google_protocol::poll_status(v.get("error").and_then(Value::as_str),delay) {
   Poll::Wait(next)=>{delay=next;continue},
   Poll::Failed=>return Err(error(&v)),
   Poll::Granted=>{let access=token(&v)?;a.refresh=field(&v,"refresh_token")?;return Ok(access)}
  }
 }
 Err("Código vencido o cancelado.".into())
}
async fn refresh(c:&reqwest::Client,a:&Account)->Result<String,String>{
 let v=post(c,TOKEN,&[("client_id",&a.id),("client_secret",&a.secret),("refresh_token",&a.refresh),("grant_type","refresh_token")]).await?;
 token(&v)
}
async fn pages(c:&reqwest::Client,access:&str,endpoint:&str,params:&[(&str,&str)],g:u64)->Result<Vec<Value>,String>{
 let mut rows=vec![];let mut page=String::new();
 let mut seen=std::collections::HashSet::new();
 for _ in 0..100 {
  if !active(g){return Err("Cancelado.".into())}
  let mut req=c.get(endpoint).bearer_auth(access).query(params);
  if !page.is_empty(){req=req.query(&[("pageToken",page.as_str())]);}
  let resp=req.send().await.map_err(|_|"No se pudo consultar YouTube.".to_owned())?;
  if !resp.status().is_success(){return Err(format!("YouTube Data API devolvió {}. Comprueba que esté habilitada y que la cuota esté disponible.",resp.status().as_u16()));}
  let v:Value=resp.json().await.map_err(|_|"Respuesta de YouTube no válida.".to_owned())?;
  let items=v.get("items").and_then(Value::as_array).ok_or_else(||"Respuesta sin lista de elementos.".to_owned())?;
  rows.extend(items.iter().cloned());
  match v.get("nextPageToken").and_then(Value::as_str).filter(|x|!x.is_empty()){
   None=>return Ok(rows),Some(p)=>{if !seen.insert(p.to_owned()){return Err("Paginación repetida; vuelve a intentar.".into())}page=p.to_owned();}
  }
 }
 Err("La lista supera el límite de seguridad de la consulta.".into())
}
fn value(v:&Value,path:&str)->String{v.pointer(path).and_then(Value::as_str).unwrap_or("").to_owned()}
enum Job{Connect,Items(String,String)}
fn start(ctx:&egui::Context,dir:PathBuf,mut a:Account,job:Job){
 let g=GENERATION.fetch_add(1,Ordering::AcqRel)+1;
 if let Ok(mut s)=state().lock(){s.busy=true;s.code=None;s.status="Conectando con Google...".into();}
 let ctx=ctx.clone();
 std::thread::spawn(move||{
  let result=(||->Result<(),String>{
   let rt=tokio::runtime::Builder::new_current_thread().enable_all().build().map_err(|_|"No se pudo iniciar la conexión.".to_owned())?;
   rt.block_on(async{
    let c=reqwest::Client::builder().timeout(Duration::from_secs(20)).redirect(reqwest::redirect::Policy::none()).build().map_err(|_|"No se pudo iniciar la conexión.".to_owned())?;
    match job{
     Job::Connect=>{
      if !valid_client(&a.id,&a.secret){return Err("Configura primero el cliente OAuth de tu proyecto de Google Cloud.".into());}
      let access=if a.refresh.is_empty(){authenticate(&c,&mut a,g,&ctx).await?}else{refresh(&c,&a).await?};
      if !active(g){return Err("Cancelado.".into())}
      save(&dir,&a)?;
      update(g,&ctx,|s|{s.account=a.clone();s.code=None;});
      let rows=pages(&c,&access,LISTS,&[("part","snippet,contentDetails"),("mine","true"),("maxResults","50"),("fields","nextPageToken,items(id,snippet(title),contentDetails(itemCount))")],g).await?;
      let lists:Vec<List>=rows.iter().map(|v|List{id:value(v,"/id"),title:value(v,"/snippet/title"),count:v.pointer("/contentDetails/itemCount").and_then(Value::as_u64).unwrap_or(0)}).filter(|x|!x.id.is_empty()).collect();
      update(g,&ctx,|s|{s.account=a;s.code=None;s.selected=None;s.items.clear();s.status=format!("{} playlists importadas de YouTube.",lists.len());s.lists=lists;});
     }
     Job::Items(id,title)=>{
      let access=refresh(&c,&a).await?;
      let rows=pages(&c,&access,ITEMS,&[("part","snippet"),("playlistId",&id),("maxResults","50"),("fields","nextPageToken,items(snippet(title,videoOwnerChannelTitle))")],g).await?;
      let items:Vec<Item>=rows.iter().map(|v|Item{title:value(v,"/snippet/title"),artist:value(v,"/snippet/videoOwnerChannelTitle")}).collect();
      update(g,&ctx,|s|{s.selected=Some(title);s.status=format!("{} elementos, en el orden de la playlist.",items.len());s.items=items;});
     }
    }
    Ok(())
   })
  })();
  update(g,&ctx,|s|{s.busy=false;s.code=None;if let Err(e)=result{s.status=e;}});
 });
}
pub(super) fn draw(app:&mut App,ctx:&egui::Context){
 let Ok(mut s)=state().lock()else{return};if !s.open{return}
 let mut job=None;let mut disconnect=false;let mut close=false;
 let modal=egui::Modal::new(egui::Id::new("google-tv-oauth-dialog")).backdrop_color(egui::Color32::from_black_alpha(100)).show(ctx,|ui|{
  ui.set_width(640.0_f32.min(ctx.content_rect().width()-100.0));
  ui.heading("Biblioteca de Google");
  ui.label("Acceso oficial de solo lectura a las playlists de YouTube. No inicia la sesión web de YouTube Music ni activa Premium.");
  ui.add_space(8.0);
  if s.account.refresh.is_empty() && !s.busy{
   ui.label("Configuración inicial: crea un cliente de tipo TV y dispositivos de entrada limitada en console.cloud.google.com/auth/clients y habilita YouTube Data API v3.");
   ui.label("ID de cliente OAuth");ui.text_edit_singleline(&mut s.account.id);
   ui.label("Secreto del cliente (se guarda solo en el llavero del Apple TV)");
   ui.add(egui::TextEdit::singleline(&mut s.account.secret).password(true));
   if ui.add_enabled(valid_client(&s.account.id,&s.account.secret),egui::Button::new("Obtener código de Google")).clicked(){job=Some(Job::Connect);}
  }else if !s.busy{
   ui.horizontal(|ui|{
    if ui.button("Actualizar mis playlists").clicked(){job=Some(Job::Connect);}
    if ui.button("Desconectar cuenta local").clicked(){disconnect=true;}
   });
  }
  if let Some((uri,code))=&s.code {
   ui.label(format!("En el iPhone: {uri}"));
   ui.label(egui::RichText::new(code).size(36.0).strong());
  }
  if s.busy{ui.spinner();if ui.button("Cancelar consulta").clicked(){GENERATION.fetch_add(1,Ordering::AcqRel);s.busy=false;s.code=None;s.status="Cancelado.".into();}}
  if !s.status.is_empty(){ui.label(&s.status);}
  if let Some(title)=s.selected.clone(){
   ui.horizontal(|ui|{if ui.button("Volver a playlists").clicked(){s.selected=None;s.items.clear();}ui.heading(title);});
   egui::ScrollArea::vertical().max_height(ctx.content_rect().height()*0.42).show(ui,|ui|{
    for (i,item) in s.items.iter().enumerate(){ui.label(format!("{}  {} · {}",i+1,item.title,item.artist));}
   });
  }else{
   egui::ScrollArea::vertical().max_height(ctx.content_rect().height()*0.38).show(ui,|ui|{
    for list in &s.lists{if ui.add_enabled(!s.busy,egui::Button::new(format!("{}  ·  {}",list.title,list.count))).clicked(){job=Some(Job::Items(list.id.clone(),list.title.clone()));}}
   });
  }
  if ui.button("Cerrar").clicked(){close=true;}
 });
 if modal.should_close(){close=true}
 let dir=app.backend.data_dir().to_path_buf();
 if disconnect{GENERATION.fetch_add(1,Ordering::AcqRel);crate::vault::delete(STORE,&dir);s.account=Account::default();s.code=None;s.lists.clear();s.items.clear();s.selected=None;s.busy=false;s.status="Cuenta local desconectada. Puedes revocar el acceso en myaccount.google.com/connections.".into();}
 if close{s.open=false;if s.busy{GENERATION.fetch_add(1,Ordering::AcqRel);s.busy=false;s.code=None;}}
 let a=s.account.clone();drop(s);
 if !close{if let Some(job)=job{start(ctx,dir,a,job);}}
}

