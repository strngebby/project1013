# Name : Youssef Elshazly (Team MB01)
# Last Modified : 3 Dec 2026
# version : 1
# Description : SS2 Tunnel Ave Control subsystem, standalone version.
#   TL4 and TL5 run a 20-10 second cycle, and PB1/PB2 start a pedestrian crossing
#   with PL1/PL2 green, then flashing red, then TL4 green again.
#   Spec features: 2.R1, 2.R2, 2.R3 (required features only).
#   Run with: python SS2.py, stop with Ctrl+C.

from pymata4 import pymata4
import time

# traffic light pins as [red, yellow, green] (placeholders until the circuit diagram is done)
# position 0 is always red, 1 yellow and 2 green, so one function can drive both lights
tl4Pins = [13, 12, 11]
tl5Pins = [10, 9, 8]

# pedestrian light pins as [red, green], PL1 and PL2 share them because they always match (placeholders)
plPins = [5 ,4]

# push button pins (placeholders), each button is wired between its pin and GND
pb1Pin = 7
pb2Pin = 6

# seconds for TL4 green, TL4 yellow, TL5 green, TL5 yellow (2.R3)
# one full cycle is 20 + 3 + 10 + 3 = 36 s
lightTimes = [20, 3, 10, 3]

# TL4 and TL5 colours in each of the four steps (2.R3)
# read them by position: step 0 is TL4 green and TL5 red, step 2 is TL4 red and TL5 green
# at least one light is red in every step, so both roads are never open together
tl4Colours = ["green", "yellow", "red", "red"]
tl5Colours = ["red", "red", "green", "yellow"]

# seconds for each part of the crossing (2.R1)
# wait after the press, pedestrian green, pedestrian red flashing
pressWait = 2
plGreenTime = 3
plFlashTime = 2

# seconds the pedestrian red light stays on or off while flashing, my choice as the spec gives none
plFlashGap = 0.25


# Sets the light pins as outputs and the buttons as pull-up inputs.
# Parameters: board (Pymata4): the connected board
# Returns: None
def setup_pins(board):
    # joining the three lists gives all eight light pins in one loop
    for pin in tl4Pins + tl5Pins + plPins:
        board.set_pin_mode_digital_output(pin)
    # the internal pull-up makes a button read 1 when up and 0 when pressed
    board.set_pin_mode_digital_input_pullup(pb1Pin)
    board.set_pin_mode_digital_input_pullup(pb2Pin)


# Turns on one colour of a traffic light and turns the other two off.
# Position 0 is always red, 1 yellow and 2 green, so one function drives both lights.
# Parameters: board (Pymata4): the connected board
#             lightPins (list): the light's [red, yellow, green] pins
#             colour (str): "red", "yellow" or "green"
# Returns: None
def set_light(board, lightPins, colour):
    # change the colour word into its position in lightPins
    colourIndex = {"red": 0, "yellow": 1, "green": 2}[colour]
    # write all three pins so an old colour can't stay on
    for index in range(3):
        if index == colourIndex:
            board.digital_write(lightPins[index], 1)
        else:
            board.digital_write(lightPins[index], 0)


# Sets the pedestrian lights PL1/PL2, which always show the same colour.
# Parameters: board (Pymata4): the connected board
#             colour (str): "red", "green" or "off" (off is the dark half of a flash)
# Returns: None
def set_pl(board, colour):
    if colour == "red":
        board.digital_write(plPins[0], 1)
        board.digital_write(plPins[1], 0)
    elif colour == "green":
        board.digital_write(plPins[0], 0)
        board.digital_write(plPins[1], 1)
    elif colour == "off":
        board.digital_write(plPins[0], 0)
        board.digital_write(plPins[1], 0)


# Shows the starting lights: TL4 green, TL5 red and the pedestrian lights red.
# Parameters: board (Pymata4): the connected board
# Returns: None
def set_starting_lights(board):
    set_light(board, tl4Pins, "green")
    set_light(board, tl5Pins, "red")
    set_pl(board, "red")


# Sets TL4 and TL5 to the colours of one cycle step (2.R3).
# Parameters: board (Pymata4): the connected board
#             step (int): the cycle step, 0 to 3
# Returns: None
def set_cycle_lights(board, step):
    set_light(board, tl4Pins, tl4Colours[step])
    set_light(board, tl5Pins, tl5Colours[step])


# Turns every light pin off, used before the board shuts down.
# Parameters: board (Pymata4): the connected board
# Returns: None
def turn_off_lights(board):
    for pin in tl4Pins + tl5Pins + plPins:
        board.digital_write(pin, 0)


