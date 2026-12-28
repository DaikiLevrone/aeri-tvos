from pathlib import Path
import sys
r=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
s=(r/'src/ui/tv_navigation.rs').read_text(encoding='utf-8')
checks={
 'camera in More (not mic button)': '(2,7)=>set_overlay_menu(ctx,5)' in s and '"Cantar con cámara".into()' in s,
 'mic button routes separately': '8=>set_overlay_menu(ctx,4)' in s and 'daiki_capture_pick(1)' in s,
 'camera submenu native picker / disconnect': '"Conectar iPhone o iPad".into()' in s and 'daiki_capture_pick(2)' in s and '"Desconectar cámara".into()' in s,
 'separate active mic badge': '(8,icon::MIC_VOCAL,true,unsafe{daiki_capture_status()}==2)' in s,
}
for n,v in checks.items():print('PASS' if v else 'FAIL',n)
assert all(checks.values())
