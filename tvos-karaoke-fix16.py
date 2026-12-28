from pathlib import Path
import sys,plistlib
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
def edit(p,a,b):
 f=root/p;s=f.read_text(encoding='utf-8');n=s.count(a);assert n==1,(p,a[:90],n);f.write_text(s.replace(a,b,1),encoding='utf-8',newline='\n')
# Original Aeri model & FFT/overlap pipeline; tvOS executes inference on its existing
# feeder/worker thread rather than spawning a child executable forbidden by tvOS.
p='src/sing/install.rs'
a='#[cfg(not(any(all(windows, any(target_arch = "x86_64", target_arch = "aarch64")), all(target_os = "linux", any(target_arch = "x86_64", target_arch = "aarch64")), all(target_os = "macos", target_arch = "aarch64"))))]'
edit(p,a,'''#[cfg(target_os = "tvos")]
pub const RUNTIME: Option<Runtime> = Some(Runtime {dir:"onnxruntime.framework",assets: &[]});
'''+a.replace('any(all(windows','any(target_os = "tvos", all(windows',1))
edit(p,'#[cfg(not(any(windows, target_os = "macos")))]\npub const RUNTIME_LIB: &str = "libonnxruntime.so";', '''#[cfg(target_os = "tvos")]
pub const RUNTIME_LIB: &str = "onnxruntime";
#[cfg(not(any(windows, target_os = "macos", target_os = "tvos")))]
pub const RUNTIME_LIB: &str = "libonnxruntime.so";''')
edit(p,'pub fn runtime_dir(dir: &Path) -> PathBuf {\n    dir.join(RUNTIME.as_ref().map_or("onnxruntime", |r| r.dir))\n}', '''pub fn runtime_dir(dir: &Path) -> PathBuf {
    #[cfg(target_os="tvos")]
    { return std::env::current_exe().ok().and_then(|p|p.parent().map(|x|x.join("Frameworks").join("onnxruntime.framework"))).unwrap_or_else(||dir.join("missing-signed-runtime")); }
    #[cfg(not(target_os="tvos"))]
    { dir.join(RUNTIME.as_ref().map_or("onnxruntime", |r| r.dir)) }
}''')
edit('src/sing/mod.rs','    install::RUNTIME.is_some()','    install::RUNTIME.is_some() && (!cfg!(target_os="tvos") || install::runtime_dir(&dir()).join(install::RUNTIME_LIB).is_file())')
edit('src/sing/client.rs','} else if cfg!(target_os = "macos") {','} else if cfg!(any(target_os = "macos",target_os="tvos")) {')
a='pub fn spawn_child(ep: Ep, m: &super::Model, killer: &Mutex<Option<Arc<Mutex<Child>>>>) -> anyhow::Result<Box<dyn Conn>> {'
edit('src/sing/client.rs',a,'''#[cfg(target_os="tvos")]
'''+a+'''
    let dir=super::dir();
    *killer.lock().unwrap()=None;
    let m=super::model(m.id).ok_or_else(||anyhow::anyhow!("Unknown Sing model"))?;
    super::worker::connect_tv(&super::install::runtime_dir(&dir),&super::install::model_path(&dir,m),m,ep,threads())
}
#[cfg(not(target_os="tvos"))]
'''+a)
p='src/sing/worker.rs'
edit(p,'struct Mdx {','''#[cfg(target_os="tvos")]
struct TvConn {mdx:Mdx}
#[cfg(target_os="tvos")]
impl super::client::Conn for TvConn {
 fn separate(&mut self,rate:u32,l:&[f32],r:&[f32])->anyhow::Result<(Vec<f32>,Vec<f32>)>{separate(&mut self.mdx,rate,l,r)}
}
#[cfg(target_os="tvos")]
pub(super) fn connect_tv(runtime:&Path,model:&Path,m:&'static Model,ep:Ep,threads:usize)->anyhow::Result<Box<dyn super::client::Conn>>{
    anyhow::ensure!(runtime.join(super::install::RUNTIME_LIB).is_file(),"Signed tvOS runtime missing");
    Ok(Box::new(TvConn{mdx:Mdx::load(runtime,model,m,ep,threads)?}))
}
struct Mdx {''')
edit(p,'let env = ort::init_from(&lib).map_err(|e| anyhow!("load {}: {e}", lib.display()))?.with_name("ytm-rs-sing").build().map_err(|e| anyhow!("{e}"))?;', '''#[cfg(not(target_os="tvos"))]
        let env = ort::init_from(&lib).map_err(|e| anyhow!("load {}: {e}", lib.display()))?.with_name("ytm-rs-sing").build().map_err(|e| anyhow!("{e}"))?;
        #[cfg(target_os="tvos")]
        let env={
            static ENV:std::sync::Mutex<Option<ort::environment::Environment>>=std::sync::Mutex::new(None);
            let mut slot=ENV.lock().unwrap_or_else(|p|p.into_inner());
            if let Some(e)=slot.as_ref(){e.clone()}else{
                let e=ort::init_from(&lib).map_err(|e| anyhow!("load {}: {e}",lib.display()))?.with_name("daiki-sing-tv").build().map_err(|e|anyhow!("{e}"))?;
                *slot=Some(e.clone());e
            }
        };''')
