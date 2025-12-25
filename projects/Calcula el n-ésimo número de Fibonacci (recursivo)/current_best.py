def calculate_sum(number):
    num = abs(number)
    total_sum = 0
    while num > 0:
        total_sum += num % 10
        num //= 10
    return total_sum