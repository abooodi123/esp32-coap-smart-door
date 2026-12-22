"""Smart door controller: asks a CoAP server before letting anyone in."""

import _thread
import time

import microcoapy
import neopixel
import network
from machine import Pin, PWM

import config

SERVER_PORT = 5683
DOOR_OPEN_S = 5
RESPONSE_TIMEOUT_MS = 3000
POLL_PERIOD_MS = 50

led = neopixel.NeoPixel(Pin(38, Pin.OUT), 1)

# Buttons stand in for the door sensors and read 0 while pressed
entry_sensor = Pin(15, Pin.IN, Pin.PULL_UP)
exit_sensor = Pin(16, Pin.IN, Pin.PULL_UP)

buzzer = PWM(Pin(7))
buzzer.freq(5000)
buzzer.duty_u16(0)


def set_led(r, g, b):
    led[0] = (r, g, b)
    led.write()


def close_door():
    set_led(255, 0, 0)
    buzzer.duty_u16(0)


def open_entry_door():
    set_led(0, 255, 0)
    buzzer.duty_u16(32768)


def open_exit_door():
    set_led(0, 200, 200)


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Connecting to Wi-Fi...")
        wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
        while not wlan.isconnected():
            time.sleep_ms(200)
    print("Wi-Fi connected:", wlan.ifconfig()[0])


def on_entry_response(packet, sender):
    answer = packet.payload.decode() if packet.payload else ""
    if answer == "ALLOW":
        print("ENTRY: access granted")
        open_entry_door()
        time.sleep(DOOR_OPEN_S)
        close_door()
    elif answer == "DENY":
        print("ENTRY: access denied, the store is full")


def on_exit_response(packet, sender):
    print("EXIT: recorded by the server")


def wait_for_trigger(sensor):
    while sensor.value() == 1:
        time.sleep_ms(10)


def wait_for_release(sensor):
    while sensor.value() == 0:
        time.sleep_ms(10)


def entry_loop():
    client = microcoapy.Coap()
    client.responseCallback = on_entry_response
    client.start(5685)

    while True:
        wait_for_trigger(entry_sensor)
        print("ENTRY: asking the server")
        client.get(config.SERVER_IP, SERVER_PORT, "entry")
        if not client.poll(RESPONSE_TIMEOUT_MS, POLL_PERIOD_MS):
            print("ENTRY: no answer, the door stays closed")
        wait_for_release(entry_sensor)


def exit_loop():
    client = microcoapy.Coap()
    client.responseCallback = on_exit_response
    client.start(5686)

    while True:
        wait_for_trigger(exit_sensor)

        # Leaving never needs permission, so the door opens before the server is told
        print("EXIT: opening the door")
        open_exit_door()
        time.sleep(DOOR_OPEN_S)
        close_door()

        client.post(config.SERVER_IP, SERVER_PORT, "exit", "EXITING", None,
                    microcoapy.COAP_CONTENT_FORMAT.COAP_TEXT_PLAIN)
        if not client.poll(RESPONSE_TIMEOUT_MS, POLL_PERIOD_MS):
            print("EXIT: no answer from the server")
        wait_for_release(exit_sensor)


def main():
    close_door()
    connect_wifi()
    _thread.start_new_thread(entry_loop, ())
    _thread.start_new_thread(exit_loop, ())
    while True:
        time.sleep(1)


if __name__ == "__main__":
    main()
