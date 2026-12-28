from pathlib import Path
p=Path("source/src")
home=(p/"ui/pages.rs").read_text()
card=(p/"ui/widgets.rs").read_text()
nav=(p/"ui/tv_navigation.rs").read_text()
np=(p/"ui/nowplaying.rs").read_text()
shell=(p/"ui/shell.rs").read_text()
layout=(p/"tvos_layout.rs").read_text()
assert "let hero=row==0;" in home
assert "tv_home_geometry" in home and "tv_home_geometry" in layout
assert "tv_portrait_cover" in card and "tv_cover_uv" in card
assert "let hash=c.title.bytes()" not in card
assert "held_down && c.zone" not in nav
assert "tv_library_sidebar" in nav and "tv_library_sidebar" in home
assert "tv_lyrics_geometry" in np and "tv_lyrics_geometry" in layout
assert "Color32::from_rgb(25,25,25)" in shell
assert "app.home.as_ref().map(|h|h.shelves.iter().enumerate().collect())" in home
assert "if !controls && alpha<=0.01" in np
print("TV reference layout, original feed, focus/scroll and controls source checks passed")
