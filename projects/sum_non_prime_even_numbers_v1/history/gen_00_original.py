def sum_non_prime_even_numbers(N):
    """
    Suma los primeros N números pares no primos.
    
    Parameters:
    N (int): El número de elementos a sumar.
    
    Returns:
    int: La suma de los N números pares no primos.
    """
    def is_prime(num):
        """Comprueba si un número es primo."""
        if num < 2:
            return False
        for i in range(2, int(num**0.5) + 1):
            if num % i == 0:
                return False
        return True

    sum_result = 0
    count = 0
    number = 2

    while count < N:
        if number % 2 == 0 and not is_prime(number):
            sum_result += number
            count += 1
        number += 1

    return sum_result