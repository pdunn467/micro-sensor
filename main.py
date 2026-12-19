from microbit import *

ADDR = 0x76  # try 0x77 if the chip ID check fails


def rd(reg, n):
    i2c.write(ADDR, bytes([reg]), repeat=True)
    return i2c.read(ADDR, n)


def wr(reg, val):
    i2c.write(ADDR, bytes([reg, val]))


def s8(b):
    return b - 256 if b > 127 else b


def s16(v):
    return v - 65536 if v > 32767 else v


# Wired to the big ring pads: SDA = pin0, SCL = pin1
# For pins 20/19 use: i2c.init()
i2c.init(freq=100000, sda=pin0, scl=pin1)

try:
    ok = rd(0xD0, 1)[0] == 0x61
except OSError:
    ok = False

if not ok:
    while True:
        display.scroll("No BME688")
        sleep(1000)

# Temperature calibration
c = rd(0x8A, 3)
t2 = s16(c[0] | (c[1] << 8))
t3 = s8(c[2])
c = rd(0xE9, 2)
t1 = c[0] | (c[1] << 8)

# Humidity calibration
h = rd(0xE1, 8)
h1 = (h[2] << 4) | (h[1] & 0x0F)
h2 = (h[0] << 4) | (h[1] >> 4)
h3 = s8(h[3])
h4 = s8(h[4])
h5 = s8(h[5])
h6 = h[6]
h7 = s8(h[7])


def read():
    wr(0x72, 0x01)  # humidity x1
    wr(0x74, 0x25)  # temp x1, pressure x1, forced mode
    sleep(150)
    d = rd(0x22, 5)
    t_adc = (d[0] << 12) | (d[1] << 4) | (d[2] >> 4)
    h_adc = (d[3] << 8) | d[4]

    v1 = (t_adc >> 3) - (t1 << 1)
    v2 = (v1 * t2) >> 11
    v3 = (((v1 >> 1) * (v1 >> 1)) >> 12) * (t3 << 4) >> 14
    t_fine = v2 + v3
    ts = (t_fine * 5 + 128) >> 8
    temp = ts / 100

    a = h_adc - (h1 * 16) - ((ts * h3) // 200)
    b = (h2 * (((ts * h4) // 100)
         + (((ts * ((ts * h5) // 100)) >> 6) // 100)
         + (1 << 14))) >> 10
    c2 = a * b
    e = ((h6 << 7) + ((ts * h7) // 100)) >> 4
    f = ((c2 >> 14) * (c2 >> 14)) >> 10
    hum = ((((c2 + ((e * f) >> 1)) >> 10) * 1000) >> 12) / 1000
    return temp, max(0, min(100, hum))


mode = 0
while True:
    if button_a.was_pressed():
        mode = (mode + 1) % 2
    t, hu = read()
    if mode == 0:
        display.scroll("%.1fC" % t)
    else:
        display.scroll("%d%%" % hu)
