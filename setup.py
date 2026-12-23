"""py2app build script (macOS).  Usage: python setup.py py2app"""
import os
from setuptools import setup

APP = ["src/AMF_Manager.py"]
ICON = "assets/AMF_Manager.icns"

OPTIONS = {
    "argv_emulation": False,
    "packages": [],
    "plist": {
        "CFBundleName": "AMF Manager",
        "CFBundleDisplayName": "AMF Manager",
        "CFBundleIdentifier": "com.edupepillow.amfmanager",
        "CFBundleVersion": "1.0.0",
        "CFBundleShortVersionString": "1.0.0",
        "NSHumanReadableCopyright": "© Edu Pepillow 2027",
        "NSHighResolutionCapable": True,
    },
}
if os.path.exists(ICON):
    OPTIONS["iconfile"] = ICON

setup(
    app=APP,
    name="AMF Manager",
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
