import signal

import objc
from AppKit import (
    NSAlert,
    NSApplication,
    NSApplicationActivationPolicyAccessory,
    NSAttributedString,
    NSBackingStoreBuffered,
    NSBox,
    NSBoxSeparator,
    NSButton,
    NSColor,
    NSFont,
    NSFontWeightBold,
    NSFontWeightMedium,
    NSFontWeightRegular,
    NSImage,
    NSMenu,
    NSMenuItem,
    NSSegmentedControl,
    NSSegmentSwitchTrackingSelectOne,
    NSSlider,
    NSStatusBar,
    NSTextAlignmentRight,
    NSTextField,
    NSVariableStatusItemLength,
    NSView,
    NSWindow,
    NSWindowStyleMaskClosable,
    NSWindowStyleMaskMiniaturizable,
    NSWindowStyleMaskTitled,
)
from Foundation import (
    NSMakeRect,
    NSObject,
    NSRunLoop,
    NSRunLoopCommonModes,
    NSTimer,
    NSUserDefaults,
)
from macimu import IMU

from . import APP_NAME, AUTHOR, __version__, resource_path
from .sensor import SensorLink
from .sounds import CreakEngine, SlapDetector, SlapPlayer, list_sounds

SENSITIVITY_LABELS = ["Low", "Normal", "High"]
SENSITIVITY_THRESHOLDS = [0.11, 0.07, 0.045]

STATUS = {
    SensorLink.IDLE: ("Starting…", "systemOrangeColor"),
    SensorLink.AUTHORIZING: ("Waiting for permission…", "systemOrangeColor"),
    SensorLink.RUNNING: ("Listening", "systemGreenColor"),
    SensorLink.DENIED: ("Needs admin permission", "systemRedColor"),
    SensorLink.FAILED: ("Sensor error", "systemRedColor"),
    SensorLink.STOPPED: ("Sensor stopped", "systemRedColor"),
}

WIDTH = 300
HEIGHT = 372


def make_label(text, x, y, w, h=18, size=13, weight=NSFontWeightRegular, color=None, right=False):
    field = NSTextField.labelWithString_(text)
    field.setFrame_(NSMakeRect(x, y, w, h))
    field.setFont_(NSFont.systemFontOfSize_weight_(size, weight))
    if color is not None:
        field.setTextColor_(color)
    if right:
        field.setAlignment_(NSTextAlignmentRight)
    return field


def make_separator(y):
    box = NSBox.alloc().initWithFrame_(NSMakeRect(20, y, WIDTH - 40, 1))
    box.setBoxType_(NSBoxSeparator)
    return box


def shared_app():
    return NSApplication.sharedApplication()


def symbol(name):
    image = NSImage.imageWithSystemSymbolName_accessibilityDescription_(name, APP_NAME)
    if image is not None:
        image.setTemplate_(True)
    return image


