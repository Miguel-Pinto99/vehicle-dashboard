# Thesis project from Miguel Pinto 2022

Car dashboard built with ROS and Kivy for ATLASCAR2, an autonomous research vehicle of the University of Aveiro.

[![ci](https://github.com/dr-pintas/vehicle-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/dr-pintas/vehicle-dashboard/actions/workflows/ci.yml) [![CodeQL](https://github.com/dr-pintas/vehicle-dashboard/actions/workflows/codeql.yml/badge.svg)](https://github.com/dr-pintas/vehicle-dashboard/actions/workflows/codeql.yml)

## Context

This repository holds all the work from my master's thesis: a dynamic dashboard for an autonomous research vehicle of the University of Aveiro. It runs on Python 3.8 with ROS Noetic and Kivy 2.1.

https://github.com/user-attachments/assets/24c1fa54-379a-4160-af00-b8634bc3b058

Link to final document: http://lars.mec.ua.pt/public/LAR%20Projects/SystemDevelopment/2022_MiguelPinto/

## Features

- Speed, trip counter, range, battery, gear, air conditioning, lights and doors.
- Visual and sound warnings, and a rear view while in reverse (recorded video).
- Map tab (fixed position, no GPS receiver is read).

## Requirements

Running it only needs [Docker](https://docs.docker.com/) with Compose. The other tools are inside the image or used for development.

[ROS](https://www.ros.org/) carries the data between the vehicle's sensors and the dashboard, [CAN-utils](https://github.com/linux-can/can-utils) talks to the vehicle's CAN bus, and [Kivy](https://kivy.org/) draws the screens. For development, [uv](https://docs.astral.sh/uv/getting-started/installation/) manages the Python libraries, [pre-commit](https://pre-commit.com/) runs the code checks and [Ruff](https://docs.astral.sh/ruff/) does the linting.

## Launch

To start the application:

1. Clone the repository:
    ```sh
    git clone https://github.com/dr-pintas/vehicle-dashboard.git
    ```
1. Navigate to the main directory:
    ```sh
    cd vehicle-dashboard
    ```
1. The window needs an X server. On Linux run `xhost +local:docker`. Windows (run from a WSL 2 terminal) and macOS (XQuartz, `DISPLAY=host.docker.internal:0`) are untested. Then run:
    ```sh
    docker compose up
    ```

1. To play with the variables in real-time, tick the box next to `/can_messages` in the rqt window (it will open automatically), and double click on the expression column of the variable you want to change. These values are simulated; reading the vehicle's `can0` needs `network_mode: host`.

    ![Screenshot 2025-02-22 193328](https://github.com/user-attachments/assets/d3593eb6-3c25-422d-ab9b-ea9ff88ddc4a)

## Description

The dashboard is the screen between the ATLASCAR2 and the driver. It shows the vehicle's data in real time, so the driver knows what is going on.

|                                                ATLASCAR2                                                |                                                   Field test                                                   |
| :-----------------------------------------------------------------------------------------------------: | :------------------------------------------------------------------------------------------------------------: |
| ![Final-ATLASCAR2-setup](https://github.com/user-attachments/assets/dc30f2cb-7cc8-4a2e-a729-0749d2315579) | ![Screenshot 2024-10-19 165427](https://github.com/user-attachments/assets/fc2b7229-ccbb-4928-85af-0701fa53b4e5) |


The car's information is on its CAN bus, so I built a ROS network with several nodes and topics. One node receives the messages through the OBD-II port, decodes them and publishes the data to a topic. A second node looks at things such as the doors or the charger state and creates warnings. A third node handles the front end. The display is built with Kivy, a Python library for multitouch applications. Most of what it shows comes from the car's original features, such as range and speed, with warnings and notifications added.

![Screenshot 2024-10-19 172207](https://github.com/user-attachments/assets/da0671ca-cc1f-41d9-a417-de4d67e222a9)

## Architecture

```mermaid
flowchart TB
    subgraph car["ATLASCAR2 hardware"]
        direction LR
        bus["Vehicle<br/>CAN bus"] --> obd["OBD-II<br/>port"] --> reader["CAN reader<br/>can0"]
    end

    subgraph docker["Docker container"]
        rqt["rqt publisher<br/>simulated values"]
        can["can_node<br/>decodes frames"]
        state_topic(["/can_messages<br/>Can_msg"])
        warn["warning_node<br/>warning rules"]
        warn_topic(["/warning_messages<br/>Warning_msg"])

        subgraph dash["dashboard_node (Kivy)"]
            state["State<br/>ROS callbacks"]
            screens["Screens<br/>main, reverse, proximity"]
            sound["Sound<br/>warning alerts"]
            video["Video<br/>recorded clips"]
            map["Map tab<br/>fixed position"]
        end
    end

    reader -->|CAN frames| can
    rqt -.->|no vehicle| state_topic
    can --> state_topic
    state_topic --> warn --> warn_topic
    state_topic --> state
    warn_topic --> state
    state --> screens
    state --> sound
    screens --> video
    screens ~~~ map
```

## CAN messages

The vehicle sends hexadecimal frames and `can_node` decodes them ([rules](src/vehicle_dashboard/can_frames.py)). Example values:

| CAN frame | Decoded message |
| --- | --- |
| `412  00 32 01 E2 40 00 00 00` | `velocidade: 50`, `contador_km: 123456` |
| `418  50 00 00 00 00 00 00 00` | `mudanca: Park` |
| `374  00 AA 00 00 00 00 00 00` | `autonomia_perc: 80` |

For example, `32` in hexadecimal is 50 km/h.

## Development

Needs [uv](https://docs.astral.sh/uv/getting-started/installation/), not ROS:

```sh
uv run pytest                        # unit tests and coverage
uv run ruff check .                  # lint
uv run mypy                          # type check
uvx pre-commit@4 run --all-files     # all the hooks
```

## CI/CD

- Every pull request: lint, types, unit tests, dependency audit, CodeQL and an image build.
- The image is started headless, without CAN and then with a virtual CAN bus, and also with Docker Compose.
- After those tests pass on `main`, the image is pushed to `ghcr.io/dr-pintas/vehicle-dashboard`; a `v*` tag also creates a release.
