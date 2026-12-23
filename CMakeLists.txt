cmake_minimum_required(VERSION 3.0.2)
project(vehicle_dashboard)

find_package(catkin REQUIRED COMPONENTS
  rospy
  std_msgs
  message_generation
)

catkin_python_setup()

add_message_files(
  FILES
  Can_msg.msg
  Warning_msg.msg
)

generate_messages(
  DEPENDENCIES
  std_msgs
)

catkin_package(
  CATKIN_DEPENDS rospy std_msgs message_runtime
)

catkin_install_python(PROGRAMS
  scripts/can_node.py
  scripts/dashboard_node.py
  scripts/warning_node.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)
