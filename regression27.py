from pathlib import Path
import sys
s=Path(sys.argv[1]) if len(sys.argv)>1 else Path("source")
assert (s/"src/ui/native_browse.rs").exists(), "Native browse is missing"
r=(s/"src/ui/native_browse.rs").read_text(encoding="utf-8")
m=(s/"tvos/native-media.m").read_text(encoding="utf-8")
u=(s/"src/ui/mod.rs").read_text(encoding="utf-8")
assert 'native_browse::frame(self,&ctx,now)' in u
assert 'native_browse::owns_input()' in u
assert 'glassButtonConfiguration' in m and '@available(tvOS 26.0' in m
assert 'UICollectionViewCompositionalLayout' in m and 'didUpdateFocusInContext' in m
assert 'app.home.as_ref()' in r and 'google_tv::account_shelves()' in r
assert 'Page::Explore' in r and 'Page::Library' in r and 'Page::Search' in r
assert 'accepted_index' in r and 'Action::Open' in r and 'Action::PlayOffline' in r
assert 'Action::OpenNowPlaying' in r and 'app.request_history_more()' in r
assert 'daiki_browse_sync' in m and 'daiki_browse_take' in m and 'image/' in m
n=(s/"src/ui/tv_navigation.rs").read_text(encoding="utf-8")
assert "native_scrub_position(base,value as f32,total)" in n
assert n.count("speed:1,last:now")==2
print("Native browse integration regression passed")
