# Karmdeep Singh
# Ultra Instinct Rover Project
# Follow-Me Autonomous Mode

## Main Function: Uses a USB camera and OpenCV's built-in HOG person detector
## to keep a person centered in frame (steering), and the front HC-SR04
## ultrasonic sensor (reused from Obstacle_Advoidance.py) to hold a following
## distance. No marker or special clothing required.

## Requires: pip install opencv-python

## Components (in addition to the base rover build described in the README)

# 1. USB Camera, mounted facing forward

import cv2
import time
import RPi.GPIO as GPIO
from Obstacle_Advoidance import forward, left_rotate, right_rotate, stop, F_TRIG, F_ECHO

########################## Tunable Parameters ##############################

FOLLOW_DISTANCE_CM = 60      # front sensor: move forward if the gap exceeds this
CENTER_TOLERANCE_PX = 60     # dead-zone width (pixels) before steering kicks in
LOST_PERSON_TIMEOUT = 1.5    # seconds without a detection before stopping
LOOP_DELAY = 0.2             # seconds between action decisions

CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

########################## Person Detector Setup ############################

hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

########################## Front Distance Function ###########################

# Mirrors the front-sensor logic inside Obstacle_Advoidance.obstacle_avoidance(),
# pulled out here so it can be polled on its own during the follow loop.

def front_distance():
    GPIO.setup(F_TRIG, GPIO.OUT)
    GPIO.setup(F_ECHO, GPIO.IN)
    GPIO.output(F_TRIG, False)
    time.sleep(0.01)
    GPIO.output(F_TRIG, True)

    time.sleep(0.00001)

    GPIO.output(F_TRIG, False)
    pulse_start = time.time()
    timeout = pulse_start + 0.04
    while GPIO.input(F_ECHO) == 0 and pulse_start < timeout:
        pulse_start = time.time()

    pulse_end = time.time()
    timeout = pulse_end + 0.04
    while GPIO.input(F_ECHO) == 1 and pulse_end < timeout:
        pulse_end = time.time()

    pulse_duration = pulse_end - pulse_start
    return pulse_duration * 17150

########################## Person Detection Function #########################

def find_person(frame):
    """Returns the centroid x-position of the largest detected person, or None"""
    boxes, weights = hog.detectMultiScale(frame, winStride=(8, 8), padding=(8, 8), scale=1.05)

    if len(boxes) == 0:
        return None

    # Track the largest bounding box (closest / most prominent person)
    x, y, w, h = max(boxes, key=lambda b: b[2] * b[3])
    return x + w // 2

########################## Follow-Me Main Loop ###############################

def follow_me():
    camera = cv2.VideoCapture(CAMERA_INDEX)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    frame_center = FRAME_WIDTH // 2
    last_seen = time.time()

    try:
        while True:
            ret, frame = camera.read()
            if not ret:
                continue

            person_x = find_person(frame)

            if person_x is None:
                if time.time() - last_seen > LOST_PERSON_TIMEOUT:
                    stop()
                continue

            last_seen = time.time()
            offset = person_x - frame_center

            # Steering takes priority: rotate toward the person if off-center
            if offset > CENTER_TOLERANCE_PX:
                right_rotate()
            elif offset < -CENTER_TOLERANCE_PX:
                left_rotate()
            else:
                # Person is centered: hold following distance with the front sensor
                if front_distance() > FOLLOW_DISTANCE_CM:
                    forward()
                else:
                    stop()

            time.sleep(LOOP_DELAY)
    finally:
        camera.release()

if __name__ == '__main__':
    try:
        follow_me()
    except KeyboardInterrupt:
        stop()
        pass
