from pathlib import Path
r=Path("source")
g=(r/"src/ui/google_tv.rs").read_text(encoding="utf8")
p=(r/"src/ui/pages.rs").read_text(encoding="utf8")
w=(r/"src/ui/widgets.rs").read_text(encoding="utf8")
n=(r/"tvos/native-media.m").read_text(encoding="utf8")
np=(r/"src/ui/nowplaying.rs").read_text(encoding="utf8")
nav=(r/"src/ui/tv_navigation.rs").read_text(encoding="utf8")
assert "pub(super) fn account_shelves" in g
assert "pub(super) fn draw_library_tab" in g
assert "google_tv::draw_library_tab(app,ui,tab)" in p
assert "let google_only=" in p and "google_tv::account_shelves()" in p
assert "DaikiGoogleReset20Applied" in n
assert "15*NSEC_PER_SEC" in n and "systemPreferredCamera" in n
assert "if camera {" in np and "tv_lyrics_geometry_v20" in np
assert "resp.gained_focus() && !ui.is_rect_visible(rect)" in w
assert "tv_explore_scroll_fallback" in p
assert "tv_explore_scroll_fallback" in nav
print("V20 source regressions passed")

