#!/usr/bin/env python3
"""V30: repair native catalogue focus ownership and lifecycle. No media/provider changes."""
from pathlib import Path
import sys,plistlib
repo=Path(__file__).resolve().parent
def replace(s,old,new):
    assert s.count(old)==1,(old[:100],s.count(old))
    return s.replace(old,new)
def patch_native(s):
    def e(old,new):
        nonlocal s
        s=replace(s,old,new)
    e("static atomic_int daikiBrowseVisible;","static atomic_int daikiBrowseVisible;\nstatic atomic_int daikiBrowseFocusOwned;")
    e("int daiki_browse_visible(void){return atomic_load(&daikiBrowseVisible);}",
      "int daiki_browse_visible(void){return atomic_load(&daikiBrowseVisible);}\nint daiki_browse_focus_owned(void){return atomic_load(&daikiBrowseFocusOwned);}")
    e("@property(nonatomic,strong) NSIndexPath *lastFocus;","@property(nonatomic,strong) NSIndexPath *lastFocus;\n@property(nonatomic,strong) UIFocusGuide *catalogueGuide;\n-(NSIndexPath *)firstFocusableIndexPath;\n-(void)restoreCatalogueFocus;\n-(void)refreshFocusOwnership;")
    e("self.collection.delegate=self;self.collection.dataSource=self;self.collection.remembersLastFocusedIndexPath=YES;self.collection.showsVerticalScrollIndicator=NO;",
      "self.collection.delegate=self;self.collection.dataSource=self;self.collection.allowsFocus=YES;self.collection.allowsSelection=YES;self.collection.selectionFollowsFocus=NO;self.collection.remembersLastFocusedIndexPath=YES;self.collection.showsVerticalScrollIndicator=NO;")
    e("[self.view addSubview:self.collection];[self.view bringSubviewToFront:self.headerButton];",
      """[self.view addSubview:self.collection];[self.view bringSubviewToFront:self.headerButton];
 self.catalogueGuide=[UIFocusGuide new];[self.view addLayoutGuide:self.catalogueGuide];
 self.catalogueGuide.preferredFocusEnvironments=@[self.collection];
 [NSLayoutConstraint activateConstraints:@[
  [self.catalogueGuide.leadingAnchor constraintEqualToAnchor:self.view.leadingAnchor],
  [self.catalogueGuide.trailingAnchor constraintEqualToAnchor:self.view.trailingAnchor],
  [self.catalogueGuide.bottomAnchor constraintEqualToAnchor:self.collection.topAnchor],
  [self.catalogueGuide.heightAnchor constraintEqualToConstant:24]
 ]];""")
    e("-(NSArray<id<UIFocusEnvironment>> *)preferredFocusEnvironments {\n if([self sections].count)return @[self.collection,self.headerButton];",
      """-(NSIndexPath *)firstFocusableIndexPath {
 for(NSInteger i=0;i<[self sections].count;i++){
  if(browseArray([self sectionAt:i][@"items"]).count>0)return [NSIndexPath indexPathForItem:0 inSection:i];
 }
 return nil;
}
-(void)refreshFocusOwnership {
 id<UIFocusItem> item=[UIFocusSystem focusSystemForEnvironment:self.view].focusedItem;
 BOOL owned=item&&[UIFocusSystem environment:self containsEnvironment:item]&&!self.view.hidden;
 atomic_store(&daikiBrowseFocusOwned,owned?1:0);
}
-(void)restoreCatalogueFocus {
 if(!self.isViewLoaded||!self.view.window||self.view.hidden)return;
 [self.view setNeedsLayout];[self.view layoutIfNeeded];[self.collection layoutIfNeeded];
 self.catalogueGuide.enabled=([self firstFocusableIndexPath]!=nil);
 UIFocusSystem *system=[UIFocusSystem focusSystemForEnvironment:self.view];
 [system requestFocusUpdateToEnvironment:self];
 [self setNeedsFocusUpdate];[self updateFocusIfNeeded];[system updateFocusIfNeeded];
 [self refreshFocusOwnership];
}
-(void)didUpdateFocusInContext:(UIFocusUpdateContext *)context withAnimationCoordinator:(UIFocusAnimationCoordinator *)coordinator {
 [super didUpdateFocusInContext:context withAnimationCoordinator:coordinator];
 id<UIFocusItem> item=context.nextFocusedItem;
 atomic_store(&daikiBrowseFocusOwned,(item&&[UIFocusSystem environment:self containsEnvironment:item]&&!self.view.hidden)?1:0);
}
-(NSArray<id<UIFocusEnvironment>> *)preferredFocusEnvironments {
 if([self firstFocusableIndexPath])return @[self.collection,self.headerButton];""")
    e("BOOL changedSidebar=![browseArray(previous[@\"sidebar\"]) isEqual:browseArray(snapshot[@\"sidebar\"])];",
      """BOOL changedSidebar=![browseArray(previous[@"sidebar"]) isEqual:browseArray(snapshot[@"sidebar"])];
 BOOL hadItems=[self firstFocusableIndexPath]!=nil;
 id<UIFocusItem> focused=self.isViewLoaded?[UIFocusSystem focusSystemForEnvironment:self.view].focusedItem:nil;
 BOOL collectionHadFocus=focused&&[UIFocusSystem environment:self.collection containsEnvironment:focused];""")
    e(" [self.view setNeedsLayout];\n if(changedPage||!previous){[self setNeedsFocusUpdate];[self updateFocusIfNeeded];}",
      """ BOOL hasItems=[self firstFocusableIndexPath]!=nil;
 self.catalogueGuide.enabled=hasItems;
 [self.view setNeedsLayout];
 if(changedPage||!previous||hadItems!=hasItems||(changedSections&&collectionHadFocus)){
  [self restoreCatalogueFocus];
 }""")
    e(" if(p&&p.section<[self sections].count&&p.item<[collection numberOfItemsInSection:p.section])return p;\n return nil;",
      """ if(p&&p.section<[self sections].count&&p.item<[collection numberOfItemsInSection:p.section])return p;
 return [self firstFocusableIndexPath];""")
    e("-(void)collectionView:(UICollectionView *)collection didUpdateFocusInContext:",
      """-(BOOL)collectionView:(UICollectionView *)collection canFocusItemAtIndexPath:(NSIndexPath *)indexPath {
 return indexPath.section<[self sections].count&&indexPath.item<[collection numberOfItemsInSection:indexPath.section];
}
-(void)collectionView:(UICollectionView *)collection didUpdateFocusInContext:""")
    e("""  if(daikiBrowseController.parentViewController!=host){
   [daikiBrowseController willMoveToParentViewController:nil];[daikiBrowseController.view removeFromSuperview];[daikiBrowseController removeFromParentViewController];
   daikiBrowseController=[DaikiBrowseController new];[host addChildViewController:daikiBrowseController];[daikiBrowseController applySnapshot:decoded revision:revision];
   daikiBrowseController.view.frame=host.view.bounds;daikiBrowseController.view.autoresizingMask=UIViewAutoresizingFlexibleWidth|UIViewAutoresizingFlexibleHeight;
   [host.view addSubview:daikiBrowseController.view];[daikiBrowseController didMoveToParentViewController:host];
  } else [daikiBrowseController applySnapshot:decoded revision:revision];
  BOOL wasHidden=daikiBrowseController.view.hidden;
  daikiBrowseController.view.hidden=NO;daikiBrowseController.view.userInteractionEnabled=YES;
  [host.view bringSubviewToFront:daikiBrowseController.view];atomic_store(&daikiBrowseVisible,1);
  if(wasHidden||daikiBrowseController.revision==1){[host setNeedsFocusUpdate];[host updateFocusIfNeeded];}""",
      """  BOOL attached=daikiBrowseController.parentViewController!=host;
  BOOL wasHidden=daikiBrowseController.isViewLoaded&&daikiBrowseController.view.hidden;
  if(attached){
   [daikiBrowseController willMoveToParentViewController:nil];[daikiBrowseController.view removeFromSuperview];[daikiBrowseController removeFromParentViewController];
   daikiBrowseController=[DaikiBrowseController new];[host addChildViewController:daikiBrowseController];
   daikiBrowseController.view.frame=host.view.bounds;daikiBrowseController.view.autoresizingMask=UIViewAutoresizingFlexibleWidth|UIViewAutoresizingFlexibleHeight;
   [host.view addSubview:daikiBrowseController.view];[daikiBrowseController didMoveToParentViewController:host];
  }
  daikiBrowseController.view.hidden=NO;daikiBrowseController.view.userInteractionEnabled=YES;
  [host.view bringSubviewToFront:daikiBrowseController.view];
  [daikiBrowseController applySnapshot:decoded revision:revision];
  atomic_store(&daikiBrowseVisible,1);
  if(attached||wasHidden){
   [daikiBrowseController restoreCatalogueFocus];
   __weak DaikiBrowseController *weak=daikiBrowseController;
   dispatch_async(dispatch_get_main_queue(),^{
    DaikiBrowseController *c=weak;
    if(c&&c==daikiBrowseController&&c.revision==revision&&!c.view.hidden){
     [c refreshFocusOwnership];
     if(!daiki_browse_focus_owned())[c restoreCatalogueFocus];
    }
   });
  }""")
    e(" atomic_store(&daikiBrowseVisible,0);"," atomic_store(&daikiBrowseVisible,0);atomic_store(&daikiBrowseFocusOwned,0);")
    return s