edit(p,'#[cfg(target_os = "macos")]\n            Ep::CoreMl','#[cfg(any(target_os = "macos",target_os="tvos"))]\n            Ep::CoreMl')
edit('Cargo.toml','[target.\'cfg(target_os = "tvos")\'.dependencies]','[target.\'cfg(target_os = "tvos")\'.dependencies]\nort = { version = "=2.0.0-rc.15", default-features = false, features = ["coreml"] }')
# Only a compiled, signed device framework is included. No executable download on TV.
edit('tvos/build-ipa.sh','cp tvos/daiki-music.png "$app/daiki-music.png"','''cp tvos/daiki-music.png "$app/daiki-music.png"
test -s ../ort-tvos-runtime/onnxruntime.framework/onnxruntime
mkdir -p "$app/Frameworks"
cp -R ../ort-tvos-runtime/onnxruntime.framework "$app/Frameworks/"
cp ../ort-tvos-runtime/ONNXRuntime-LICENSE ../ort-tvos-runtime/ONNXRuntime-ThirdPartyNotices.txt "$app/"''')
# Apple system picker and native input. Never request permission or start capture without a user choice.
p='tvos/native-media.m'
edit(p,'#import <UIKit/UIKit.h>','#import <UIKit/UIKit.h>\n#import <AVKit/AVKit.h>\n#import <stdatomic.h>\nint daiki_capture_mic_active(void);')
edit(p,'if (playing && (![AVAudioSession.sharedInstance.category isEqualToString:AVAudioSessionCategoryPlayback] || !audioActive)) {','if (playing && !daiki_capture_mic_active() && (![AVAudioSession.sharedInstance.category isEqualToString:AVAudioSessionCategoryPlayback] || !audioActive)) {')
f=root/p;s=f.read_text(encoding='utf-8');s+=r'''
// Continuity Camera / Microphone. User-initiated, preview/monitor locally, no recording or upload.
static atomic_int captureState; // 0 off, 1 picker, 2 mic, 3 camera, 4 preparing, -1 unavailable
static atomic_uint captureGeneration;
static AVAudioEngine *micEngine;
static AVAudioMixerNode *inputMixer;
static AVCaptureSession *cameraSession;
static UIView *cameraView;
static NSString *micUID;
static dispatch_queue_t captureQueue;
static id captureResignObserver, captureRouteObserver, captureDisconnectObserver;
static int selectedCaptureMode;
int daiki_capture_status(void){return atomic_load(&captureState);}
int daiki_capture_mic_active(void){return atomic_load(&captureState)==2;}
static void captureStopMain(int state){
    atomic_fetch_add(&captureGeneration,1);
    int old=atomic_exchange(&captureState,state);
    if(micEngine){[micEngine stop];[micEngine reset];micEngine=nil;inputMixer=nil;}
    micUID=nil;
    if(old==2||[AVAudioSession.sharedInstance.category isEqualToString:AVAudioSessionCategoryPlayAndRecord]){
        [AVAudioSession.sharedInstance setPreferredInput:nil error:NULL];
        [AVAudioSession.sharedInstance setCategory:AVAudioSessionCategoryPlayback error:NULL];
        [AVAudioSession.sharedInstance setActive:YES error:NULL];
    }
    [cameraView removeFromSuperview];cameraView=nil;
    AVCaptureSession *session=cameraSession;cameraSession=nil;
    if(session)dispatch_async(captureQueue,^{[session stopRunning];});
}
void daiki_capture_stop(void){dispatch_async(dispatch_get_main_queue(),^{captureStopMain(0);});}
static void captureObserve(void){
    if(captureResignObserver)return;
    captureQueue=dispatch_queue_create("app.daiki.continuity.capture",DISPATCH_QUEUE_SERIAL);
    NSNotificationCenter *n=NSNotificationCenter.defaultCenter;
    captureResignObserver=[n addObserverForName:UIApplicationDidEnterBackgroundNotification object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note){
        int st=atomic_load(&captureState);if(st==2||st==3||st==4)captureStopMain(0);
    }];
    captureRouteObserver=[n addObserverForName:AVAudioSessionRouteChangeNotification object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note){
        if(atomic_load(&captureState)!=2||!micUID)return;
        BOOL valid=NO;for(AVAudioSessionPortDescription *port in AVAudioSession.sharedInstance.currentRoute.inputs)if([port.UID isEqualToString:micUID]){valid=YES;break;}
        if(!valid)captureStopMain(0);
    }];
    captureDisconnectObserver=[n addObserverForName:AVCaptureDeviceWasDisconnectedNotification object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note){
        if(atomic_load(&captureState)==3)captureStopMain(0);
    }];
}
static void beginCamera(AVCaptureDevice *device,unsigned generation){
    if(!device){captureStopMain(-1);return;}
    [AVCaptureDevice requestAccessForMediaType:AVMediaTypeVideo completionHandler:^(BOOL allowed){
      dispatch_async(dispatch_get_main_queue(),^{
        if(generation!=atomic_load(&captureGeneration))return;
        if(!allowed){captureStopMain(-1);return;}
        UIViewController *controller=daiki_root_controller();if(!controller){captureStopMain(-1);return;}
        while(controller.presentingViewController) controller=controller.presentingViewController;
        NSError *error=nil;AVCaptureDeviceInput *input=[AVCaptureDeviceInput deviceInputWithDevice:device error:&error];
        if(!input){captureStopMain(-1);return;}
        AVCaptureSession *session=[AVCaptureSession new];
        if([session canSetSessionPreset:AVCaptureSessionPresetMedium])session.sessionPreset=AVCaptureSessionPresetMedium;
        if(![session canAddInput:input]){captureStopMain(-1);return;}
        [session addInput:input];cameraSession=session;
        CGRect b=controller.view.bounds;CGFloat width=b.size.width*0.35,height=width*0.75;
        cameraView=[[UIView alloc] initWithFrame:CGRectMake(b.size.width*0.065,b.size.height*0.19,width,height)];
        cameraView.userInteractionEnabled=NO;cameraView.layer.cornerRadius=20;cameraView.layer.masksToBounds=YES;
        AVCaptureVideoPreviewLayer *layer=[AVCaptureVideoPreviewLayer layerWithSession:session];layer.frame=cameraView.bounds;layer.videoGravity=AVLayerVideoGravityResizeAspectFill;
        [cameraView.layer addSublayer:layer];[controller.view addSubview:cameraView];
        atomic_store(&captureState,3);
        dispatch_async(captureQueue,^{if(generation==atomic_load(&captureGeneration))[session startRunning];});
      });
    }];
}
static void beginMic(AVAudioSessionPortDescription *port,unsigned generation){
    if(!port){captureStopMain(-1);return;}
    [AVCaptureDevice requestAccessForMediaType:AVMediaTypeAudio completionHandler:^(BOOL allowed){
      dispatch_async(dispatch_get_main_queue(),^{
        if(generation!=atomic_load(&captureGeneration))return;
        if(!allowed){captureStopMain(-1);return;}
        AVAudioSession *session=AVAudioSession.sharedInstance;NSError *error=nil;
        if(![session setCategory:AVAudioSessionCategoryPlayAndRecord mode:AVAudioSessionModeVoiceChat options:0 error:&error]||![session setActive:YES error:&error]||![session setPreferredInput:port error:&error]){captureStopMain(-1);return;}
        micUID=port.UID;micEngine=[AVAudioEngine new];AVAudioInputNode *input=micEngine.inputNode;
        // Echo cancellation requested. Do not amplify at all if the supported route rejects it.
        if(![input setVoiceProcessingEnabled:YES error:&error]){captureStopMain(-1);return;}
        AVAudioFormat *format=[input outputFormatForBus:0];
        if(format.sampleRate<=0||format.channelCount==0){captureStopMain(-1);return;}
        inputMixer=[AVAudioMixerNode new];[micEngine attachNode:inputMixer];
        [micEngine connect:input to:inputMixer format:format];[micEngine connect:inputMixer to:micEngine.mainMixerNode format:nil];
        inputMixer.outputVolume=0.12f;
        [micEngine prepare];if(![micEngine startAndReturnError:&error]){captureStopMain(-1);return;}
        atomic_store(&captureState,2);
      });
    }];
}
@interface DaikiContinuityDelegate : NSObject<AVContinuityDevicePickerViewControllerDelegate>
@end
@implementation DaikiContinuityDelegate
-(void)continuityDevicePickerDidCancel:(AVContinuityDevicePickerViewController *)picker{ if(atomic_load(&captureState)==1)captureStopMain(0); }
-(void)continuityDevicePicker:(AVContinuityDevicePickerViewController *)picker didConnectDevice:(AVContinuityDevice *)device{
    if(atomic_load(&captureState)!=1)return;
    atomic_store(&captureState,4);unsigned generation=atomic_load(&captureGeneration);
    if(selectedCaptureMode==1)beginMic(device.audioSessionInputs.firstObject,generation);
    else if(selectedCaptureMode==2)beginCamera(device.videoDevices.firstObject,generation);
    else captureStopMain(-1);
}
@end
static DaikiContinuityDelegate *continuityDelegate;
void daiki_capture_pick(int mode){
    dispatch_async(dispatch_get_main_queue(),^{
      if(mode!=1&&mode!=2)return;
      captureStopMain(0);
      if(!AVContinuityDevicePickerViewController.supported){atomic_store(&captureState,-1);return;}
      UIViewController *c=daiki_root_controller();if(!c){atomic_store(&captureState,-1);return;}
      captureObserve();selectedCaptureMode=mode;atomic_store(&captureState,1);
      continuityDelegate=[DaikiContinuityDelegate new];
      AVContinuityDevicePickerViewController *picker=[AVContinuityDevicePickerViewController new];picker.delegate=continuityDelegate;
      [c presentViewController:picker animated:YES completion:nil];
    });
}
void daiki_capture_visible(int visible){int st=atomic_load(&captureState);if(!visible&&(st==2||st==3))daiki_capture_stop();}
''';f.write_text(s,encoding='utf-8',newline='\n')
edit('build.rs','["Foundation","AVFoundation","MediaPlayer","UIKit"]','["Foundation","AVFoundation","MediaPlayer","UIKit","AVKit"]')
# Adapt now-playing controls; existing lyrics/queue/remote rendering remains original.
p='src/ui/tv_navigation.rs'
edit(p,'unsafe extern "C"{','unsafe extern "C"{\n fn daiki_capture_pick(mode:i32);fn daiki_capture_stop();fn daiki_capture_status()->i32;fn daiki_capture_visible(visible:i32);')
edit(p,'        8=>app.toast("Micrófono del iPhone no disponible: requiere una integración de audio independiente"),','        8=>set_overlay_menu(ctx,4),')
edit(p,'"Reducir voz (no disponible)".into(),"Micrófono del iPhone (no disponible)".into()','"Karaoke · Reducir voz".into(),"iPhone · Cámara o micrófono".into()')
edit(p,'       3=>vec!["Cambiar nivel de voz".into(),"Volver".into()],','''       3=>{
        use crate::sing;
        if !sing::install::installed(){vec![if sing::install::running(){{let(d,t)=sing::install::progress();format!("Descargando {}% · Cancelar",if t>0{d.saturating_mul(100)/t}else{0})}}else{format!("Descargar modelo · {}",crate::cache::size_text(sing::install::download_size()))},"Volver".into()]}
        else{vec![format!("Separar voz · {}",yes(sing::on())),format!("Voz -10%  ·  {}%",app.sing_level),format!("Voz +10%  ·  {}%",app.sing_level),format!("Modelo · {}",if sing::current_model().id=="kara_2"{"Voz principal"}else{"Todas las voces"}),"Volver".into()]}
       },
       4=>vec!["Conectar micrófono del iPhone".into(),"Conectar cámara del iPhone".into(),"Detener cámara / micrófono".into(),"Volver".into()],''')
