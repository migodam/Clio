use std::io::{BufRead, BufReader};
use std::path::{Path, PathBuf};
use std::process::{Child, Command};
use std::sync::Mutex;
use std::thread;
use std::time::{SystemTime, UNIX_EPOCH};

use serde::Serialize;
use tauri::{
    menu::{Menu, MenuItem, PredefinedMenuItem},
    tray::TrayIconBuilder,
    webview::Color,
    Emitter,
    Manager,
};

struct BackendState(Mutex<Option<Child>>);
struct DebugState(Mutex<Vec<DebugEvent>>);

#[derive(Clone, Serialize)]
struct DebugEvent {
    id: String,
    ts: u128,
    level: String,
    source: String,
    message: String,
}

fn emit_debug(app: &tauri::AppHandle, level: &str, source: &str, message: impl Into<String>) {
    let ts = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis();
    let entry = DebugEvent {
        id: format!("rust-{ts}-{source}"),
        ts,
        level: level.to_string(),
        source: source.to_string(),
        message: message.into(),
    };

    if let Ok(mut logs) = app.state::<DebugState>().0.lock() {
        logs.insert(0, entry.clone());
        if logs.len() > 300 {
            logs.truncate(300);
        }
    }

    let _ = app.emit("clio-debug", entry);
}

fn show_control_window(app: &tauri::AppHandle) {
    emit_debug(app, "info", "control-window", "show_control_window");
    if let Some(window) = app.get_webview_window("control") {
        let _ = window.show();
        let _ = window.set_focus();
    }
}

fn hide_control_window(app: &tauri::AppHandle) {
    emit_debug(app, "info", "control-window", "hide_control_window");
    if let Some(window) = app.get_webview_window("control") {
        let _ = window.hide();
    }
}

fn project_root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .unwrap()
        .parent()
        .unwrap()
        .to_path_buf()
}

fn dev_backend_command() -> (PathBuf, Vec<String>, PathBuf) {
    let root = project_root();
    (
        root.join("venv").join("Scripts").join("python.exe"),
        vec![root.join("backend").join("server.py").display().to_string()],
        root,
    )
}

fn find_sidecar_in_dir(dir: &Path) -> Option<PathBuf> {
    std::fs::read_dir(dir)
        .ok()?
        .filter_map(|entry| entry.ok().map(|item| item.path()))
        .find(|path| {
            path.is_file()
                && path
                    .file_name()
                    .and_then(|name| name.to_str())
                    .map(|name| name.starts_with("clio-backend") && name.ends_with(".exe"))
                    .unwrap_or(false)
        })
}

fn find_backend_command(app: &tauri::AppHandle) -> Result<(PathBuf, Vec<String>, PathBuf), String> {
    if cfg!(debug_assertions) {
        let (exe, args, cwd) = dev_backend_command();
        if exe.exists() {
            return Ok((exe, args, cwd));
        }
    }

    if let Ok(app_exe) = std::env::current_exe() {
        if let Some(dir) = app_exe.parent() {
            if let Some(sidecar) = find_sidecar_in_dir(dir) {
                let runtime_dir = app
                    .path()
                    .app_data_dir()
                    .map_err(|e| format!("Failed to resolve app data dir: {e}"))?;
                std::fs::create_dir_all(&runtime_dir)
                    .map_err(|e| format!("Failed to create runtime dir: {e}"))?;
                return Ok((sidecar, vec![], runtime_dir));
            }

            let resources_dir = dir.join("resources");
            if let Some(sidecar) = find_sidecar_in_dir(&resources_dir) {
                let runtime_dir = app
                    .path()
                    .app_data_dir()
                    .map_err(|e| format!("Failed to resolve app data dir: {e}"))?;
                std::fs::create_dir_all(&runtime_dir)
                    .map_err(|e| format!("Failed to create runtime dir: {e}"))?;
                return Ok((sidecar, vec![], runtime_dir));
            }
        }
    }

    let (exe, args, cwd) = dev_backend_command();
    Ok((exe, args, cwd))
}

