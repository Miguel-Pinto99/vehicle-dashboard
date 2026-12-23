# Thesis project from Miguel Pinto 2022
[![ci](https://github.com/Miguel-Pinto99/vehicle-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/Miguel-Pinto99/vehicle-dashboard/actions/workflows/ci.yml)

## Context

Repository which contains all the work developed during my masters thesis. The project consisted of a dynamic dashboard for an autonomous research vehicle of the University of Aveiro.

https://github.com/user-attachments/assets/24c1fa54-379a-4160-af00-b8634bc3b058

Link to final document: http://lars.mec.ua.pt/public/LAR%20Projects/SystemDevelopment/2022_MiguelPinto/

## Requirements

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
1. On a Linux desktop, allow the container to open windows (`xhost +local:docker`), then run:
    ```sh
    docker-compose up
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