edit(p,'      (3,0)=>{app.toast("El motor de separación de voz aún no está disponible en tvOS");set_overlay_menu(ctx,0);},','''      (3,0)=>{
       use crate::sing;
       if sing::install::running(){sing::install::cancel();}
       else if !sing::install::installed(){if sing::install::begin(){let http=app.backend.http();app.backend.spawn(async move{sing::install::run(http).await});}}
       else{sing::set_level(app.sing_level as f32/100.0);sing::set_on(!sing::on());}
      },
      (3,1) if crate::sing::install::installed()=>{app.sing_level=app.sing_level.saturating_sub(10);crate::sing::set_level(app.sing_level as f32/100.0);},
      (3,2) if crate::sing::install::installed()=>{app.sing_level=app.sing_level.saturating_add(10).min(100);crate::sing::set_level(app.sing_level as f32/100.0);},
      (3,3) if crate::sing::install::installed()=>{crate::sing::set_on(false);crate::sing::set_model(if crate::sing::current_model().id=="kara_2"{"kim_vocal_2"}else{"kara_2"});},
      (4,0..=1)=>{app.np_tab=super::NpTab::Lyrics;app.np_open=true;set_overlay_menu(ctx,0);hide_controls(ctx);unsafe{daiki_capture_pick((i+1) as i32);}},
      (4,2)=>{unsafe{daiki_capture_stop();}set_overlay_menu(ctx,0);},''')
