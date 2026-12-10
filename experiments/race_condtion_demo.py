# implemention race condition manually using barrier
import threading
import time

seat_status = 'Available'
booked = []

barrier = threading.Barrier(5)
seat_lock = threading.Lock()

# def booking(cust):
#     global seat_status 
#     print(cust, "checking seat")
#     if seat_status == 'Available':
#         print(cust," found seat available")
#         #barrier.wait() #without this only one thread gets the seat
#         seat_status = 'booked'
#         booked.append(cust)
#         print(cust," successfully booked the seat")

#     else:
#         print(cust, "seat unavailable")

def booking(cust):
    global seat_status 
    with seat_lock:
        print(cust, "checking seat")
        if seat_status == 'Available':
            print(cust," found seat available")
            
            seat_status = 'booked'
            booked.append(cust)
            print(cust," successfully booked the seat")

        else:
            print(cust, "seat unavailable")
    print(cust,"released seat lock")


t1 = threading.Thread(target=booking,args=('cust 1',))
t2 = threading.Thread(target=booking,args=('cust 2',))
t3 = threading.Thread(target=booking,args=('cust 3',))
t4 = threading.Thread(target=booking,args=('cust 4',))
t5 = threading.Thread(target=booking,args=('cust 5',))

t1.start()
t2.start()
t3.start()
t4.start()
t5.start()

t1.join()
t2.join()
t3.join()
t4.join()
t5.join()

print("\nFinal seat status:", seat_status)

print("Booked by:", booked)

print("Total successful bookings:", len(booked))