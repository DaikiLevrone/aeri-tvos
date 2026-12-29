from pathlib import Path
import sys,plistlib
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
def edit(p,a,b):
 f=root/p;s=f.read_text(encoding='utf8');assert s.count(a)==1,(p,a[:100],s.count(a));f.write_text(s.replace(a,b,1),encoding='utf8',newline='\n')
p='tvos/native-media.m'
f=root/p;s=f.read_text(encoding='utf8');s+=r'''
// Native UIKit remote recognizers for the existing Rust audio engine. No second AVPlayer,
// no silent proxy asset, no network audio. Focus and gestures remain system input.
static atomic_int transportReady;
static atomic_int transportDesired;
static NSMutableArray<NSArray<NSNumber *> *> *transportEvents;
static void transportPost(int code,double value){
 if(!atomic_load(&transportReady))return;
 @synchronized([UIDevice class]){
  if(!atomic_load(&transportReady))return;
  if(!transportEvents)transportEvents=[NSMutableArray new];
  if(code==5&&transportEvents.lastObject.firstObject.intValue==5){
   double sum=transportEvents.lastObject.lastObject.doubleValue+value;
   [transportEvents removeLastObject];[transportEvents addObject:@[@5,@(sum)]];
  }else{
   if(transportEvents.count>=24)[transportEvents removeObjectAtIndex:0];
   [transportEvents addObject:@[@(code),@(value)]];
  }
 }
}
int daiki_transport_take(int *code,double *value){
 @synchronized([UIDevice class]){
  if(!atomic_load(&transportReady)||!transportEvents.count)return 0;
  NSArray<NSNumber *> *e=transportEvents.firstObject;[transportEvents removeObjectAtIndex:0];
  *code=e[0].intValue;*value=e[1].doubleValue;return 1;
 }
}
int daiki_transport_ready(void){return atomic_load(&transportReady);}
static UIView *transportRootView(void){
 for(UIScene *scene in UIApplication.sharedApplication.connectedScenes){
  if(scene.activationState!=UISceneActivationStateForegroundActive||![scene isKindOfClass:UIWindowScene.class])continue;
  for(UIWindow *w in ((UIWindowScene *)scene).windows){
   if(!w.isKeyWindow||!w.rootViewController||w.rootViewController.presentedViewController)continue;
   return w.rootViewController.view;
  }
 }
 return nil;
}
@interface DaikiTransportInput : NSObject<UIGestureRecognizerDelegate>
@property(nonatomic,weak) UIView *host;
@property(nonatomic,strong) NSArray<UIGestureRecognizer *> *buttons;
@property(nonatomic,strong) UIPanGestureRecognizer *pan;
@end
@implementation DaikiTransportInput
-(void)left:(UITapGestureRecognizer *)g{if(g.state==UIGestureRecognizerStateRecognized)transportPost(1,0);}
-(void)right:(UITapGestureRecognizer *)g{if(g.state==UIGestureRecognizerStateRecognized)transportPost(2,0);}
-(void)holdLeft:(UILongPressGestureRecognizer *)g{if(g.state==UIGestureRecognizerStateBegan)transportPost(3,0);}
-(void)holdRight:(UILongPressGestureRecognizer *)g{if(g.state==UIGestureRecognizerStateBegan)transportPost(4,0);}
-(BOOL)gestureRecognizerShouldBegin:(UIGestureRecognizer *)g{
 if(!atomic_load(&transportReady)||!self.host||transportRootView()!=self.host)return NO;
 if(g==self.pan){
  CGPoint v=[self.pan velocityInView:self.host];
  return fabs(v.x)>fabs(v.y)*1.35;
 }
 return YES;
}
-(void)swipe:(UIPanGestureRecognizer *)g{
 if(g.state==UIGestureRecognizerStateCancelled||g.state==UIGestureRecognizerStateFailed){transportPost(6,0);return;}
 if(g.state==UIGestureRecognizerStateBegan||g.state==UIGestureRecognizerStateChanged||g.state==UIGestureRecognizerStateEnded){
  CGPoint t=[g translationInView:self.host];
  [g setTranslation:CGPointZero inView:self.host];
  double span=fmax(200.,CGRectGetWidth(self.host.bounds)*.46);
  if(fabs(t.x)>.05)transportPost(5,t.x/span);
 }
}
-(void)attach:(UIView *)v{
 if(self.host==v&&self.buttons)return;
 for(UIGestureRecognizer *g in self.buttons)[self.host removeGestureRecognizer:g];
 if(self.pan)[self.host removeGestureRecognizer:self.pan];
 self.host=v;
 UILongPressGestureRecognizer *ll=[[UILongPressGestureRecognizer alloc]initWithTarget:self action:@selector(holdLeft:)];
 UILongPressGestureRecognizer *lr=[[UILongPressGestureRecognizer alloc]initWithTarget:self action:@selector(holdRight:)];
 ll.allowedPressTypes=@[@(UIPressTypeLeftArrow)];lr.allowedPressTypes=@[@(UIPressTypeRightArrow)];
 ll.minimumPressDuration=.38;lr.minimumPressDuration=.38;
 UITapGestureRecognizer *tl=[[UITapGestureRecognizer alloc]initWithTarget:self action:@selector(left:)];
 UITapGestureRecognizer *tr=[[UITapGestureRecognizer alloc]initWithTarget:self action:@selector(right:)];
 tl.allowedPressTypes=@[@(UIPressTypeLeftArrow)];tr.allowedPressTypes=@[@(UIPressTypeRightArrow)];
 [tl requireGestureRecognizerToFail:ll];[tr requireGestureRecognizerToFail:lr];
 self.buttons=@[ll,lr,tl,tr];
 for(UIGestureRecognizer *g in self.buttons){g.delegate=self;g.cancelsTouchesInView=YES;[v addGestureRecognizer:g];}
 self.pan=[[UIPanGestureRecognizer alloc]initWithTarget:self action:@selector(swipe:)];
 self.pan.allowedTouchTypes=@[@(UITouchTypeIndirect)];self.pan.allowedPressTypes=@[];
 self.pan.delegate=self;self.pan.cancelsTouchesInView=YES;[v addGestureRecognizer:self.pan];
}
-(void)setActive:(BOOL)active paused:(BOOL)paused{
 for(UIGestureRecognizer *g in self.buttons)g.enabled=active;
 self.pan.enabled=active&&paused;
}
@end
static DaikiTransportInput *transportInput;
void daiki_transport_configure(int active,int paused){
 int desired=(active!=0)?((paused!=0)?2:1):0;
 int old=atomic_exchange(&transportDesired,desired);
 if(!desired)atomic_store(&transportReady,0);
 if(old==desired&&(!desired||atomic_load(&transportReady)))return;
 void (^apply)(void)=^{
  int request=atomic_load(&transportDesired);UIView *view=request?transportRootView():nil;
  if(!request||!view){
   atomic_store(&transportReady,0);[transportInput setActive:NO paused:NO];
   @synchronized([UIDevice class]){[transportEvents removeAllObjects];}return;
  }
  if(!transportInput)transportInput=[DaikiTransportInput new];
  [transportInput attach:view];[transportInput setActive:YES paused:request==2];
  atomic_store(&transportReady,1);
 };
 if(NSThread.isMainThread)apply();else dispatch_async(dispatch_get_main_queue(),apply);
}
'''
f.write_text(s,encoding='utf8',newline='\n')
# Native system skip controls: prefer ten seconds and use the existing real playback-position command.
edit(p,'        registerCommand(c.changePlaybackPositionCommand,6);','''        registerCommand(c.changePlaybackPositionCommand,6);
        c.skipForwardCommand.preferredIntervals=@[@10];c.skipBackwardCommand.preferredIntervals=@[@10];
        for(MPSkipIntervalCommand *skip in @[c.skipBackwardCommand,c.skipForwardCommand]){
          BOOL forward=(skip==c.skipForwardCommand);skip.enabled=YES;
          id token=[skip addTargetWithHandler:^MPRemoteCommandHandlerStatus(MPRemoteCommandEvent *event){
            NSDictionary *info=MPNowPlayingInfoCenter.defaultCenter.nowPlayingInfo;
            double len=[info[MPMediaItemPropertyPlaybackDuration] doubleValue],at=[info[MPNowPlayingInfoPropertyElapsedPlaybackTime] doubleValue];
            if(len<=0)return MPRemoteCommandHandlerStatusCommandFailed;
            double interval=[event isKindOfClass:MPSkipIntervalCommandEvent.class]?[(MPSkipIntervalCommandEvent *)event interval]:10.;
            return sendEvent(6,fmin(len,fmax(0.,at+(forward?interval:-interval))));
          }];[commands addObject:skip];[tokens addObject:token];
        }''')
