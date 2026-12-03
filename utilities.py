import time


# make an outputs dictionary with every output off
def create_outputs(outputNames):
    outputs = {}
    for name in outputNames:
        outputs[name] = 0
    return outputs


# set each mapped pin as a digital output and return the driver
def create_direct_driver(board, pinMap):
    for pin in pinMap.values():
        board.set_pin_mode_digital_output(pin)
    return {"mode": "direct", "pinMap": pinMap, "lastWritten": {}}


# list the output names of one light, e.g. tl1Red, tl1Yellow, tl1Green
def light_output_names(lightName, hasYellow=True):
    if hasYellow:
        return [lightName + "Red", lightName + "Yellow", lightName + "Green"]
    return [lightName + "Red", lightName + "Green"]


# turn on one colour of a light and turn the others off
def set_light(outputs, lightName, colour):
    for lamp in ("Red", "Yellow", "Green"):
        outputName = lightName + lamp
        if outputName in outputs:
            if lamp.lower() == colour:
                outputs[outputName] = 1
            else:
                outputs[outputName] = 0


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
    set_light(outputs, sequence["lightName"], sequence["colour"])
    return stepChanged


# hold a colour and cancel the running sequence
def set_light_colour(sequence, colour):
    sequence["steps"] = [(colour, None)]
    sequence["stepIndex"] = 0
    sequence["colour"] = colour
    sequence["timer"] = None


# check if a timed step is still counting down
def sequence_running(sequence):
    if sequence["timer"] is None:
        return False
    else:
        return True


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


# make a moving average filter
def create_moving_average(windowSize):
    return {"windowSize": windowSize, "readings": []}


# add a reading and return the average of the latest readings
def update_moving_average(movingAverage, newReading):
    readings = movingAverage["readings"]
    readings.append(newReading)
    if len(readings) > movingAverage["windowSize"]:
        readings.pop(0)
    return sum(readings) / len(readings)


# return the current date and time as text
def timestamp():
    return time.strftime("%Y-%m-%d %H:%M:%S")
