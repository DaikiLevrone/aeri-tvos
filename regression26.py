from pathlib import Path
import sys,plistlib
r=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
m=(r/'tvos/native-media.m').read_text(encoding='utf8')
n=(r/'src/ui/tv_navigation.rs').read_text(encoding='utf8')
u=(r/'src/ui/mod.rs').read_text(encoding='utf8')
l=(r/'src/tvos_layout.rs').read_text(encoding='utf8')
assert 'DaikiTransportInput' in m and 'll.allowedPressTypes=@[@(UIPressTypeLeftArrow)]' in m and 'tr.allowedPressTypes=@[@(UIPressTypeRightArrow)]' in m
assert 'requireGestureRecognizerToFail:ll' in m and 'UIPanGestureRecognizer' in m and 'UITouchTypeIndirect' in m
assert 'skipForwardCommand.preferredIntervals=@[@10]' in m and 'sendEvent(6,fmin(len,fmax' in m
assert 'daiki_transport_take' in n and 'native_transport_frame(self,ctx,now)' in u
assert 'native_owns_transport(self,ctx)' in u and '!native_transport&&tv_navigation::scrub_touch' in u
assert 'native_scan_rate(label:u8)' in l and '[8.,24.,48.,96.]' in l and 'cycle_and_decrease' in l
assert 'native_scan_transition(scan.dir,scan.speed,dir)' in n and 'finish_native_scan(app)' in n
assert 'reference_timeline_v24' in n and 'visible_top=[4usize,5,6]' in n
assert 'daiki_capture_latest_frame' in m and 'playlist_cache' in (r/'src/ui/google_tv.rs').read_text(encoding='utf8')
assert plistlib.loads((r/'tvos/Info.plist').read_bytes())['CFBundleVersion']=='26'
print('V26 native transport regression PASS')
