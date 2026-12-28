from pathlib import Path
r=Path("source")
n=(r/"src/ui/tv_navigation.rs").read_text(encoding="utf-8")
m=(r/"tvos/native-media.m").read_text(encoding="utf-8")
checks={
"native tvOS glass": "UIGlassEffect" in m and "daiki_glass_menu_show" in m and "preferredFocusEnvironments" in m,
"Rust uses native menu": "daiki_glass_menu_take" in n,
"compact overlay": "visible_top" in n and "visible_lower" in n,
"native spatial audio": (r/"tvos/AetherBridge/Package.swift").exists(),
"real engine route": (r/"tvos/AetherBridge/Sources/DaikiAetherBridge/Bridge.swift").exists(),
"one source": "daiki_spatial_active" in m and "AudioCmd::Pause" in n
}
for k,v in checks.items(): print(("PASS" if v else "FAIL")+": "+k)
assert all(checks.values())

