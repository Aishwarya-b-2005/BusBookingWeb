import psutil
import time
import argparse


def monitor_process(pid, duration=15):

    try:
        process = psutil.Process(pid)

    except psutil.NoSuchProcess:
        print("Flask process not found!")
        return

    print("\nBUSFLOW SYSTEM MONITOR")
    print("=" * 50)

    print("Process ID:", pid)
    print("Monitoring duration:", duration, "seconds")

    cpu_values = []
    ram_values = []
    virtual_memory_values = []
    idle_values = []

    for second in range(duration):

        try:
            # Process CPU usage
            cpu_usage = process.cpu_percent(interval=1)

            # Process memory usage
            memory = process.memory_info()

            # Physical memory in MB
            ram_mb = memory.rss / (1024 * 1024)

            # Virtual memory in MB
            virtual_mb = memory.vms / (1024 * 1024)

            # System CPU idle percentage
            cpu_times = psutil.cpu_times_percent(interval=None)
            idle_percentage = cpu_times.idle

            cpu_values.append(cpu_usage)
            ram_values.append(ram_mb)
            virtual_memory_values.append(virtual_mb)
            idle_values.append(idle_percentage)

            print(
                f"Second {second + 1:02d} | "
                f"CPU: {cpu_usage:.2f}% | "
                f"RAM: {ram_mb:.2f} MB | "
                f"Virtual Memory: {virtual_mb:.2f} MB | "
                f"System Idle: {idle_percentage:.2f}%"
            )

        except psutil.NoSuchProcess:
            print("Flask process stopped!")
            break

    if cpu_values:

        print("\nFINAL MONITORING REPORT")
        print("=" * 50)

        print("Average CPU Usage:",
              round(sum(cpu_values) / len(cpu_values), 2), "%")

        print("Maximum CPU Usage:",
              round(max(cpu_values), 2), "%")

        print("Average RAM Usage:",
              round(sum(ram_values) / len(ram_values), 2), "MB")

        print("Maximum Physical Memory:",
              round(max(ram_values), 2), "MB")

        print("Maximum Virtual Memory:",
              round(max(virtual_memory_values), 2), "MB")

        print("Average System CPU Idle:",
              round(sum(idle_values) / len(idle_values), 2), "%")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--duration", type=int, default=15)

    args = parser.parse_args()

    monitor_process(args.pid, args.duration)