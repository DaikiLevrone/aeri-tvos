from pathlib import Path
import plistlib
r=Path("source")
n=(r/"tvos/native-media.m").read_text(encoding="utf-8")
nav=(r/"src/ui/tv_navigation.rs").read_text(encoding="utf-8")
pages=(r/"src/ui/pages.rs").read_text(encoding="utf-8")
np=(r/"src/ui/nowplaying.rs").read_text(encoding="utf-8")
assert "[panel.topAnchor constraintEqualToAnchor:self.view.topAnchor constant:36]" in n
assert "[panel.leadingAnchor constraintEqualToAnchor:self.view.leadingAnchor constant:36]" in n
assert "UIGlassEffectStyleRegular" in n and "profile.spacing=9" in n
assert "button.titleLabel.numberOfLines=1" in n
assert "if menu_visible{return resp;}" in nav
start=nav.index("fn search_header(app:&mut App,ui:&mut Ui)")
end=nav.index("enum Choice{Page(Page),Playing,Search}",start)
inline=nav[start:end]
assert "abcdefghijklmnñopqrstuvwxyz⌫" in inline
assert "Teclado del iPhone" in inline and "if native{" in inline
assert "let mut native=false" in inline and "if activate{" not in inline
assert "daiki-search22-debounce" in inline
assert "if section{header_button(app,ui);return;}" in inline
assert "category_shelves" in pages and "widgets::paint_cover(ui,r,&card.thumbs" in pages
assert "Google conectado · sin feed original" in pages
assert "let shelves:Vec<(usize,&crate::model::Shelf)>=if google_only" in pages
assert "reference_timeline_v21" in nav and "tv_lyrics_geometry_v20" in np
assert any(plistlib.loads(p.read_bytes()).get("CFBundleVersion")=="22" for p in (r/"tvos").rglob("*.plist") if p.name=="Info.plist")
print("V22 regression checks pass: menu placement, one-line titles, inline search, category source and unchanged playback.")
