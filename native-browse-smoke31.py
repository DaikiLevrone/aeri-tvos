#!/usr/bin/env python3
"""Real UIKit focus update for the fallback path, not physical iPhone input."""
from pathlib import Path
import subprocess,sys
repo=Path(__file__).resolve().parent
subprocess.run([sys.executable,'native-browse-smoke30.py','--generate-only'],cwd=repo,check=True)
subprocess.run([sys.executable,'tvos-reference31.py','--preview'],cwd=repo,check=True)
s=(repo/'native-browse-smoke30-generated.m').read_text(encoding='utf8')
s=s.replace('#import "native-browse30.preview.m"','#import "native-browse31.preview.m"')
s=s.replace('@"items":@[tile]', '@"items":@[tile,@{@"title":@"Second item",@"subtitle":@"Synthetic metadata",@"art":@"",@"action":@10,@"round":@NO}]',1)
s=s.replace('numberOfItemsInSection:0]==1,@"live item count"','numberOfItemsInSection:0]==2,@"live item count"')
anchor='  uint64_t rev=0;int action=-1;'
assert s.count(anchor)==1
s=s.replace(anchor,'''  NSLog(@"V31_DIAG pan=%@ view=%@ types=%@ expectedIndirect=%ld expectedPointer=%ld",c.remotePan,c.remotePan.view,c.remotePan.allowedTouchTypes,(long)UITouchTypeIndirect,(long)UITouchTypeIndirectPointer);
  verify(c.remotePan!=nil && c.remotePan.view==c.view,@"indirect remote pan attached to native view");
  [c remoteBegin];[c remoteFinish:CGPointMake(180,0)];
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW,(int64_t)(.4*NSEC_PER_SEC)),dispatch_get_main_queue(),^{
  NSIndexPath *second=[NSIndexPath indexPathForItem:1 inSection:0];
  DaikiBrowseCell *next=(DaikiBrowseCell *)[c.collection cellForItemAtIndexPath:second];
  verify(next&&next.isFocused,@"actual UIKit focus moved right through controller preferred focus update");
  NSLog(@"NATIVE_TOUCH31_PASS actual UIKit focus transitioned through controller environment");
'''+anchor)
s=s.replace('  exit(0);\n  });\n });','  exit(0);\n  });\n  });\n });')
(repo/'native-browse-smoke31-generated.m').write_text(s,encoding='utf8')
driver=(repo/'native-browse-smoke28.py').read_text(encoding='utf8')
driver=driver.replace('native-browse-smoke28.m','native-browse-smoke31-generated.m')
driver=driver.replace('assert "NATIVE_BROWSE_SMOKE_PASS" in result.stdout+result.stderr','assert all(x in result.stdout+result.stderr for x in ("NATIVE_FOCUS30_PASS","NATIVE_TOUCH31_PASS","NATIVE_BROWSE_SMOKE_PASS"))')
driver=driver.replace('sys.exit(0)','sys.exit(2)')
if '--generate-only' in sys.argv:print('V31 simulator harness generated')
else:exec(compile(driver,'native-browse-smoke31-driver','exec'),{'__name__':'__main__'})
