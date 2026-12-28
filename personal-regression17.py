from pathlib import Path
import os,plistlib
s=Path(os.environ.get("DAIKI_SOURCE","source"))
def read(p):return (s/p).read_text(encoding="utf-8")
g=read("src/ui/google_tv.rs");p=read("src/ui/pages.rs");v=read("src/ui/tv_navigation.rs");a=read("src/ui/playback.rs");m=read("src/ui/mod.rs");l=read("src/tvos_layout.rs")
checks={
 "no generic feed when connected": "if connected{personal.iter().enumerate().collect()}" in p,
 "real user playlists": "groups.push((list.title.clone(),tracks))" in g,
 "favorite tracks from official API": '("myRating","like")' in g,
 "recent listened actual position": "position_smooth().as_secs()>=20" in a and "note_heard(t)" in a,
 "mix rotation": "mix_rotation(count,day,s.recent.len()*3)" in g and "Porque escuchas" in g,
 "source data cleared on logout": "s.groups.clear();s.recent.clear();" in g,
 "personal search mode": "library_matches(q)" in p,
 "search categories and top hits": "Explorar categorías" in p and "Resultados principales" in p and "tv_search(app,ui,q,now);return;" in p,
 "native search preserved": "daiki_search_open" in v,
 "eager current lyric and queued prefetch": 'self.current().is_some() && !self.window_hidden' in a and 'self.backend.request(Req::Lyrics{track:t.clone(),edit})' in a,
 "official duration metadata": 'fill_durations' in g and 'contentDetails(duration)' in g,
 "confirmed preview and back cancel": "take_scrub(app)" in v and "cancel_scrub();ctx.request_repaint();consume(raw,key);return" in v,
 "10s repeat acceleration": "timeline_delta(repeat" in v and "if !repeat{return 10.;}" in l,
 "continuous touch scrub": "scrub_touch(self,ctx,raw)" in m and "delta*total/600." in v,
 "lower-left brand": "area.left_bottom()+vec2(23.,-20.)" in v,
 "version": plistlib.loads((s/"tvos/Info.plist").read_bytes())["CFBundleVersion"]=="17"
}
for name,ok in checks.items():print(("PASS " if ok else "FAIL ")+name)
assert all(checks.values())
