import re
import os
import json
import objc
import platform
from io import open
from subprocess import Popen, PIPE

from ..lib.cocoa import *
from .. import free_threaded as running_free_threaded
from plotdevice.gui import bundle_path, set_timeout

def get_default(label):
    if not re.match(r'^(NS|Web)', label):
        label = 'plotdevice:%s'%label
    defaults = NSUserDefaults.standardUserDefaults()
    if isinstance(defaultDefaults().get(label), bool):
        return defaults.boolForKey_(label) # read "no" as false, the way main.m does
    return defaults.objectForKey_(label)

def set_default(label, value):
    if not re.match(r'^(NS|Web)', label):
        label = 'plotdevice:%s'%label
    NSUserDefaults.standardUserDefaults().setObject_forKey_(value, label)
    NSUserDefaults.standardUserDefaults().synchronize()

def defaultDefaults():
    return {
        "plotdevice:theme":"Samizdat",
        "plotdevice:bindings":"mac",
        "plotdevice:font-name":"Menlo",
        "plotdevice:font-size":11,
        "plotdevice:autosave":True,
        "plotdevice:free-threading":False # read by main.m at launch
    }
NSUserDefaults.standardUserDefaults().registerDefaults_(defaultDefaults())
THEMES = None # to be filled in as needed
BINDINGS = ['mac', 'sublime', 'vscode', 'emacs', 'vim'] # in the order of the menu's tags

def dev_extras():
    """Should the editor's web inspector be enabled?

    Defaults to on for dev builds (running from the source checkout, or an app
    built by `make.py app`/`py2app`) and off for official releases (which have a
    real version stamped over info.plist's "in flux" placeholder by `make.py dist`).
    Either behavior can be forced with e.g.:
        defaults write io.plotdevice.PlotDevice WebKitDeveloperExtras -bool YES
    """
    override = get_default('WebKitDeveloperExtras')
    if override is not None:
        return bool(override)
    bundle = NSBundle.mainBundle()
    if bundle.bundleIdentifier() != 'io.plotdevice.PlotDevice':
        return True # running from the source checkout rather than PlotDevice.app
    return bundle.objectForInfoDictionaryKey_('CFBundleVersion') == 'in flux'

def _hex_to_nscolor(hexclr):
    hexclr = hexclr.lstrip('#')
    r, g, b, a = [int(n, 16)/255.0 for n in (hexclr[0:2], hexclr[2:4], hexclr[4:6], hexclr[6:8])]
    return NSColor.colorWithDeviceRed_green_blue_alpha_(r,g,b,a)

_editor_info = {}
def editor_info(name=None):
    if not _editor_info:
        global THEMES
        if THEMES is None:
            THEMES = json.load(open(bundle_path(rsrc='ui/themes.json')))
        info = dict(family=get_default('font-name'), px=get_default('font-size'), bindings=get_default('bindings'))
        if info['bindings'] not in BINDINGS:
            info['bindings'] = defaultDefaults()['plotdevice:bindings']
        theme = get_default('theme')
        if theme not in THEMES:
            theme = defaultDefaults()['plotdevice:theme']
        info.update(THEMES[theme])
        info['colors'] = {k:_hex_to_nscolor(v) for k,v in info['colors'].items()}
        valid_size = isinstance(info['px'], (int, float)) and info['px'] > 0
        if not valid_size:
            info['px'] = defaultDefaults()['plotdevice:font-size']
        fm = NSFontManager.sharedFontManager()
        monospaced = NSFixedPitchFontMask|NSUnboldFontMask|NSUnitalicFontMask
        info['font'] = fm.fontWithFamily_traits_weight_size_(info['family'], monospaced, 6, info['px'])
        if info['font'] is None: # just in case the active font was uninstalled
            info['font'] = fm.fontWithFamily_traits_weight_size_(defaultDefaults()['plotdevice:font-name'], monospaced, 6, info['px'])
        info['family'] = info['font'].familyName()
        _editor_info.clear()
        _editor_info.update(info)
    if name:
        return _editor_info.get(name)
    return dict(_editor_info)

