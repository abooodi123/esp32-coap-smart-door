# ESP32-S3 Smart Door with CoAP

A door controller that limits how many people can be in a store. The door asks a server for permission before it lets anyone in, using CoAP, a lightweight web protocol for small devices.

**Built with:** MicroPython, Python, CoAP over UDP, ESP32-S3

![The light turns from red to cyan when the exit button is pressed](docs/exit.gif)

*Someone leaves: pressing the exit button opens the exit door, and the light turns from red to cyan. Recorded with an earlier version of the code.*

## How it works

```mermaid
sequenceDiagram
    participant D as Door (ESP32-S3)
    participant S as Server (PC)
    Note over D: Someone at the entrance
    D->>S: GET /entry
    alt There is room
        S-->>D: ALLOW
        Note over D: Open for 5 seconds
    else The store is full
        S-->>D: DENY
        Note over D: Stay closed
    end
    Note over D: Someone at the exit
    Note over D: Open for 5 seconds
    D->>S: POST /exit
    S-->>D: ACK
```

- **The server decides.** It holds the count and the limit (10 people), so more doors could share it.
- **Exits never wait.** The exit door opens at once and the server is told afterwards, so nobody is kept inside by a network problem.
- **Fails closed at the entrance.** If the server does not answer, the entrance stays shut.
- **Two threads.** The entrance and the exit run independently on the ESP32-S3.

## Hardware

| Part | ESP32-S3 pin |
|---|---|
| Entrance sensor (button to GND) | 15 |
| Exit sensor (button to GND) | 16 |
| Buzzer | 7 |
| On-board RGB LED | 38 |

The LED shows the door: red is closed, green is the entrance open and cyan is the exit open. The buzzer sounds while the entrance is open.

## Run it

**On the PC**, with Python 3:

```sh
pip install -r server/requirements.txt
python server/server.py
```

**On the ESP32-S3**, with MicroPython installed:

1. Copy the `microcoapy` folder from [microCoAPy](https://github.com/insighio/microCoAPy) to the board.
2. Copy `device/config.example.py` to `device/config.py`, then enter your Wi-Fi details and the PC's IP address.
3. Copy `device/main.py` and `device/config.py` to the board and run `main.py`.

## Limitations

- Messages are not encrypted or authenticated.
- `GET /entry` changes the count on the server. A `POST` would fit CoAP's rules better.
- The count is kept in memory and starts from zero when the server restarts.
