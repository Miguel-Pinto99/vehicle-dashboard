FROM osrf/ros:noetic-desktop-full-focal

# python-can comes from apt so it matches the system Python used by ROS.
# libmtdev1 and xclip are used by Kivy for input and clipboard.
RUN apt-get update && apt-get install --no-install-recommends -y \
    python3-can \
    python3-pip \
    libmtdev1 \
    xclip \
    && rm -rf /var/lib/apt/lists/*

# Kivy 2.1.0 and KivyMD 0.104.2 are the versions the UI was written for.
# ffpyplayer plays the recorded views.
RUN pip3 install --no-cache-dir --upgrade pip && \
    pip3 install --no-cache-dir \
    kivy==2.1.0 \
    kivymd==0.104.2 \
    kivy_garden.mapview==1.0.6 \
    ffpyplayer==4.5.2

ENV ROS_WS=/root/catkin_ws
WORKDIR $ROS_WS

COPY . src/vehicle_dashboard/
RUN /bin/bash -c "source /opt/ros/noetic/setup.bash && catkin_make" && \
    echo "source $ROS_WS/devel/setup.bash" >> ~/.bashrc
