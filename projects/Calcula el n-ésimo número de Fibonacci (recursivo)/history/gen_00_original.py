def calculate_sum(number):
    """Calcula la suma de los dígitos de un número entero."""
    result = sum(int(digit) for digit in str(abs(number)))
    return result