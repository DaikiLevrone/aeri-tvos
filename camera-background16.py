from pathlib import Path
import sys
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
def edit(p,a,b):
 f=root/p;s=f.read_text(encoding='utf-8');assert s.count(a)==1,(p,a[:80],s.count(a));f.write_text(s.replace(a,b,1),encoding='utf-8',newline='\n')
p='tvos/native-media.m'
edit(p,'#import <AVKit/AVKit.h>','#import <AVKit/AVKit.h>\n#import <CoreVideo/CoreVideo.h>\n#import <CoreMedia/CoreMedia.h>')
edit(p,'static UIView *cameraView;',r'''static AVCaptureVideoDataOutput *cameraOutput;
static NSData *cameraFrame;
static unsigned cameraWidth,cameraHeight;
static uint64_t cameraSerial;
static unsigned cameraFrameGeneration;
@interface DaikiFrameSink : NSObject<AVCaptureVideoDataOutputSampleBufferDelegate>
@end
static DaikiFrameSink *cameraSink;
@implementation DaikiFrameSink
-(void)captureOutput:(AVCaptureOutput *)output didOutputSampleBuffer:(CMSampleBufferRef)sample fromConnection:(AVCaptureConnection *)connection{
 if(atomic_load(&captureState)!=3 || output!=cameraOutput)return;
 unsigned generation=atomic_load(&captureGeneration);
 CVPixelBufferRef pix=CMSampleBufferGetImageBuffer(sample);
 if(!pix||CVPixelBufferGetPixelFormatType(pix)!=kCVPixelFormatType_32BGRA)return;
 size_t w=CVPixelBufferGetWidth(pix),h=CVPixelBufferGetHeight(pix);
 if(w<16||h<16||w>1920||h>1080)return;
 if(CVPixelBufferLockBaseAddress(pix,kCVPixelBufferLock_ReadOnly)!=kCVReturnSuccess)return;
 const uint8_t *src=CVPixelBufferGetBaseAddress(pix);size_t stride=CVPixelBufferGetBytesPerRow(pix);
 if(src&&stride>=w*4){
   NSMutableData *frame=[NSMutableData dataWithLength:w*h*4];
   uint8_t *dst=frame.mutableBytes;
   for(size_t y=0;y<h;y++)memcpy(dst+y*w*4,src+y*stride,w*4);
   @synchronized([DaikiFrameSink class]){
     if(atomic_load(&captureState)==3 && generation==atomic_load(&captureGeneration)){
       cameraFrame=frame;cameraWidth=(unsigned)w;cameraHeight=(unsigned)h;cameraFrameGeneration=generation;cameraSerial++;
     }
   }
 }
 CVPixelBufferUnlockBaseAddress(pix,kCVPixelBufferLock_ReadOnly);
}
@end
int daiki_capture_frame_info(unsigned *w,unsigned *h,uint64_t *serial){
 @synchronized([DaikiFrameSink class]){
  if(atomic_load(&captureState)!=3||!cameraFrame||cameraFrameGeneration!=atomic_load(&captureGeneration))return 0;
  *w=cameraWidth;*h=cameraHeight;*serial=cameraSerial;return 1;
 }
}
int daiki_capture_frame_copy(uint64_t serial,uint8_t *dest,size_t cap){
 @synchronized([DaikiFrameSink class]){
  if(atomic_load(&captureState)!=3||!cameraFrame||cameraFrameGeneration!=atomic_load(&captureGeneration)||cameraSerial!=serial||cameraFrame.length!=cap)return 0;
  memcpy(dest,cameraFrame.bytes,cap);return 1;
 }
}''')
edit(p,'    [cameraView removeFromSuperview];cameraView=nil;\n    AVCaptureSession *session=cameraSession;cameraSession=nil;',r'''    @synchronized([DaikiFrameSink class]){cameraFrame=nil;cameraWidth=0;cameraHeight=0;cameraSerial++;}
    [cameraOutput setSampleBufferDelegate:nil queue:NULL];cameraOutput=nil;cameraSink=nil;
    AVCaptureSession *session=cameraSession;cameraSession=nil;''')
edit(p,r'''        [session addInput:input];cameraSession=session;
        CGRect b=controller.view.bounds;CGFloat width=b.size.width*0.35,height=width*0.75;
        cameraView=[[UIView alloc] initWithFrame:CGRectMake(b.size.width*0.065,b.size.height*0.19,width,height)];
        cameraView.userInteractionEnabled=NO;cameraView.layer.cornerRadius=20;cameraView.layer.masksToBounds=YES;
        AVCaptureVideoPreviewLayer *layer=[AVCaptureVideoPreviewLayer layerWithSession:session];layer.frame=cameraView.bounds;layer.videoGravity=AVLayerVideoGravityResizeAspectFill;
        [cameraView.layer addSublayer:layer];[controller.view addSubview:cameraView];
        atomic_store(&captureState,3);
        dispatch_async(captureQueue,^{if(generation==atomic_load(&captureGeneration))[session startRunning];});''',r'''        [session addInput:input];
        AVCaptureVideoDataOutput *output=[AVCaptureVideoDataOutput new];
        output.alwaysDiscardsLateVideoFrames=YES;
        output.videoSettings=@{(id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_32BGRA)};
        if(![session canAddOutput:output]){captureStopMain(-1);return;}
        [session addOutput:output]; cameraSession=session;cameraOutput=output;
        cameraSink=[DaikiFrameSink new];[output setSampleBufferDelegate:cameraSink queue:captureQueue];
        dispatch_async(captureQueue,^{
            if(generation!=atomic_load(&captureGeneration))return;
            [session startRunning];
            if(generation!=atomic_load(&captureGeneration)){[session stopRunning];return;}
            if(session.isRunning)atomic_store(&captureState,3);else dispatch_async(dispatch_get_main_queue(),^{captureStopMain(-1);});
        });''')
