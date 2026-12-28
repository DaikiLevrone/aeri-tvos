from pathlib import Path
import sys
r=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
checks={
 'official QR with quiet zone':('src/ui/google_tv.rs',['QrCode::encode_text','quiet','TextureOptions::NEAREST']),
 'account channel identity':('src/ui/google_tv.rs',['youtube/v3/channels','channel_name','mine','snippet/title']),
 'automatic library':('src/ui/google_tv.rs',['fn ensure(','fn draw_library(','last_sync']),
 'playlist and personal feed':('src/ui/google_tv.rs',['fn personal_shelf(','playlistItems','Para ti · de tus playlists']),
 'original Home selector':('src/ui/pages.rs',['google_tv::personal_shelf','google_tv::draw_library']),
 'system artwork branding':('tvos/native-media.m',['daikiBrandArtwork','pathForResource:@"daiki-music" ofType:@"png"']),
 'single Home scrolling owner':('src/ui/pages.rs',['ScrollSource::NONE','rail-focus-offset']),
 'no conflicting card scroll':('src/ui/widgets.rs',['if jump{resp.request_focus();}']),
 'persistent brand switch':('src/ui/tv_navigation.rs',['Mostrar marca Daiki Music','brand_enabled','set_brand_clock']),
 'original animated background clock':('src/ui/shell.rs',['set_brand_clock(app.bg_time)','tv_lyrics_motion','app.bg_time += dt']),
 'immediate TV lyrics':('src/ui/playback.rs',['tv_lyrics_eager']),
}
fail=[]
for n,(p,terms) in checks.items():
 s=(r/p).read_text(encoding='utf-8') if (r/p).is_file() else ''
 if not all(t in s for t in terms):fail.append(n)
 print(('FAIL' if n in fail else 'PASS'),n)
sys.exit(bool(fail))
