#!/usr/bin/env python3
"""V30 simulator smoke checks native focus engine with mount >1 and live data reload.
It is deliberately not passed off as a physical Siri Remote test.
"""
from pathlib import Path
import subprocess,sys
repo=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(repo/"tvos-reference30.py"),"--preview"],cwd=repo,check=True)
p=repo/"native-browse-smoke30-generated.m"
smoke=(repo/"native-browse-smoke28.m").read_text(encoding="utf8")
smoke=smoke.replace('#import "native-browse28.m"','#import "native-browse30.preview.m"')
# First attach an empty page at a revision other than 1, then update the same
# page to nonempty data. The focus engine must actually land in the collection.
start=smoke.index('  NSData *json=')
end=smoke.index('  uint64_t rev=0;',start)
smoke=smoke[:start]+'''  NSMutableDictionary *empty=[snap mutableCopy];empty[@"sections"]=@[];empty[@"status"]=@"Loading";
  NSData *emptyData=[NSJSONSerialization dataWithJSONObject:empty options:0 error:nil];NSString *emptyText=[[NSString alloc] initWithData:emptyData encoding:NSUTF8StringEncoding];
  daiki_browse_sync(emptyText.UTF8String,16);
  DaikiBrowseController *c=daikiBrowseController;
  verify(c&&c.parentViewController==self.window.rootViewController&&c.view.window==self.window,@"mounted at noninitial revision");
  verify([c firstFocusableIndexPath]==nil,@"empty catalogue not focusable");
  NSData *json=[NSJSONSerialization dataWithJSONObject:snap options:0 error:nil];NSString *text=[[NSString alloc] initWithData:json encoding:NSUTF8StringEncoding];
  daiki_browse_sync(text.UTF8String,17);
  [c.view layoutIfNeeded];[c.collection layoutIfNeeded];
  verify([c numberOfSectionsInCollectionView:c.collection]==1,@"live section count");
  verify([c collectionView:c.collection numberOfItemsInSection:0]==1,@"live item count");
  NSIndexPath *ip=[NSIndexPath indexPathForItem:0 inSection:0];
  verify([c firstFocusableIndexPath]!=nil&&[[c collectionView:c.collection indexPathForPreferredFocusedViewInCollectionView:c.collection] isEqual:ip],@"preferred first item");
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW,1*NSEC_PER_SEC),dispatch_get_main_queue(),^{
  id<UIFocusItem> actual=[UIFocusSystem focusSystemForEnvironment:c.view].focusedItem;
  verify(actual&&[UIFocusSystem environment:c.collection containsEnvironment:actual],@"actual system focus in the collection after loading");
  verify(daiki_browse_focus_owned()==1,@"native focus ownership published");
  DaikiBrowseCell *cell=(DaikiBrowseCell *)[c.collection cellForItemAtIndexPath:ip];
  verify(cell && cell.isFocused && [cell.titleText.text isEqualToString:@"Test item"],@"actual cell is focused, not only focusable");
'''+smoke[end:]
# Close the additional delay block. The remainder exercises the prior routes.
old='  exit(0);\n });'
assert smoke.count(old)==1
smoke=smoke.replace(old,'  NSLog(@"NATIVE_FOCUS30_PASS real UIKit focus after empty-to-data update");\n  exit(0);\n  });\n });')
# Correct the call shape to the UICollectionViewDelegate API, not a synthetic press.
smoke=smoke.replace('[c collectionView:c.collection indexPathForPreferredFocusedViewInCollectionView:c.collection]','[c indexPathForPreferredFocusedViewInCollectionView:c.collection]')
p.write_text(smoke,encoding="utf8")
driver=(repo/"native-browse-smoke28.py").read_text(encoding="utf8")
driver=driver.replace('native-browse-smoke28.m','native-browse-smoke30-generated.m')
driver=driver.replace('assert "NATIVE_BROWSE_SMOKE_PASS" in result.stdout+result.stderr','assert "NATIVE_FOCUS30_PASS" in result.stdout+result.stderr and "NATIVE_BROWSE_SMOKE_PASS" in result.stdout+result.stderr')
# A skipped simulator isn't a pass. It will be reported separately from build
# failure; user must never receive an unverified version labeled final.
driver=driver.replace('sys.exit(0)','sys.exit(2)')
if "--generate-only" in sys.argv:
    print("V30 simulator harness generated; not executed")
else:
    exec(compile(driver,"native-browse-smoke30-driver","exec"),{"__name__":"__main__"})
