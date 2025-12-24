def sum_of_first_primes(n):
    primes = [2]
    for i in range(3, n+1, 2):
        is_prime = True
        for j in primes:
            if i % j == 0:
                is_prime = False
                break
        if is_prime:
            primes.append(i)
    return sum(primes[:n])