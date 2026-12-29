from pathlib import Path
import sys
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
def edit(p,a,b):
 f=root/p;s=f.read_text(encoding='utf-8');assert s.count(a)==1,(p,a[:110],s.count(a));f.write_text(s.replace(a,b,1),encoding='utf-8',newline='\n')
p='tvos/native-media.m'
edit(p,'#import <CoreMedia/CoreMedia.h>','#import <CoreMedia/CoreMedia.h>\n#import <CoreImage/CoreImage.h>')
edit('build.rs','"CoreVideo","CoreMedia"]','"CoreVideo","CoreMedia","CoreImage","CoreGraphics"]')
a=''' if(!pix||CVPixelBufferGetPixelFormatType(pix)!=kCVPixelFormatType_32BGRA)return;
 size_t w=CVPixelBufferGetWidth(pix),h=CVPixelBufferGetHeight(pix);
 if(w<16||h<16||w>1920||h>1920||w*h>2073600)return;
 if(CVPixelBufferLockBaseAddress(pix,kCVPixelBufferLock_ReadOnly)!=kCVReturnSuccess)return;
 const uint8_t *src=CVPixelBufferGetBaseAddress(pix);size_t stride=CVPixelBufferGetBytesPerRow(pix);
 if(src&&stride>=w*4){
   NSMutableData *frame=[NSMutableData dataWithLength:w*h*4];
   uint8_t *dst=frame.mutableBytes;
   for(size_t y=0;y<h;y++)memcpy(dst+y*w*4,src+y*stride,w*4);'''
b=''' if(!pix)return;
 size_t iw=CVPixelBufferGetWidth(pix),ih=CVPixelBufferGetHeight(pix);
 if(iw<16||ih<16||iw>8192||ih>8192)return;
 // Accept native YUV/HDR formats and cap the local preview resolution.
 double factor=fmin(1.0,fmin(1280.0/fmax(iw,ih),720.0/fmin(iw,ih)));
 size_t w=(size_t)fmax(16.,floor(iw*factor)),h=(size_t)fmax(16.,floor(ih*factor));
 NSMutableData *frame=[NSMutableData dataWithLength:w*h*4];
 BOOL valid=NO;
 if(w==iw&&h==ih&&CVPixelBufferGetPixelFormatType(pix)==kCVPixelFormatType_32BGRA &&
    CVPixelBufferLockBaseAddress(pix,kCVPixelBufferLock_ReadOnly)==kCVReturnSuccess){
    const uint8_t *src=CVPixelBufferGetBaseAddress(pix);size_t stride=CVPixelBufferGetBytesPerRow(pix);
    if(src&&stride>=w*4){uint8_t *dst=frame.mutableBytes;for(size_t y=0;y<h;y++)memcpy(dst+y*w*4,src+y*stride,w*4);valid=YES;}
    CVPixelBufferUnlockBaseAddress(pix,kCVPixelBufferLock_ReadOnly);
 }else{
    static CIContext *conversion; static dispatch_once_t once;
    dispatch_once(&once,^{conversion=[CIContext contextWithOptions:@{kCIContextCacheIntermediates:@NO}];});
    CIImage *image=[CIImage imageWithCVPixelBuffer:pix];
    if(image){image=[image imageByApplyingTransform:CGAffineTransformMakeScale((CGFloat)w/iw,(CGFloat)h/ih)];
      CGColorSpaceRef rgb=CGColorSpaceCreateDeviceRGB();
      [conversion render:image toBitmap:frame.mutableBytes rowBytes:w*4 bounds:CGRectMake(0,0,w,h) format:kCIFormatBGRA8 colorSpace:rgb];
      CGColorSpaceRelease(rgb);valid=YES;}
 }
 if(valid){'''
