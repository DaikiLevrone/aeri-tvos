import os,sys,plistlib
from pathlib import Path
root=Path(os.environ.get("DAIKI_SOURCE","source"))
s=(root/"tvos/native-media.m").read_text(encoding="utf-8")
u=(root/"src/ui/tv_navigation.rs").read_text(encoding="utf-8")
checks={
"Permission before native picker": "[AVCaptureDevice requestAccessForMediaType:media completionHandler" in s and "presentContinuityPicker(mode,generation)" in s,
"Correct AVKit Objective-C delegate": "continuityDevicePicker:(AVContinuityDevicePickerViewController *)picker didConnectDevice:" in s,
"Retain chosen device": "connectedContinuityDevice=device" in s and "connectSelected(generation,40)" in s,
"Wait for app focus": "UIApplicationStateActive" in s,
"Serial capture configuration": "dispatch_async(captureQueue" in s and "[session beginConfiguration]" in s and "[session commitConfiguration]" in s,
"Keep music session": "automaticallyConfiguresApplicationAudioSession=NO" in s,
"First frame confirmation": "cameraSerial++;atomic_store(&captureState,3)" in s and "waiting for first frame" in s,
"No background capture": "st==2||st==3||(st==4&&(cameraSession||micEngine))" in s,
"Only selected camera disconnect": "[d.uniqueID isEqualToString:cameraUID]" in s,
"Stage error messages": "daiki_capture_error()" in u and "La cámara no entregó una imagen" in u,
"Portrait camera rendering": "h<=1920 && w*h<=2073600" in u,
"Version remains 17": plistlib.loads((root/"tvos/Info.plist").read_bytes())["CFBundleVersion"]=="17"
}
if sys.platform=="darwin":
 d=plistlib.loads((root/"tvos/Info.plist").read_bytes())
 checks["Primary icon regenerated"]=d["CFBundleIcons"]["CFBundlePrimaryIcon"]=="Daiki Music Icon" and (root/"tvos/compiled-assets/Assets.car").stat().st_size>0
for n,v in checks.items():print(("PASS " if v else "FAIL ")+n)
assert all(checks.values())