edit(p,'if(!visible&&(st==2||st==3))','if(!visible&&(st==2||st==3||st==4))')
edit('build.rs','["Foundation","AVFoundation","MediaPlayer","UIKit","AVKit"]','["Foundation","AVFoundation","MediaPlayer","UIKit","AVKit","CoreVideo","CoreMedia"]')
p='src/ui/tv_navigation.rs'
edit(p,' fn daiki_capture_pick(mode:i32);fn daiki_capture_stop();fn daiki_capture_status()->i32;fn daiki_capture_visible(visible:i32);',' fn daiki_capture_pick(mode:i32);fn daiki_capture_stop();fn daiki_capture_status()->i32;fn daiki_capture_visible(visible:i32);\n fn daiki_capture_frame_info(w:*mut u32,h:*mut u32,serial:*mut u64)->i32;\n fn daiki_capture_frame_copy(serial:u64,p:*mut u8,len:usize)->i32;')
# A new frame is copied only when the sequence changes; the sole GPU texture is reused.
f=root/p;s=f.read_text(encoding='utf-8');s+=r'''
pub(super) fn paint_camera_background(ui:&Ui,area:Rect)->bool{
 let id=Id::new("daiki-continuity-background");
 if unsafe{daiki_capture_status()}!=3{ui.ctx().data_mut(|d|{d.remove::<egui::TextureHandle>(id);d.remove::<u64>(id.with("seq"));d.remove::<Vec2>(id.with("dimensions"));});return false;}
 let(mut w,mut h,mut seq)=(0u32,0u32,0u64);
 if unsafe{daiki_capture_frame_info(&mut w,&mut h,&mut seq)}==0{return false;}
 let mut tex=ui.ctx().data(|d|d.get_temp::<egui::TextureHandle>(id));
 let old=ui.ctx().data(|d|d.get_temp::<u64>(id.with("seq"))).unwrap_or(0);
 if w>0 && h>0 && w<=1920 && h<=1080 && seq!=old{
  let mut bgra=vec![0u8;(w as usize)*(h as usize)*4];
  if unsafe{daiki_capture_frame_copy(seq,bgra.as_mut_ptr(),bgra.len())}!=0{
   for p in bgra.chunks_exact_mut(4){p.swap(0,2);p[3]=255;}
   let image=egui::ColorImage::from_rgba_unmultiplied([w as usize,h as usize],&bgra);
   if let Some(t)=tex.as_mut(){t.set(image,egui::TextureOptions::LINEAR);}else{tex=Some(ui.ctx().load_texture("local-camera-frame",image,egui::TextureOptions::LINEAR));}
   if let Some(t)=tex.as_ref(){ui.ctx().data_mut(|d|{d.insert_temp(id,t.clone());d.insert_temp(id.with("seq"),seq);d.insert_temp(id.with("dimensions"),vec2(w as f32,h as f32));});}
  }
 }
 if let Some(t)=tex{
   let d=ui.ctx().data(|d|d.get_temp::<Vec2>(id.with("dimensions"))).unwrap_or(vec2(w as f32,h as f32));
   let aspect=(area.width()/area.height().max(1.))/(d.x/d.y.max(1.));
   let uv=if aspect>1.0{Rect::from_center_size(pos2(0.5,0.5),vec2(1.,1./aspect))}else{Rect::from_center_size(pos2(0.5,0.5),vec2(aspect,1.))};
   ui.painter().image(t.id(),area,uv,Color32::WHITE);
   ui.painter().rect_filled(area,0.,Color32::from_black_alpha(92));
   ui.ctx().request_repaint_after(std::time::Duration::from_millis(33));return true
 }
 false
}
''';f.write_text(s,encoding='utf-8',newline='\n')
edit('src/ui/nowplaying.rs','    let ctx=ui.ctx().clone();\n    let controls=super::tv_navigation::controls_visible(&ctx,now);','    let ctx=ui.ctx().clone();\n    let camera=super::tv_navigation::paint_camera_background(ui,ui.max_rect());\n    let controls=super::tv_navigation::controls_visible(&ctx,now);')
# Camera is the actual background while the lyrics, cover and controls remain foreground.
edit('src/ui/nowplaying.rs','    if !controls && alpha<=0.01 {super::tv_navigation::background_mark(ui,area);}','    if !controls && alpha<=0.01 && !camera {super::tv_navigation::background_mark(ui,area);}')
print('Native camera video frames rendered as background; no recording or upload')