def possibleToolLocations():
    # find the user's login shell
    userdir = '/Users/' + os.environ['USER']
    out, _ = Popen(['dscl', '.', '-read', userdir, 'UserShell'], stdout=PIPE, text=True).communicate()
    shell = out.replace('UserShell:', '').strip()

    # read the login shell's exported environment (using env for consistency)
    shell_env = {}
    if shell:
        out, _ = Popen([shell, '-l'], stdout=PIPE, stderr=PIPE, stdin=PIPE, text=True).communicate('/usr/bin/env')
        for line in out.splitlines():
            name, _, value = line.partition('=')
            if name in ('PATH', 'XDG_BIN_HOME'):
                shell_env[name] = value
    path_dirs = [d.rstrip('/') for d in shell_env.get('PATH', '').split(':') if d]

    # place the usual bin dirs first if they're on the PATH, then add any other writable PATH dir
    home = os.environ['HOME']
    usual = [shell_env.get('XDG_BIN_HOME', home + '/.local/bin').rstrip('/'), home + '/bin', '/usr/local/bin']
    on_path = [d for d in usual if d in path_dirs]
    others = []
    for d in path_dirs:
        is_bundled = '.app/' in d
        if d in usual or is_bundled or d.endswith('/sbin'):
            continue
        if os.access(d, os.W_OK):
            others.append(d)
    off_path = [d for d in usual if d not in path_dirs]
    return [os.path.join(d, 'plotdevice') for d in dict.fromkeys(on_path + others + off_path)]



# the xib's free-threading compatibility note
class PlotDeviceLinkField(NSTextField):
    """A label whose links open when clicked"""
    @objc.python_method
    def links(self):
        """The (rect, url) of each link in the label's text"""
        title_rect = self.cell().titleRectForBounds_(self.bounds())
        text = NSTextStorage.alloc().initWithAttributedString_(self.attributedStringValue())
        layout = NSLayoutManager.alloc().init()
        container = NSTextContainer.alloc().initWithSize_((title_rect.size.width, title_rect.size.height))
        container.setLineFragmentPadding_(2)  # what the cell draws with
        layout.addTextContainer_(container)
        text.addLayoutManager_(layout)
        links, i = [], 0
        while i < text.length():
            url, link_range = text.attribute_atIndex_effectiveRange_(NSLinkAttributeName, i, None)
            if url:
                glyphs, _ = layout.glyphRangeForCharacterRange_actualCharacterRange_(link_range, None)
                rect = layout.boundingRectForGlyphRange_inTextContainer_(glyphs, container)
                links.append((NSOffsetRect(rect, title_rect.origin.x, title_rect.origin.y), url))
            i = link_range.location + link_range.length
        return links

    def resetCursorRects(self):
        for rect, url in self.links():
            self.addCursorRect_cursor_(rect, NSCursor.pointingHandCursor())

    def mouseDown_(self, event):
        point = self.convertPoint_fromView_(event.locationInWindow(), None)
        for rect, url in self.links():
            if NSPointInRect(point, rect):
                NSWorkspace.sharedWorkspace().openURL_(url)
                return
        objc.super(PlotDeviceLinkField, self).mouseDown_(event)

