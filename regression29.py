from pathlib import Path
root=Path("source")
def read(p):return (root/p).read_text(encoding="utf8")
a=read("src/aerilink.rs");b=read("src/backend.rs");r=read("src/ui/responses.rs");u=read("src/ui/aerilink.rs");n=read("src/ui/native_browse.rs");m=read("src/ui/mod.rs");p=read("src/ui/pages.rs")
project=u.split("fn tv_feed_reply",1)[-1]
# A wire projection that only uses label strings, not original model/URLs/IDs.
forbidden=("to_value","serde_json::to_value","t.id","c.thumbs","t.thumbs","strap_thumb","not_interested","stream::","backend.request","Req::","audio.","lyrics","cookie","refresh_token","account_name")
checks={
 "async provenance generation and auth travels with original response": "Home(ytm::HomePage,u64,bool)" in b and "await?,epoch,me)" in b and "epoch!=self.backend.api().epoch()||auth!=self.backend.is_logged_in()" in r,
 "cache provenance starts empty and clears on transition": "home_feed_epoch:None" in m and "self.home_feed_epoch=None;self.tv_feed_invalidate(true)" in r,
 "cap negotiation only new read-only metadata": 'vec!["remote", "speed", "feed-meta-v1"]' in a and '"home_metadata" if caps.feed_meta&&said.len()==1' in a,
 "default-off session grant and stale denial": "feed_grants:BTreeMap<u64,u64>" in u and "permitted(self.phones.feed_grants.get(&serial).copied(),epoch,self.phones.link.is_open(serial))" in project and "self.home_stale||self.home_loading||self.home.is_none()" in u,
 "per peer explicit UI opt-in": "Intent::LinkFeedToggle(phone.id.clone())" in n and "tv_feed_toggle(&id)" in n,
 "stale/account change/opt-out/disconnect invalidation": '"home_metadata_invalidated"' in u and "feed_grants.remove(&serial)" in u and "std::mem::take(&mut self.phones.feed_sent)" in u and "self.tv_feed_invalidate(!self.link_enabled)" in u,
 "home provenance checked just before wire": "self.backend.api().epoch()!=epoch" in project and 'response["shelves"]=json!([])' in project,
 "strict label-only projection": 'fn tv_feed_reply' in u and all(v not in project for v in forbidden) and '"title":label(' in project and '"artist":label(' in project and '"album":label(' in project,
 "bounded shelf/item/frame": ".take(MAX_SHELVES)" in project and ".take(MAX_ITEMS)" in project and "response.to_string().len()>MAX_WIRE" in project,
 "honest separate Google library": "Biblioteca de Google · sin feed personalizado de Aeri" in n and "app.logged_in&&!app.tv_feed_ready()" in n and "Inicio original" in p and "app.tv_feed_ready()" in p,
}
for k,v in checks.items():print(("PASS" if v else "FAIL"),k)
assert all(checks.values()),"V29 feed privacy and provenance regression"
