//! Pure rules shared by the Google device authorization flow and its tests.
#[derive(Debug,PartialEq,Eq)]
pub enum Poll { Granted, Wait(u64), Failed }
pub fn poll_status(error:Option<&str>,delay:u64)->Poll {
 match error {
  None=>Poll::Granted,
  Some("authorization_pending")=>Poll::Wait(delay.max(5)),
  Some("slow_down")=>Poll::Wait((delay.max(5)+5).min(60)),
  Some(_)=>Poll::Failed,
 }
}
pub fn granted_scope(scope:Option<&str>,needed:&str)->bool {
 scope.is_none_or(|s|s.split_ascii_whitespace().any(|x|x==needed))
}
pub fn allowed_verification(scheme:&str,host:Option<&str>)->bool{
 scheme=="https"&&matches!(host,Some("google.com"|"www.google.com"|"accounts.google.com"|"googleapis.com"))
}
#[cfg(test)]mod tests{
 use super::*;
 #[test]fn polling_never_floods_google(){
  assert_eq!(poll_status(Some("authorization_pending"),1),Poll::Wait(5));
  assert_eq!(poll_status(Some("slow_down"),5),Poll::Wait(10));
  assert_eq!(poll_status(Some("slow_down"),59),Poll::Wait(60));
 }
 #[test]fn denial_and_expiration_stop(){
  assert_eq!(poll_status(Some("access_denied"),5),Poll::Failed);
  assert_eq!(poll_status(Some("expired_token"),5),Poll::Failed);
  assert_eq!(poll_status(None,5),Poll::Granted);
 }
 #[test]fn only_exact_google_host_and_https(){
  assert!(allowed_verification("https",Some("www.google.com")));
  assert!(!allowed_verification("https",Some("www.google.com.evil.com")));
  assert!(!allowed_verification("http",Some("www.google.com")));
 }
 #[test]fn read_only_scope_is_not_assumed_if_server_says_otherwise(){
  let needed="https://www.googleapis.com/auth/youtube.readonly";
  assert!(granted_scope(Some(needed),needed));
  assert!(!granted_scope(Some("openid email"),needed));
 }
}

