def sum_non_prime_even_numbers(N):
    def is_prime(num, prime_cache):
        """Comprueba si un número es primo con memoización."""
        if num in prime_cache:
            return prime_cache[num]
        if num < 2:
            result = False
        else:
            result = True
            for i in range(2, int(num**0.5) + 1):
                if num % i == 0:
                    result = False
                    break
        prime_cache[num] = result
        return result

    prime_cache = {}
    sum_result = 0
    count = 0
    number = 2

    while count < N:
        if number % 2 == 0 and not is_prime(number, prime_cache):
            sum_result += number
            count += 1
        number += 1

    return sum_result