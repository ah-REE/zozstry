import sys
import os
import socket
import json

def is_admin_linux():
    return os.geteuid() == 0

def is_admin_windows():
    import ctypes
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def handle_tools(command):
    """Linux only: check for the system tools Zozstry needs, or install them.

    --check-tools restore      Tools for "Restore Drive"
    --check-tools flash ISO    Tools for writing this image
    --install-tools            Install everything Zozstry can use (needs root)
    """
    import linux_core
    import linux_deps

    if command == "--check-tools":
        job = sys.argv[2]
        if job == "flash":
            job = "windows-image" if linux_core.may_be_windows_image(sys.argv[3]) else "linux-image"
        print(json.dumps(linux_deps.check(job)))
        return

    try:
        for job in linux_deps.TOOLS_FOR:
            linux_deps.require(job, install=True, report=print)
        print("All tools are installed.")
    except linux_deps.MissingTools as e:
        sys.exit(str(e))

if __name__ == "__main__":
    # Determine current operating system
    is_linux = sys.platform.startswith("linux")

    if is_linux:
        import linux_deps
        linux_deps.prepare_environment()

    # IPC Socket setup for Tauri communication
    ipc_socket = None
    if "--ipc" in sys.argv:
        idx = sys.argv.index("--ipc")
        port = int(sys.argv[idx + 1])
        sys.argv.pop(idx)
        sys.argv.pop(idx)
        
        ipc_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        ipc_socket.connect(("127.0.0.1", port))

    command = sys.argv[1] if len(sys.argv) > 1 else None

    if is_linux and command in ["--check-tools", "--install-tools"]:
        handle_tools(command)

    elif command in ["--flash", "--restore"]:
        
        # --- PRIVILEGE ESCALATION ROUTER ---
        if is_linux and not is_admin_linux():
            # Ask for the password, then run this engine again as root
            import linux_root
            sys.exit(linux_root.run_as_root(sys.argv[1:]))

        elif not is_linux and not is_admin_windows():
            # Trigger Windows UAC prompt
            import ctypes
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.bind(("127.0.0.1", 0))
            server.listen(1)
            bridge_port = server.getsockname()[1]

            params = ' '.join([f'"{arg}"' for arg in sys.argv[1:]])
            params += f' --ipc {bridge_port}'

            if getattr(sys, 'frozen', False):
                exe_path = sys.executable
                exe_params = params
            else:
                script = os.path.abspath(sys.argv[0])
                exe_path = sys.executable
                exe_params = f'"{script}" {params}'

            ret = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe_path, exe_params, None, 0)
            if int(ret) <= 32:
                print(json.dumps({"error": "Admin privileges required. UAC prompt was rejected."}))
                sys.exit(1)
            
            server.settimeout(15.0)
            try:
                conn, _ = server.accept()
                with conn, conn.makefile('r', encoding='utf-8') as f:
                    for line in f:
                        print(line.strip())
                        sys.stdout.flush()
            except socket.timeout:
                print(json.dumps({"error": "Failed to establish secure IPC bridge with elevated process."}))
            sys.exit(0)

        # --- HARDWARE EXECUTION ROUTER ---
        if command == "--flash":
            verify_flag = "--verify" in sys.argv
            force_gpt_flag = "--force-gpt" in sys.argv
            install_tools_flag = "--install-tools" in sys.argv
            persistent_mb = 0
            if "--persistent" in sys.argv:
                try:
                    p_idx = sys.argv.index("--persistent")
                    persistent_mb = int(sys.argv[p_idx + 1])
                except: pass
            
            if is_linux:
                import linux_core
                linux_core.set_ipc_socket(ipc_socket)
                linux_core.flash_drive(sys.argv[2], sys.argv[3], verify=verify_flag, force_gpt=force_gpt_flag, persistent_mb=persistent_mb, install_tools=install_tools_flag)
            else:
                import windows_core
                windows_core.set_ipc_socket(ipc_socket)
                windows_core.flash_drive(sys.argv[2], sys.argv[3], verify=verify_flag, force_gpt=force_gpt_flag, persistent_mb=persistent_mb)

        elif command == "--restore":
            if is_linux:
                import linux_core
                linux_core.set_ipc_socket(ipc_socket)
                linux_core.restore_drive(sys.argv[2], install_tools="--install-tools" in sys.argv)
            else:
                import windows_core
                windows_core.set_ipc_socket(ipc_socket)
                windows_core.restore_drive(sys.argv[2])

    else:
        # Check USB Drives (Does not require Admin privileges)
        if is_linux:
            import linux_core
            print(json.dumps(linux_core.get_usb_drives(), indent=4))
        else:
            import windows_core
            print(json.dumps(windows_core.get_usb_drives(), indent=4))