fn start_backend_inner(app: &tauri::AppHandle, state: &tauri::State<BackendState>) -> Result<String, String> {
    let mut guard = state.0.lock().unwrap();
    if let Some(child) = guard.as_mut() {
        if matches!(child.try_wait(), Ok(None)) {
            emit_debug(app, "info", "backend", "start_backend skipped: already running");
            return Ok("already_running".into());
        }
        *guard = None;
    }

    let (exe, args, cwd) = find_backend_command(app)?;
    emit_debug(
        app,
        "info",
        "backend",
        format!("starting backend with {}", exe.display()),
    );
    let child = Command::new(&exe)
        .args(&args)
        .current_dir(&cwd)
        .env("CLIO_RUNTIME_DIR", &cwd)
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .map_err(|e| format!("Failed to start backend: {e}"))?;

    let mut child = child;
    if let Some(stdout) = child.stdout.take() {
        let app_handle = app.clone();
        std::thread::spawn(move || {
            for line in BufReader::new(stdout).lines().map_while(Result::ok) {
                if !line.trim().is_empty() {
                    emit_debug(&app_handle, "info", "backend-stdout", line);
                }
            }
        });
    }
    if let Some(stderr) = child.stderr.take() {
        let app_handle = app.clone();
        std::thread::spawn(move || {
            for line in BufReader::new(stderr).lines().map_while(Result::ok) {
                if !line.trim().is_empty() {
                    emit_debug(&app_handle, "warn", "backend-stderr", line);
                }
            }
        });
    }

    emit_debug(app, "info", "backend", format!("backend spawned with pid {}", child.id()));
    *guard = Some(child);
    Ok("started".into())
}

fn stop_backend_inner_with_app(app: Option<&tauri::AppHandle>, state: &tauri::State<BackendState>) -> Result<(), String> {
    let mut guard = state.0.lock().unwrap();
    if let Some(mut child) = guard.take() {
        if let Some(app) = app {
            emit_debug(app, "info", "backend", format!("stopping backend pid {}", child.id()));
        }
        #[cfg(target_os = "windows")]
        {
            let status = Command::new("taskkill")
                .args(["/PID", &child.id().to_string(), "/T", "/F"])
                .status();
            match status {
                Ok(exit_status) if exit_status.success() => {
                    if let Some(app) = app {
                        emit_debug(app, "info", "backend", "taskkill /T /F succeeded");
                    }
                }
                _ => {
                    child.kill().map_err(|e| e.to_string())?;
                    if let Some(app) = app {
                        emit_debug(app, "warn", "backend", "taskkill failed; fallback child.kill() used");
                    }
                }
            }
        }
        #[cfg(not(target_os = "windows"))]
        {
            child.kill().map_err(|e| e.to_string())?;
        }
        let mut waited = false;
        for _ in 0..20 {
            match child.try_wait() {
                Ok(Some(_)) => {
                    waited = true;
                    break;
                }
                Ok(None) => thread::sleep(std::time::Duration::from_millis(100)),
                Err(_) => break,
            }
        }
        if let Some(app) = app {
            if waited {
                emit_debug(app, "info", "backend", "backend process exit observed");
            } else {
                emit_debug(app, "warn", "backend", "backend process did not report exit in time; continuing shutdown");
            }
        }
    }
    Ok(())
}

fn stop_backend_inner(state: &tauri::State<BackendState>) -> Result<(), String> {
    stop_backend_inner_with_app(None, state)
}

#[tauri::command]
fn launch_pet(app: tauri::AppHandle) -> Result<(), String> {
    launch_pet_impl(app)
}

