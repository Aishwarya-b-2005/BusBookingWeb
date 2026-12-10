import multiprocessing
import time
import os

def booking(cust):
    print(f"Customer {cust} is booking")
    print("Process ID: ",os.getpid())
    print("Parent process ID: ",os.getppid())
    time.sleep(2)
    print(f"{cust} done booking")

if __name__ == '__main__':
    process = []
    customer =['cust1','cust2','cust3']

    start = time.time()
    for c in customer:
        proc = multiprocessing.Process(target=booking,args=(c,))
        process.append(proc)
        proc.start()

    for p in process:
        p.join()

    end = time.time()

    print("Parallel time: ",end-start)

