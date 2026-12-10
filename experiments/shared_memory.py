# import multiprocessing


# counter = 0


# def increment_counter():

#     global counter

#     counter += 1

#     print(
#         "Child Process Counter:",
#         counter
#     )


# if __name__ == "__main__":

#     counter = 10

#     p = multiprocessing.Process(
#         target=increment_counter
#     )

#     p.start()

#     p.join()

#     print("Parent Process Counter:", counter)

import multiprocessing


def increment_counter(counter):

    counter.value += 1

    print(
        "Child Process Counter:",
        counter.value
    )


if __name__ == "__main__":

    counter = multiprocessing.Value('i', 10)

    p = multiprocessing.Process(
        target=increment_counter,
        args=(counter,)
    )

    p.start()

    p.join()

    print(
        "Parent Process Counter:",
        counter.value
    )