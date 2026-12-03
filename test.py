import time
from pymata4 import pymata4

us1TriggerPin, us1EchoPin = 2, 3
us2TriggerPin, us2EchoPin = 7, 8
tl1Pins = [4, 5, 6]     # [red, yellow, green]
tl2Pins = [9, 10, 11]
names = ["red", "yellow", "green"]

board = pymata4.Pymata4()

for pin in tl1Pins + tl2Pins:
    board.set_pin_mode_digital_output(pin)
board.set_pin_mode_sonar(us1TriggerPin, us1EchoPin)
board.set_pin_mode_sonar(us2TriggerPin, us2EchoPin)

def all_off():
    for pin in tl1Pins + tl2Pins:
        board.digital_write(pin, 0)

# --- LED test: one at a time, so you can see which is dead ---
for label, pins in (("TL1", tl1Pins), ("TL2", tl2Pins)):
    for name, pin in zip(names, pins):
        print(f"{label} {name} (pin {pin})")
        board.digital_write(pin, 1)
        time.sleep(0.7)
        board.digital_write(pin, 0)

# --- all on together (checks ground/rail problems) ---
print("All ON")
for pin in tl1Pins + tl2Pins:
    board.digital_write(pin, 1)
time.sleep(2)
all_off()

# --- sensor test: wave your hand in front of each one ---
print("Sensors: Ctrl+C to stop")
try:
    while True:
        d1 = board.sonar_read(us1TriggerPin)[0]
        d2 = board.sonar_read(us2TriggerPin)[0]
        print(f"US1: {d1:6.1f} cm   US2: {d2:6.1f} cm")
        time.sleep(0.3)
except KeyboardInterrupt:
    all_off()
    board.shutdown()