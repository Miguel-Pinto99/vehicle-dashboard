# Read by catkin (catkin_python_setup), not meant to be run by hand.
from catkin_pkg.python_setup import generate_distutils_setup
from setuptools import setup

setup(
    **generate_distutils_setup(packages=["vehicle_dashboard"], package_dir={"": "src"})
)
