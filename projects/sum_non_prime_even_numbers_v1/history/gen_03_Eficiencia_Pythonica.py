def sum_non_prime_even_numbers(N):
    import math
    
    def is_prime(num):
        if num < 2:
            return False
        for i in range(2, int(math.sqrt(num)) + 1):
            if num % i == 0:
                return False
        return True

    sum_result = 0
    count = 0
    number = 2

    while count < N:
        if not is_prime(number) and number % 2 == 0:
            sum_result += number
            count += 1
        number += 1

    return sum_result