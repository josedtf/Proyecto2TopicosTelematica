import subprocess
import sys


processes = []


def create_instance():

    process = subprocess.Popen(
        [sys.executable, "-m", "monitor_c.server"]
    )

    processes.append(process)

    print("[INSTANCE CREATED]")


def destroy_instance():

    if processes:

        process = processes.pop()

        process.terminate()

        print("[INSTANCE DESTROYED]")