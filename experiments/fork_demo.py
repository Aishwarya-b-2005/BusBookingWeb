import os
import time

print("Before fork")

pid = os.fork()

if pid > 0:
    print("I am the Parent Process")
    print("Parent PID:", os.getpid())
    print("Child PID:", pid)
    
    # Parent blocks here until the child finishes
    finished_pid, status = os.wait()
    os.wait()
    print(f"Child {finished_pid} exited with status {status}")

elif pid == 0:
    print("I am the Child Process")
    print("Child PID:", os.getpid())
    print("Parent PID (before sleep):", os.getppid())
    
    time.sleep(2)
    
    print("Child waking up...")

print("Process execution completed:", os.getpid())