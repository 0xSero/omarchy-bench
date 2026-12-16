"""A display battery on the verifier's private system bus."""
import sys
import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
import ctypes

ROOT = "org.freedesktop.UPower"
DEVICE = ROOT + ".Device"
DISPLAY = "/org/freedesktop/UPower/devices/DisplayDevice"
PROPERTIES = "org.freedesktop.DBus.Properties"
DBusGMainLoop(set_as_default=True)
bus = dbus.SystemBus()
name = dbus.service.BusName(ROOT, bus)


class Props(dbus.service.Object):
    @dbus.service.method(PROPERTIES, in_signature="s", out_signature="a{sv}")
    def GetAll(self, interface):
        return self.props

    @dbus.service.method(PROPERTIES, in_signature="ss", out_signature="v")
    def Get(self, interface, key):
        return self.props[key]


class Manager(Props):
    props = {"OnBattery": dbus.Boolean(True), "DaemonVersion": dbus.String("1.90.10")}

    @dbus.service.method(ROOT, out_signature="ao")
    def EnumerateDevices(self):
        return [dbus.ObjectPath(DISPLAY)]

    @dbus.service.method(ROOT, out_signature="o")
    def GetDisplayDevice(self):
        return dbus.ObjectPath(DISPLAY)


class Display(Props):
    props = {"Type": dbus.UInt32(2), "State": dbus.UInt32(2), "IsPresent": dbus.Boolean(True),
             "PowerSupply": dbus.Boolean(True), "Percentage": dbus.Double(67.0),
             "Energy": dbus.Double(20.0), "EnergyFull": dbus.Double(30.0),
             "NativePath": dbus.String("BAT0")}

    @dbus.service.signal(PROPERTIES, signature="sa{sv}as")
    def PropertiesChanged(self, interface, values, invalidated):
        pass

    @dbus.service.method("org.example.Trace", in_signature="d")
    def SetPercentage(self, value):
        self.props["Percentage"] = dbus.Double(value)
        self.PropertiesChanged(DEVICE, {"Percentage": self.props["Percentage"]}, [])


manager = Manager(name, "/org/freedesktop/UPower")
display = Display(name, DISPLAY)
open(sys.argv[1], "w").close()
glib = ctypes.CDLL("libglib-2.0.so.0")
while True:
    glib.g_main_context_iteration(None, True)
