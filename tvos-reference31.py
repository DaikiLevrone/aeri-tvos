#!/usr/bin/env python3
"""V31: indirect touch fallback for UIKit catalogue; retain native focus and arrows."""
from pathlib import Path
import sys,plistlib
repo=Path(__file__).resolve().parent
def rep(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b)
def patch(s):
    s=rep(s,'#import <QuartzCore/QuartzCore.h>','#import <QuartzCore/QuartzCore.h>\\n#import <math.h>')
    s=rep(s,'@interface DaikiBrowseController : UIViewController<UICollectionViewDelegate,UICollectionViewDataSource>','@interface DaikiBrowseController : UIViewController<UICollectionViewDelegate,UICollectionViewDataSource,UIGestureRecognizerDelegate>')
    s=rep(s,'@property(nonatomic,strong) UIFocusGuide *catalogueGuide;','''@property(nonatomic,strong) UIFocusGuide *catalogueGuide;
@property(nonatomic,strong) UIPanGestureRecognizer *remotePan;
@property(nonatomic,weak) UIView *remoteStartFocus;
@property(nonatomic,weak) UIView *remoteTarget;
@property(nonatomic) BOOL remoteGestureActive;
@property(nonatomic) NSUInteger remoteGestureRevision;
@property(nonatomic) CFTimeInterval remoteLastEnd;
-(void)remoteBegin;
-(void)remoteFinish:(CGPoint)delta;
-(void)remoteCancel;
-(UIView *)remoteCandidate:(CGPoint)delta from:(UIView *)current;
-(void)remoteMove:(CGPoint)delta from:(UIView *)current;''')
    s=rep(s,'[self.view addGestureRecognizer:menuTap];','''[self.view addGestureRecognizer:menuTap];
 self.remotePan=[[UIPanGestureRecognizer alloc] initWithTarget:self action:@selector(remotePanChanged:)];
 self.remotePan.allowedTouchTypes=@[@(UITouchTypeIndirect),@(UITouchTypeIndirectPointer)];
 self.remotePan.cancelsTouchesInView=NO;
 self.remotePan.delaysTouchesBegan=NO;
 self.remotePan.delaysTouchesEnded=NO;
 self.remotePan.delegate=self;
 [self.view addGestureRecognizer:self.remotePan];''')
    s=rep(s,'-(NSArray<id<UIFocusEnvironment>> *)preferredFocusEnvironments {','''// Preserve system movement. Only request a focus update if the native system
// did not move during this indirect gesture. A second source cannot double-step.
-(BOOL)gestureRecognizer:(UIGestureRecognizer *)recognizer shouldRecognizeSimultaneouslyWithGestureRecognizer:(UIGestureRecognizer *)other {
 return recognizer==self.remotePan||other==self.remotePan;
}
-(void)remoteBegin {
 if(self.view.hidden||!self.view.window||self.remoteGestureActive)return;
 id<UIFocusItem> focus=[UIFocusSystem focusSystemForEnvironment:self.view].focusedItem;
 UIView *start=[focus isKindOfClass:UIView.class]?(UIView *)focus:nil;
 if(!start&&self.lastFocus)start=[self.collection cellForItemAtIndexPath:self.lastFocus];
 if(!start){NSIndexPath *first=[self firstFocusableIndexPath];if(first){[self.collection scrollToItemAtIndexPath:first atScrollPosition:UICollectionViewScrollPositionNone animated:NO];[self.collection layoutIfNeeded];start=[self.collection cellForItemAtIndexPath:first];}}
 self.remoteStartFocus=start;
 self.remoteGestureActive=(start!=nil);
 NSLog(@"DAIKI_REMOTE_BEGIN focus=%@ fallback=%@",focus,start);
}
-(void)remoteCancel {self.remoteGestureActive=NO;self.remoteStartFocus=nil;self.remoteGestureRevision++;}
-(BOOL)visibleFocusCandidate:(UIView *)item {
 if(!item||item.hidden||!item.window||!item.canBecomeFocused)return NO;
 for(UIView *v=item;v;v=v.superview){if(v.hidden||v.alpha<.01||!v.userInteractionEnabled)return NO;if(v==self.view)break;}
 return CGRectIntersectsRect([item convertRect:item.bounds toView:self.view],self.view.bounds);
}
-(UIView *)remoteCandidate:(CGPoint)delta from:(UIView *)current {
 NSMutableArray<UIView *> *items=[NSMutableArray arrayWithArray:@[self.headerButton,self.searchButton,self.refreshButton,self.accountButton,self.legacyButton,self.playingButton]];
 [items addObjectsFromArray:self.sidebar.arrangedSubviews];[items addObjectsFromArray:self.collection.visibleCells];
 if(!current)return [self firstFocusableIndexPath] ? [self.collection cellForItemAtIndexPath:[self firstFocusableIndexPath]] : self.headerButton;
 CGRect a=[current convertRect:current.bounds toView:self.view];CGPoint start=CGPointMake(CGRectGetMidX(a),CGRectGetMidY(a));
 BOOL horizontal=fabs(delta.x)>fabs(delta.y);CGFloat sign=(horizontal?delta.x:delta.y)>0?1:-1;
 UIView *best=nil;CGFloat score=CGFLOAT_MAX;
 for(UIView *item in items){
  if(item==current||![self visibleFocusCandidate:item])continue;
  CGRect b=[item convertRect:item.bounds toView:self.view];
  CGFloat dx=CGRectGetMidX(b)-start.x,dy=CGRectGetMidY(b)-start.y;
  CGFloat forward=sign*(horizontal?dx:dy),cross=fabs(horizontal?dy:dx);
  if(forward<=8)continue;
  CGFloat cost=forward+cross*3.0;
  if(cost<score){score=cost;best=item;}
 }
 return best;
}
-(void)remoteMove:(CGPoint)delta from:(UIView *)current {
 if(self.view.hidden||!self.view.window)return;
 UIFocusSystem *system=[UIFocusSystem focusSystemForEnvironment:self.view];
 if(!system||(system.focusedItem&&system.focusedItem!=current))return;
 UIView *next=[self remoteCandidate:delta from:current];
 if(!next&&[current isKindOfClass:UICollectionViewCell.class]){
  NSIndexPath *p=[self.collection indexPathForCell:(UICollectionViewCell *)current];
  if(!p)return;
  NSInteger section=p.section,item=p.item;
  NSString *mode=browseText([self sectionAt:section][@"mode"]);
  BOOL horizontal=fabs(delta.x)>fabs(delta.y);
  NSInteger direction=(horizontal?delta.x:delta.y)>0?1:-1;
  if(horizontal){if([mode isEqualToString:@"list"])return;item+=direction;}
  else if([mode isEqualToString:@"list"]){item+=direction;if(item<0||item>=[self.collection numberOfItemsInSection:section]){section+=direction;item=0;}}
  else{section+=direction;item=0;}
  if(section<0||section>=[self sections].count||item<0||item>=[self.collection numberOfItemsInSection:section])return;
  NSIndexPath *target=[NSIndexPath indexPathForItem:item inSection:section];
  [self.collection scrollToItemAtIndexPath:target atScrollPosition:UICollectionViewScrollPositionNone animated:NO];
  [self.collection layoutIfNeeded];next=[self.collection cellForItemAtIndexPath:target];
 }
 if(!next||![self visibleFocusCandidate:next])return;
 self.remoteTarget=next;
 [system requestFocusUpdateToEnvironment:self];
 [self setNeedsFocusUpdate];[self updateFocusIfNeeded];
 [self.collection setNeedsFocusUpdate];[self.collection updateFocusIfNeeded];
 [system updateFocusIfNeeded];
 self.remoteTarget=nil;
}
-(void)remoteFinish:(CGPoint)delta {
 if(!self.remoteGestureActive)return;
 self.remoteGestureActive=NO;
 UIView *start=self.remoteStartFocus;self.remoteStartFocus=nil;
 if(MAX(fabs(delta.x),fabs(delta.y))<24)return;
 CFTimeInterval now=CACurrentMediaTime();
 if(now-self.remoteLastEnd<.18)return;
 self.remoteLastEnd=now;
 NSUInteger generation=++self.remoteGestureRevision;
 __weak DaikiBrowseController *weak=self;
 __weak UIView *weakStart=start;
 dispatch_after(dispatch_time(DISPATCH_TIME_NOW,(int64_t)(.10*NSEC_PER_SEC)),dispatch_get_main_queue(),^{
  DaikiBrowseController *c=weak;UIView *origin=weakStart;
  if(!c||!origin||c.remoteGestureRevision!=generation||c.view.hidden)return;
  id<UIFocusItem> focused=[UIFocusSystem focusSystemForEnvironment:c.view].focusedItem;
  if(focused&&focused!=origin)return;
  [c remoteMove:delta from:origin];
 });
}
-(void)remotePanChanged:(UIPanGestureRecognizer *)p {
 if(p.state==UIGestureRecognizerStateBegan){[self remoteBegin];}
 if(p.state==UIGestureRecognizerStateEnded){[self remoteFinish:[p translationInView:self.view]];}
 if(p.state==UIGestureRecognizerStateCancelled||p.state==UIGestureRecognizerStateFailed){[self remoteCancel];}
}
-(NSArray<id<UIFocusEnvironment>> *)preferredFocusEnvironments {
 if(self.remoteTarget)return @[self.remoteTarget];''')
    s=rep(s,'void daiki_browse_hide(void){','''// The legacy Winit view may receive indirect remote events rather than UIKit.
void daiki_browse_remote_touch(int phase,double dx,double dy){
 dispatch_block_t work=^{
  DaikiBrowseController *c=daikiBrowseController;
  if(!c||c.view.hidden||!daiki_browse_visible())return;
  if(phase==0)[c remoteBegin];else if(phase==1)[c remoteFinish:CGPointMake(dx,dy)];else [c remoteCancel];
 };
 if(NSThread.isMainThread)work();else dispatch_async(dispatch_get_main_queue(),work);
}
void daiki_browse_hide(void){''')
    s=rep(s,'daikiBrowseController.view.hidden=YES;daikiBrowseController.view.userInteractionEnabled=NO;', '[daikiBrowseController remoteCancel];daikiBrowseController.view.hidden=YES;daikiBrowseController.view.userInteractionEnabled=NO;')
    return s
