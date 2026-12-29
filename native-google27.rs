
// Native UIKit reads only the account data the existing official OAuth session already owns.
pub(super) fn native_library_lists()->(Option<String>,Vec<Track>,Vec<(String,String,u64,Vec<Thumb>)>){
 let Ok(s)=state().lock()else{return (None,vec![],vec![])};
 if s.account.refresh.is_empty(){return (None,vec![],vec![])}
 let lists=s.lists.iter().map(|l|{
   let thumbs=s.groups.iter().find(|(n,_)|n==&l.title).and_then(|(_,tracks)|tracks.first()).map(|t|t.thumbs.clone()).unwrap_or_default();
   (l.id.clone(),l.title.clone(),l.count,thumbs)
 }).collect();
 (s.selected.clone(),s.items.iter().map(|i|i.track.clone()).collect(),lists)
}
pub(super) fn native_library_tracks(tab:super::LibTab)->Vec<Track>{
 let Ok(s)=state().lock()else{return vec![]};if s.account.refresh.is_empty(){return vec![]}
 let mut tracks:Vec<Track>=match tab{
    super::LibTab::Saved=>s.groups.iter().flat_map(|(_,ts)|ts.iter().cloned()).collect(),
    super::LibTab::Songs=>s.groups.iter().find(|(name,_)|name=="Tus canciones favoritas").map(|(_,ts)|ts.clone()).unwrap_or_default(),
    super::LibTab::History=>s.recent.clone(),_=>vec![],
 };
 let mut seen=std::collections::HashSet::new();tracks.retain(|t|seen.insert(t.id.clone()));tracks
}
pub(super) fn native_close_list(){
 if let Ok(mut s)=state().lock(){s.selected=None;s.items.clear();s.pending_playlist=None;}
}
pub(super) fn native_select_list(id:&str,dir:&Path,ctx:&egui::Context){
 let Ok(mut s)=state().lock()else{return};
 if s.account.refresh.is_empty(){return}
 let Some(list)=s.lists.iter().find(|l|l.id==id).cloned()else{return};
 s.selected=Some(list.title.clone());s.items=s.playlist_cache.get(id).cloned().unwrap_or_default();
 if !s.playlist_cache.contains_key(id){s.pending_playlist=Some((list.id,list.title));}
 drop(s);native_pump_list(dir,ctx);ctx.request_repaint();
}
pub(super) fn native_pump_list(dir:&Path,ctx:&egui::Context){
 let Ok(mut s)=state().lock()else{return};
 if s.busy||s.account.refresh.is_empty(){return}
 let Some((id,title))=s.pending_playlist.take()else{return};
 let account=s.account.clone();drop(s);start(ctx,dir.to_path_buf(),account,Job::Items(id,title));
}