edit(p,a,b)
edit(p,' }\n CVPixelBufferUnlockBaseAddress(pix,kCVPixelBufferLock_ReadOnly);\n}\n@end',' }\n}\n@end')
edit(p,'''      if([output.availableVideoCVPixelFormatTypes containsObject:@(kCVPixelFormatType_32BGRA)])output.videoSettings=@{(id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_32BGRA)};
      if(![session canAddOutput:output]){[session commitConfiguration];dispatch_async(dispatch_get_main_queue(),^{if(generation==atomic_load(&captureGeneration))captureFail(5);});return;}
      [session addOutput:output];''','''      if(![session canAddOutput:output]){[session commitConfiguration];dispatch_async(dispatch_get_main_queue(),^{if(generation==atomic_load(&captureGeneration))captureFail(5);});return;}
      [session addOutput:output];
      // The supported formats depend on the connected camera's active format.
      if([output.availableVideoCVPixelFormatTypes containsObject:@(kCVPixelFormatType_32BGRA)])output.videoSettings=@{(id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_32BGRA)};
      else output.videoSettings=@{};''')
# Keep the original exact-copy ABI for previous regression tests. New bounded latest snapshot avoids losing frames to serial races.
edit(p,'static NSString *micUID;','''int daiki_capture_latest_frame(uint64_t *serial,unsigned w,unsigned h,uint8_t *dest,size_t cap){
 @synchronized([DaikiFrameSink class]){
  if(atomic_load(&captureState)!=3||!cameraFrame||cameraFrameGeneration!=atomic_load(&captureGeneration)||cameraWidth!=w||cameraHeight!=h||cameraFrame.length!=cap)return 0;
  memcpy(dest,cameraFrame.bytes,cap);*serial=cameraSerial;return 1;
 }
}
static NSString *micUID;''')
# Camera and mic can share the selected device, but only after an explicit combined-mode choice and permission.
edit(p,'static int selectedCaptureMode;','static int selectedCaptureMode;\nstatic _Atomic int combinedMic=0;')
edit(p,'return s==2||(s==4&&selectedCaptureMode==1);','return s==2||(s==4&&selectedCaptureMode==1)||atomic_load(&combinedMic)>0;')
edit(p,'    int old=atomic_exchange(&captureState,state);','    int old=atomic_exchange(&captureState,state);atomic_store(&combinedMic,0);')
edit(p,'if(atomic_load(&captureState)!=2||!micUID)return;','if(!daiki_capture_mic_active()||!micUID)return;')
edit(p,'static void beginMic(AVAudioSessionPortDescription *port,unsigned generation){','''static void beginMic(AVAudioSessionPortDescription *port,unsigned generation){
    BOOL combined=selectedCaptureMode==3;
    if(combined)atomic_store(&combinedMic,1);''')
# If combined mic fails, leave the explicitly selected camera running; never leak mic state or prevent playback.
edit(p,'    if(!port){captureFail(3);return;}\n    [AVCaptureDevice requestAccessForMediaType:AVMediaTypeAudio','''    if(!port){atomic_store(&combinedMic,0);if(!combined)captureFail(3);return;}
    [AVCaptureDevice requestAccessForMediaType:AVMediaTypeAudio''')
a='''        if(!allowed){captureFail(1);return;}
        AVAudioSession *session=AVAudioSession.sharedInstance;NSError *error=nil;'''
b='''        if(!allowed){atomic_store(&combinedMic,0);if(!combined)captureFail(1);return;}
        AVAudioSession *session=AVAudioSession.sharedInstance;NSError *error=nil;
        void (^micFailure)(int)=^(int code){
          if(!combined){captureFail(code);return;}
          if(micEngine){[micEngine stop];[micEngine reset];micEngine=nil;inputMixer=nil;}
          micUID=nil;atomic_store(&combinedMic,0);
          [session setPreferredInput:nil error:NULL];[session setCategory:AVAudioSessionCategoryPlayback error:NULL];[session setActive:YES error:NULL];
          NSLog(@"Daiki Continuity microphone unavailable: %d; camera kept active",code);
        };'''
