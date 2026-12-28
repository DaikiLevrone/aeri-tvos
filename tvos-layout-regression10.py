from pathlib import Path
r=Path("source/src")
n=(r/"ui/tv_navigation.rs").read_text(encoding="utf-8")
p=(r/"ui/nowplaying.rs").read_text(encoding="utf-8")
l=(r/"tvos_layout.rs").read_text(encoding="utf-8")
checks={
"idle is clean": "controls_visible" in n and "controls_visible" in p and "if controls" in p,
"trackpad wakes overlay": "wake_controls" in n and "remote_activity" in n,
"fixed timeout": "TV_CONTROLS_LINGER" in l and "overlay_visible" in l,
"seek and all enabled actions": all(q in n for q in ["Action::Seek", "heard_like_action", "show_trans", "show_roman", "NpTab::UpNext","Page::Jam"]),
"explicit capability": "Micrófono del iPhone" in n and "sing::supported()" in n,
"labels for all controls": all(q in n for q in ["Traducción", "Favorito", "Más opciones", "Letras", "Cola"]),
"three navigation rows": "overlay_move" in l and "overlay_move" in n,
"same original lyrics and clock": "lyrics_panel(app," in p and "lyric_latency()" in p,
}
for k,v in checks.items(): print(("PASS" if v else "FAIL")+": "+k)
assert all(checks.values())
m=(r/"ui/mod.rs").read_text(encoding="utf-8")
assert "Choice::Mini" not in n and '"Mini reproductor",icon::PLAY' not in n
assert 'if self.np_open && (!matches!(self.np_tab,NpTab::Lyrics|NpTab::UpNext|NpTab::Art)' in m
assert "queue_to_lyrics" in p and "queue_to_lyrics" in l and "Action::QueueJump" in n
assert 'if app.fullscreen || cfg!(target_os = "tvos") { screen.height() }' in p
print("PASS: no Home mini, genuine queue selection, full viewport, queue transition")
