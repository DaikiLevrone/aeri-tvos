#!/usr/bin/env python3
from pathlib import Path
import sys,shutil,plistlib
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("source")
repo=Path(__file__).resolve().parent
def edit(path,old,new):
 p=root/path;s=p.read_text(encoding="utf8")
 assert s.count(old)==1,(path,old,s.count(old))
 p.write_text(s.replace(old,new),encoding="utf8")
a="src/aerilink.rs";u="src/ui/aerilink.rs";b="src/ui/native_browse.rs";m="src/ui/mod.rs";r="src/ui/responses.rs";back="src/backend.rs"
# Provenance must travel with original Home response across the async channel.
edit(back,"    Home(ytm::HomePage),\n    HomeMore(ytm::HomePage),","    Home(ytm::HomePage,u64,bool),\n    HomeMore(ytm::HomePage,u64,bool),")
edit(back,"Resp::Home(_)\n                | Resp::HomeMore(_)","Resp::Home(..)\n                | Resp::HomeMore(..)")
edit(back,"Resp::Home(ytm::home(api, params.as_deref(), me, videos).await?)","Resp::Home(ytm::home(api, params.as_deref(), me, videos).await?,epoch,me)")
edit(back,"Resp::HomeMore(ytm::home_more(api, &token, me, videos).await?)","Resp::HomeMore(ytm::home_more(api, &token, me, videos).await?,epoch,me)")
edit(m,"    home: Option<HomeState>,","    home: Option<HomeState>,\n    #[cfg(target_os=\"tvos\")] home_feed_epoch:Option<u64>,")
edit(m,"            home: None,","            home: None,\n            #[cfg(target_os=\"tvos\")] home_feed_epoch:None,")
edit(r,"Resp::Home(page) if home_is_stale","Resp::Home(page,_,_) if home_is_stale")
edit(r,"Resp::HomeMore(page) if home_is_stale","Resp::HomeMore(page,_,_) if home_is_stale")
edit(r,"            Resp::Home(page) => self.on_home(page),\n            Resp::HomeMore(page) => {","""            Resp::Home(page,epoch,auth) => {
                if epoch!=self.backend.api().epoch()||auth!=self.backend.is_logged_in(){return;}
                #[cfg(target_os="tvos")]
                {self.home_feed_epoch=auth.then_some(epoch);}
                self.on_home(page);
            }
            Resp::HomeMore(page,epoch,auth) => {
                if epoch!=self.backend.api().epoch()||auth!=self.backend.is_logged_in(){return;}
                #[cfg(target_os="tvos")]
                if auth&&self.home_feed_epoch!=Some(epoch){return;}""")
