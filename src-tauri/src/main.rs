#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::env;
use std::fs::File;
use std::path::PathBuf;
use tauri::{AppHandle, Emitter};
use tauri_plugin_shell::process::CommandEvent;
use tauri_plugin_shell::ShellExt;

/// The engine stops when it finds this file.
fn cancel_flag() -> PathBuf {
    // On Linux the engine runs as root, and it always looks in /tmp.
    let folder = if cfg!(target_os = "linux") {
        PathBuf::from("/tmp")
    } else {
        env::temp_dir()
    };
    folder.join("zozstry_cancel.flag")
}

/// Run the engine once and return what it printed.
async fn ask_engine(app_handle: &AppHandle, args: Vec<String>) -> Result<String, String> {
    let output = app_handle
        .shell()
        .sidecar("zozstry-core")
        .map_err(|e| e.to_string())?
        .args(args)
        .output()
        .await
        .map_err(|e| format!("Failed to start the engine: {}", e))?;

    if output.status.success() {
        Ok(String::from_utf8_lossy(&output.stdout).to_string())
    } else {
        Err(String::from_utf8_lossy(&output.stderr).to_string())
    }
}

/// True for the engine's last message: an error, or 100 percent.
fn is_result(line: &str) -> bool {
    serde_json::from_str::<serde_json::Value>(line)
        .map(|message| message.get("error").is_some() || message["progress"] == 100)
        .unwrap_or(false)
}

/// Start the engine and pass every line it prints to the window.
/// The engine asks for administrator rights by itself, on Windows and on Linux.
fn run_engine(app_handle: AppHandle, args: Vec<String>) -> Result<(), String> {
    let (mut events, _child) = app_handle
        .shell()
        .sidecar("zozstry-core")
        .map_err(|e| e.to_string())?
        .args(args)
        .spawn()
        .map_err(|e| format!("Failed to start the engine: {}", e))?;

    tauri::async_runtime::spawn(async move {
        let mut has_result = false;
        let mut last_error = String::new();

        while let Some(event) = events.recv().await {
            match event {
                CommandEvent::Stdout(line) => {
                    let line = String::from_utf8_lossy(&line).to_string();
                    has_result |= is_result(&line);
                    let _ = app_handle.emit("flash-progress", line);
                }
                CommandEvent::Stderr(line) => {
                    let line = String::from_utf8_lossy(&line).trim().to_string();
                    if !line.is_empty() {
                        last_error = line;
                    }
                }
                _ => {}
            }
        }

        // Without this, the window would wait forever for an engine that crashed.
        if !has_result {
            let error = format!("The engine stopped before it finished. {}", last_error);
            let message = serde_json::json!({ "error": error.trim() });
            let _ = app_handle.emit("flash-progress", message.to_string());
        }
    });

    Ok(())
}

#[tauri::command]
async fn get_usb_drives(app_handle: AppHandle) -> Result<String, String> {
    ask_engine(&app_handle, vec![]).await
}

/// List the system tools that a job needs and this computer doesn't have.
/// Every job starts here, so this also forgets a cancel from an earlier job.
/// A cancel sent after this point stops the engine before it touches the drive.
#[tauri::command]
async fn check_tools(
    app_handle: AppHandle,
    job: String,
    iso_path: Option<String>,
) -> Result<String, String> {
    let _ = std::fs::remove_file(cancel_flag());

    if cfg!(target_os = "windows") {
        return Ok(r#"{"missing":[]}"#.to_string());
    }

    let mut args = vec!["--check-tools".to_string(), job];
    args.extend(iso_path);
    ask_engine(&app_handle, args).await
}

#[tauri::command]
async fn flash_drive(
    app_handle: AppHandle,
    device_id: String,
    iso_path: String,
    verify: bool,
    force_gpt: bool,
    persistent_storage: u32,
    install_tools: bool,
) -> Result<(), String> {
    let mut args = vec!["--flash".to_string(), device_id, iso_path];

    if verify {
        args.push("--verify".to_string());
    }
    if force_gpt {
        args.push("--force-gpt".to_string());
    }
    if persistent_storage > 0 {
        let persistent_mb = persistent_storage * 1024;
        args.push("--persistent".to_string());
        args.push(persistent_mb.to_string());
    }
    if install_tools {
        args.push("--install-tools".to_string());
    }

    run_engine(app_handle, args)
}

#[tauri::command]
async fn restore_drive(
    app_handle: AppHandle,
    device_id: String,
    install_tools: bool,
) -> Result<(), String> {
    let mut args = vec!["--restore".to_string(), device_id];

    if install_tools {
        args.push("--install-tools".to_string());
    }

    run_engine(app_handle, args)
}

#[tauri::command]
fn cancel_flash() -> Result<(), String> {
    match File::create(cancel_flag()) {
        Ok(_) => Ok(()),
        Err(e) => Err(format!("Failed to execute cancel order: {}", e)),
    }
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_dialog::init())
        .invoke_handler(tauri::generate_handler![
            get_usb_drives,
            check_tools,
            flash_drive,
            restore_drive,
            cancel_flash
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
