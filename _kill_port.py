import subprocess, re
result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
for line in result.stdout.splitlines():
    if ':8001' in line and ('LISTENING' in line or 'LISTEN' in line):
        parts = line.strip().split()
        pid = parts[-1]
        print(f"Killing PID {pid} (port 8001)")
        subprocess.run(['taskkill', '/F', '/PID', pid], capture_output=True)
