from pymata4 import pymata4
import time


"""
TODO : 
    - Replace Pins with actual number 
    - test the code 
    - final checks with AI
"""

# sensor pins (placeholders until the circuit diagram is done)
us1TriggerPin = 2
us1EchoPin = 3
us2TriggerPin = 7
us2EchoPin = 8

# sensor height above the model road in cm and real cm per model cm (placeholders)
mountHeightCm = 20
modelScale = 25

# light pins as [red, yellow, green] (placeholders)
tl1Pins = [4, 5, 6]
tl2Pins = [9, 10, 11]



# yellow 1 s, red 30 s, then green (1.R2, 1.R3)
lightSequence = [("yellow", 1), ("red", 10), ("green", None)]


# ask for the height limit, blank input = 4.0 m (1.R4)
defaultHeightLimit = 4.0
def get_height_limit():
    while True:
        heightInput = input("Enter the height limit in metres (blank = 4.0): ").strip()
        if heightInput == "":
            return defaultHeightLimit
        try:
            heightLimit = float(heightInput)
        except ValueError:
            print("Please enter a number")
            continue
        if heightLimit > 0:
            return heightLimit
        print("Please enter a number greater than 0")


# start a timer that lasts duration seconds
def start_timer(duration, now):
    return {"startTime": now, "duration": duration}


# check if a timer has finished
def timer_done(timer, now):
    if timer is None:
        return False
    elif now - timer["startTime"] >= timer["duration"]:
        return True
    else:
        return False


# make a light sequence that starts on startColour
def create_light_sequence(lightName, startColour):
    return {"lightName": lightName, "colour": startColour, "steps": [],
            "stepIndex": 0, "timer": None}


# start a new list of (colour, seconds) steps
def start_light_sequence(sequence, steps, now):
    sequence["steps"] = steps
    sequence["stepIndex"] = 0
    enter_step(sequence, now)


# show the current step's colour and start its timer
def enter_step(sequence, now):
    step = sequence["steps"][sequence["stepIndex"]]
    colour = step[0]
    seconds = step[1]
    sequence["colour"] = colour
    if seconds is None:
        sequence["timer"] = None
    else:
        sequence["timer"] = start_timer(seconds, now)


# move to the next step when its time is up and update the outputs
def update_light_sequence(sequence, now, outputs):
    stepChanged = False
    if timer_done(sequence["timer"], now):
        if sequence["stepIndex"] < len(sequence["steps"]) - 1:
            sequence["stepIndex"] += 1
            enter_step(sequence, now)
            stepChanged = True
        else:
            sequence["timer"] = None
    set_output_light(outputs, sequence["lightName"], sequence["colour"])
    return stepChanged


# make an outputs dictionary with every output off
def create_outputs(outputNames):
    outputs = {}
    for name in outputNames:
        outputs[name] = 0
    return outputs


# list the output names of one light, e.g. tl1Red, tl1Yellow, tl1Green
def light_output_names(lightName, hasYellow = True):
    if hasYellow:
        return [lightName + "Red", lightName + "Yellow", lightName + "Green"]
    return [lightName + "Red", lightName + "Green"]


# record one colour of a light as on and the others as off
def set_output_light(outputs, lightName, colour):
    for lamp in ("Red", "Yellow", "Green"):
        outputName = lightName + lamp
        if outputName in outputs:
            if lamp.lower() == colour:
                outputs[outputName] = 1
            else:
                outputs[outputName] = 0


# set up one ultrasonic sensor
def setup_sonar(board, triggerPin, echoPin):
    board.set_pin_mode_sonar(triggerPin, echoPin)


# read the sensor and return the vehicle height in metres
def read_vehicle_height(board, triggerPin, mountHeightCm, modelScale):
    distanceCm = board.sonar_read(triggerPin)[0]
    if distanceCm is None:
        return 0.0
    elif distanceCm <= 0:
        return 0.0
    elif distanceCm >= mountHeightCm:
        return 0.0
    else:
        return (mountHeightCm - distanceCm) * modelScale / 100.0


# return the current date and time as text
def timestamp():
    return time.strftime("%Y-%m-%d %H:%M:%S")