edit(p,a,b)
# Edits scoped to beginMic to avoid modifying camera failure handling.
f=root/p;s=f.read_text(encoding='utf-8');a=s.index('static void beginMic(');b=s.index('static void connectSelected(',a)
chunk=s[a:b].replace('{captureFail(10);return;}','{micFailure(10);return;}').replace('{captureFail(11);return;}','{micFailure(11);return;}').replace('{captureStopMain(-1);return;}','{micFailure(10);return;}').replace('atomic_store(&captureState,2);','if(combined)atomic_store(&combinedMic,2);else atomic_store(&captureState,2);')
f.write_text(s[:a]+chunk+s[b:],encoding='utf-8',newline='\n')
edit(p,' if(selectedCaptureMode==2&&video){beginCamera(video,generation);return;}',''' if((selectedCaptureMode==2||selectedCaptureMode==3)&&video){
   beginCamera(video,generation);
   if(selectedCaptureMode==3&&audio)beginMic(audio,generation);
   return;
 }''')
edit(p,'   if(mode!=1&&mode!=2)return;','   if(mode!=1&&mode!=2&&mode!=3)return;')
edit(p,'AVMediaType media=(mode==2)?AVMediaTypeVideo:AVMediaTypeAudio;','AVMediaType media=(mode==1)?AVMediaTypeAudio:AVMediaTypeVideo;')
# Preserve V20's explicitly authorized existing-camera path; the full CI reconstruction includes it.
old_reuse='''       if(!allowed){captureFail(1);return;}
       // The user explicitly selected camera; reuse a system-connected camera when present.
       AVCaptureDevice *existing=(mode==2)?AVCaptureDevice.systemPreferredCamera:nil;
       if(existing){atomic_store(&captureState,4);beginCamera(existing,generation);}else{presentContinuityPicker(mode,generation);}'''
old_simple='       if(!allowed){captureFail(1);return;}presentContinuityPicker(mode,generation);'
new_permission='''       if(!allowed){captureFail(1);return;}
       if(mode==3){[AVCaptureDevice requestAccessForMediaType:AVMediaTypeAudio completionHandler:^(BOOL micAllowed){
           dispatch_async(dispatch_get_main_queue(),^{if(generation!=atomic_load(&captureGeneration))return;if(!micAllowed){captureFail(1);return;}presentContinuityPicker(mode,generation);});
       }];}else{
         AVCaptureDevice *existing=(mode==2)?AVCaptureDevice.systemPreferredCamera:nil;
         if(existing){atomic_store(&captureState,4);beginCamera(existing,generation);}else{presentContinuityPicker(mode,generation);}
       }'''
native=(root/p).read_text(encoding='utf8')
if old_reuse in native:edit(p,old_reuse,new_permission)
else:edit(p,old_simple,new_permission)
p='src/ui/tv_navigation.rs'
edit(p,' fn daiki_capture_frame_copy(serial:u64,p:*mut u8,len:usize)->i32;',' fn daiki_capture_frame_copy(serial:u64,p:*mut u8,len:usize)->i32;\n fn daiki_capture_latest_frame(serial:*mut u64,w:u32,h:u32,p:*mut u8,len:usize)->i32;\n fn daiki_capture_mic_active()->i32;')
edit(p,'if unsafe{daiki_capture_frame_copy(seq,bgra.as_mut_ptr(),bgra.len())}!=0{','if unsafe{daiki_capture_latest_frame(&mut seq,w,h,bgra.as_mut_ptr(),bgra.len())}!=0{')
edit(p,'let visible=app.np_open && app.np_tab==super::NpTab::Lyrics;','let visible=app.np_open && matches!(app.np_tab,super::NpTab::Lyrics|super::NpTab::Art|super::NpTab::UpNext);')
# Keep original camera-only button and add an explicit combined choice.
edit(p,'5=>vec![if unsafe{daiki_capture_status()}==3{"Desconectar cámara".into()}else{"Conectar iPhone o iPad".into()},"Volver".into()],','5=>if unsafe{daiki_capture_status()}==3{vec!["Desconectar cámara".into(),"Volver".into()]}else{vec!["Conectar cámara".into(),"Conectar cámara y micrófono".into(),"Volver".into()]},')
# Preserve existing action 5,0, insert new action 5,1 safely only if not camera active; otherwise Back.
anchor='      (5,0)=>{let st=unsafe{daiki_capture_status()};app.np_tab=super::NpTab::Lyrics;app.np_open=true;set_overlay_menu(ctx,0);hide_controls(ctx);if st==3{unsafe{daiki_capture_stop();}}else{unsafe{daiki_capture_pick(2);}}},'
edit(p,anchor,anchor+'\n      (5,1)=>{if unsafe{daiki_capture_status()}==3{set_overlay_menu(ctx,0);}else{app.np_tab=super::NpTab::Lyrics;app.np_open=true;set_overlay_menu(ctx,0);hide_controls(ctx);unsafe{daiki_capture_pick(3);}}},')
edit(p,'(8,icon::MIC_VOCAL,true,unsafe{daiki_capture_status()}==2)','(8,icon::MIC_VOCAL,true,unsafe{daiki_capture_mic_active()}!=0)')
# Native menu choices queue actions after logic has already run. Wake immediately rather than waiting for another tap.
edit(p,'app.actions.push(Action::OpenNowPlaying(true));}\n}}','app.actions.push(Action::OpenNowPlaying(true));}\n}ctx.request_repaint();}')
edit('src/ui/mod.rs','        // Next frame\'s root starts from the pages\' mode.','''        // tvOS inputs may enqueue navigation after logic() has drained the queue.
        #[cfg(target_os="tvos")]
        if !self.actions.is_empty(){ctx.request_repaint();}
        // Next frame's root starts from the pages' mode.''')
