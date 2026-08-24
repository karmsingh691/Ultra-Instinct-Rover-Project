# Karmdeep Singh
# Ultra Instinct Rover Project
# Bluetooth Control Server

## Main Function: Accepts a Bluetooth Classic (RFCOMM/SPP) connection from
## the companion Android app (see AndroidApp/) and maps single-character
## commands to the rover's existing motor functions.

## Requires: pip install pybluez
## The Pi must be paired with your phone beforehand -- see the "Remote
## Control via Android App" section of the README for the bluetoothctl
## pairing steps.

import bluetooth
from Obstacle_Advoidance import forward, backward, left_rotate, right_rotate, stop

########################## Command Protocol #################################

# The Android app sends a single ASCII character per command:
# F = forward, B = backward, L = left rotate, R = right rotate, S = stop

COMMANDS = {
    'F': forward,
    'B': backward,
    'L': left_rotate,
    'R': right_rotate,
    'S': stop,
}

SPP_UUID = "00001101-0000-1000-8000-00805F9B34FB"

########################## Bluetooth Server Loop #############################

def bluetooth_control():
    server_sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
    server_sock.bind(("", bluetooth.PORT_ANY))
    server_sock.listen(1)

    port = server_sock.getsockname()[1]
    bluetooth.advertise_service(
        server_sock,
        "UltraInstinctRover",
        service_id=SPP_UUID,
        service_classes=[SPP_UUID, bluetooth.SERIAL_PORT_CLASS],
        profiles=[bluetooth.SERIAL_PORT_PROFILE],
    )

    print("Waiting for Bluetooth connection on RFCOMM channel", port)

    # Accept new connections forever, so the app can reconnect after
    # walking out of range or the rover restarting
    while True:
        client_sock, client_info = server_sock.accept()
        print("Connected to", client_info)

        try:
            while True:
                data = client_sock.recv(1)
                if not data:
                    break

                action = COMMANDS.get(data.decode("utf-8").strip().upper())
                if action:
                    action()
        except (IOError, bluetooth.BluetoothError):
            pass
        finally:
            print("Disconnected from", client_info)
            stop()
            client_sock.close()

if __name__ == '__main__':
    try:
        bluetooth_control()
    except KeyboardInterrupt:
        stop()
        pass
