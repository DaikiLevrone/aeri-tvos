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