# Playlist cache keyed by provider ID rather than title; use all previously synchronized metadata.
p='src/ui/google_tv.rs'
edit(p,' lists:Vec<List>, items:Vec<Item>, selected:Option<String>, status:String, configured:bool,',' lists:Vec<List>, items:Vec<Item>, selected:Option<String>, status:String, configured:bool,\n playlist_cache:std::collections::HashMap<String,Vec<Item>>, pending_playlist:Option<(String,String)>,')
edit(p,'Ok(a)=>{let tracks:Vec<Track>=a.iter().filter_map(track).collect();if !tracks.is_empty(){groups.push((list.title.clone(),tracks));','''Ok(a)=>{let tracks:Vec<Track>=a.iter().filter_map(track).collect();
       let items:Vec<Item>=tracks.iter().cloned().map(|track|Item{track}).collect();
       update(g,ctx,|s|{s.playlist_cache.insert(list.id.clone(),items.clone());if s.pending_playlist.as_ref().is_some_and(|(id,_)|id==&list.id){s.items=items;s.pending_playlist=None;}});
       if !tracks.is_empty(){groups.push((list.title.clone(),tracks));''')
edit(p,'s.status=format!("{} elementos, en el orden de la playlist.",items.len());s.items=items;','s.status=format!("{} elementos, en el orden de la playlist.",items.len());s.playlist_cache.insert(id.clone(),items.clone());s.items=items;s.pending_playlist=None;')
edit(p,' let mut job=None;let mut open_account=false;',''' let mut job=None;let mut open_account=false;let mut selection=None;
 if !s.busy{if let Some((id,title))=s.pending_playlist.take(){job=Some(Job::Items(id,title));}}''')
edit(p,'s.selected=None;s.items.clear();}\n  ui.label','s.selected=None;s.items.clear();s.pending_playlist=None;}\n  ui.label')
edit(p,'if resp.clicked()&&!s.busy{job=Some(Job::Items(l.id.clone(),l.title.clone()));}','if resp.clicked(){selection=Some((l.id.clone(),l.title.clone()));}')
edit(p,' let a=s.account.clone();drop(s);\n if open_account',''' if let Some((id,title))=selection{
   s.selected=Some(title.clone());s.items=s.playlist_cache.get(&id).cloned().unwrap_or_default();
   if !s.playlist_cache.contains_key(&id){if s.busy{s.pending_playlist=Some((id,title));}else{job=Some(Job::Items(id,title));}}
   ui.ctx().request_repaint();
 }
 if s.busy||s.pending_playlist.is_some(){ui.ctx().request_repaint_after(Duration::from_millis(120));}
 let a=s.account.clone();drop(s);
 if open_account''')
