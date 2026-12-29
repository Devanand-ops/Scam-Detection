
import psutil
import time


def main():

    print("===== BACKEND RESOURCE MONITOR =====")

    pid = int(input("Enter backend process ID: "))

    try:

        process = psutil.Process(pid)

        process.cpu_percent(interval=None)

        while True:

            cpu = process.cpu_percent(interval=1)

            memory = (
                process.memory_info().rss
                / (1024 * 1024)
            )

            print(
                f"CPU: {cpu:.2f}% | "
                f"RAM: {memory:.2f} MB",
                flush=True
            )

            time.sleep(1)

    except KeyboardInterrupt:

        print("\nMonitoring stopped.")

    except psutil.NoSuchProcess:

        print("Backend process not found.")

    except psutil.AccessDenied:

        print("Unable to access backend process.")


if __name__ == "__main__":

    main()
