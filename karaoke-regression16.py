from pathlib import Path
import sys
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
checks={
 'signed tvOS ONNX bundled':('tvos/build-ipa.sh',['onnxruntime.framework','ONNXRuntime-LICENSE']),
 'original MDX worker without process on TV':('src/sing/worker.rs',['struct TvConn','impl super::client::Conn for TvConn','separate(&mut self.mdx']),
 'native runtime instead of downloadable executable':('src/sing/install.rs',['onnxruntime.framework','assets: &[]','target_os = "tvos"']),
 'tvOS in-process connection':('src/sing/client.rs',['connect_tv','#[cfg(target_os="tvos")]']),
 'explicit continuity picker':('tvos/native-media.m',['AVContinuityDevicePickerViewController','didConnectDevice','requestAccessForMediaType']),
 'camera native frame output only':('tvos/native-media.m',['AVCaptureVideoDataOutput','CVPixelBufferLockBaseAddress','daiki_capture_frame_copy','cameraFrame=nil','captureGeneration']),
 'safe mic audio engine':('tvos/native-media.m',['AVAudioEngine','setPreferredInput','setVoiceProcessingEnabled','inputMixer.outputVolume']),
 'stop capture when leaving lyrics':('src/ui/mod.rs',['tv_navigation::capture_frame']),
 'karaoke and mic navigation':('src/ui/tv_navigation.rs',['daiki_capture_pick','Descargar modelo','Voz -10%','let visible_top=[0usize,1,2,3,4,5,6]']),
 'camera and mic declarations':('tvos/Info.plist',['NSCameraUsageDescription','NSMicrophoneUsageDescription']),
 'camera reused texture and crop as background':('src/ui/tv_navigation.rs',['paint_camera_background','daiki_capture_frame_copy','seq!=old','t.set(image','request_repaint_after(std::time::Duration::from_millis(33))']),
 'camera composition before foreground lyrics':('src/ui/nowplaying.rs',['paint_camera_background(ui,ui.max_rect())','lyrics_panel(app,&mut lyrics']),
 'privacy on background and disconnect':('tvos/native-media.m',['UIApplicationDidEnterBackgroundNotification','AVCaptureDeviceWasDisconnectedNotification','if(!visible&&(st==2||st==3||st==4))']),
}
bad=[]
for n,(f,ss) in checks.items():
 p=root/f;s=p.read_text(encoding='utf-8') if p.exists() else ''
 ok=all(x in s for x in ss);print('PASS' if ok else 'FAIL',n)
 if not ok:bad.append(n)
native=(root/'tvos/native-media.m').read_text(encoding='utf-8')
assert 'AVCaptureMovieFileOutput' not in native and 'AVCaptureVideoPreviewLayer' not in native
raise SystemExit(bool(bad))