edit(p,'s.account=a;s.lists.clear();s.items.clear();s.personal.clear();','s.account=a;s.lists.clear();s.items.clear();s.playlist_cache.clear();s.pending_playlist=None;s.personal.clear();')
# Timeline: direct physical click differs from synthetic gesture. Keep geometry untouched.
p='src/ui/tv_navigation.rs'
edit(p,'pub(super) fn route_remote(app:&mut App,ctx:&egui::Context,raw:&mut egui::RawInput,_held_down:bool,remote_activity:bool){','pub(super) fn route_remote(app:&mut App,ctx:&egui::Context,raw:&mut egui::RawInput,_held_down:bool,remote_activity:bool,direct:bool){')
edit(p,'matches!(k,egui::Key::ArrowLeft|egui::Key::ArrowRight)&&!remote_activity','matches!(k,egui::Key::ArrowLeft|egui::Key::ArrowRight)&&direct')
edit(p,'if i==12{set_lyric_zone(ctx,LyricZone::Controls(7));}else{control_action(app,ctx,i);}','if i==12{set_lyric_zone(ctx,LyricZone::Controls(7));control_action(app,ctx,7);}else{control_action(app,ctx,i);}')
edit(p,'else if i==7 && matches!(key,egui::Key::ArrowLeft|egui::Key::ArrowRight){\n            timeline_arrow(app,ctx,raw,key,now);','else if (i==7||i==12&&direct) && matches!(key,egui::Key::ArrowLeft|egui::Key::ArrowRight){\n            set_lyric_zone(ctx,LyricZone::Controls(7));timeline_arrow(app,ctx,raw,key,now);')
edit(p,'else if app.playing(){app.toggle();}},','else{app.toggle();}},')
# Paused horizontal scrub begins from neutral/hidden playback, never from menus or lyric browsing.
edit(p,'if !app.np_open||app.playing()||lyric_zone(ctx)!=LyricZone::Controls(7){return false;}','''if !app.np_open||app.playing()||browsing(ctx)||overlay_menu(ctx)!=0||ctx.data(|d|d.get_temp::<bool>(menu_id()).unwrap_or(false)){return false;}
 if !matches!(lyric_zone(ctx),LyricZone::Controls(7)|LyricZone::Controls(12)|LyricZone::Lyrics){return false;}
 if raw.events.iter().any(|e|matches!(e,egui::Event::Key{key:egui::Key::ArrowLeft|egui::Key::ArrowRight,pressed:true,..})){return false;}''')
edit(p,'let mut anchor=ctx.data(|d|d.get_temp::<f32>(key));let mut handled=false;','let mut anchor=ctx.data(|d|d.get_temp::<egui::Pos2>(key));let mut handled=ctx.data(|d|d.get_temp::<bool>(key.with("active"))).unwrap_or(false);')
edit(p,'   handled=true;\n   match phase{\n    egui::TouchPhase::Start=>anchor=Some(pos.x),','   match phase{\n    egui::TouchPhase::Start=>{anchor=Some(*pos);handled=false;},')
edit(p,'if let Some(x)=anchor{let delta=pos.x-x;if delta.abs()>0.3{let p=scrub_pos(app).unwrap_or_else(||app.audio.status.position_smooth().as_secs_f32());preview_scrub(app,p+delta*total/600.,total);wake_controls(ctx,raw.time.unwrap_or_else(||control_time(ctx)));}}\n     anchor=if *phase==egui::TouchPhase::End{None}else{Some(pos.x)};','''if let Some(x)=anchor{let delta=pos.x-x.x;let dy=pos.y-x.y;
       if handled||(delta.abs()>5.&&delta.abs()>dy.abs()*1.4){
          handled=true;let p=scrub_pos(app).unwrap_or_else(||app.audio.status.position_smooth().as_secs_f32());
          preview_scrub(app,p+delta*total/600.,total);set_lyric_zone(ctx,LyricZone::Controls(7));wake_controls(ctx,raw.time.unwrap_or_else(||control_time(ctx)));
          anchor=Some(*pos);
       }
     }
     if *phase==egui::TouchPhase::End{anchor=None;}''')
