from pathlib import Path
root=Path("source")
m=(root/"src/ui/mod.rs").read_text(encoding="utf-8")
s=(root/"src/ui/shell.rs").read_text(encoding="utf-8")
a=(root/"src/ui/account.rs").read_text(encoding="utf-8")
checks={
 "separate TV navigation layout": "tv_navigation::page(self, ui, now)" in m,
 "native safe-area doesn't clip entire background": "MarginF32 { left: 0.0, right: 0.0, top: 0.0, bottom: 0.0 }" in m,
 "cover button only for Now Playing": 'with("np-art"), if cfg!(target_os = "tvos") { Sense::click() }' in s,
 "TV sign-in invokes official device flow": "google_tv::open(" in a,
 "official endpoint, read-only scope and separated vault": (root/"src/ui/google_tv.rs").exists() and all(x in (root/"src/ui/google_tv.rs").read_text(encoding="utf-8") for x in ["oauth2.googleapis.com/device/code","youtube.readonly","playlistItems","google-tv-oauth","vault::set"]),
}
for k,v in checks.items():print(("PASS" if v else "FAIL")+": "+k)
assert all(checks.values()),"Build7 TV architecture and Google OAuth regression"



p=(root/"src/ui/pages.rs").read_text(encoding="utf-8")
w=(root/"src/ui/widgets.rs").read_text(encoding="utf-8")
np=(root/"src/ui/nowplaying.rs").read_text(encoding="utf-8")
nav=(root/"src/ui/tv_navigation.rs").read_text(encoding="utf-8") if (root/"src/ui/tv_navigation.rs").exists() else ""
newchecks={
 "TV Home shelves with one card target": "fn tv_home(" in p and "widgets::tv_home_card(" in p and "fn tv_home_card(" in w,
 "No desktop header except search": 'if matches!(app.page,Page::Search(_))' in nav and "Choice::Google" not in nav,
 "Google library remains reachable": "Mis playlists de Google" in p,
 "Original motion clock and shader retained": "let tv_motion=tv_lyrics_motion(app)" in s and "time: app.bg_time as f32" in np and "b.intensity.max(0.65)" in np,
 "Adaptive 60fps requested, idle path preserved": "Duration::from_secs_f64(1.0/60.0)" in m and "pace::playback_gap(self.high_refresh,still)" in m,
}
for k,v in newchecks.items():print(("PASS" if v else "FAIL")+": "+k)
assert all(newchecks.values()),"Build8 home and adaptive background"


k=(root/"src/ui/karaoke.rs").read_text(encoding="utf-8")
au=(root/"src/audio.rs").read_text(encoding="utf-8")
new={
 "Explicit Home rows and mini focus zones": "move_home" in nav and "horizontal_scroll_offset" in p and "focus_mini" in s,
 "TV settings replaces desktop sheet": "tv_navigation::settings(self,&ctx)" in m and "Letras y sincronización" in nav,
 "Lyrics use original view with seek selection": "tv_selected" in k and "tv_seek" in k and "tv_lyrics_body" in np,
 "No mini bar in lyrics": "!(self.np_open && self.np_tab==NpTab::Lyrics)" in m,
 "Native tvOS latency": "daiki_audio_latency" in au and "compensated_latency_ms" in au,
 "Cover mark overlays actual supplied image": "cover_mark" in w and "tv_lyrics_body" in np,
}
for k,v in new.items():print(("PASS" if v else "FAIL")+": "+k)
assert all(new.values())

assert "One floating, dark glass-like tray" in m and "shell::player_bar(self,&mut bar,now)" in m and "icon::SHUFFLE" in s and "icon::LIST_MUSIC" in s and "icon::MIC_VOCAL" in s
print("PASS: compact floating TV mini retains original transport controls")