old=(repo/"native-browse28.m").read_text(encoding="utf8")
new=patch_native(old)
if len(sys.argv)>1 and sys.argv[1]=="--preview":
    (repo/"native-browse30.preview.m").write_text(new,encoding="utf8")
    print("native preview created; no app or repository change")
    sys.exit(0)
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("source")
p=root/"tvos/native-media.m"
s=p.read_text(encoding="utf8")
assert s.count("@implementation DaikiBrowseController")==1,"reconstruct exactly once"
p.write_text(replace(s,old,new),encoding="utf8")
# The native catalogue may not swallow unhandled winit input if UIKit never
# acquired focus. Restore the established TV navigation for that page only.
p=root/"src/ui/native_browse.rs";s=p.read_text(encoding="utf8")
s=replace(s,"    fn daiki_browse_visible()->i32;","    fn daiki_browse_visible()->i32;\n    fn daiki_browse_focus_owned()->i32;")
s=replace(s,"pub(super) fn owns_input()->bool { unsafe { daiki_browse_visible()!=0 } }",
"""pub(super) fn owns_input()->bool { unsafe { daiki_browse_visible()!=0 } }
pub(super) fn yield_unowned_input(app:&App,ctx:&Context,raw:&egui::RawInput)->bool {
    if !supported(&app.page)||app.settings_open||unsafe{daiki_browse_focus_owned()!=0}{return false;}
    let directional=raw.events.iter().any(|e|matches!(e,egui::Event::Key{key:egui::Key::ArrowUp|egui::Key::ArrowDown|egui::Key::ArrowLeft|egui::Key::ArrowRight,pressed:true,..}|egui::Event::Touch{phase:egui::TouchPhase::Move,..}));
    if directional {
        ctx.data_mut(|d|d.insert_temp(Id::new("daiki-native-catalogue27").with("legacy"),app.page.clone()));
        unsafe{daiki_browse_hide();}
        ctx.request_repaint();
    }
    directional
}""")
p.write_text(s,encoding="utf8")
p=root/"src/ui/mod.rs";s=p.read_text(encoding="utf8")
s=replace(s,"            if native_browse::owns_input(){\n                raw.events.retain",
          "            if native_browse::owns_input()&&!native_browse::yield_unowned_input(self,ctx,raw){\n                raw.events.retain")
p.write_text(s,encoding="utf8")
for p in (root/"tvos").rglob("*.plist"):
    try:data=plistlib.loads(p.read_bytes())
    except Exception:continue
    if str(data.get("CFBundleVersion"))=="29":data["CFBundleVersion"]="30";p.write_bytes(plistlib.dumps(data))
print("V30 focus lifecycle implementation integrated")
