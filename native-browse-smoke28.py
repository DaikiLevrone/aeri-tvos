#!/usr/bin/env python3
"""Run source-backed UIKit smoke on an available tvOS simulator; no media/network test."""
import json,os,plistlib,subprocess,sys,tempfile,platform
from pathlib import Path
def invoke(*args,**kwargs): return subprocess.run(args,check=True,**kwargs)
def output(*args): return invoke(*args,capture_output=True,text=True).stdout
devices=json.loads(output("xcrun","simctl","list","devices","available","--json"))["devices"]
tvs=[d for k,v in devices.items() if "tvOS" in k for d in v if d.get("isAvailable",True)]
if not tvs:
    print("NATIVE_BROWSE_SMOKE_NOT_RUN: GitHub runner has no tvOS simulator runtime")
    sys.exit(0)
device=next((d for d in tvs if d["state"]=="Booted"),tvs[-1]);udid=device["udid"]
with tempfile.TemporaryDirectory() as tmp:
    app=Path(tmp)/"DaikiBrowseSmoke.app";app.mkdir()
    appid="app.daiki.browse.smoketest"
    (app/"Info.plist").write_bytes(plistlib.dumps({
      "CFBundleIdentifier":appid,"CFBundleExecutable":"DaikiBrowseSmoke","CFBundleName":"DaikiBrowseSmoke",
      "CFBundlePackageType":"APPL","CFBundleVersion":"1","CFBundleShortVersionString":"1.0","MinimumOSVersion":"17.0",
      "UIDeviceFamily":[3],"CFBundleSupportedPlatforms":["AppleTVSimulator"],"UIApplicationSceneManifest":{"UIApplicationSupportsMultipleScenes":False,
        "UISceneConfigurations":{"UIWindowSceneSessionRoleApplication":[{"UISceneConfigurationName":"Smoke","UISceneDelegateClassName":"SmokeScene"}]}}
    }))
    sdk=output("xcrun","--sdk","appletvsimulator","--show-sdk-path").strip()
    arch=platform.machine()
    invoke("xcrun","--sdk","appletvsimulator","clang","-target",arch+"-apple-tvos17.0-simulator","-isysroot",sdk,
      "-fobjc-arc","-fblocks","native-browse-smoke28.m","-framework","UIKit","-framework","Foundation","-framework","QuartzCore","-framework","CoreGraphics","-o",str(app/"DaikiBrowseSmoke"))
    invoke("codesign","--force","--sign","-",str(app))
    if device["state"]!="Booted":invoke("xcrun","simctl","boot",udid)
    invoke("xcrun","simctl","bootstatus",udid,"-b",timeout=180)
    invoke("xcrun","simctl","install",udid,str(app))
    result=subprocess.run(["xcrun","simctl","launch","--console","--terminate-running-process",udid,appid],capture_output=True,text=True,timeout=90)
    print(result.stdout,result.stderr)
    assert "NATIVE_BROWSE_SMOKE_PASS" in result.stdout+result.stderr,"native UIKit functional smoke did not pass"