edit(p,'ctx.data_mut(|d|{if let Some(x)=anchor{d.insert_temp(key,x);}else{d.remove::<f32>(key);}});','ctx.data_mut(|d|{if let Some(x)=anchor{d.insert_temp(key,x);d.insert_temp(key.with("active"),handled);}else{d.remove::<egui::Pos2>(key);d.remove::<bool>(key.with("active"));}});')
# Maintain overlay while a paused preview is active. Direct taps remain exactly 10 seconds via prior timeline_delta.
edit(p,'let visible=controls_visible(ctx,now);','let visible=controls_visible(ctx,now)||scrub_pos(app).is_some();')
edit(p,'let controls=super::tv_navigation::controls_visible(&ctx,now);','let controls=super::tv_navigation::controls_visible(&ctx,now);') if False else None
edit('src/ui/mod.rs','tv_navigation::route_remote(self,ctx,raw,held_down,remote_activity);','tv_navigation::route_remote(self,ctx,raw,held_down,remote_activity,direct);')
edit('src/ui/mod.rs','if scrubbed{raw.events.retain(|e|!matches!(e,egui::Event::Touch{..}));}','if scrubbed{raw.events.retain(|e|!matches!(e,egui::Event::Touch{..}));ctx.data_mut(|d|{d.remove::<egui::Pos2>(anchor);d.remove::<bool>(consumed_id);});}')
print("V25 camera frames, explicit combined device, queued navigation repaint, cache, and timeline input patched")

# V25 continuous scanning: one pause, one final seek; no torrent of audio reloads.
p='src/ui/tv_navigation.rs'
edit(p,'fn cancel_scrub(){if let Ok(mut s)=scrub_state().lock(){*s=None;}}','''#[derive(Clone)]struct Scan{track:String,dir:i32,speed:u8,last:f64}
static SCAN:std::sync::OnceLock<std::sync::Mutex<Option<Scan>>>=std::sync::OnceLock::new();
fn scan_state()->&'static std::sync::Mutex<Option<Scan>>{SCAN.get_or_init(||std::sync::Mutex::new(None))}
fn cancel_scan(){if let Ok(mut s)=scan_state().lock(){*s=None;}}
fn cancel_scrub(){cancel_scan();if let Ok(mut s)=scrub_state().lock(){*s=None;}}
pub(super) fn preview_pending(app:&App)->bool{scrub_pos(app).is_some()}
pub(super) fn scan_tick(app:&App,ctx:&egui::Context,now:f64){
 let Some(track)=app.current().map(|t|t.id.clone())else{cancel_scrub();return};
 let Some(mut scan)=scan_state().lock().ok().and_then(|s|s.clone())else{return};
 if !app.np_open||scan.track!=track{cancel_scrub();return;}
 let total=app.audio.status.duration().map_or(0.,|d|d.as_secs_f32());
 let base=scrub_pos(app).unwrap_or_else(||app.audio.status.position_smooth().as_secs_f32());
 let next=crate::tvos_layout::scan_position(base,scan.dir,scan.speed,now-scan.last,total);
 scan.last=now;
 preview_scrub(app,next,total);
 if let Ok(mut s)=scan_state().lock(){*s=Some(scan);}
 wake_controls(ctx,now);ctx.request_repaint_after(std::time::Duration::from_millis(50));
}''')
edit(p,'pub(super) fn take_scrub(app:&App)->Option<f32>{let id=app.current()?.id.clone();','pub(super) fn take_scrub(app:&App)->Option<f32>{cancel_scan();let id=app.current()?.id.clone();')
edit(p,''' let id=overlay_id().with("seek-repeat");
 let prior=ctx.data(|d|d.get_temp::<SeekRepeat>(id)).filter(|r|r.direction==dir&&now-r.last<0.8);
 let start=prior.map_or(now,|r|r.started);
 let step=crate::tvos_layout::timeline_delta(repeat,now-start,prior.map_or(0.15,|r|now-r.last));
 let base=if app.playing(){prior.map_or(pos,|r|r.target)}else{scrub_pos(app).unwrap_or(pos)};
 let target=(base+dir as f32*step).clamp(0.,total);
 ctx.data_mut(|d|d.insert_temp(id,SeekRepeat{direction:dir,started:start,last:now,target}));
 if app.playing(){app.actions.push(Action::Seek(target));}else{preview_scrub(app,target,total);}
 ctx.request_repaint();''',''' let id=overlay_id().with("seek-repeat");
 let prior=ctx.data(|d|d.get_temp::<SeekRepeat>(id)).filter(|r|r.direction==dir&&now-r.last<0.8);
 let Some(track)=app.current().map(|t|t.id.clone())else{return};
 let active=scan_state().lock().ok().and_then(|s|s.clone()).filter(|s|s.track==track);
 if let Some(mut scan)=active{
   if scan.dir!=dir{scan.dir=dir;scan.speed=2;}else if !repeat{scan.speed=crate::tvos_layout::next_scan_speed(scan.speed);}
   scan.last=now;if let Ok(mut s)=scan_state().lock(){*s=Some(scan);}
 }else if repeat && app.playing(){
   // Holding a direction enters persistent 2x scanning. Further taps cycle speeds.
   app.set_playing(false);preview_scrub(app,prior.map_or(pos,|r|r.target),total);
   if let Ok(mut s)=scan_state().lock(){*s=Some(Scan{track,dir,speed:2,last:now});}
 }else{
   let step=crate::tvos_layout::timeline_delta(repeat,0.,prior.map_or(0.15,|r|now-r.last));
   let base=if app.playing(){prior.map_or(pos,|r|r.target)}else{scrub_pos(app).unwrap_or(pos)};
   let target=(base+dir as f32*step).clamp(0.,total);
   ctx.data_mut(|d|d.insert_temp(id,SeekRepeat{direction:dir,started:now,last:now,target}));
   if app.playing(){app.actions.push(Action::Seek(target));}else{preview_scrub(app,target,total);}
 }
 ctx.request_repaint();''')