base=(repo/'native-browse30.preview.m').read_text(encoding='utf8')
new=patch(base)
if len(sys.argv)>1 and sys.argv[1]=='--preview':
    (repo/'native-browse31.preview.m').write_text(new,encoding='utf8')
    print('V31 preview generated');sys.exit(0)
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('source')
p=root/'tvos/native-media.m';p.write_text(rep(p.read_text(encoding='utf8'),base,new),encoding='utf8')
p=root/'src/ui/native_browse.rs';s=p.read_text(encoding='utf8')
s=rep(s,'    fn daiki_browse_focus_owned()->i32;','    fn daiki_browse_focus_owned()->i32;\n    fn daiki_browse_remote_touch(phase:i32,dx:f64,dy:f64);')
s=rep(s,'pub(super) fn yield_unowned_input','''pub(super) fn route_native_touch(ctx:&Context,raw:&egui::RawInput){
    let id=Id::new("daiki-native-touch31");
    let mut anchor=ctx.data(|d|d.get_temp::<egui::Pos2>(id));
    for event in &raw.events {
        if let egui::Event::Touch{phase,pos,..}=event {
            match phase {
              egui::TouchPhase::Start=>{anchor=Some(*pos);unsafe{daiki_browse_remote_touch(0,0.,0.)};},
              egui::TouchPhase::Move=>{},
              egui::TouchPhase::End=>{if let Some(start)=anchor.take(){let delta=*pos-start;unsafe{daiki_browse_remote_touch(1,delta.x as f64,delta.y as f64)};}},
              egui::TouchPhase::Cancel=>{anchor=None;unsafe{daiki_browse_remote_touch(2,0.,0.)};}
            }
        }
    }
    ctx.data_mut(|d|{if let Some(p)=anchor{d.insert_temp(id,p);}else{d.remove::<egui::Pos2>(id);}});
}
pub(super) fn yield_unowned_input''')
s=rep(s,'|egui::Event::Touch{phase:egui::TouchPhase::Move,..}','')
p.write_text(s,encoding='utf8')
p=root/'src/ui/mod.rs';s=p.read_text(encoding='utf8')
s=rep(s,'if native_browse::owns_input()&&!native_browse::yield_unowned_input(self,ctx,raw){','if native_browse::owns_input()&&!native_browse::yield_unowned_input(self,ctx,raw){\n                native_browse::route_native_touch(ctx,raw);')
p.write_text(s,encoding='utf8')
for p in (root/'tvos').rglob('*.plist'):
    try:d=plistlib.loads(p.read_bytes())
    except Exception:continue
    if str(d.get('CFBundleVersion'))=='30':d['CFBundleVersion']='31';p.write_bytes(plistlib.dumps(d))
print('V31 native and Winit indirect gesture routing integrated')