edit(p,'let visible_top=[0usize,1,2,3,5,6];','let visible_top=[0usize,1,2,3,4,5,6];')
edit(p,'3=>0.73,5=>0.79,_=>0.85','3=>0.65,4=>0.72,5=>0.79,_=>0.86')
edit(p,'let visible_lower=[(10,icon::MUSIC,true,app.np_tab==super::NpTab::Lyrics),(11,icon::LIST_MUSIC,true,app.np_tab==super::NpTab::UpNext)];','let visible_lower=[(8,icon::MIC_VOCAL,true,unsafe{daiki_capture_status()}>1),(9,icon::CIRCLE_USER,true,false),(10,icon::MUSIC,true,app.np_tab==super::NpTab::Lyrics),(11,icon::LIST_MUSIC,true,app.np_tab==super::NpTab::UpNext)];')
# Expose truthful active/preparing/failure state; stop on navigation away, no background capture.
f=root/p;s=f.read_text(encoding='utf-8');s+='''\npub(super) fn capture_frame(app:&mut App,ctx:&egui::Context){
 let visible=app.np_open && app.np_tab==super::NpTab::Lyrics;
 unsafe{daiki_capture_visible(visible as i32);}
 let st=unsafe{daiki_capture_status()};
 let key=Id::new("daiki-continuity-status");let old=ctx.data_mut(|d|{let old=d.get_temp::<i32>(key).unwrap_or(0);d.insert_temp(key,st);old});
 if st!=old{match st{2=>app.toast("Micrófono conectado · Volumen inicial bajo"),3=>app.toast("Cámara conectada · Vista local"),-1=>app.toast("No se pudo conectar cámara o micrófono"),_=>{}}}
 if st>0{ctx.request_repaint_after(std::time::Duration::from_millis(200));}
 if crate::sing::install::running(){ctx.request_repaint_after(std::time::Duration::from_millis(200));}
}\n''';f.write_text(s,encoding='utf-8',newline='\n')
edit('src/ui/mod.rs','tv_navigation::draw(self, &ctx);','tv_navigation::draw(self, &ctx);\n            tv_navigation::capture_frame(self,&ctx);')
p='src/tvos_layout.rs';edit(p,'        (5,Direction::Left)=>Some(3),\n','');edit(p,'        (3,Direction::Right)=>Some(5),\n','');edit(p,'(7,Direction::Down)=>Some(10),','(7,Direction::Down)=>Some(8),');edit(p,'i.saturating_sub(1).max(10)','i.saturating_sub(1).max(8)');edit(p,'overlay_move(7,Direction::Down),Some(10)','overlay_move(7,Direction::Down),Some(8)');edit(p,'overlay_move(10,Direction::Left),Some(10)','overlay_move(10,Direction::Left),Some(9)')
for rel in ['tvos/Info.plist','tvos/DaikiTopShelf.appex/Info.plist']:
 f=root/rel
 if f.exists():
  v=plistlib.loads(f.read_bytes());assert v['CFBundleVersion']=='15';v['CFBundleVersion']='16'
  if rel=='tvos/Info.plist':
   v['NSCameraUsageDescription']='Daiki Music muestra tu cámara únicamente cuando la conectas para cantar. No graba ni envía video.'
   v['NSMicrophoneUsageDescription']='Daiki Music usa tu micrófono cuando eliges conectarlo para escuchar tu voz al cantar. No graba ni envía audio.'
  f.write_bytes(plistlib.dumps(v,sort_keys=False))
print('Build16: native MDX/ONNX separation, explicit Continuity device picker and camera/mic live monitor')