# Scanning speed displayed in existing timeline text, layout/geometry unchanged.
edit(p,'let preview=scrub_pos(app);let shown=preview.unwrap_or(heard);','let preview=scrub_pos(app);let shown=preview.unwrap_or(heard);')
edit(p,'    let time=|v:f32|format!("{}:{:02}",v.max(0.) as u32/60,v.max(0.) as u32%60);','''    let time=|v:f32|format!("{}:{:02}",v.max(0.) as u32/60,v.max(0.) as u32%60);
    if let Some(s)=scan_state().lock().ok().and_then(|s|s.clone()){ui.painter().text(pos2(marker,bar.top()-8.),Align2::CENTER_BOTTOM,format!("{} {}×",if s.dir<0{"◀"}else{"▶"},s.speed),theme::semibold(15.),Color32::WHITE);}''')
# Paused scrub touch cancels persistent shuttle and holds preview; ignore synthetic swipe duplication.
edit(p,'handled=true;let p=scrub_pos(app).unwrap_or_else','handled=true;cancel_scan();let p=scrub_pos(app).unwrap_or_else')
# If paused with a preview, overlay should remain visible; app-specific test does not alter geometry.
edit('src/ui/nowplaying.rs','let controls=super::tv_navigation::controls_visible(&ctx,now);','let controls=super::tv_navigation::controls_visible(&ctx,now)||super::tv_navigation::preview_pending(app);')
# Integrate tick and ensure remote Play routes via app while preview is active.
p='src/ui/mod.rs'
edit(p,'        hotkeys::poll(self, ctx, frame);','        hotkeys::poll(self, ctx, frame);\n        #[cfg(target_os="tvos")]\n        tv_navigation::scan_tick(self,ctx,now);')
edit(p,'        if let Some(m) = &mut self.media {\n            // Play and pause from the OS skip the frame while they\'d do what `toggle` does.\n            m.set_direct(self.queue.index.is_some() && self.resume_at.is_none() && !self.jam.guest());','''        #[cfg(target_os="tvos")]
        let timeline_preview=tv_navigation::preview_pending(self);
        #[cfg(not(target_os="tvos"))]
        let timeline_preview=false;
        if let Some(m) = &mut self.media {
            // A paused preview must be confirmed by the app, not by the direct media shortcut.
            m.set_direct(self.queue.index.is_some() && self.resume_at.is_none() && !self.jam.guest() && !timeline_preview);''')
