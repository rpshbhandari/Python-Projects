# Script to free a port on macOS or Linux by stopping the program that listens on it
import subprocess
import os
import signal
import sys


def get_pid_using_port(port):
    """Get the PIDs of the processes listening on the specified port."""
    try:
        # Only listeners: without -sTCP:LISTEN, lsof also lists clients such as an open browser
        result = subprocess.run(
            ['lsof', '-t', f'-iTCP:{port}', '-sTCP:LISTEN'], capture_output=True, text=True
        )
        return [int(pid) for pid in result.stdout.split()]
    except OSError as e:
        print(f"Error getting PID for port {port}: {e}")
        return []


def kill_process(pid) -> bool:
    """Ask the process with the specified PID to stop."""
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"Process {pid} stopped.")
        return True
    except OSError as e:
        print(f"Error stopping process {pid}: {e}")
        return False


def remove_port_binding(port) -> bool:
    """Remove port binding by stopping the processes listening on the port."""
    pids = get_pid_using_port(port)
    if not pids:
        print(f"No process found listening on port {port}.")
        return True
    return all([kill_process(pid) for pid in pids])


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1].isdigit() or not 1 <= int(sys.argv[1]) <= 65535:
        print("Usage: python remove_binding.py <port>")
        sys.exit(1)
    sys.exit(0 if remove_port_binding(int(sys.argv[1])) else 1)
