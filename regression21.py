from pathlib import Path
r=Path("source")
n=(r/"src/ui/tv_navigation.rs").read_text(encoding="utf-8")
m=(r/"tvos/native-media.m").read_text(encoding="utf-8")
p=(r/"src/ui/pages.rs").read_text(encoding="utf-8")
l=(r/"src/tvos_layout.rs").read_text(encoding="utf-8")
checks={"top-left native sidebar": "panel.topAnchor constraintEqualToAnchor:self.view.safeAreaLayoutGuide.topAnchor constant:16" in m, "menu routes": all(x in n for x in ['karaoke canciones','vídeos musicales','radio música']), "timeline reference": "reference_timeline_v21" in n and "elapsed_x=marker.clamp" in n and "reference21_tests" in l, "focus-driven library": "resp.gained_focus()||resp.clicked()" in n, "genuine category searches": all(x in p for x in ['DJ Mixes','Cine, TV y teatro','K-pop']), "preserve V20 playback layout": "tv_lyrics_geometry_v20" in n or "tv_lyrics_geometry_v20" in l}
for name,ok in checks.items(): print(name,ok)
assert all(checks.values()),checks
