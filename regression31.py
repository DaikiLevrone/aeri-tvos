from pathlib import Path
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('source')
native=(root/'tvos/native-media.m').read_text(encoding='utf8')
rust=(root/'src/ui/native_browse.rs').read_text(encoding='utf8')
ui=(root/'src/ui/mod.rs').read_text(encoding='utf8')
checks={
 'indirect and indirect-pointer pan installed':'self.remotePan.allowedTouchTypes=@[@(UITouchTypeIndirect),@(UITouchTypeIndirectPointer)]' in native,
 'preserve system focus and do not intercept select':'self.remotePan.cancelsTouchesInView=NO' in native and 'shouldRecognizeSimultaneouslyWithGestureRecognizer' in native,
 'no duplicate move if UIKit moves':'focused&&focused!=origin' in native and 'remoteLastEnd<.18' in native,
 'focus update targets controller preferredFocusEnvironments':'requestFocusUpdateToEnvironment:self' in native and 'self.collection updateFocusIfNeeded' in native,
 'raw touches bridged before filtering':'native_browse::route_native_touch(ctx,raw);' in ui and 'fn daiki_browse_remote_touch' in rust,
 'unowned touch does not hide native catalogue':'|egui::Event::Touch{phase:egui::TouchPhase::Move,..}' not in rust,
}
for k,v in checks.items():print(('PASS ' if v else 'FAIL ')+k)
assert all(checks.values())
