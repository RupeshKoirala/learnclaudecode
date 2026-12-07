import legacy

ABSOLUTE_ZERO_C = -273.15


def c_to_f(celsius):
    return round(celsius * 9 / 5 + 32, 2)


def f_to_c(fahrenheit):
    return round((fahrenheit - 32) * 5 / 9, 2)


def clamp_celsius(celsius, lo, hi):
    return legacy.clamp(max(celsius, ABSOLUTE_ZERO_C), lo, hi)
