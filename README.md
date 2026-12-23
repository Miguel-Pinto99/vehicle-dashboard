# Thesis project from Miguel Pinto 2022

Car dashboard built with ROS and Kivy for ATLASCAR2, an autonomous research vehicle of the University of Aveiro.

[![ci](https://github.com/Miguel-Pinto99/vehicle-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/Miguel-Pinto99/vehicle-dashboard/actions/workflows/ci.yml) [![CodeQL](https://github.com/Miguel-Pinto99/vehicle-dashboard/actions/workflows/codeql.yml/badge.svg)](https://github.com/Miguel-Pinto99/vehicle-dashboard/actions/workflows/codeql.yml) ![Python 3.8](https://img.shields.io/badge/python-3.8-blue?style=flat) ![ROS Noetic](https://img.shields.io/badge/ROS-Noetic-22314E?style=flat) ![Kivy 2.1](https://img.shields.io/badge/Kivy-2.1-191A1B?style=flat) [![uv](https://img.shields.io/badge/packages-uv-DE5FE9?style=flat)](https://docs.astral.sh/uv/) [![Ruff](https://img.shields.io/badge/lint-Ruff-261230?style=flat)](https://docs.astral.sh/ruff/)

## Context

Repository which contains all the work developed during my masters thesis. The project consisted of a dynamic dashboard for an autonomous research vehicle of the University of Aveiro.

https://github.com/user-attachments/assets/24c1fa54-379a-4160-af00-b8634bc3b058

Link to final document: http://lars.mec.ua.pt/public/LAR%20Projects/SystemDevelopment/2022_MiguelPinto/

## Features

- Speed, trip counter, range, battery, gear, air conditioning, lights and doors.
- Visual and sound warnings, and a rear view while in reverse (recorded video).
- Map tab (fixed position, no GPS receiver is read).

## Requirements

Running it only needs [Docker](https://docs.docker.com/) with Compose; the other tools are inside the image or used for development.


- [Docker](https://docs.docker.com/): To containerize the application and manage dependencies.
- [CAN-utils](https://github.com/linux-can/can-utils): To interact with the CAN-Bus of the vehicle.
- [Kivy](https://kivy.org/): For developing the dashboard's front-end.
- [UV](https://docs.astral.sh/uv/getting-started/installation/): To manage Python libraries.
- [pre-commit](https://pre-commit.com/): To ensure code quality and consistency.
- [ROS](https://www.ros.org/): To facilitate communication between the vehicle's sensors and the dashboard.
## Launch

To start the application:

1. Clone the repository:
    ```sh
    git clone https://github.com/Miguel-Pinto99/vehicle-dashboard.git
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

The dashboard served as a display that enabled communication between the ATLASCAR2 and the driver, updating the driver in real-time with all data related to the vehicle on a dynamic screen, thereby enhancing the driver’s situational awareness.

|                                                ATLASCAR2                                                |                                                   Field test                                                   |
| :-----------------------------------------------------------------------------------------------------: | :------------------------------------------------------------------------------------------------------------: |
| ![Final-ATLASCAR2-setup](https://github.com/user-attachments/assets/dc30f2cb-7cc8-4a2e-a729-0749d2315579) | ![Screenshot 2024-10-19 165427](https://github.com/user-attachments/assets/fc2b7229-ccbb-4928-85af-0701fa53b4e5) |


The information relative to the car was present at the CAN-Bus of the vehicle. Therefore a ROS network was created with several nodes and topics. A node was responsible for receiving and decoding the messages using a OBD-II port connection and then the data would be published into a topic.  Another node creates warnings by analysing information such as doors or the charger state. Finally a third node would be responsible for the front-end logic. The display for the project was developed using Kivy, a Python library for developing multitouch applications. Most information was related to the car’s original features, such as autonomy and velocity. Warnings and notifications were also added.

![Screenshot 2024-10-19 172207](https://github.com/user-attachments/assets/da0671ca-cc1f-41d9-a417-de4d67e222a9)

```mermaid
flowchart LR
    bus["ATLASCAR2<br/>CAN bus"] -->|CAN frames| can["can_node<br/>decodes frames"]
    rqt["rqt publisher<br/>simulated values"] -->|/can_messages| warn["warning_node<br/>warning rules"]
    can -->|/can_messages| warn
    can -->|/can_messages| dash["dashboard_node<br/>Kivy dashboard"]
    rqt -->|/can_messages| dash
    warn -->|/warning_messages| dash
```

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
- After those tests pass on `main`, the image is pushed to `ghcr.io/miguel-pinto99/vehicle-dashboard`; a `v*` tag also creates a release.