# Connects, runs the light cycle and pedestrian crossing loop, and shuts down safely on Ctrl+C.
# Parameters: none
# Returns: None
def main():
    # stop with a clear message if no Arduino is found or Ctrl+C is pressed while connecting
    try:
        board = pymata4.Pymata4()
    except RuntimeError:
        print("Could not connect to the Arduino, check the USB cable and try again")
        return
    except KeyboardInterrupt:
        print("Stopped while connecting")
        return
    # starts True so the first readings don't count as a press
    # pymata4 shows 0 before the first real reading, and 0 means pressed
    buttonWasDown = True
    # True from an accepted press until the crossing ends, so extra presses are ignored
    crossingRequested = False
    # which of the four cycle steps the lights are on, 0 to 3
    # starts on the last step with no time left so the first pass moves to step 0
    cycleStep = 3
    # when the current cycle step started and how many seconds it lasts
    stepStartTime = 0
    stepDuration = 0
    # which part of the crossing is happening: none, wait, yellow, green or flashing
    crossingStage = "none"
    # when the current crossing stage started
    stageStartTime = 0
    # Ctrl+C anywhere below turns the lights off and shuts the board down
    try:
        setup_pins(board)
        # wait for the first readings to arrive
        time.sleep(1)
        set_starting_lights(board)
        # each pass checks every timer and the buttons, nothing in the loop waits
        while True:
            # save the time once so every check in this pass uses the same time
            now = time.time()

            # read the buttons, 0 = pressed and 1 = not pressed
            # digital_read gives the value and when it changed, [0] takes the value
            pb1Reading = board.digital_read(pb1Pin)[0]
            pb2Reading = board.digital_read(pb2Pin)[0]

            # move TL4 and TL5 to the next step when the time is up (2.R3)
            # only in none and wait, in the other stages the crossing controls TL4 and TL5
            if crossingStage == "none" or crossingStage == "wait":
                # compare how long this step has run with how long it should last
                if now - stepStartTime >= stepDuration:
                    cycleStep += 1
                    # after step 3 go back to step 0 so the cycle repeats
                    if cycleStep > 3:
                        cycleStep = 0
                    set_cycle_lights(board, cycleStep)
                    # start the timer for the new step
                    stepStartTime = now
                    stepDuration = lightTimes[cycleStep]

            # check if PB1 or PB2 is down right now
            if pb1Reading == 0 or pb2Reading == 0:
                buttonDown = True
            else:
                buttonDown = False

            # a new press is when the button was up last pass and is down now, so holding counts once
            if buttonDown and not buttonWasDown:
                buttonPressed = True
            else:
                buttonPressed = False
            # remember this pass's answer for the next pass
            buttonWasDown = buttonDown

            # only the first press counts until the crossing ends (2.R2)
            if buttonPressed and not crossingRequested:
                crossingRequested = True
                print("Pedestrian button pressed")
                # start the crossing and its 2 s timer
                crossingStage = "wait"
                stageStartTime = now

            # run the crossing one stage at a time, each stage moves on when its time is up (2.R1)
            if crossingStage == "wait":
                # wait 2 s after the press, the normal cycle keeps running meanwhile
                if now - stageStartTime >= pressWait:
                    # a green light turns yellow, a light already yellow finishes its own time
                    if cycleStep == 0 or cycleStep == 2:
                        # step 0 becomes 1 (TL4 yellow), step 2 becomes 3 (TL5 yellow)
                        cycleStep += 1
                        set_cycle_lights(board, cycleStep)
                        # restart the cycle timer so the yellow gets its full 3 s
                        stepStartTime = now
                        stepDuration = lightTimes[cycleStep]
                    crossingStage = "yellow"
            elif crossingStage == "yellow":
                # wait for the yellow to end, using the cycle's own timer
                if now - stepStartTime >= stepDuration:
                    # both road lights red before the pedestrians get green
                    set_light(board, tl4Pins, "red")
                    set_light(board, tl5Pins, "red")
                    set_pl(board, "green")
                    crossingStage = "green"
                    stageStartTime = now
            elif crossingStage == "green":
                # pedestrians cross for 3 s, then the red light starts flashing
                if now - stageStartTime >= plGreenTime:
                    set_pl(board, "red")
                    crossingStage = "flashing"
                    stageStartTime = now
            elif crossingStage == "flashing":
                # after 2 s, solid red, then TL4 green and the cycle restarts
                if now - stageStartTime >= plFlashTime:
                    set_pl(board, "red")
                    cycleStep = 0
                    set_cycle_lights(board, cycleStep)
                    # TL4 gets a full green from now
                    stepStartTime = now
                    stepDuration = lightTimes[cycleStep]
                    # give the lights back to the cycle and allow the next press
                    crossingStage = "none"
                    crossingRequested = False
                else:
                    # count the 0.25 s gaps since flashing began, even count = red on, odd = off
                    flashCount = int((now - stageStartTime) / plFlashGap)
                    if flashCount % 2 == 0:
                        set_pl(board, "red")
                    else:
                        set_pl(board, "off")

            # short pause so the loop runs about 20 times a second instead of flat out
            time.sleep(0.05)
    except KeyboardInterrupt:
        # turn every light off before the board is shut down, as the spec asks
        print("Stopping SS2 - User terminated")
        turn_off_lights(board)
        board.shutdown()


# run main only when this file is started directly, not when it is imported
if __name__ == "__main__":
    main()
