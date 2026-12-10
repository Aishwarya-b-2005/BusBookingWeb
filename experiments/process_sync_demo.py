import multiprocessing
import time

def bookseat(cust,seatstatus,lock):
    with lock:
        print(f"customer {cust} acquired lock")
        if seatstatus.value == 0:
            time.sleep(2)
            seatstatus.value = 1
            print(f"Customer {cust} booked seat")
        else:
            print("seat not available")
    print(cust,"released lock")

if __name__ == '__main__':
    seatstatus = multiprocessing.Value('i',0);
    lock = multiprocessing.Lock()
    p1 = multiprocessing.Process(target=bookseat,args=('cust1',seatstatus,lock))
    p2 = multiprocessing.Process(target=bookseat,args=('cust2',seatstatus,lock))

    p1.start()
    p2.start()

    p1.join()
    p2.join()
    print("\nFinal Seat Status:", seatstatus.value)