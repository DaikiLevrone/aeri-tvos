from pathlib import Path
import os,sys,plistlib,subprocess,json,hashlib
root=Path(os.environ.get("DAIKI_SOURCE","source"))
p=root/"tvos/native-media.m"
s=p.read_text(encoding="utf-8")
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace("static atomic_uint captureGeneration;","static atomic_uint captureGeneration;\nstatic atomic_int captureError;\nstatic AVContinuityDevice *connectedContinuityDevice;\nstatic NSString *cameraUID;")
replace("static dispatch_queue_t captureQueue;","static dispatch_queue_t captureQueue,frameQueue;\nstatic id captureRuntimeObserver;")
replace("int daiki_capture_mic_active(void){return atomic_load(&captureState)==2;}","int daiki_capture_mic_active(void){int s=atomic_load(&captureState);return s==2||(s==4&&selectedCaptureMode==1);}\nint daiki_capture_error(void){return atomic_load(&captureError);}")
replace("    micUID=nil;","    micUID=nil;cameraUID=nil;connectedContinuityDevice=nil;")
replace("static void captureObserve(void){","static void captureFail(int code){ atomic_store(&captureError,code); NSLog(@\"Daiki Continuity stage failed: %d\",code);captureStopMain(-1); }\nstatic void captureObserve(void){")
replace('captureQueue=dispatch_queue_create("app.daiki.continuity.capture",DISPATCH_QUEUE_SERIAL);','captureQueue=dispatch_queue_create("app.daiki.continuity.capture",DISPATCH_QUEUE_SERIAL);\n    frameQueue=dispatch_queue_create("app.daiki.continuity.frames",DISPATCH_QUEUE_SERIAL);')
replace("int st=atomic_load(&captureState);if(st==2||st==3||st==4)captureStopMain(0);","int st=atomic_load(&captureState);if(st==2||st==3||(st==4&&(cameraSession||micEngine)))captureStopMain(0);")
replace('''        if(atomic_load(&captureState)==3)captureStopMain(0);
    }];
}
static void beginCamera''','''        AVCaptureDevice *d=[note.object isKindOfClass:AVCaptureDevice.class]?note.object:nil;
        if(atomic_load(&captureState)==3&&cameraUID&&[d.uniqueID isEqualToString:cameraUID])captureFail(7);
    }];
    captureRuntimeObserver=[n addObserverForName:AVCaptureSessionRuntimeErrorNotification object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note){
        if(note.object==cameraSession&&(atomic_load(&captureState)==3||atomic_load(&captureState)==4)){
          NSError *error=note.userInfo[AVCaptureSessionErrorKey];
          NSLog(@"Daiki Continuity capture runtime error code %ld",(long)error.code);captureFail(8);
        }
    }];
}
static void beginCamera''')
start=s.index("static void beginCamera(")
end=s.index("static void beginMic(",start)
s=s[:start]+'''static void beginCamera(AVCaptureDevice *device,unsigned generation){
    if(!device){captureFail(3);return;}
    if([AVCaptureDevice authorizationStatusForMediaType:AVMediaTypeVideo]!=AVAuthorizationStatusAuthorized){captureFail(1);return;}
    cameraUID=device.uniqueID;
    AVCaptureSession *session=[AVCaptureSession new];cameraSession=session;
    AVCaptureVideoDataOutput *output=[AVCaptureVideoDataOutput new];cameraOutput=output;
    DaikiFrameSink *sink=[DaikiFrameSink new];cameraSink=sink;
    dispatch_async(captureQueue,^{
      if(generation!=atomic_load(&captureGeneration))return;
      NSError *error=nil;
      AVCaptureDeviceInput *input=[AVCaptureDeviceInput deviceInputWithDevice:device error:&error];
      if(!input){NSLog(@"Daiki Continuity input error %ld",(long)error.code);dispatch_async(dispatch_get_main_queue(),^{if(generation==atomic_load(&captureGeneration))captureFail(4);});return;}
      [session beginConfiguration];
      session.automaticallyConfiguresApplicationAudioSession=NO;
      if([session canSetSessionPreset:AVCaptureSessionPresetMedium])session.sessionPreset=AVCaptureSessionPresetMedium;
      if(![session canAddInput:input]){[session commitConfiguration];dispatch_async(dispatch_get_main_queue(),^{if(generation==atomic_load(&captureGeneration))captureFail(4);});return;}
      [session addInput:input];
      output.alwaysDiscardsLateVideoFrames=YES;
      if([output.availableVideoCVPixelFormatTypes containsObject:@(kCVPixelFormatType_32BGRA)])output.videoSettings=@{(id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_32BGRA)};
      if(![session canAddOutput:output]){[session commitConfiguration];dispatch_async(dispatch_get_main_queue(),^{if(generation==atomic_load(&captureGeneration))captureFail(5);});return;}
      [session addOutput:output];
      [output setSampleBufferDelegate:sink queue:frameQueue];
      [session commitConfiguration];
      if(generation!=atomic_load(&captureGeneration))return;
      [session startRunning];
      dispatch_async(dispatch_get_main_queue(),^{
        if(generation!=atomic_load(&captureGeneration)){dispatch_async(captureQueue,^{[session stopRunning];});return;}
        if(!session.isRunning){captureFail(6);return;}
        // Do not call it connected until the first valid frame is delivered.
        NSLog(@"Daiki Continuity video session started; waiting for first frame");
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,8*NSEC_PER_SEC),dispatch_get_main_queue(),^{if(generation==atomic_load(&captureGeneration)&&atomic_load(&captureState)==4)captureFail(9);});
      });
    });
}
''' + s[end:]
# Active only on a real frame, use 1920x1080 or portrait orientation without discarding valid portrait frames.
replace(" if(atomic_load(&captureState)!=3 || output!=cameraOutput)return;"," int state=atomic_load(&captureState);if((state!=3&&state!=4)||output!=cameraOutput)return;")
replace(" if(w<16||h<16||w>1920||h>1080)return;"," if(w<16||h<16||w>1920||h>1920||w*h>2073600)return;")
replace("     if(atomic_load(&captureState)==3 && generation==atomic_load(&captureGeneration)){","     if((atomic_load(&captureState)==3||atomic_load(&captureState)==4) && generation==atomic_load(&captureGeneration)){")
replace("cameraFrame=frame;cameraWidth=(unsigned)w;cameraHeight=(unsigned)h;cameraFrameGeneration=generation;cameraSerial++;","cameraFrame=frame;cameraWidth=(unsigned)w;cameraHeight=(unsigned)h;cameraFrameGeneration=generation;cameraSerial++;atomic_store(&captureState,3);")
# Only established camera or mic is stopped immediately by a page exit/background; the system picker
# and its permission UI can temporarily change app focus. Start only after deliberate device selection.
replace("if(!visible&&(st==2||st==3||st==4))","if(!visible&&(st==2||st==3||(st==4&&(cameraSession||micEngine))))")
replace("    if(!port){captureStopMain(-1);return;}","    if(!port){captureFail(3);return;}")
replace("if(!allowed){captureStopMain(-1);return;}","if(!allowed){captureFail(1);return;}")
replace("if(![session setCategory:AVAudioSessionCategoryPlayAndRecord mode:AVAudioSessionModeVoiceChat options:0 error:&error]||![session setActive:YES error:&error]||![session setPreferredInput:port error:&error]){captureStopMain(-1);return;}",'''if(![session setCategory:AVAudioSessionCategoryPlayAndRecord mode:AVAudioSessionModeVoiceChat options:0 error:&error]||![session setActive:YES error:&error]||![session setPreferredInput:port error:&error]){captureFail(10);return;}''')
replace("if(![input setVoiceProcessingEnabled:YES error:&error]){captureStopMain(-1);return;}","if(![input setVoiceProcessingEnabled:YES error:&error]){captureFail(11);return;}")
# Retain selected continuity device during the session; allow endpoints time to register.
replace("@interface DaikiContinuityDelegate : NSObject<AVContinuityDevicePickerViewControllerDelegate>",'''static void connectSelected(unsigned generation,int attempts){
 if(generation!=atomic_load(&captureGeneration)||atomic_load(&captureState)!=4)return;
 if(UIApplication.sharedApplication.applicationState!=UIApplicationStateActive){
   if(attempts<=0){captureFail(12);return;}
   dispatch_after(dispatch_time(DISPATCH_TIME_NOW,250*NSEC_PER_MSEC),dispatch_get_main_queue(),^{connectSelected(generation,attempts-1);});return;
 }
 AVCaptureDevice *video=connectedContinuityDevice.videoDevices.firstObject;
 AVAudioSessionPortDescription *audio=connectedContinuityDevice.audioSessionInputs.firstObject;
 if(selectedCaptureMode==2&&video){beginCamera(video,generation);return;}
 if(selectedCaptureMode==1&&audio){beginMic(audio,generation);return;}
 if(attempts<=0){captureFail(3);return;}
 dispatch_after(dispatch_time(DISPATCH_TIME_NOW,250*NSEC_PER_MSEC),dispatch_get_main_queue(),^{connectSelected(generation,attempts-1);});
}
@interface DaikiContinuityDelegate : NSObject<AVContinuityDevicePickerViewControllerDelegate>''')
replace("-(void)continuityDevicePickerDidCancel:(AVContinuityDevicePickerViewController *)picker{ if(atomic_load(&captureState)==1)captureStopMain(0); }",'''-(void)continuityDevicePickerDidCancel:(AVContinuityDevicePickerViewController *)picker{ if(atomic_load(&captureState)==1){NSLog(@"Daiki Continuity picker ended without device");captureFail(2);} }
-(void)continuityDevicePickerDidEndPresenting:(AVContinuityDevicePickerViewController *)picker{
 if(atomic_load(&captureState)==1){unsigned g=atomic_load(&captureGeneration);dispatch_after(dispatch_time(DISPATCH_TIME_NOW,500*NSEC_PER_MSEC),dispatch_get_main_queue(),^{if(g==atomic_load(&captureGeneration)&&atomic_load(&captureState)==1)captureFail(2);});}
}''')
replace('''    atomic_store(&captureState,4);unsigned generation=atomic_load(&captureGeneration);
    if(selectedCaptureMode==1)beginMic(device.audioSessionInputs.firstObject,generation);
    else if(selectedCaptureMode==2)beginCamera(device.videoDevices.firstObject,generation);
    else captureStopMain(-1);''','''    connectedContinuityDevice=device;atomic_store(&captureState,4);unsigned generation=atomic_load(&captureGeneration);
    NSLog(@"Daiki Continuity device selected successfully");
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,350*NSEC_PER_MSEC),dispatch_get_main_queue(),^{connectSelected(generation,40);});''')
start=s.index("void daiki_capture_pick(int mode){")
end=s.index("void daiki_capture_visible",start)
s=s[:start]+'''static void presentContinuityPicker(int mode,unsigned generation){
 if(generation!=atomic_load(&captureGeneration))return;
 UIViewController *c=daiki_root_controller();if(!c){captureFail(12);return;}
 selectedCaptureMode=mode;atomic_store(&captureState,1);
 continuityDelegate=[DaikiContinuityDelegate new];
 AVContinuityDevicePickerViewController *picker=[AVContinuityDevicePickerViewController new];picker.delegate=continuityDelegate;
 [c presentViewController:picker animated:YES completion:^{NSLog(@"Daiki Continuity picker presented");}];
}
void daiki_capture_pick(int mode){
 dispatch_async(dispatch_get_main_queue(),^{
   if(mode!=1&&mode!=2)return;
   captureObserve();captureStopMain(0);atomic_store(&captureError,0);selectedCaptureMode=mode;
   if(!AVContinuityDevicePickerViewController.supported){captureFail(13);return;}
   unsigned generation=atomic_load(&captureGeneration);
   AVMediaType media=(mode==2)?AVMediaTypeVideo:AVMediaTypeAudio;
   // Ask for permission BEFORE the iPhone countdown and presentation, per Apple's sample.
   [AVCaptureDevice requestAccessForMediaType:media completionHandler:^(BOOL allowed){
      dispatch_async(dispatch_get_main_queue(),^{if(generation!=atomic_load(&captureGeneration))return;
       if(!allowed){captureFail(1);return;}presentContinuityPicker(mode,generation);});
   }];
 });
}
''' + s[end:]
p.write_text(s,encoding="utf-8")
p=root/"src/ui/tv_navigation.rs";s=p.read_text(encoding="utf-8")
replace("fn daiki_capture_status()->i32;","fn daiki_capture_status()->i32;fn daiki_capture_error()->i32;")
replace('-1=>app.toast("No se pudo conectar cámara o micrófono"),','''-1=>app.toast(match unsafe{daiki_capture_error()}{1=>"Permiso de cámara o micrófono no autorizado",2=>"Apple TV no confirmó la conexión del iPhone; vuelve a conectarlo",3=>"El iPhone no ofreció el dispositivo de captura",4=>"No se pudo abrir la entrada de cámara",5=>"Formato de salida de cámara incompatible",6=>"No arrancó la sesión de vídeo",7=>"Se desconectó el iPhone",8=>"Error del motor de captura",9=>"La cámara no entregó una imagen",10=>"No se pudo activar el micrófono",11=>"El micrófono no admite aislamiento de voz",12=>"No se pudo volver a Daiki Music",13=>"Este Apple TV no admite cámara de continuidad",_=>"No se pudo conectar cámara o micrófono"}),''')
replace("if w>0 && h>0 && w<=1920 && h<=1080 && seq!=old{","if w>0 && h>0 && w<=1920 && h<=1920 && w*h<=2073600 && seq!=old{")
p.write_text(s,encoding="utf-8")
# Compile a fresh, versioned tvOS image-stack name so switcher/continuity UI can resolve
# the correct app icon instead of old asset-cache entries. Use the requested existing logo.
if sys.platform=="darwin":
 from PIL import Image
 cat=root/"tvos/Assets.xcassets";brand=cat/"App Icon & Top Shelf Image.brandassets"
 assert brand.is_dir()
 logo=Image.open(root/"tvos/daiki-music.png").convert("RGBA");assert logo.getbbox()
 manifest=brand/"Contents.json";info=json.loads(manifest.read_text())
 names={"App Icon.imagestack":"Daiki Music Icon.imagestack","App Icon - App Store.imagestack":"Daiki Music Icon - App Store.imagestack"}
 for old,new in names.items():
  assert (brand/old).is_dir();(brand/old).rename(brand/new)
  for item in info["assets"]:
   if item.get("filename")==old:item["filename"]=new
 manifest.write_text(json.dumps(info,indent=2))
 for f in brand.rglob("Logo-*.png"):
  with Image.open(f) as orig:w,h=orig.size
  layer=Image.new("RGBA",(w,h),(0,0,0,0));mark=logo.crop(logo.getbbox());mark.thumbnail((int(w*.62),int(h*.76)),Image.Resampling.LANCZOS)
  layer.alpha_composite(mark,((w-mark.width)//2,(h-mark.height)//2));layer.save(f)
 for f in brand.rglob("Background-*.png"):
  with Image.open(f) as orig:w,h=orig.size
  Image.new("RGBA",(w,h),(18,19,24,255)).save(f)
 out=root/"tvos/compiled-assets";partial=out/"icon-info17.plist";out.mkdir(parents=True,exist_ok=True)
 subprocess.run(["xcrun","actool","--compile",str(out),"--platform","appletvos","--minimum-deployment-target","17.0","--target-device","tv","--app-icon",brand.stem,"--output-partial-info-plist",str(partial),str(cat)],check=True)
 data=plistlib.loads(partial.read_bytes());assert data["CFBundleIcons"]["CFBundlePrimaryIcon"]=="Daiki Music Icon",data
 assert (out/"Assets.car").stat().st_size>0
 p=root/"tvos/Info.plist";d=plistlib.loads(p.read_bytes());d.update(data);p.write_bytes(plistlib.dumps(d,sort_keys=False))
 print("Versioned primary icon verified:",data["CFBundleIcons"]["CFBundlePrimaryIcon"])
print("Continuity permission-first, explicit selection, endpoint wait, generation guard, first-frame confirmation and stage errors.")