edit('src/ui/playback.rs','        } else if on {\n            if self.resume_at.is_some() {','''        } else if on {
            #[cfg(target_os="tvos")]
            if let Some(at)=super::tv_navigation::take_scrub(self){self.seek_to(Duration::from_secs_f32(at));}
            if self.resume_at.is_some() {''')
# End-of-hold uses play/pause to confirm, Back discards preview. No protected audio required for these tests.
f=root/'src/tvos_layout.rs';s=f.read_text(encoding='utf-8');s+='''
pub fn next_scan_speed(speed:u8)->u8{match speed{2=>3,3=>4,_=>2}}
pub fn scan_position(start:f32,dir:i32,speed:u8,dt:f64,total:f32)->f32{
 (start+dir.signum() as f32*speed.clamp(2,4) as f32*dt.clamp(0.,0.5) as f32).clamp(0.,total.max(0.))
}
#[cfg(test)]mod tv25_seek_tests{
 use super::*;
 #[test]fn direct_skip_ten(){assert_eq!(timeline_delta(false,0.,0.),10.);}
 #[test]fn cycle_scan(){assert_eq!((next_scan_speed(2),next_scan_speed(3),next_scan_speed(4)),(3,4,2));}
 #[test]fn clamp_both_directions(){assert_eq!(scan_position(1.,-1,4,0.5,150.),0.);assert_eq!(scan_position(149.,1,4,0.5,150.),150.);}
 #[test]fn progress_without_remote_repeats(){assert_eq!(scan_position(20.,1,2,0.25,150.),20.5);assert_eq!(scan_position(20.,-1,3,0.5,150.),18.5);}
}
''';f.write_text(s,encoding='utf-8',newline='\n')
# Protect against synchronous camera failure before combined mic tries activation.
edit('tvos/native-media.m','if(selectedCaptureMode==3&&audio)beginMic(audio,generation);','if(generation==atomic_load(&captureGeneration)&&selectedCaptureMode==3&&audio)beginMic(audio,generation);')
print("V25 continuous preview and native press/hold/tap rules added")
# Final small correctness fixes for local candidate/CI.
p='src/ui/tv_navigation.rs'
edit(p,'''     }else{set_lyric_zone(ctx,LyricZone::Controls(12));if let Some(k)=key{consume(raw,k);}}
     return;''','''     }else{set_lyric_zone(ctx,LyricZone::Controls(12));if let Some(k)=key{if k==egui::Key::Enter{control_action(app,ctx,7);}consume(raw,k);}}
     return;''')
# A menu's active mic icon reflects the separate combined microphone state.
# Use current media control intent even with active camera; disconnect combined at the explicit camera button.
edit(p,'4=>vec![if unsafe{daiki_capture_status()}==2{"Desconectar micrófono".into()}','4=>vec![if unsafe{daiki_capture_mic_active()}!=0{"Desconectar micrófono".into()}')
edit(p,'if st==2{unsafe{daiki_capture_stop();}}else{unsafe{daiki_capture_pick(1);}}','if st==2||unsafe{daiki_capture_mic_active()}!=0{unsafe{daiki_capture_stop();}}else{unsafe{daiki_capture_pick(1);}}')
# Free repeated navigation state when the user cancels from Back.
edit(p,'if scrub_pos(app).is_some(){cancel_scrub();ctx.request_repaint();consume(raw,key);return;}','if scrub_pos(app).is_some(){cancel_scrub();hide_controls(ctx);reset_lyrics(ctx);ctx.request_repaint();consume(raw,key);return;}')
# No timer polling after a playlist actually completed; metadata cached only in memory.
# Version both main app and matching Top Shelf plist produced by prior patches.
import plistlib
for f in (root/'tvos').rglob('*.plist'):
 try:d=plistlib.loads(f.read_bytes())
 except Exception:continue
 if d.get('CFBundleIdentifier') in ('app.daiki.aeri.tv','app.daiki.aeri.tv.topshelf') or d.get('CFBundleVersion')=='24':
  d['CFBundleVersion']='25';f.write_bytes(plistlib.dumps(d))
print("V25 final version and consented native controls prepared")
