sum_cache = {}

def calculate_sum(number):
    num = abs(number)
    if num in sum_cache:
        return sum_cache[num]
    
    total_sum = 0
    while num > 0:
        total_sum += num % 10
        num //= 10
    
    sum_cache[number] = total_sum
    return total_sum