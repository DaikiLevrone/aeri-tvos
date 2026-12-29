from pathlib import Path
import sys,plistlib
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
m=(root/'tvos/native-media.m').read_text(encoding='utf-8')
n=(root/'src/ui/tv_navigation.rs').read_text(encoding='utf-8')
u=(root/'src/ui/mod.rs').read_text(encoding='utf-8')
p=(root/'src/ui/playback.rs').read_text(encoding='utf-8')
g=(root/'src/ui/google_tv.rs').read_text(encoding='utf-8')
np=(root/'src/ui/nowplaying.rs').read_text(encoding='utf-8')
l=(root/'src/tvos_layout.rs').read_text(encoding='utf-8')
assert 'daiki_capture_latest_frame' in m and 'imageWithCVPixelBuffer' in m and 'kCIFormatBGRA8' in m
assert m.index('[session addOutput:output]')<m.index('output.availableVideoCVPixelFormatTypes')
assert 'if(mode!=1&&mode!=2&&mode!=3)' in m and 'micAllowed' in m
assert 'Conectar cámara y micrófono' in n and 'daiki_capture_pick(3)' in n
assert 'if !self.actions.is_empty(){ctx.request_repaint();}' in u
assert 'playlist_cache.get(&id)' in g and 'playlist_cache.clear()' in g
assert 's.pending_playlist=Some((id,title))' in g and 's.pending_playlist.take()' in g
assert '&&direct' in n and 'remote_activity,direct' in u and 'if (i==7||i==12&&direct)' in n
assert 'scan_tick' in n and 'tv_navigation::scan_tick(self,ctx,now)' in u
assert 'timeline_preview' in u and 'take_scrub(self)' in p
assert 'pub fn next_scan_speed' in l and 'progress_without_remote_repeats' in l
assert 'reference_timeline_v24' in n and 'tv_lyrics_geometry_v24' in np and 'visible_top=[4usize,5,6]' in n
assert plistlib.loads((root/'tvos/Info.plist').read_bytes())['CFBundleVersion']=='25'
print('V25 source regressions PASS; V24 geometry retained')