class AppDelegate(NSObject):
    def applicationDidFinishLaunching_(self, notification):
        self.defaults = NSUserDefaults.standardUserDefaults()
        self.defaults.registerDefaults_(
            {"volume": 1.0, "sensitivity": 1, "slaps": True, "creak": True}
        )

        self.slap_count = 0
        self.lid_shown = None
        self.shown_state = None

        self.detector = SlapDetector(SENSITIVITY_THRESHOLDS[self.sensitivityIndex()])
        self.slaps = SlapPlayer(list_sounds(resource_path("slaps")))
        self.creak = CreakEngine(list_sounds(resource_path("creaking")))
        self.applyVolume()

        self.buildMainMenu()
        self.buildStatusItem()
        self.buildWindow()
        self.syncControls()

        if not IMU.available():
            self.showNoSensorAlert()
            shared_app().terminate_(None)
            return

        self.link = SensorLink(f"{APP_NAME} needs administrator access to read your Mac's motion sensor.")
        self.link.start()
        self.refreshStatus()

        self.timer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
            0.01, self, "tick:", None, True
        )
        NSRunLoop.currentRunLoop().addTimer_forMode_(self.timer, NSRunLoopCommonModes)

    def applicationWillTerminate_(self, notification):
        link = getattr(self, "link", None)
        if link is not None:
            link.stop()

    def applicationShouldHandleReopen_hasVisibleWindows_(self, app, visible):
        self.showWindow_(None)
        return True

    @objc.python_method
    def sensitivityIndex(self):
        index = int(self.defaults.integerForKey_("sensitivity"))
        return index if 0 <= index < len(SENSITIVITY_THRESHOLDS) else 1

    @objc.python_method
    def volume(self):
        return max(0.0, min(1.0, float(self.defaults.floatForKey_("volume"))))

    @objc.python_method
    def slapsOn(self):
        return bool(self.defaults.boolForKey_("slaps"))

    @objc.python_method
    def creakOn(self):
        return bool(self.defaults.boolForKey_("creak"))

    @objc.python_method
    def applyVolume(self):
        self.slaps.volume = self.volume()
        self.creak.set_volume(self.volume())

    @objc.python_method
    def buildMainMenu(self):
        main_menu = NSMenu.alloc().init()
        app_item = NSMenuItem.alloc().init()
        main_menu.addItem_(app_item)
        app_menu = NSMenu.alloc().init()
        app_menu.addItemWithTitle_action_keyEquivalent_("Close Window", "performClose:", "w")
        app_menu.addItemWithTitle_action_keyEquivalent_(f"Quit {APP_NAME}", "terminate:", "q")
        app_item.setSubmenu_(app_menu)
        shared_app().setMainMenu_(main_menu)

    @objc.python_method
    def addItem(self, menu, title, action=None, key=""):
        item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(title, action, key)
        if action:
            item.setTarget_(self)
        else:
            item.setEnabled_(False)
        menu.addItem_(item)
        return item

    @objc.python_method
    def buildStatusItem(self):
        self.status_item = NSStatusBar.systemStatusBar().statusItemWithLength_(
            NSVariableStatusItemLength
        )
        self.status_item.button().setToolTip_(APP_NAME)

        menu = NSMenu.alloc().init()
        menu.setAutoenablesItems_(False)

        self.menu_status = self.addItem(menu, "Starting…")
        self.addItem(menu, "Show Window", "showWindow:")
        menu.addItem_(NSMenuItem.separatorItem())

        self.menu_slaps = self.addItem(menu, "Slap Sounds", "toggleSlaps:")
        self.menu_creak = self.addItem(menu, "Lid Creak", "toggleCreak:")
        menu.addItem_(NSMenuItem.separatorItem())

        self.addItem(menu, "Volume")
        slider_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 220, 28))
        self.menu_volume = NSSlider.sliderWithValue_minValue_maxValue_target_action_(
            self.volume(), 0.0, 1.0, self, "volumeChanged:"
        )
        self.menu_volume.setFrame_(NSMakeRect(20, 4, 184, 20))
        self.menu_volume.setContinuous_(True)
        slider_view.addSubview_(self.menu_volume)
        slider_item = NSMenuItem.alloc().init()
        slider_item.setView_(slider_view)
        menu.addItem_(slider_item)

        sensitivity_item = self.addItem(menu, "Sensitivity", "noop:")
        sensitivity_menu = NSMenu.alloc().init()
        sensitivity_menu.setAutoenablesItems_(False)
        self.menu_sensitivity = []
        for index, title in enumerate(SENSITIVITY_LABELS):
            item = self.addItem(sensitivity_menu, title, "pickSensitivity:")
            item.setTag_(index)
            self.menu_sensitivity.append(item)
        sensitivity_item.setSubmenu_(sensitivity_menu)

        self.addItem(menu, "Play Test Sound", "testSound:")
        self.menu_restart = self.addItem(menu, "Restart Sensor", "restartSensor:")
        menu.addItem_(NSMenuItem.separatorItem())

        self.addItem(menu, f"About {APP_NAME}", "about:")
        self.addItem(menu, f"Made by {AUTHOR}")
        self.addItem(menu, f"Quit {APP_NAME}", "quit:", "q")

        self.status_item.setMenu_(menu)

    @objc.python_method
    def buildWindow(self):
        style = NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable
        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(0, 0, WIDTH, HEIGHT), style, NSBackingStoreBuffered, False
        )
        self.window.setTitle_(APP_NAME)
        self.window.setReleasedWhenClosed_(False)
        self.window.center()
        view = self.window.contentView()
        secondary = NSColor.secondaryLabelColor()
        top = HEIGHT

        view.addSubview_(make_label(APP_NAME, 20, top - 50, 160, 30, 24, NSFontWeightBold))
        view.addSubview_(make_label(f"v{__version__}", 180, top - 44, 100, 16, 11, color=secondary, right=True))

        self.status_dot = make_label("●", 20, top - 80, 16, 18, 12)
        view.addSubview_(self.status_dot)
        self.status_text = make_label("Starting…", 36, top - 80, 160, 18, 13, NSFontWeightMedium)
        view.addSubview_(self.status_text)
        self.retry_button = NSButton.buttonWithTitle_target_action_("Try Again", self, "restartSensor:")
        self.retry_button.setFrame_(NSMakeRect(190, top - 86, 92, 28))
        self.retry_button.setHidden_(True)
        view.addSubview_(self.retry_button)

        view.addSubview_(make_separator(top - 100))

        rows = []
        for offset, title in enumerate(["Lid angle", "Slaps", "Last hit"]):
            y = top - 128 - offset * 24
            view.addSubview_(make_label(title, 20, y, 120, color=secondary))
            value = make_label("–", 140, y, WIDTH - 160, right=True)
            view.addSubview_(value)
            rows.append(value)
        self.lid_value, self.count_value, self.hit_value = rows

        view.addSubview_(make_separator(top - 186))

        self.slaps_box = NSButton.checkboxWithTitle_target_action_("Slap sounds", self, "toggleSlaps:")
        self.slaps_box.setFrame_(NSMakeRect(18, top - 218, 200, 20))
        view.addSubview_(self.slaps_box)
        self.creak_box = NSButton.checkboxWithTitle_target_action_("Lid creak", self, "toggleCreak:")
        self.creak_box.setFrame_(NSMakeRect(18, top - 244, 200, 20))
        view.addSubview_(self.creak_box)

        view.addSubview_(make_label("Volume", 20, top - 280, 80))
        self.window_volume = NSSlider.sliderWithValue_minValue_maxValue_target_action_(
            self.volume(), 0.0, 1.0, self, "volumeChanged:"
        )
        self.window_volume.setFrame_(NSMakeRect(104, top - 282, WIDTH - 124, 22))
        self.window_volume.setContinuous_(True)
        view.addSubview_(self.window_volume)

        view.addSubview_(make_label("Sensitivity", 20, top - 314, 80))
        self.window_sensitivity = NSSegmentedControl.segmentedControlWithLabels_trackingMode_target_action_(
            SENSITIVITY_LABELS, NSSegmentSwitchTrackingSelectOne, self, "pickSensitivity:"
        )
        self.window_sensitivity.setFrame_(NSMakeRect(104, top - 318, WIDTH - 124, 24))
        view.addSubview_(self.window_sensitivity)

        view.addSubview_(make_label(f"made by {AUTHOR}", 20, 16, 160, 16, 11, color=secondary))
        quit_button = NSButton.buttonWithTitle_target_action_("Quit", self, "quit:")
        quit_button.setFrame_(NSMakeRect(WIDTH - 92, 9, 76, 28))
        view.addSubview_(quit_button)

        self.showWindow_(None)

    @objc.python_method
    def syncControls(self):
        on, off = 1, 0
        self.menu_slaps.setState_(on if self.slapsOn() else off)
        self.menu_creak.setState_(on if self.creakOn() else off)
        self.slaps_box.setState_(on if self.slapsOn() else off)
        self.creak_box.setState_(on if self.creakOn() else off)
        self.menu_volume.setDoubleValue_(self.volume())
        self.window_volume.setDoubleValue_(self.volume())
        index = self.sensitivityIndex()
        for item in self.menu_sensitivity:
            item.setState_(on if item.tag() == index else off)
        self.window_sensitivity.setSelectedSegment_(index)
        self.refreshIcon()

    @objc.python_method
    def refreshIcon(self):
        running = getattr(self, "link", None) is not None and self.link.state == SensorLink.RUNNING
        if not (self.slapsOn() or self.creakOn()):
            name = "laptopcomputer.slash"
        elif running:
            name = "laptopcomputer"
        else:
            name = "laptopcomputer.trianglebadge.exclamationmark"
        image = symbol(name)
        button = self.status_item.button()
        if image is not None:
            button.setImage_(image)
        else:
            button.setTitle_("G")

    @objc.python_method
    def refreshStatus(self):
        state = self.link.state
        self.shown_state = state
        text, color = STATUS.get(state, STATUS[SensorLink.IDLE])
        self.status_text.setStringValue_(text)
        self.status_dot.setTextColor_(getattr(NSColor, color)())
        self.menu_status.setTitle_(f"{APP_NAME}: {text}")
        stopped = state in (SensorLink.DENIED, SensorLink.FAILED, SensorLink.STOPPED)
        self.retry_button.setHidden_(not stopped)
        self.status_text.setToolTip_(self.link.error if state == SensorLink.FAILED else None)
        if state == SensorLink.RUNNING:
            self.detector.reset()
        self.refreshIcon()

    @objc.python_method
    def showNoSensorAlert(self):
        shared_app().activateIgnoringOtherApps_(True)
        alert = NSAlert.alloc().init()
        alert.setMessageText_("No motion sensor found")
        alert.setInformativeText_(
            f"{APP_NAME} only works on Apple Silicon MacBooks that have the built-in "
            "accelerometer. This Mac doesn't seem to have one."
        )
        alert.addButtonWithTitle_("Quit")
        alert.runModal()

    def tick_(self, timer):
        samples, lid = self.link.poll()
        if self.link.state != self.shown_state:
            self.refreshStatus()

        for sample in samples:
            mag = self.detector.feed(sample)
            if mag is not None and self.slapsOn():
                self.slaps.play()
                self.slap_count += 1
                self.count_value.setStringValue_(str(self.slap_count))
                self.hit_value.setStringValue_(f"{mag:.3f} g")

        if self.creakOn():
            self.creak.tick(lid)

        if lid is not None and round(lid) != self.lid_shown:
            self.lid_shown = round(lid)
            self.lid_value.setStringValue_(f"{self.lid_shown}°")

    def showWindow_(self, sender):
        shared_app().activateIgnoringOtherApps_(True)
        self.window.makeKeyAndOrderFront_(None)

    def toggleSlaps_(self, sender):
        self.defaults.setBool_forKey_(not self.slapsOn(), "slaps")
        self.syncControls()

    def toggleCreak_(self, sender):
        enabled = not self.creakOn()
        self.defaults.setBool_forKey_(enabled, "creak")
        if not enabled:
            self.creak.silence()
        self.syncControls()

    def volumeChanged_(self, sender):
        self.defaults.setFloat_forKey_(float(sender.doubleValue()), "volume")
        self.applyVolume()
        other = self.window_volume if sender is self.menu_volume else self.menu_volume
        other.setDoubleValue_(sender.doubleValue())

    def pickSensitivity_(self, sender):
        if isinstance(sender, NSSegmentedControl):
            index = sender.selectedSegment()
        else:
            index = sender.tag()
        self.defaults.setInteger_forKey_(index, "sensitivity")
        self.detector.threshold = SENSITIVITY_THRESHOLDS[self.sensitivityIndex()]
        self.syncControls()

    def testSound_(self, sender):
        self.slaps.play()

    def restartSensor_(self, sender):
        self.lid_shown = None
        self.creak.silence()
        self.link.start()
        self.refreshStatus()

    def about_(self, sender):
        shared_app().activateIgnoringOtherApps_(True)
        shared_app().orderFrontStandardAboutPanelWithOptions_(
            {
                "ApplicationName": APP_NAME,
                "ApplicationVersion": __version__,
                "Version": "",
                "Copyright": f"© 2026 {AUTHOR}",
                "Credits": NSAttributedString.alloc().initWithString_(
                    f"Made by {AUTHOR}. Slap your MacBook, hear it slap back."
                ),
            }
        )

    def quit_(self, sender):
        shared_app().terminate_(sender)

    def noop_(self, sender):
        pass


def run():
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    icon = NSImage.alloc().initWithContentsOfFile_(resource_path("assets", "icon.png"))
    if icon is not None:
        app.setApplicationIconImage_(icon)
    delegate = AppDelegate.alloc().init()
    app.setDelegate_(delegate)
    signal.signal(signal.SIGINT, lambda *args: app.terminate_(None))
    app.run()
