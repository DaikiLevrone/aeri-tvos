// Read-only local metadata, never passes Track/Card structs or provider identifiers to wire.
#[cfg(target_os="tvos")]
impl App {
    pub(super) fn tv_feed_ready(&self)->bool{
        crate::aerilink::feed_meta::provenance(self.home_feed_epoch,self.backend.api().epoch(),self.logged_in&&self.backend.is_logged_in(),self.home_stale||self.home_loading||self.home.is_none())
    }
    pub(super) fn tv_feed_allowed(&self,id:&str)->bool{
        let epoch=self.backend.api().epoch();
        self.phones.connected.iter().any(|p|p.id==id&&crate::aerilink::feed_meta::permitted(self.phones.feed_grants.get(&p.serial).copied(),epoch,self.phones.link.is_open(p.serial)))
    }
    pub(super) fn tv_feed_toggle(&mut self,id:&str){
        let Some(serial)=self.phones.connected.iter().find(|p|p.id==id&&self.phones.link.is_open(p.serial)).map(|p|p.serial) else{return};
        if self.phones.feed_grants.remove(&serial).is_some(){
            self.phones.feed_sent.remove(&serial);self.phones.feed_last.remove(&serial);
            self.phones.link.send(serial,&json!({"t":"home_metadata_invalidated"}));
        }else if self.tv_feed_ready(){
            self.phones.feed_grants.insert(serial,self.backend.api().epoch());
        }
    }
    fn tv_feed_invalidate(&mut self,all:bool){
        let epoch=self.backend.api().epoch();
        let logged=self.logged_in&&self.backend.is_logged_in();
        let expired=self.phones.feed_grants.iter().filter(|(serial,granted)|all||!logged||**granted!=epoch||!self.phones.link.is_open(**serial)).map(|(serial,_)|*serial).collect::<Vec<_>>();
        for serial in expired{
            self.phones.link.send(serial,&json!({"t":"home_metadata_invalidated"}));
            self.phones.feed_grants.remove(&serial);
            self.phones.feed_last.remove(&serial);
            self.phones.feed_sent.remove(&serial);
        }
        if !self.tv_feed_ready(){
            let sent=std::mem::take(&mut self.phones.feed_sent);
            for serial in sent{self.phones.link.send(serial,&json!({"t":"home_metadata_invalidated"}));self.phones.feed_last.remove(&serial);}
        }
    }
    fn tv_feed_reply(&mut self,serial:u64,n:u64){
        use crate::aerilink::feed_meta::{label,permitted,MAX_SHELVES,MAX_ITEMS,MAX_WIRE};
        use crate::model::{ShelfKind,Target};
        self.tv_feed_invalidate(false);
        let epoch=self.backend.api().epoch();
        let allowed=permitted(self.phones.feed_grants.get(&serial).copied(),epoch,self.phones.link.is_open(serial));
        let status=if !self.logged_in||!self.backend.is_logged_in(){"logged_out"}else if !allowed||!self.tv_feed_ready(){"unavailable"}else{"ok"};
        self.phones.feed_revision=self.phones.feed_revision.wrapping_add(1);
        let revision=format!("m{:x}",self.phones.feed_revision);
        let mut response=json!({"t":"home_metadata","n":n,"status":status,"revision":revision,"shelves":[]});
        if status=="ok"{
            let now=Instant::now();
            if self.phones.feed_last.get(&serial).is_some_and(|t|now.duration_since(*t)<Duration::from_millis(500)){
                response["status"]=json!("unavailable");
            }else if let Some(home)=self.home.as_ref(){
                self.phones.feed_last.insert(serial,now);
                let mut shelves=Vec::new();
                for shelf in home.shelves.iter().filter(|s|!self.hidden_home.iter().any(|t|t.eq_ignore_ascii_case(&s.title))).take(MAX_SHELVES){
                    let (kind,rows,items)=match &shelf.kind{
                        ShelfKind::Songs{tracks,rows,..}=>("songs",(*rows).clamp(1,MAX_ITEMS),
                            tracks.iter().filter(|t|!(self.hide_explicit&&t.explicit)&&!self.hiding.by_artist(t)).take(MAX_ITEMS).map(|t|json!({"title":label(&t.title),"artist":label(&t.artist_line()),"album":label(t.album.as_ref().map(|a|a.name.as_str()).unwrap_or(""))})).collect::<Vec<_>>()),
                        ShelfKind::Cards(cards)=>("cards",1,
                            cards.iter().filter(|c|!matches!(&c.target,Target::Song(t) if (self.hide_explicit&&t.explicit)||self.hiding.by_artist(t))).take(MAX_ITEMS).map(|c|match &c.target{
                                Target::Song(t)=>json!({"title":label(&c.title),"artist":label(&t.artist_line()),"album":label(t.album.as_ref().map(|a|a.name.as_str()).unwrap_or(""))}),
                                _=>json!({"title":label(&c.title),"artist":label(&c.subtitle),"album":""})
                            }).collect::<Vec<_>>())
                    };
                    if !items.is_empty(){shelves.push(json!({"title":label(&shelf.title),"kind":kind,"rows":rows,"items":items}));}
                }
                response["shelves"]=json!(shelves);
                while response.to_string().len()>MAX_WIRE{
                    if let Some(items)=response["shelves"].as_array_mut(){if items.pop().is_none(){break;}}else{break;}
                }
            }
        }
        // Generation is checked again at send: a sign-out/switch can occur in backend thread.
        if self.backend.api().epoch()!=epoch||!self.phones.link.is_open(serial)||!self.backend.is_logged_in(){
            response["status"]=json!(if self.backend.is_logged_in(){"unavailable"}else{"logged_out"});response["shelves"]=json!([]);
        }
        if response["status"]=="ok"{self.phones.feed_sent.insert(serial);}
        else{self.phones.feed_sent.remove(&serial);}
        self.phones.link.send(serial,&response);
    }
}
