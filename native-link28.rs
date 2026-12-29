// Original Aeri Link transport; native settings display only.
fn link_screen_active(app:&App,ctx:&Context)->bool {
    super::tv_navigation::link_settings_open(app,ctx) &&
        (app.dialog.is_none() || matches!(app.dialog,Some(super::Dialog::PairPhone))) &&
        !super::google_tv::is_open()
}
fn link_pending()->Id { Id::new("daiki-link28-forget") }
fn link_build(app:&App,ctx:&Context)->(Value,Vec<Intent>){
    use crate::aerilink::CodeNow;
    let mut b=Builder::new();
    let back=b.action(Intent::LinkBack);
    let noop=b.action(Intent::LinkNoop);
    let mut title="Control desde iPhone".to_owned();
    let mut status=if app.link_enabled {"Activo en tu red local".to_owned()}else{"Desactivado · solo se abre con tu permiso".to_owned()};
    let mut items=Vec::new();
    let confirm=ctx.data(|d|d.get_temp::<String>(link_pending()));
    if let Some(id)=confirm.filter(|id|app.phones.tv_link_phones().iter().any(|p|&p.id==id)) {
        title="¿Desvincular iPhone?".into();
        status="El teléfono deberá vincularse de nuevo.".into();
        items.push(b.item("Desvincular","Confirmar",&[],false,Intent::LinkForgetConfirm(id)));
        items.push(b.item("Cancelar","Conservar conexión",&[],false,Intent::LinkForgetCancel));
    } else if matches!(app.dialog,Some(super::Dialog::PairPhone)) && app.link_enabled {
        match app.phones.code() {
            Some(CodeNow::Good{digits,left})=>{
                title=format!("Código {digits}");
                status=format!("Introduce el código en Daiki Music iOS · {} s", left.as_secs());
            },
            Some(CodeNow::Out)=>status="El código caducó. Genera uno nuevo.".into(),
            None=>status="Esperando confirmación de vinculación.".into(),
        }
        items.push(b.item("Generar otro código","Invalida el anterior",&[],false,Intent::LinkPair));
        items.push(b.item("Cerrar código","Dejar de vincular",&[],false,Intent::LinkCloseCode));
    }else{
        items.push(b.item(if app.link_enabled{"Desactivar control"}else{"Activar control"},if app.link_enabled{"Activado"}else{"Desactivado"},&[],false,Intent::LinkToggle));
        if app.link_enabled && app.phones.tv_link_running(){
            items.push(b.item("Vincular iPhone","Código seguro de seis dígitos",&[],false,Intent::LinkPair));
            for phone in app.phones.tv_link_phones(){
                items.push(b.item(&phone.name,if phone.here.is_some(){"Conectado · desvincular"}else{"Vinculado · desvincular"},&[],false,Intent::LinkForgetAsk(phone.id)));
            }
        }else if app.link_enabled{
            status="Iniciando servicio local…".into();
        }
        items.push(b.item("Volver a Ajustes","",&[],false,Intent::LinkBack));
    }
    b.section("Conexiones","list",items);
    let data=json!({"page":"LinkSettings","title":title,"section":"Control desde iPhone","status":status,"sections":b.sections,"sidebar":[],"menu":back,"legacy":back,"refresh":noop,"account":noop,"playing":noop,"search":noop,"search_mode":false,"query":"","more":null,"current":null});
    (data,b.intents)
}
fn perform_link(app:&mut App,ctx:&Context,intent:Intent){
    if !link_screen_active(app,ctx){return}
    match intent{
        Intent::LinkBack=>{
            if matches!(app.dialog,Some(super::Dialog::PairPhone)){
                app.dialog=None;app.phones.tv_drop_code();
            }else if ctx.data(|d|d.get_temp::<String>(link_pending())).is_some(){
                ctx.data_mut(|d|{d.remove::<String>(link_pending());});
            }else{super::tv_navigation::close_link_settings(ctx);}
        }
        Intent::LinkToggle=>{
            app.link_enabled=!app.link_enabled;
            app.dialog=None;app.phones.tv_drop_code();ctx.data_mut(|d|{d.remove::<String>(link_pending());});
        }
        Intent::LinkPair if app.link_enabled&&app.phones.tv_link_running()=>{
            app.phones.new_code();app.dialog=Some(super::Dialog::PairPhone);
        }
        Intent::LinkCloseCode=>{app.dialog=None;app.phones.tv_drop_code();}
        Intent::LinkForgetAsk(id) if app.link_enabled && app.phones.tv_link_phones().iter().any(|p|p.id==id)=>{
            ctx.data_mut(|d|d.insert_temp(link_pending(),id));
        }
        Intent::LinkForgetConfirm(id) if ctx.data(|d|d.get_temp::<String>(link_pending())).as_ref()==Some(&id)=>{
            if app.link_enabled && app.phones.tv_link_phones().iter().any(|p|p.id==id){app.tv_forget_phone(&id);}
            ctx.data_mut(|d|{d.remove::<String>(link_pending());});
        }
        Intent::LinkForgetCancel=>{ctx.data_mut(|d|{d.remove::<String>(link_pending());});}
        _=>{}
    }
}
