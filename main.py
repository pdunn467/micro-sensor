from microbit import *
import struct

ADDR = 0x76  # try 0x77 if the chip ID check fails

def rd(reg, n):
    i2c.write(ADDR, bytes([reg]), repeat=True)
    return i2c.read(ADDR, n)

def wr(reg, val):
    i2c.write(ADDR, bytes([reg, val]))

def s8(b):
    return b - 256 if b > 127 else b

i2c.init(freq=100000, sda=pin0, scl=pin1)

if rd(0xD0, 1)[0] != 0x61:
    display.scroll("No BME688")
    raise SystemExit

# Calibration
t2, t3 = struct.unpack('<hb', rd(0x8A, 3))
t1 = struct.unpack('<H', rd(0xE9, 2))[0]
h = rd(0xE1, 8)
h1 = (h[2] << 4) | (h[1] & 0x0F)
h2 = (h[0] << 4) | (h[1] >> 4)
h3, h4, h5, h7 = s8(h[3]), s8(h[4]), s8(h[5]), s8(h[7])
h6 = h[6]

def read():
    wr(0x72, 0x01)          # humidity x1
    wr(0x74, 0x25)          # temp x1, pressure x1, forced mode
    sleep(150)
    d = rd(0x22, 5)
    t_adc = (d[0] << 12) | (d[1] << 4) | (d[2] >> 4)
    h_adc = (d[3] << 8) | d[4]

    v1 = (t_adc >> 3) - (t1 << 1)
    v2 = (v1 * t2) >> 11
    v3 = (((v1 >> 1) * (v1 >> 1)) >> 12) * (t3 << 4) >> 14
    t_fine = v2 + v3
    temp = ((t_fine * 5 + 128) >> 8) / 100

    ts = (t_fine * 5 + 128) >> 8
    a = h_adc - (h1 * 16) - ((ts * h3) // 200)
    b = (h2 * (((ts * h4) // 100)
        + (((ts * ((ts * h5) // 100)) >> 6) // 100) + (1 << 14))) >> 10
    c = a * b
    e = ((h6 << 7) + ((ts * h7) // 100)) >> 4
    f = ((c >> 14) * (c >> 14)) >> 10
    hum = ((((c + ((e * f) >> 1)) >> 10) * 1000) >> 12) / 1000
    return temp, max(0, min(100, hum))

mode = 0
while True:
    if button_a.was_pressed():
        mode = (mode + 1) % 2
    t, hu = read()
    display.scroll("%.1fC" % t if mode == 0 else "%d%%" % hu)