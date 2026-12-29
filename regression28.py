from pathlib import Path
root=Path('source')
def read(p): return (root/p).read_text(encoding='utf-8')
l=read('src/aerilink.rs')
a=read('src/ui/aerilink.rs')
b=read('src/ui/native_browse.rs')
n=read('src/ui/tv_navigation.rs')
m=read('src/ui/mod.rs')
checks={
 'tv caps remote and speed only': 'let caps = vec!["remote", "speed"];' in l,
 'whitelist messages and commands': 'tv_remote_policy::allows_message' in l and 'tv_remote_policy::allows_command' in l,
 'no tv fixed debug code': '#[cfg(any(not(debug_assertions),target_os="tvos"))]' in a,
 'bounded preexisting queue next/prev': 'tv_remote_policy::next_index' in a and 'tv_remote_policy::{previous,Previous}' in a and 'app.queue.entries.get(index).is_some_and(|e| e.track.id == id)' in a,
 'application defense': 'if !matches!(&ask, Ask::Cmd{' in a,
 'persisted opt-in': 'get("link_enabled")' in m and 'app.link_enabled=!app.link_enabled' in b,
 'settings access': 'Control desde iPhone' in n and 'link_settings_open' in n,
 'native pair and revoke': 'CodeNow::Good' in b and 'LinkForgetConfirm' in b and 'tv_drop_code()' in b and 'tv_forget_phone' in b,
 'uses original PairPhone dialog lifecycle': 'Some(super::Dialog::PairPhone)' in b and 'native_browse::link_screen_active' in m,
 'native focus routing': 'let show=link_screen||' in b and 'link_build(app,ctx)' in b,
}
for key,ok in checks.items(): print(('PASS' if ok else 'FAIL'),key)
assert all(checks.values()), 'V28 remote control regression'