# Native scan labels map to Apple developer guidance (8/24/48/96), not ordinary playback rate 2/3/4.
f=root/'src/tvos_layout.rs';s=f.read_text(encoding='utf8');s+='''
pub fn native_scan_rate(label:u8)->f32{match label{1=>8.,2=>24.,3=>48.,_=>96.}}
pub fn native_scan_position(start:f32,dir:i32,label:u8,dt:f64,total:f32)->f32{
 (start+dir.signum() as f32*native_scan_rate(label)*dt.clamp(0.,0.5) as f32).clamp(0.,total.max(0.))
}
pub fn native_scan_transition(dir:i32,label:u8,pressed:i32)->Option<(i32,u8)>{
 if pressed.signum()==dir.signum(){if label>=4{None}else{Some((dir,label+1))}}
 else if label<=1{None}else{Some((dir,label-1))}
}
#[cfg(test)]mod tv26_native_transport_tests{
 use super::*;
 #[test]fn apple_rates(){assert_eq!([1,2,3,4].map(native_scan_rate),[8.,24.,48.,96.]);}
 #[test]fn cycle_and_decrease(){assert_eq!(native_scan_transition(1,2,1),Some((1,3)));assert_eq!(native_scan_transition(1,2,-1),Some((1,1)));assert_eq!(native_scan_transition(-1,4,-1),None);assert_eq!(native_scan_transition(-1,1,1),None);}
 #[test]fn timeline_progress(){assert_eq!(native_scan_position(20.,1,2,0.5,150.),32.);assert_eq!(native_scan_position(20.,-1,4,0.5,150.),0.);}
}
''';f.write_text(s,encoding='utf8',newline='\n')
p='src/ui/tv_navigation.rs'
edit(p,' fn daiki_capture_mic_active()->i32;',' fn daiki_capture_mic_active()->i32;\n fn daiki_transport_configure(active:i32,paused:i32);\n fn daiki_transport_ready()->i32;\n fn daiki_transport_take(code:*mut i32,value:*mut f64)->i32;')
edit(p,'let next=crate::tvos_layout::scan_position(base,scan.dir,scan.speed,now-scan.last,total);','let next=crate::tvos_layout::native_scan_position(base,scan.dir,scan.speed,now-scan.last,total);')
edit(p,'''   if scan.dir!=dir{scan.dir=dir;scan.speed=2;}else if !repeat{scan.speed=crate::tvos_layout::next_scan_speed(scan.speed);}
   scan.last=now;if let Ok(mut s)=scan_state().lock(){*s=Some(scan);}''','''   if !repeat{
     if let Some((direction,speed))=crate::tvos_layout::native_scan_transition(scan.dir,scan.speed,dir){scan.dir=direction;scan.speed=speed;}
     else{finish_native_scan(app);ctx.request_repaint();return;}
   }
   scan.last=now;if let Ok(mut s)=scan_state().lock(){*s=Some(scan);}''')
