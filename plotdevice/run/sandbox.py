import os, sys, re, ast
from os.path import dirname, basename, abspath, relpath, isdir
from functools import partial
from inspect import getfullargspec
from collections import namedtuple
from PyObjCTools import AppHelper
from ..lib.io import MovieExportSession, ImageExportSession
from .common import stacktrace, coredump, uncoded
from plotdevice import util, context, gfx, Halted, DeviceError
from ..gfx.canvas import Canvas
from ..gfx.profiles import Output, Profile, RGB

__all__ = ['Sandbox']

Outcome = namedtuple('Outcome', ['ok', 'output'])
Echo = namedtuple('Echo', ['isErr', 'data'])

class Metadata(object):
    __slots__ = 'args', 'virtualenv', 'first', 'frame', 'last', 'loop', 'colors'
    def __init__(self, **opts):
        for k,v in opts.items(): setattr(self,k,v)
    def update(self, changes):
        for k,v in changes.items():
            try: setattr(self,k,v)
            except AttributeError: pass
    def items(self):
        for k in self.__slots__:
            yield k, getattr(self, k)

class Delegate(object):
    """No-op sandbox delegate that will be used by default if a delegate isn't specified"""
    def exportRender(self, frame, work):
        work(None)
    def exportReady(self):
        return True
    def exportFrame(self, status, canvas=None):
        pass
    def exportStatus(self, status):
        pass
    def exportProgress(self, written, total):
        pass

class ScriptDoctor(ast.NodeVisitor):
    # parse the source and determine whether the script is an animation
    def __init__(self, src):
        self.is_animated = False
        try:
            self.visit(ast.parse(src))
        except SyntaxError:
            pass

    def visit_Module(self, node):
        ast.NodeVisitor.generic_visit(self, node)

    def visit_FunctionDef(self, node):
        if node.name=='draw': self.is_animated = True

    def generic_visit(self, node):
        pass

