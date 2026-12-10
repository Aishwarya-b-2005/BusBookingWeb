import threading
import time
import os

cust = ['cust1','cust2','cust3']

def process_booking(cust):
    print(f"Customer {cust} started booking...")
    print(f"Process ID: ",os.getpid())
    print(f"Thread id: ",threading.get_ident())
    time.sleep(2)
    print(f"Customer {cust} done booking")

print("---------seq-------")

start = time.time()
for c in cust:
    process_booking(c)
end = time.time()

print("Sequential execution time:", end - start)


print("-------parallel---------")
start = time.time();
threads = []

for c in cust:
    t = threading.Thread(target=process_booking,args=(c,))
    threads.append(t)
    t.start()

for t in threads:
    t.join()

end = time.time()
print("Parallel execution time: ",end-start)

