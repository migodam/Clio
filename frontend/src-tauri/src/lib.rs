use std::process::{Child, Command};
use std::sync::Mutex;
use tauri::{
    menu::{Menu, MenuItem, PredefinedMenuItem},
    tray::TrayIconBuilder,
    Manager,
};

struct BackendState(Mutex<Option<Child>>);

// ── helpers ──────────────────────────────────────────────────────────────────

fn project_root() -> std::path::PathBuf {
    // CARGO_MANIFEST_DIR = frontend/src-tauri  →  .parent x2 = project root
    std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .unwrap()
        .parent()
        .unwrap()
        .to_path_buf()
}

/// Returns (exe_path, args, working_dir).
/// In a production install, runs the bundled clio-backend.exe (no args needed).
/// In development, runs uvicorn via the project venv.
fn find_backend_exe() -> (std::path::PathBuf, Vec<String>, std::path::PathBuf) {
    if let Ok(app_exe) = std::env::current_exe() {
        if let Some(dir) = app_exe.parent() {
            let bundled = dir.join("clio-backend.exe");
            if bundled.exists() {
                return (bundled, vec![], dir.to_path_buf());
            }
        }
    }
    // Development fallback: venv uvicorn
    let root = project_root();
    (
        root.join("venv/Scripts/uvicorn.exe"),
        vec!["main:app".into(), "--port".into(), "8765".into()],
        root.join("backend"),
    )
}

fn start_backend_inner(state: &tauri::State<BackendState>) -> Result<String, String> {
    let mut guard = state.0.lock().unwrap();
    // If already running and still alive, do nothing
    if let Some(child) = guard.as_mut() {
        if matches!(child.try_wait(), Ok(None)) {
            return Ok("already_running".into());
        }
        // Process died — clear it
        *guard = None;
    }

    let (exe, args, cwd) = find_backend_exe();

    let child = Command::new(&exe)
        .args(&args)
        .current_dir(&cwd)
        .spawn()
        .map_err(|e| format!("Failed to start backend: {e}"))?;

    *guard = Some(child);
    Ok("started".into())
}

fn stop_backend_inner(state: &tauri::State<BackendState>) -> Result<(), String> {
    let mut guard = state.0.lock().unwrap();
    if let Some(mut child) = guard.take() {
        child.kill().map_err(|e| e.to_string())?;
    }
    Ok(())
}

// ── pet window ───────────────────────────────────────────────────────────────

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

// ── backend commands ──────────────────────────────────────────────────────────

#[tauri::command]
fn start_backend(state: tauri::State<BackendState>) -> Result<String, String> {
    start_backend_inner(&state)
}

#[tauri::command]
fn stop_backend(state: tauri::State<BackendState>) -> Result<(), String> {
    stop_backend_inner(&state)
}

#[tauri::command]
fn get_backend_running(state: tauri::State<BackendState>) -> bool {
    let mut guard = state.0.lock().unwrap();
    let running = match guard.as_mut() {
        Some(child) => matches!(child.try_wait(), Ok(None)),
        None => false,
    };
    if !running {
        *guard = None;
    }
    running
}

// ── app entry ─────────────────────────────────────────────────────────────────

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(BackendState(Mutex::new(None)))
        .setup(|app| {
            // Auto-start backend when app launches
            let backend_state = app.state::<BackendState>();
            let _ = start_backend_inner(&backend_state);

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
                        // Kill backend before exiting
                        if let Ok(mut lock) = app.state::<BackendState>().0.lock() {
                            if let Some(mut child) = lock.take() {
                                let _ = child.kill();
                            }
                        }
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
        .invoke_handler(tauri::generate_handler![
            launch_pet,
            close_pet,
            start_backend,
            stop_backend,
            get_backend_running,
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