#[tauri::command]
fn close_pet(app: tauri::AppHandle) -> Result<(), String> {
    if let Some(window) = app.get_webview_window("pet") {
        window.close().map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[tauri::command]
fn get_pet_running(app: tauri::AppHandle) -> Result<bool, String> {
    match app.get_webview_window("pet") {
        Some(window) => window.is_visible().map_err(|e| e.to_string()),
        None => Ok(false),
    }
}

#[tauri::command]
fn pet_window_ready(app: tauri::AppHandle) -> Result<(), String> {
    if let Some(window) = app.get_webview_window("pet") {
        emit_debug(&app, "info", "pet-window", "pet_window_ready received; showing pet window");
        window.show().map_err(|e| e.to_string())?;
        window.set_focus().map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[tauri::command]
fn show_control_panel(app: tauri::AppHandle) {
    show_control_window(&app);
}

fn shutdown_app(app: &tauri::AppHandle) {
    emit_debug(app, "info", "app", "shutdown_app invoked");

    if let Some(window) = app.get_webview_window("pet") {
        let _ = window.close();
    }
    if let Some(window) = app.get_webview_window("control") {
        let _ = window.destroy();
    }

    let state = app.state::<BackendState>();
    let _ = stop_backend_inner_with_app(Some(app), &state);

    app.exit(0);
    std::process::exit(0);
}

#[tauri::command]
fn quit_app(app: tauri::AppHandle) {
    shutdown_app(&app);
}

#[tauri::command]
fn restart_backend(app: tauri::AppHandle, state: tauri::State<BackendState>) -> Result<(), String> {
    emit_debug(&app, "info", "backend", "restart_backend invoked");
    stop_backend_inner_with_app(Some(&app), &state)?;
    start_backend_inner(&app, &state)?;
    Ok(())
}

#[tauri::command]
fn get_debug_logs(state: tauri::State<DebugState>) -> Vec<DebugEvent> {
    state.0.lock().unwrap().clone()
}

fn launch_pet_impl(app: tauri::AppHandle) -> Result<(), String> {
    if let Some(window) = app.get_webview_window("pet") {
        emit_debug(&app, "info", "pet-window", "existing pet window found; showing");
        window.show().map_err(|e| e.to_string())?;
        window.set_focus().map_err(|e| e.to_string())?;
    } else {
        emit_debug(&app, "info", "pet-window", "creating pet window");
        tauri::WebviewWindowBuilder::new(&app, "pet", tauri::WebviewUrl::App("/#/pet".into()))
            .title("")
            .inner_size(160.0, 220.0)
            .resizable(false)
            .transparent(true)
            .background_color(Color(0, 0, 0, 0))
            .decorations(false)
            .shadow(false)
            .always_on_top(true)
            .skip_taskbar(true)
            .build()
            .map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[tauri::command]
fn start_backend(app: tauri::AppHandle, state: tauri::State<BackendState>) -> Result<String, String> {
    start_backend_inner(&app, &state)
}

#[tauri::command]
fn stop_backend(app: tauri::AppHandle, state: tauri::State<BackendState>) -> Result<(), String> {
    stop_backend_inner_with_app(Some(&app), &state)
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

#[tauri::command]
fn pick_watch_directory() -> Option<String> {
    rfd::FileDialog::new()
        .pick_folder()
        .map(|path| path.display().to_string())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(BackendState(Mutex::new(None)))
        .manage(DebugState(Mutex::new(Vec::new())))
        .setup(|app| {
            let backend_state = app.state::<BackendState>();
            let app_handle = app.handle().clone();
            let _ = start_backend_inner(&app_handle, &backend_state);

            let show_control = MenuItem::with_id(app, "show_control", "Show Control Panel", true, None::<&str>)?;
            let hide_control = MenuItem::with_id(app, "hide_control", "Hide Control Panel", true, None::<&str>)?;
            let sep1 = PredefinedMenuItem::separator(app)?;
            let start_backend_item = MenuItem::with_id(app, "start_backend", "Start Backend", true, None::<&str>)?;
            let stop_backend_item = MenuItem::with_id(app, "stop_backend", "Stop Backend", true, None::<&str>)?;
            let restart_backend_item = MenuItem::with_id(app, "restart_backend", "Restart Backend", true, None::<&str>)?;
            let sep2 = PredefinedMenuItem::separator(app)?;
            let launch_pet_item = MenuItem::with_id(app, "launch_pet", "Launch Pet", true, None::<&str>)?;
            let stop_pet = MenuItem::with_id(app, "stop_pet", "Stop Pet", true, None::<&str>)?;
            let sep3 = PredefinedMenuItem::separator(app)?;
            let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;

            let menu = Menu::with_items(
                app,
                &[
                    &show_control,
                    &hide_control,
                    &sep1,
                    &start_backend_item,
                    &stop_backend_item,
                    &restart_backend_item,
                    &sep2,
                    &launch_pet_item,
                    &stop_pet,
                    &sep3,
                    &quit,
                ],
            )?;

            let tray = TrayIconBuilder::new()
                .icon(tauri::image::Image::from_bytes(include_bytes!("../icons/tray.png"))?)
                .menu(&menu)
                .show_menu_on_left_click(false)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "show_control" => show_control_window(app),
                    "hide_control" => hide_control_window(app),
                    "start_backend" => {
                        let state = app.state::<BackendState>();
                        let _ = start_backend_inner(app, &state);
                    }
                    "stop_backend" => {
                        let state = app.state::<BackendState>();
                        let _ = stop_backend_inner(&state);
                    }
                    "restart_backend" => {
                        let state = app.state::<BackendState>();
                        let _ = stop_backend_inner(&state);
                        let _ = start_backend_inner(app, &state);
                    }
                    "launch_pet" => {
                        let _ = launch_pet_impl(app.clone());
                    }
                    "stop_pet" => {
                        if let Some(window) = app.get_webview_window("pet") {
                            let _ = window.close();
                        }
                    }
                    "quit" => {
                        shutdown_app(app);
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
            restart_backend,
            get_debug_logs,
            get_backend_running,
            get_pet_running,
            pet_window_ready,
            show_control_panel,
            quit_app,
            pick_watch_directory,
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