class Sandbox(object):

    def __init__(self, delegate=None):
        self._meta = None       # runtime opts for the script
        self._path = None       # file path to the active script
        self._source = None     # unicode contents of script
        self._code = None       # byte-compiled source
        self._anim = None       # persistent dict passed to animation functions in script
        self.canvas = None      # can be handed off to views or exporters to access the image
        self.context = None     # quartz playground
        self.namespace = {}     # a reference to the script's namespace (managed by self.context)
        self.crashed = False    # flag whether the script exited abnormally
        self.live = False       # whether to keep the output pipe open between runs
        self.session = None     # the image/movie export session (if any)
        self._stopped = False   # session ended early by stopExport()
        self.delegate = None    # object with export-lifecycle methods

        # set up the graphics plumbing
        self.canvas = Canvas()
        self.context = context.Context(self.canvas, self.namespace)
        self.delegate = delegate or Delegate()

        # control params used during exports and console-based runs
        self._meta = Metadata(args=[], virtualenv=None, # environmant
                              first=1, frame=1, last=None, # runtime
                              loop=False, colors=None) # export opts

    # .script
    def _get_path(self):
        """Path to the current python script (r/w)"""
        return self._path
    def _set_path(self, pth):
        if pth==self._path: return
        self._path = pth
    path = property(_get_path, _set_path)

    # .source
    def _get_source(self):
        """Contents of the current python script (r/w)"""
        return self._source
    def _set_source(self, src):
        if src==self._source: return
        self._source = src
        self._code = None
        if ScriptDoctor(self._source).is_animated:
            self._anim = util.adict()

    source = property(_get_source, _set_source)

    # .state
    def _set_state(self, ui_state):
        """Update the mouse and keyboard globals in the namespace (w)"""
        # Update keyboard/mouse event globals
        self.namespace.update(ui_state)
    state = property(fset=_set_state)

    # .metadata
    def _get_meta(self):
        """Runtime parameters corresponding to the console.py command line switches (r/w)"""
        return dict(self._meta.items())
    def _set_meta(self, metadict):
        self._meta.update(metadict)
        self.live = metadict.get('live', self.live)
    metadata = property(_get_meta, _set_meta)

    # .params
    def _get_params(self):
        """Script variables currently being displayed in the UI (r/w)"""
        return self.context._params
    def _set_params(self, new_params):
        self.context._params.clear()
        self.context._params.update(new_params)
    params = property(_get_params, _set_params)

    @property
    def ran(self):
        """Whether the current source has run without crashing (r)"""
        return self._code is not None and not self.crashed

    @property
    def vars(self):
        """Script variables added through the var() method in the last run (r)"""
        return self.context._vars

    @property
    def speed(self):
        """Frames per second if an animation, None if not (r)"""
        return self.canvas.speed

    @property
    def animated(self):
        """Whether the script has multiple frames (r)"""
        return self._anim is not None or callable(self.namespace.get('draw',None))

    @property
    def tty(self):
        """Whether the script's output is being redirected to a pipe (r)"""
        return getattr(self.delegate, 'graphicsView', None) is None

    def _preflight(self):
        """Set up a namespace for the script and prepare it for rendering"""

        # Initialize the namespace
        self.context._resetEnvironment()

        # add a pathname (if the script exists on the filesystem)
        if self._path:
            self.namespace['__file__'] = self._path

        # start off with all systems nominal (fingers crossed)
        self.crashed = False
        result = Outcome(True, [])
        self._meta.frame = self._meta.first
        self._anim = None

        # if our .source attr has been changed since the last run, compile it now
        if not self._code:
            def compileScript():
                # _source is already unicode so strip out the `encoding:` comment
                src = uncoded(self._source)
                fname = self._path or "<Untitled>"
                self._code = compile(src, fname, "exec")
            result = self.call(compileScript)
            if not result.ok:
                return result

        return result

    def run(self, method=None):
        """Clear the context and run either the entire script or a specific method."""

        # if this is the initial pass, reset the namespace and canvas state
        if method is None:
            check = self._preflight() # compile the script
            colors = self._meta.colors # a windowless run's --colors
            self.context._output = Output(Profile.named[colors], None) if colors else Output.working(RGB)
            if not check.ok:
                return check

        # Clear the canvas
        if method != 'setup':
            self.canvas.clear()

        # Reset the context state (and bind the .gfx objects as a side-effect)
        self.context._resetContext()

        # pass setup() & draw() the current values from the Variables panel
        if method is not None:
            for name, p in self.params.items():
                if p.type is not context.BUTTON: # buttons don't actually create variables
                    self.namespace[name] = p.value

        # Set the frame/pagenum
        self.namespace['PAGENUM'] = self.namespace['FRAME'] = self._meta.frame

        # Run the specified method (or script's top-level if None)
        result = self.call(method)

        # (non-animation scripts are now complete (as are anims that just crashed))
        if self.animated and result.ok:
            # animations require special bookkeeping depending on which routine is being run
            if method is None:
                # we're in the initial pass through the script so flag the run as ongoing
                self._anim = util.adict()

                # default to 60fps if speed() wasn't called in the script
                if self.speed is None:
                    self.canvas.speed = 60

                # determine which of the script's routines accept an argument
                for routine in 'setup','draw','stop':
                    func = self.namespace.get(routine)
                    # replace each such routine with a partial application passing
                    # the dict. this means we can .call() it without any explicit args
                    if callable(func) and getfullargspec(func).args:
                        self.namespace[routine] = partial(self.namespace[routine], self._anim)

            elif method=='draw':
                # tick the frame ahead after each draw call
                self._meta.frame+=1
                if self._meta.last and self._meta.frame > self._meta.last and self._meta.loop:
                    self._meta.frame = self._meta.first

        return result

    def call(self, method=None):
        """
        Runs the given method in a boxed environment.

        Boxed environments:
         - Have their current directory set to the directory of the file
         - Have their argument set to the filename
         - Have their outputs redirect to an output stream.
        Returns:
           An namedtuple containing two fields:
             - "ok": A boolean indicating whether the run was successful
             - "output": The OutputFile
        """

        # default to running the script itself if a method (e.g., compile) isn't specified.
        if not method:
            def execScript():
                exec(self._code, self.namespace)
            method = execScript
        elif callable(self.namespace.get(method, None)):
            method = self.namespace[method]
        elif not callable(method):
            # silently skip over undefined methods (convenient if a script lacks 'setup' or 'draw')
            return Outcome(True, [])

        # find the script name and directory (or substitute placeholder values)
        if not self._path:
            scriptDir = os.getenv("HOME")
            scriptName = "<untitled>"
        else:
            scriptName = self._path
            scriptDir = dirname(scriptName)

        # save the external runtime environment
        pipes = sys.stdout, sys.stderr
        cwd = os.getcwd()
        argv = sys.argv
        syspath = list(sys.path)
        sys.argv = [scriptName] + self._meta.args

        # set up environment for script
        output = StdIO()
        sys.stdout, sys.stderr = output.pipes
        if self._meta.virtualenv:
            sys.path.insert(0, self._meta.virtualenv)
        sys.path.insert(0, scriptDir)
        os.chdir(scriptDir)

        try:
            self.context._activate() # ensure this sandbox's context is bound
            method() # run the code object we were passed
        except Halted:
            return Outcome('HALTED', output.data)
        except:
            # print the stacktrace and quit
            sys.stderr.write(self.die())
            return Outcome(False, output.data)
        finally:
            # restore the environment
            sys.stdout, sys.stderr = pipes
            os.chdir(cwd)
            sys.path = syspath
            sys.argv = argv
        return Outcome(True, output.data)

    def stop(self):
        """Called when an animated run is halted (voluntarily or otherwise)"""
        # print "stopping at", self._meta.frame-1, "of", self._meta.last
        result = Outcome(True, [])
        if not self.crashed:
            result = self.call("stop")
        return result

    def die(self):
        """Triggered by self.call() if the script raised an exception or by
        the ScriptController if the view bombed during canvas.draw()"""
        self.crashed = coredump(self._path, self._source)
        return stacktrace(self._path, self._source)

    def export(self, kind, fname, opts):
        """Export graphics and animations to image and movie files.

        args:
            kind - 'image' or 'movie'
            fname - path to outputfile
            opts - dictionary with required keys:
                     first, last, format
                   for a movie export also include:
                     bitrate, fps, loop
                   and for an image sequence:
                     colors, single
        """

        # pull off the file extension and use that as the format
        opts.setdefault('format', fname.lower().rsplit('.',1)[-1])

        # set the in/out frames for the export
        self._meta.first, self._meta.last = opts['first'], opts['last']

        # compile & evaluate the script once
        firstpass = self.run()
        self.delegate.exportFrame(firstpass, canvas=None)
        if not firstpass.ok:
            return

        # call the script's setup() routine and pass the output along to the delegate
        if self.animated:
            setup = self.run("setup")
            self.delegate.exportFrame(setup)
            if not setup.ok:
                return

        # set up an export manager and attach the delegate's callbacks
        ExportSession = ImageExportSession if kind=='image' else MovieExportSession
        output = Output.parse(opts.get('colors'), opts['format'])
        self.session = ExportSession(fname, output=output, **opts)
        self.session.on(progress=self.delegate.exportProgress,
                        status=self.delegate.exportStatus,
                        complete=self._exportComplete)

        # start looping through frames, calling draw() and adding the canvas
        # to the export-session on each iteration
        self._stopped = False
        self._exportFrame()

    def exportCanvas(self, fname, opts):
        """Write the canvas as it stands to an image file, without running the script"""
        output = Output.parse(opts.get('colors'), opts['format'])
        self.session = ImageExportSession(fname, output=output, **opts)
        self.session.presents = False # the window already shows this canvas
        self.session.on(progress=self.delegate.exportProgress,
                        status=self.delegate.exportStatus,
                        complete=self._exportComplete)
        self.session.add(self.canvas, self.delegate.exportRender)
        self.session.done(self.delegate.exportRender)

    def stopExport(self):
        """End the export early, still running the script's stop()"""
        self._stopped = True
        self.session.cancel()
        self.call("stop")

    def _exportFrame(self):
        if self._stopped:
            return
        if self.session.next():
            # wait for the render thread to have room for another frame
            if not self.delegate.exportReady():
                AppHelper.callLater(0.005, self._exportFrame)
                return

            # step to the proper FRAME value
            self._meta.frame = self.session.next()

            if self.animated:
                # run the draw() function if it exists
                result = self.run("draw")
            else:
                # if not, we've already exec'd the module & setup() so use the canvas as-is
                result = Outcome(True, StdIO().data)

            # let the delegate draw to the screen
            preview = None if self.session.presents else self.canvas # unless it shows the export's render
            self.delegate.exportFrame(result, preview)

            # pass the frame content to the file-writer
            if result.ok:
                self.session.add(self.canvas, self.delegate.exportRender)

            # know when to fold 'em
            if result.ok in (False, 'HALTED'):
                self.session.cancel()

            # give the runloop a chance to collect events between frames
            AppHelper.callLater(0.001, self._exportFrame)
        else:
            # we've drawn the final frame in the export
            result = self.call("stop")
            self.delegate.exportFrame(result, canvas=None)
            self.session.done(self.delegate.exportRender)

    def _exportComplete(self):
        self.session = None
        self.context._tilecache.clear()

    def _cleanup(self):
        # self.session = None
        self.delegate = None

class StdIO(object):
    class OutputFile(object):
        def __init__(self, stream, streamname):
            self._stream = stream
            self.fileno = lambda: 1 if streamname=='stdout' else 2

        def write(self, data):
            self._stream.write(Echo(self.fileno()==2, data))

        def writelines(self, lines):
            self._stream.write(Echo(self.fileno()==2, ''.join(lines)))

        def writable(self):
            return True

        def readable(self, data):
            return False

        def isatty(self):
            return False

        def flush(self):
            pass

    def __init__(self):
        self.data = [] # the list of (isErr, txt) tuples .write calls go to

    @property
    def pipes(self):
        return self.OutputFile(self, 'stdout'), self.OutputFile(self, 'stderr')

    def write(self, output):
        self.data.append(output)
