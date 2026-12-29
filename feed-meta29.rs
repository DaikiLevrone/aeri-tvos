//! Metadata-only wire limits, independent of playback/provider I/O.
pub(crate) const MAX_SHELVES:usize=30;
pub(crate) const MAX_ITEMS:usize=30;
pub(crate) const MAX_LABEL:usize=256;
pub(crate) const MAX_WIRE:usize=512*1024;
pub(crate) fn label(input:&str)->String{
    let lower=input.to_ascii_lowercase();
    // Never send textual URL-like data or arbitrary control bytes.
    if lower.contains("://")||lower.contains("www.")||lower.contains("data:")||lower.contains("file:"){return String::new();}
    let mut out=String::new();
    for c in input.chars().filter(|c|!c.is_control()){
        if out.len()+c.len_utf8()>MAX_LABEL{break;}out.push(c);
    }
    out
}
pub(crate) fn permitted(grant:Option<u64>,current_epoch:u64,live:bool)->bool{
    live && grant==Some(current_epoch)
}
pub(crate) fn provenance(loaded:Option<u64>,epoch:u64,logged_in:bool,stale:bool)->bool{
    logged_in&&!stale&&loaded==Some(epoch)
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test] fn no_url_or_control(){
  for input in ["https://example.test/a","www.example.test","data:text/plain,hi","file:/x"]{assert_eq!(label(input),"");}
  assert_eq!(label("a\u{0}b"),"ab");
  assert_eq!(label(&"é".repeat(200)).len(),256);
 }
 #[test] fn fail_closed_across_accounts_and_disconnect(){
  assert!(!permitted(None,1,true));assert!(permitted(Some(1),1,true));assert!(!permitted(Some(1),2,true));assert!(!permitted(Some(1),1,false));
  assert!(!provenance(None,1,true,false));assert!(!provenance(Some(1),2,true,false));assert!(!provenance(Some(1),1,false,false));assert!(!provenance(Some(1),1,true,true));assert!(provenance(Some(1),1,true,false));
 }
 #[test] fn bounds(){assert_eq!((MAX_SHELVES,MAX_ITEMS,MAX_LABEL,MAX_WIRE),(30,30,256,524288));}
}
