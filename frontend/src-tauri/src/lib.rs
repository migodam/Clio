use tauri::{
    menu::{Menu, MenuItem, PredefinedMenuItem},
    tray::TrayIconBuilder,
    Manager,
};

#[tauri::command]
fn launch_pet(app: tauri::AppHandle) -> Result<(), String> {
    launch_pet_impl(app)
}

#[tauri::command]
fn close_pet(app: tauri::AppHandle) -> Result<(), String> {
    if let Some(window) = app.get_webview_window("pet") {
        window.hide().map_err(|e| e.to_string())?;
    }
    Ok(())
}

fn launch_pet_impl(app: tauri::AppHandle) -> Result<(), String> {
    if let Some(window) = app.get_webview_window("pet") {
        window.show().map_err(|e| e.to_string())?;
        window.set_focus().map_err(|e| e.to_string())?;
    } else {
        tauri::WebviewWindowBuilder::new(&app, "pet", tauri::WebviewUrl::App("/pet".into()))
            .title("")
            .inner_size(160.0, 220.0)
            .resizable(false)
            .transparent(true)
            .decorations(false)
            .always_on_top(true)
            .skip_taskbar(true)
            .build()
            .map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            let open_control = MenuItem::with_id(app, "open_control", "Open Control Panel", true, None::<&str>)?;
            let sep1 = PredefinedMenuItem::separator(app)?;
            let launch_pet_item = MenuItem::with_id(app, "launch_pet", "Launch Pet", true, None::<&str>)?;
            let stop_pet = MenuItem::with_id(app, "stop_pet", "Stop Pet", true, None::<&str>)?;
            let sep2 = PredefinedMenuItem::separator(app)?;
            let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;

            let menu = Menu::with_items(app, &[
                &open_control, &sep1, &launch_pet_item, &stop_pet, &sep2, &quit,
            ])?;

            let tray = TrayIconBuilder::new()
                .icon(tauri::image::Image::from_bytes(include_bytes!("../icons/tray.png"))?)
                .menu(&menu)
                .menu_on_left_click(false)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "open_control" => {
                        if let Some(window) = app.get_webview_window("control") {
                            let _ = window.show();
                            let _ = window.set_focus();
                        }
                    }
                    "launch_pet" => {
                        let _ = launch_pet_impl(app.clone());
                    }
                    "stop_pet" => {
                        if let Some(window) = app.get_webview_window("pet") {
                            let _ = window.hide();
                        }
                    }
                    "quit" => {
                        app.exit(0);
                    }
                    _ => {}
                })
                .build(app)?;
            app.manage(std::sync::Mutex::new(tray));

            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                if window.label() == "control" {
                    let _ = window.hide();
                    api.prevent_close();
                }
            }
        })
        .invoke_handler(tauri::generate_handler![launch_pet, close_pet])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
