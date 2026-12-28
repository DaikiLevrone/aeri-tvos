from pathlib import Path
r=Path("source/src/ui")
pages=(r/"pages.rs").read_text(encoding="utf-8")
widgets=(r/"widgets.rs").read_text(encoding="utf-8")
nav=(r/"tv_navigation.rs").read_text(encoding="utf-8")
play=(r/"playback.rs").read_text(encoding="utf-8")
actions=(r/"actions.rs").read_text(encoding="utf-8")
checks={"TV hero and regular rows": "tv_home_rank" in pages and "hero" in pages and "hero:bool" in widgets,
"One compact header pill": "tv_section_title" in nav and "title_width" in nav,
"Starts playback and opens Now Playing": 'self.np_tab = super::NpTab::UpNext;' in play,
"Now Playing explicit opens queue": 'if open && cfg!(target_os = "tvos")' in actions,
"Home mini remains removed": "Choice::Mini" not in nav}
for k,v in checks.items():print(("PASS" if v else "FAIL")+": "+k)
assert all(checks.values())

