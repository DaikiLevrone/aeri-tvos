from pathlib import Path
import sys
r=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
checks={
 'Google owns remote input before Settings':('src/ui/tv_navigation.rs',['if super::google_tv::is_open(){','super::google_tv::route_key(ctx,key)','!app.settings_open||super::google_tv::is_open()']),
 'Google logout clears vault, validates and cancels old jobs':('src/ui/google_tv.rs',['AccountAction::Logout','crate::vault::delete(STORE,&dir)','load(&dir).is_some_and','GENERATION.fetch_add']),
 'Google exit and account controls selectable':('src/ui/google_tv.rs',['google-tv-activate','AccountAction::Close','resp.request_focus()']),
 'native tvOS keyboard and verified result':('tvos/native-media.m',['daiki_search_open','UITextField *field','becomeFirstResponder','daiki_search_take']),
 'search header uses actual native keyboard':('src/ui/tv_navigation.rs',['search_header(app,ui)','daiki_search_open(q.as_ptr())','Action::Go(Page::Search(q.to_owned()))']),
 'empty query never requested':('src/ui/mod.rs',['Page::Search(q) if !q.trim().is_empty()']),
 'empty query page has real recent searches':('src/ui/pages.rs',['if q.trim().is_empty()','app.recent_searches.clone()']),
 'home cards avoid duplicate focus paint':('src/ui/widgets.rs',['if !selected {focus_ring','rect.intersect(ui.clip_rect())']),
 'song and grid cards have one selector':('src/ui/widgets.rs',['focus_ring(ui,&resp,rect,rl.radius.max(10.0))','focus_ring(ui,&resp,img,radius)','!cfg!(target_os="tvos") && outline > 0.0']),
 'brand only idle on background':('src/ui/nowplaying.rs',['if !controls && alpha<=0.01 {super::tv_navigation::background_mark']),
 'system artwork original only':('tvos/native-media.m',['static UIImage *daikiBrandArtwork(UIImage *img) { return img; }']),
 'private one-time Google reset':('src/ui/google_tv.rs',['reset_session','daiki_google_reset_done','crate::vault::delete(STORE,dir)']),
}
bad=[]
for n,(f,ss) in checks.items():
 s=(r/f).read_text(encoding='utf-8') if (r/f).exists() else ''
 ok=all(x in s for x in ss);print('PASS' if ok else 'FAIL',n)
 if not ok:bad.append(n)
assert 'super::tv_navigation::cover_mark' not in (r/'src/ui/widgets.rs').read_text(encoding='utf-8'), 'album art still marked'
raise SystemExit(bool(bad))
