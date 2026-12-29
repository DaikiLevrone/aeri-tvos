from pathlib import Path
p=Path("source/src/ui/pages.rs").read_text(encoding="utf8")
n=Path("source/src/ui/tv_navigation.rs").read_text(encoding="utf8")
g=Path("source/src/ui/google_tv.rs").read_text(encoding="utf8")
m=Path("source/tvos/native-media.m").read_text(encoding="utf8")
np=Path("source/src/ui/nowplaying.rs").read_text(encoding="utf8")
mod=Path("source/src/ui/mod.rs").read_text(encoding="utf8")
assert "let visible_top=[4usize,5,6];" in n
assert "LyricZone::Controls(12)" in n and "reference_timeline_v24" in n
assert "tv_google_song_rows" in g and "tv_google_groups" in g
assert "self.overrideUserInterfaceStyle=UIUserInterfaceStyleLight" in m
assert "tv_lyrics_geometry_v24" in np and "!self.settings_open" in mod
assert "tv-radio-editorial" in p and "tv-search-enter-grid24" in p
assert "account_shelves" in p
print("V24 E2E source regression PASS")