edit(r,"        self.home = None;\n        self.home_loading = true;","        self.home = None;\n        #[cfg(target_os=\"tvos\")] {self.home_feed_epoch=None;self.tv_feed_invalidate(true);}\n        self.home_loading = true;")
# TV-only extra protocol message and capability. No media resolver or API request.
shutil.copyfile(repo/"feed-meta29.rs",root/"src/aerilink/feed_meta.rs")
p=root/a;p.write_text(p.read_text(encoding="utf8")+'\n#[cfg(target_os="tvos")] #[path="aerilink/feed_meta.rs"] pub(crate) mod feed_meta;\n',encoding="utf8")
edit(a,"pub enum Ask {\n","pub enum Ask {\n    #[cfg(target_os=\"tvos\")] HomeMetadata {n:u64},\n")
edit(a,"struct Caps {\n","struct Caps {\n    feed_meta:bool,\n")
edit(a,'let caps = vec!["remote", "speed"];','let caps = vec!["remote", "speed", "feed-meta-v1"];')
edit(a,"let caps = Caps { remote, play,","let caps = Caps { feed_meta:both(\"feed-meta-v1\"),remote, play,")
edit(a,'if !tv_remote_policy::allows_message(t.as_str()?, said.contains_key("items")) {return None;}','if !(t.as_str()==Some("home_metadata")&&caps.feed_meta)&&!tv_remote_policy::allows_message(t.as_str()?, said.contains_key("items")) {return None;}')
edit(a,'        "cmd" if caps.remote => {','        #[cfg(target_os="tvos")]\n        "home_metadata" if caps.feed_meta&&said.len()==1 => Some(Ask::HomeMetadata{n:n?}),\n        "cmd" if caps.remote => {')
if (root/"src/aerilink/tests.rs").exists():edit("src/aerilink/tests.rs","Caps { remote: true, play: true,","Caps { feed_meta:false,remote: true, play: true,")
# Permission is session memory only. Any reconnect, opt-out, loss of login or epoch clears it.
edit(u,"    link: Link,\n","    link: Link,\n    #[cfg(target_os=\"tvos\")] feed_grants:BTreeMap<u64,u64>,\n    #[cfg(target_os=\"tvos\")] feed_last:BTreeMap<u64,Instant>,\n    #[cfg(target_os=\"tvos\")] feed_sent:std::collections::BTreeSet<u64>,\n    #[cfg(target_os=\"tvos\")] feed_revision:u64,\n")
edit(u,"        let fixed = fixed_code();","        #[cfg(target_os=\"tvos\")] self.tv_feed_invalidate(!self.link_enabled);\n        let fixed = fixed_code();")
edit(u,"        self.phones.link.forget(id);","        #[cfg(target_os=\"tvos\")] if let Some(s)=self.phones.connected.iter().find(|p|p.id==id).map(|p|p.serial){self.phones.link.send(s,&json!({\"t\":\"home_metadata_invalidated\"}));self.phones.feed_grants.remove(&s);self.phones.feed_last.remove(&s);self.phones.feed_sent.remove(&s);}\n        self.phones.link.forget(id);")
edit(u,"        self.phones.connected.retain(|p| p.serial != serial);","        #[cfg(target_os=\"tvos\")] {self.phones.feed_grants.remove(&serial);self.phones.feed_last.remove(&serial);self.phones.feed_sent.remove(&serial);}\n        self.phones.connected.retain(|p| p.serial != serial);")
edit(u,"    fn on_phone(&mut self, serial: u64, ask: Ask) {","    fn on_phone(&mut self, serial: u64, ask: Ask) {\n        #[cfg(target_os=\"tvos\")] if let Ask::HomeMetadata{n}=&ask{self.tv_feed_reply(serial,*n);return;}")
edit(u,"        let (n, done) = match ask {","        let (n, done) = match ask {\n            #[cfg(target_os=\"tvos\")] Ask::HomeMetadata{..}=>return,")
p=root/u;p.write_text(p.read_text(encoding="utf8")+"\n"+(repo/"feed-link29.rs").read_text(encoding="utf8").replace("    fn tv_feed_invalidate(","    pub(super) fn tv_feed_invalidate("),encoding="utf8")
# Native Home provenance and honest Google library label; never call it personalized Aeri.
edit("src/ui/pages.rs",'    } else if app.home.as_ref().is_none_or(|h|app.home_loading&&h.shelves.is_empty()){placeholder(app,ui,now,3,CARD);return;}','    } else if app.logged_in&&!app.tv_feed_ready(){ui.label("Inicio original todavía no disponible");return;} else if app.home.as_ref().is_none_or(|h|app.home_loading&&h.shelves.is_empty()){placeholder(app,ui,now,3,CARD);return;}')

edit(b,'status=if shelves.is_empty(){super::google_tv::account_status().1}else{"Tu biblioteca de Google".into()};','status=if shelves.is_empty(){super::google_tv::account_status().1}else{"Biblioteca de Google · sin feed personalizado de Aeri".into()};')
edit(b,'} else if let Some(h)=app.home.as_ref(){\n                b.shelves(app,&h.shelves);','''} else if app.logged_in&&!app.tv_feed_ready(){
                status="Esperando el feed original de esta sesión de Aeri…".into();
            } else if let Some(h)=app.home.as_ref(){
                if !app.logged_in {status="Inicio público · sin sesión original de Aeri".into();}
                b.shelves(app,&h.shelves);''')
edit(b,"enum Intent { LinkBack,","enum Intent { LinkFeedToggle(String), LinkBack,")
edit(b,"i @ (Intent::LinkBack|","i @ (Intent::LinkFeedToggle(_)|Intent::LinkBack|")
edit(b,'            for phone in app.phones.tv_link_phones(){\n                items.push','''            for phone in app.phones.tv_link_phones(){
                if phone.here.is_some()&&!app.tv_feed_ready()&&!app.tv_feed_allowed(&phone.id){
                    items.push(b.item("Inicio original no disponible","Necesita sesión original y feed cargado",&[],false,Intent::LinkNoop));
                }else if phone.here.is_some()&&(app.tv_feed_ready()||app.tv_feed_allowed(&phone.id)){
                    items.push(b.item(if app.tv_feed_allowed(&phone.id){"Dejar de compartir Inicio"}else{"Compartir Inicio con iPhone"},&phone.name,&[],false,Intent::LinkFeedToggle(phone.id.clone())));
                }
                items.push''')
edit(b,"        Intent::LinkToggle=>{\n            app.link_enabled=!app.link_enabled;","        Intent::LinkFeedToggle(id)=>app.tv_feed_toggle(&id),\n        Intent::LinkToggle=>{\n            app.link_enabled=!app.link_enabled;\n            if !app.link_enabled{app.tv_feed_invalidate(true);}")
for p in (root/"tvos").rglob("*.plist"):
 try:data=plistlib.loads(p.read_bytes())
 except Exception:continue
 if str(data.get("CFBundleVersion"))=="28":data["CFBundleVersion"]="29";p.write_bytes(plistlib.dumps(data))
print("V29 metadata-only feed integrated")
