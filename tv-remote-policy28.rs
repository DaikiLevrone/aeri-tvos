//! TV-only Aeri Link control policy. It never adds/catalog-resolves a track.
pub(crate) fn allows_command(kind: &str, moved: bool) -> bool {
    !moved && matches!(kind, "play" | "pause" | "next" | "prev" | "seek" | "jump")
}
pub(crate) fn allows_message(kind: &str, queue_items: bool) -> bool {
    matches!(kind, "cmd") || (kind == "queue" && !queue_items)
}
pub(crate) fn next_index(current: Option<usize>, len: usize) -> Option<usize> {
    current.filter(|i| *i < len)?.checked_add(1).filter(|i| *i < len)
}
#[derive(Debug,PartialEq,Eq)]
pub(crate) enum Previous { Restart, Jump(usize) }
pub(crate) fn previous(current: Option<usize>, len: usize, position_ms: u64) -> Option<Previous> {
    let i = current.filter(|i| *i < len)?;
    Some(if i == 0 || position_ms >= 3000 { Previous::Restart } else { Previous::Jump(i - 1) })
}
#[cfg(test)]
mod tests {
 use super::*;
 #[test] fn whitelist() {
  for cmd in ["play","pause","next","prev","seek","jump"] { assert!(allows_command(cmd,false)); assert!(!allows_command(cmd,true)); }
  for cmd in ["","add","remove","move","like","give","take","url","source","resolve","play_url","shuffle","repeat","volume"] { assert!(!allows_command(cmd,false)); }
 }
 #[test] fn only_metadata_and_control() {
  assert!(allows_message("cmd",false)); assert!(allows_message("queue",false));
  assert!(!allows_message("queue",true));
  for t in ["give","take","stay","get","put","list","state","tick","audio","stream","catalog"] { assert!(!allows_message(t,false)); }
 }
 #[test] fn bounded_existing_queue() {
  assert_eq!(next_index(Some(1),3),Some(2)); assert_eq!(next_index(Some(2),3),None); assert_eq!(next_index(None,0),None); assert_eq!(next_index(Some(usize::MAX),3),None);
  assert_eq!(previous(Some(0),3,0),Some(Previous::Restart)); assert_eq!(previous(Some(2),3,2999),Some(Previous::Jump(1))); assert_eq!(previous(Some(2),3,3000),Some(Previous::Restart));
  assert_eq!(previous(None,0,0),None); assert_eq!(previous(Some(3),3,4),None);
 }
}