# turn on one colour of a light, turn the other two off
def set_light(board, lightPins, colour):
    colourIndex = {"red": 0, "yellow": 1, "green": 2}[colour]
    for index in range(3):
        if index == colourIndex:
            board.digital_write(lightPins[index], 1)
        else:
            board.digital_write(lightPins[index], 0)


# set light pins as outputs and start both lights on green
def setup_lights(board):
    for pin in tl1Pins + tl2Pins:
        board.set_pin_mode_digital_output(pin)
    set_light(board, tl1Pins, "green")
    set_light(board, tl2Pins, "green")


# set up US1 and US2 as ultrasonic sensors
def setup_sensors(board):
    setup_sonar(board, us1TriggerPin, us1EchoPin)
    setup_sonar(board, us2TriggerPin, us2EchoPin)


# turn every light pin off
def turn_off_lights(board):
    for pin in tl1Pins + tl2Pins:
        board.digital_write(pin, 0)


# set up everything, run the loop, and shut down safely on Ctrl+C
def main():
    # Ctrl+C at the prompt exits cleanly, nothing is connected yet
    try:
        heightLimit = get_height_limit()
    except KeyboardInterrupt:
        print("\nStopped before start-up")
        return
    print(f"Height limit set to {heightLimit} m")
    # stop with a clear message if no Arduino is found
    try:
        board = pymata4.Pymata4()
    except RuntimeError:
        print("Could not connect to the Arduino, check the USB cable and try again")
        return
    except KeyboardInterrupt:
        print("Stopped while connecting")
        return
    tl1Sequence = create_light_sequence("tl1", "green")
    tl1Outputs = create_outputs(light_output_names("tl1"))
    tl2Sequence = create_light_sequence("tl2", "green")
    tl2Outputs = create_outputs(light_output_names("tl2"))
    us1WasOver = False
    us2WasOver = False
    # remembers that US1 caught the vehicle until it reaches US2
    us1Detected = False
    try:
        setup_lights(board)
        setup_sensors(board)
        while True:
            now = time.time()
            # read the vehicle height under each sensor in metres
            us1Height = read_vehicle_height(board, us1TriggerPin, mountHeightCm, modelScale)
            us2Height = read_vehicle_height(board, us2TriggerPin, mountHeightCm, modelScale)

            # US1 detects an over-height vehicle: alert and start TL1 (1.R1, 1.R2)
            if us1Height >= heightLimit:
                us1Over = True
            else:
                us1Over = False
            # only count a new vehicle while TL1 is green, so sensor flicker can't restart the red
            if us1Over and not us1WasOver and tl1Sequence["colour"] == "green":
                print(f"Over-height vehicle at US1: {us1Height:.2f} m at {timestamp()}")
                start_light_sequence(tl1Sequence, lightSequence, now)
                set_light(board, tl1Pins, tl1Sequence["colour"])
                us1Detected = True
            us1WasOver = us1Over

            # US2 detects: TL1 too if US1 missed it, otherwise only TL2 (1.R3)
            if us2Height >= heightLimit:
                us2Over = True
            else:
                us2Over = False
            if us2Over and not us2WasOver:
                if not us1Detected:
                    start_light_sequence(tl1Sequence, lightSequence, now)
                    set_light(board, tl1Pins, tl1Sequence["colour"])
                start_light_sequence(tl2Sequence, lightSequence, now)
                set_light(board, tl2Pins, tl2Sequence["colour"])
                us1Detected = False
            us2WasOver = us2Over

            # move TL1 and TL2 to their next colour when their time is up
            if update_light_sequence(tl1Sequence, now, tl1Outputs):
                set_light(board, tl1Pins, tl1Sequence["colour"])
            if update_light_sequence(tl2Sequence, now, tl2Outputs):
                set_light(board, tl2Pins, tl2Sequence["colour"])

            # short pause so the loop doesn't run flat out
            # so the laptop doesnt over heat and lags
            time.sleep(0.05)
    except KeyboardInterrupt:
        print("Stopping SS1- User terminated")
        turn_off_lights(board)
        board.shutdown()


if __name__ == "__main__":
    main()