insert=r'''
fn native_transport_wanted(app:&App,ctx:&egui::Context)->bool{
 if !app.np_open||app.np_tab==super::NpTab::UpNext||app.shown_video().is_some()||app.settings_open||browsing(ctx)||overlay_menu(ctx)!=0||super::google_tv::is_open(){return false}
 if ctx.data(|d|d.get_temp::<bool>(menu_id()).unwrap_or(false))||egui::Popup::is_any_open(ctx)||ctx.memory(|m|m.top_modal_layer()).is_some(){return false}
 !crate::tvos_layout::overlay_visible(last_controls(ctx),control_time(ctx))||matches!(lyric_zone(ctx),LyricZone::Controls(7)|LyricZone::Controls(12)|LyricZone::Lyrics)
}
pub(super) fn native_owns_transport(app:&App,ctx:&egui::Context)->bool{
 native_transport_wanted(app,ctx)&&unsafe{daiki_transport_ready()}!=0
}
fn finish_native_scan(app:&mut App){
 if let Some(p)=take_scrub(app){app.seek_to(std::time::Duration::from_secs_f32(p));}
 app.set_playing(true);
}
fn start_native_scan(app:&mut App,ctx:&egui::Context,dir:i32,now:f64){
 let Some(track)=app.current().map(|t|t.id.clone())else{return};
 let total=app.audio.status.duration().map_or(0.,|d|d.as_secs_f32());if total<=0.{return}
 let base=scrub_pos(app).unwrap_or_else(||app.audio.status.position_smooth().as_secs_f32());
 app.set_playing(false);preview_scrub(app,base,total);
 if let Ok(mut s)=scan_state().lock(){*s=Some(Scan{track,dir,speed:2,last:now});}
 set_lyric_zone(ctx,LyricZone::Controls(7));wake_controls(ctx,now);
}
pub(super) fn native_transport_frame(app:&mut App,ctx:&egui::Context,now:f64){
 let active=native_transport_wanted(app,ctx);
 unsafe{daiki_transport_configure(active as i32,(!app.playing()) as i32);}
 if !active{return;}
 // Native UIKit gestures can consume input before egui receives a wake event.
 ctx.request_repaint_after(std::time::Duration::from_millis(40));
 for _ in 0..24{
  let(mut code,mut value)=(0i32,0f64);if unsafe{daiki_transport_take(&mut code,&mut value)}==0{break;}
  let total=app.audio.status.duration().map_or(0.,|d|d.as_secs_f32());if total<=0.{continue}
  set_lyric_zone(ctx,LyricZone::Controls(7));wake_controls(ctx,now);
  match code{
    1|2=>{let key=if code==1{egui::Key::ArrowLeft}else{egui::Key::ArrowRight};timeline_arrow(app,ctx,&egui::RawInput::default(),key,now);}
    3|4=>start_native_scan(app,ctx,if code==3{-1}else{1},now),
    5 if !app.playing()=>{cancel_scan();let base=scrub_pos(app).unwrap_or_else(||app.audio.status.position_smooth().as_secs_f32());preview_scrub(app,base+(value as f32).clamp(-1.,1.)*total,total);}
    6=>{cancel_scrub();ctx.request_repaint();}
    _=>{}
  }
 }
}
'''
edit(p,'pub(super) fn route_remote(app:&mut App,',insert+'\npub(super) fn route_remote(app:&mut App,')
# Control Apple-style physical timeline gestures through UIKit when ready; egui fallback otherwise.
p='src/ui/mod.rs'
edit(p,'        tv_navigation::scan_tick(self,ctx,now);','        tv_navigation::native_transport_frame(self,ctx,now);\n        #[cfg(target_os="tvos")]\n        tv_navigation::scan_tick(self,ctx,now);')
edit(p,'            let scrubbed=tv_navigation::scrub_touch(self,ctx,raw);','''            let native_transport=tv_navigation::native_owns_transport(self,ctx);
            if native_transport{raw.events.retain(|e|!matches!(e,egui::Event::Key{key:egui::Key::ArrowLeft|egui::Key::ArrowRight,..}));}
            let scrubbed=!native_transport&&tv_navigation::scrub_touch(self,ctx,raw);''')
edit(p,'                if let Some(key) = key {\n                    last = now;','''                if let Some(key) = key.filter(|k| !(native_transport&&!self.playing()&&matches!(k,egui::Key::ArrowLeft|egui::Key::ArrowRight))) {
                    last = now;''')
# Preserve V25 camera / layout and bump only app and existing extension versions.
for f in (root/'tvos').rglob('*.plist'):
 try:d=plistlib.loads(f.read_bytes())
 except Exception:continue
 if d.get('CFBundleVersion')=='25' or d.get('CFBundleIdentifier') in ('app.daiki.aeri.tv','app.daiki.aeri.tv.topshelf'):
  d['CFBundleVersion']='26';f.write_bytes(plistlib.dumps(d))
print('V26 native transport and system media controls prepared')
