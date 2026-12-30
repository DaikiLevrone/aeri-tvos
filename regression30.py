"""V30 source-contract regression, plus separately required physical remote test.
This test verifies lifecycle/selection invariants; it is not a user-input simulator.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path("source/tvos/native-media.m")
s=p.read_text(encoding="utf8")
# Only inspect the last native catalogue implementation if this local preview was
# reconstructed twice. CI reconstructs exactly once; generation rejects duplicates.
start=s.rfind("void daiki_browse_sync(")
assert start>=0
sync=s[start:s.index("void daiki_browse_hide",start)]
pref=s[s.rfind("-(NSIndexPath *)indexPathForPreferredFocusedViewInCollectionView:"):start]
controller=s[s.rfind("@implementation DaikiBrowseController"):start]
checks={
 "tvOS API availability (no iOS-only selectionFollowsFocus)": "selectionFollowsFocus" not in controller,
 "mount before applying first snapshot":sync.index("[host.view addSubview:")<sync.index("[daikiBrowseController applySnapshot:"),
 "explicit collection focus enabled":"self.collection.allowsFocus=YES" in controller and "canFocusItemAtIndexPath" in controller,
 "valid first focus target on first page": "firstFocusableIndexPath" in pref,
 "layout before requesting initial focus": "restoreCatalogueFocus" in sync and "[self.collection layoutIfNeeded]" in controller,
 "reload transition recovers focus when sections arrive": "hadItems" in controller and "hasItems" in controller and "restoreCatalogueFocus" in controller,
 "normal UIKit focus generation remains":"didUpdateFocusInContext" in controller and "UIFocusSystem" in controller,
}
for name,passed in checks.items(): print(("PASS" if passed else "FAIL"),name)
assert all(checks.values()),"Focus lifecycle regression"