# class defined in PlotDevicePreferences.xib
class PlotDevicePreferencesController(NSWindowController):
    themeMenu = IBOutlet()
    bindingsMenu = IBOutlet()
    fontMenu = IBOutlet()
    fontSizeMenu = IBOutlet()
    autosaveEnabledRadio = IBOutlet()
    autosaveDisabledRadio = IBOutlet()
    pythonVersion = IBOutlet()
    pythonModeStandardRadio = IBOutlet()
    pythonModeFreeRadio = IBOutlet()
    pythonModeNote = IBOutlet()
    pythonModeNoteAsterisk = IBOutlet()
    toolPath = IBOutlet()
    toolAction = IBOutlet()
    toolBoilerplate = IBOutlet()
    toolInstallSheet = IBOutlet()
    toolInstallMenu = IBOutlet()
    updateDaily = IBOutlet()
    updateNow = IBOutlet()

    def init(self):
        self = self.initWithWindowNibName_("PlotDevicePreferences")
        self.setWindowFrameAutosaveName_("PlotDevicePreferencesPanel")
        return self

    def awakeFromNib(self):
        self.window().setRestorable_(True)
        self.checkTool()
        self.checkThemes()
        self.checkFonts()
        self.checkBindings()
        self.checkAutosave()
        self.checkPythonMode()
        self.checkUpdater()

    @objc.python_method
    def _notify(self, notification):
        nc = NSNotificationCenter.defaultCenter()
        nc.postNotificationName_object_(notification, None)

    def validateMenuItem_(self, item):
        return item.title() not in ('Light', 'Dark')

    def windowDidBecomeMain_(self, notification):
        self.checkTool()
        self.checkFonts()

    def checkUpdater(self):
        sparkle_path = bundle_path(fmwk='Sparkle')
        if os.path.exists(sparkle_path):
            # if this is a sparkle build, hook the ui elements up to the sharedUpdater
            objc.loadBundle('Sparkle', globals(), bundle_path=sparkle_path)
            sparkle = objc.lookUpClass('SUUpdater').sharedUpdater()
            self.updateDaily.bind_toObject_withKeyPath_options_('value', sparkle, "automaticallyChecksForUpdates", None)
            self.updateNow.setTarget_(sparkle)
            self.updateNow.setAction_("checkForUpdates:")
        else:
            # otherwise hide the Software Update box and resize the window
            updater_box = self.updateNow.superview().superview()
            updater_box.setHidden_(True)
            frame = self.window().frame()
            frame.size.height -= 52
            self.window().setFrame_display_(frame, True)

    def checkBindings(self):
        self.bindingsMenu.selectItemWithTag_(BINDINGS.index(editor_info('bindings')))

    @IBAction
    def bindingsChanged_(self, sender):
        style = BINDINGS[sender.selectedItem().tag()]
        set_default('bindings', style)
        _editor_info.clear()
        self._notify('BindingsChanged')

    def checkAutosave(self):
        enabled = get_default('autosave')
        if enabled:
            self.autosaveEnabledRadio.setState_(NSOnState)
        else:
            self.autosaveDisabledRadio.setState_(NSOnState)
        self.autosaveEnabledRadio.setState_(NSOnState if enabled else NSOffState)

    @IBAction
    def autosaveChanged_(self, sender):
        enabled = sender.tag() == 1
        set_default('autosave', enabled)

    def checkPythonMode(self):
        # add clickable links to the free-threading note
        self.pythonVersion.setStringValue_(platform.python_version())
        links = {
            'in parallel': 'https://docs.python.org/3/howto/free-threading-python.html',
            'yet': 'https://py-free-threading.github.io/tracking/',
        }
        note = self.pythonModeNote.attributedStringValue().mutableCopy()
        for phrase, url in links.items():
            phrase_range = note.string().rangeOfString_(phrase)
            if phrase_range.location != NSNotFound:
                note.addAttribute_value_range_(NSLinkAttributeName, NSURL.URLWithString_(url), phrase_range)
        self.pythonModeNote.setAttributedStringValue_(note)
        self._noteText = note
        if os.path.exists(bundle_path(fmwk='PythonT')):
            free_threaded = get_default('free-threading')
        else:
            # other builds run on whatever Python built them
            free_threaded = running_free_threaded
            unavailable = self.pythonModeStandardRadio if free_threaded else self.pythonModeFreeRadio
            unavailable.setEnabled_(False)
        radio = self.pythonModeFreeRadio if free_threaded else self.pythonModeStandardRadio
        radio.setState_(NSOnState)
        self._updatePythonModeNote(free_threaded)

    @IBAction
    def pythonModeChanged_(self, sender):
        free_threaded = sender.tag() == 1
        set_default('free-threading', free_threaded)
        self._updatePythonModeNote(free_threaded)

    @objc.python_method
    def _updatePythonModeNote(self, free_threaded):
        # a mode change waits for a relaunch
        relaunch = free_threaded != running_free_threaded
        if relaunch:
            self.pythonModeNote.setStringValue_("Settings will take effect the next time you launch PlotDevice")
        else:
            self.pythonModeNote.setAttributedStringValue_(self._noteText)
        self.pythonModeNoteAsterisk.setHidden_(relaunch)
        self.window().invalidateCursorRectsForView_(self.pythonModeNote)

    def checkThemes(self):
        light = sorted([t for t,m in THEMES.items() if not m['dark']], reverse=True)
        dark = sorted([t for t,m in THEMES.items() if m['dark']], reverse=True)
        for theme in dark:
            self.themeMenu.insertItemWithTitle_atIndex_(theme, 3)
        for theme in light:
            self.themeMenu.insertItemWithTitle_atIndex_(theme, 1)
        for item in self.themeMenu.itemArray():
            item.setRepresentedObject_(THEMES.get(item.title()))

        selected = get_default('theme')
        if selected not in THEMES:
            selected = defaultDefaults()['plotdevice:theme']

        self.themeMenu.selectItemWithTitle_(selected)

    @IBAction
    def themeChanged_(self, sender):
        set_default('theme', sender.title())
        _editor_info.clear()
        self._notify("ThemeChanged")

    def checkFonts(self):
        allmono = NSFontManager.sharedFontManager().availableFontNamesWithTraits_(NSFixedPitchFontMask)
        validmono = [fn for fn in allmono if NSFont.fontWithName_size_(fn, 12).mostCompatibleStringEncoding()==NSMacOSRomanStringEncoding]
        validmono = [fn for fn in validmono if 'emoji' not in fn.lower()]
        fonts = {NSFont.fontWithName_size_(fn, 12).familyName() for fn in validmono}

        fontname = editor_info('family')
        fonts.add(fontname) # for some reason macOS filters out Courier (and other valid choices?)
        self.fontMenu.removeAllItems()
        self.fontMenu.addItemsWithTitles_(sorted(fonts))
        self.fontMenu.selectItemWithTitle_(fontname)
        for item in self.fontMenu.itemArray():
            item.setRepresentedObject_(item.title())

        fontsize = editor_info('px')
        sizes =  [9, 10, 11, 12, 13, 14, 15, 16, 18, 21, 24, 36, 48, 60, 72]
        self.fontSizeMenu.removeAllItems()
        self.fontSizeMenu.addItemsWithTitles_(['%i pt'%s for s in sizes])
        self.fontSizeMenu.selectItemWithTitle_('%i pt'%fontsize)
        for item, size in zip(self.fontSizeMenu.itemArray(), sizes):
            item.setRepresentedObject_(size)

    @IBAction
    def fontChanged_(self, sender):
        if sender is self.fontMenu:
            default = 'font-name'
        elif sender is self.fontSizeMenu:
            default = 'font-size'
        else:
            return
        item = sender.selectedItem()
        set_default(default, item.representedObject())
        _editor_info.clear()
        self._notify("FontChanged")

    def checkTool(self):
        found, valid, action = self._tool
        self.toolAction.setTitle_(action.title())
        self.toolPath.setSelectable_(found is not None)
        self.toolPath.setStringValue_(found.replace(os.environ['HOME'], '~') if found else '')
        self.toolPath.setTextColor_(NSColor.labelColor() if valid else NSColor.systemRedColor())
        self.toolBoilerplate.setHidden_(found is not None)
        self.toolPath.setHidden_(found is None)

    @property
    def _tool(self):
        broken = []
        for path in possibleToolLocations():
            if os.path.islink(path):
                # if it's a symlink, make sure it points to this bundle
                tool_path = os.path.realpath(path)
                found = path
                valid = tool_path.startswith(bundle_path())
                if valid:
                    action = 'reveal'
                    break
                broken.append(path)
            if os.path.exists(path):
                # if it's a normal file, something went wrong
                broken.append(path)
        else:
            # didn't find any working symlinks in the $PATH
            found = broken[0] if broken else None
            valid = False
            action = 'install' if not found else 'repair'

        return found, valid, action

    @IBAction
    def toolChanged_(self, sender):
        found, _, action = self._tool

        if action == 'reveal':
            os.system('open --reveal "%s"' % found)
        elif action in ('install', 'repair'):
            locs = [loc.replace(os.environ['HOME'], '~') for loc in possibleToolLocations()]
            self.toolInstallMenu.removeAllItems()
            self.toolInstallMenu.addItemsWithTitles_(locs)
            NSApp().beginSheet_modalForWindow_modalDelegate_didEndSelector_contextInfo_(self.toolInstallSheet, self.window(), self, None, 0)

    @IBAction
    def finishInstallation_(self, sender):
        should_install = sender.tag()
        if should_install:
            console_py = bundle_path('Contents/SharedSupport/plotdevice')
            pth = self.toolInstallMenu.selectedItem().title().replace('~', os.environ['HOME'])
            dirname = os.path.dirname(pth)
            try:
                if os.path.exists(pth) or os.path.islink(pth):
                    os.unlink(pth)
                elif not os.path.exists(dirname):
                    os.makedirs(dirname)
                os.symlink(console_py, pth)
            except OSError:
                SysAdmin = objc.lookUpClass('SysAdmin')
                SysAdmin.createSymlink_(pth)
        self.checkTool()
        NSApp().endSheet_(self.toolInstallSheet)
        self.toolInstallSheet.orderOut_(self)

    # def windowWillClose_(self, notification):
    #     pass
