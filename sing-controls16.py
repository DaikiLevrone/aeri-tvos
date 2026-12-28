from pathlib import Path
import sys
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source')
p=root/'src/ui/tv_navigation.rs';s=p.read_text(encoding='utf-8')
def e(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a));s=s.replace(a,b,1)
e('"iPhone · Cámara o micrófono".into()','"Cantar con cámara".into()')
e('       4=>vec!["Conectar micrófono del iPhone".into(),"Conectar cámara del iPhone".into(),"Detener cámara / micrófono".into(),"Volver".into()],','''       4=>vec![if unsafe{daiki_capture_status()}==2{"Desconectar micrófono".into()}else{"Conectar micrófono del iPhone".into()},"Volver".into()],
       5=>vec![if unsafe{daiki_capture_status()}==3{"Desconectar cámara".into()}else{"Conectar iPhone o iPad".into()},"Volver".into()],''')
e('      (2,7)=>{set_overlay_menu(ctx,0);control_action(app,ctx,8);},','      (2,7)=>set_overlay_menu(ctx,5),')
e('      (4,0..=1)=>{app.np_tab=super::NpTab::Lyrics;app.np_open=true;set_overlay_menu(ctx,0);hide_controls(ctx);unsafe{daiki_capture_pick((i+1) as i32);}},\n      (4,2)=>{unsafe{daiki_capture_stop();}set_overlay_menu(ctx,0);},','''      (4,0)=>{let st=unsafe{daiki_capture_status()};app.np_tab=super::NpTab::Lyrics;app.np_open=true;set_overlay_menu(ctx,0);hide_controls(ctx);if st==2{unsafe{daiki_capture_stop();}}else{unsafe{daiki_capture_pick(1);}}},
      (5,0)=>{let st=unsafe{daiki_capture_status()};app.np_tab=super::NpTab::Lyrics;app.np_open=true;set_overlay_menu(ctx,0);hide_controls(ctx);if st==3{unsafe{daiki_capture_stop();}}else{unsafe{daiki_capture_pick(2);}}},
      (5,1)=>set_overlay_menu(ctx,2),''')
e('        p.rect_stroke(r.shrink(1.),r.height()*0.5,egui::Stroke::new(1.,Color32::from_white_alpha(210)),egui::StrokeKind::Inside);\n','')
e('      6=>{for x in [-7.,0.,7.]{p.circle_filled(r.center()+vec2(x,0.),2.1,color);}},','''      6=>{for x in [-7.,0.,7.]{p.circle_filled(r.center()+vec2(x,0.),2.1,color);}},
      8=>{let phone=Rect::from_center_size(r.center(),vec2(16.,27.));p.rect_stroke(phone,4.,egui::Stroke::new(1.8,color),egui::StrokeKind::Inside);widgets::icon_at(ui,r.center(),icon::MIC_VOCAL,12.,color);},''')
e('(8,icon::MIC_VOCAL,true,unsafe{daiki_capture_status()}>1)','(8,icon::MIC_VOCAL,true,unsafe{daiki_capture_status()}==2)')
p.write_text(s,encoding='utf-8',newline='\n')
print('Separate Sing vocal control, iPhone mic control, camera in More > Sing with Camera')
