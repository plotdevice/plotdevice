<center>

![PlotDevice: A Python-based graphics language for designers, developers, and tinkerers](app/art/hero@2x.png)

</center>

<div align="center">
  <a href="https://plotdevice.io">Website</a> <span>&nbsp;&nbsp;·&nbsp;&nbsp;</span>
  <a href="https://github.com/plotdevice/plotdevice/releases">Download</a> <span>&nbsp;&nbsp;·&nbsp;&nbsp;</span>
  <a href="https://plotdevice.io/manual">Docs</a>  <span>&nbsp;&nbsp;·&nbsp;&nbsp;</span>
  <a href="https://github.com/plotdevice/plotdevice/discussions">Discussion Forum</a>
</div>

---

PlotDevice is a Macintosh application used for computational graphic design. It
provides an interactive Python environment where you can create two-dimensional
graphics and output them in a variety of vector, bitmap, and animation formats.
It is meant both as a sketch environment for exploring generative design and as
a general-purpose graphics library for use in external Python programs.

PlotDevice scripts can create images from simple geometric primitives, text, and
external vector or bitmap images. Drawing commands provide an idiomatic abstraction
over macOS's Quartz graphics engine, providing high-quality rendering
of 2D imagery and powerful compositing operations.

#### Requirements

The PlotDevice application requires macOS 11 or greater (either on Intel or Apple Silicon).
Installing the `plotdevice` Python module and command line tool via `pip3` requires you to
have Python version ≥3.9 on your system.

See the [build instructions](BUILDING.md) for details on setting up Python locally using
one of the recommended interpreters:
- [Homebrew](BUILDING.md#homebrew) (recommended)
- [Xcode command line tools](BUILDING.md#xcode) (stuck at version 3.9)
- [`pyenv`](BUILDING.md#pyenv)
- [`uv`](BUILDING.md#uv)

#### Latest changes

Version 2.0 adds significant speed boosts and reduced memory usage as well as
improved color management, new output formats, and updated Python support:
- **Color**: Wide-gamut Display P3 is the new default and exports tag their
  [RGB](https://plotdevice.io/tut/Color#color-for-display) or
  [CMYK](https://plotdevice.io/tut/Color#color-for-print) color space (with on-screen
  [proofing](https://plotdevice.io/tut/Color#proofing) and color-blindness modes)
- **Drawing**: Vector-based [patterns](https://plotdevice.io/tut/Color#patterns) and
  [gradients](https://plotdevice.io/tut/Color#gradients) can be used for fills, strokes, or
  backgrounds, and paths can be [traced](https://plotdevice.io/tut/Bezier_Paths#trace()),
  [inset](https://plotdevice.io/tut/Bezier_Paths#inset()), or
  [simplified](https://plotdevice.io/tut/Bezier_Paths#simplify()) using Clipper2 or positioned
  and scaled with [plot()](https://plotdevice.io/ref/Canvas#plot())
- **Video**: Exports now support transparency (using the ProRes 4444 codec) and `.mp4` output
  (for HEVC and H.264)
- **Performance**: Drawing is now 2–8× faster than 1.0 and each window renders in its own thread
- **Python**: Prebuilt wheels make Xcode tools unnecessary for installation, `uv`/`uvx` are
  supported, and a free-threaded Python 3.15 is included in the app

See the [changelog](CHANGES.md) for additional details (and note the Breaking Changes
section with its quick fixes for migrating your `.pv` scripts from 1.0).

Installation
------------

PlotDevice can be used as either a full-fledged Cocoa application or
a standard Python module installed into a virtualenv alongside your source files.
In both cases, it includes a command line tool called [`plotdevice`](#running-scripts)
allowing you to run scripts and perform batch exports from the console.

#### Application

You can download a copy of the GUI app from the [PlotDevice website](https://plotdevice.io) or the
most recent [release](https://github.com/plotdevice/plotdevice/releases) on GitHub. The app has a
built-in code editor and is bundled with a copy of Python 3.15, so it's everything you need to write
and run scripts. Open the app's Settings window to
[set up the command line tool](https://plotdevice.io/tut/Console) if you'd like to
[run scripts](#running-scripts) from the terminal as well.

Alternatively, if you use [Homebrew](https://brew.sh), you can install the app and its command line tool with:
```console
brew install plotdevice/tap/plotdevice
```


#### Python module & terminal command

To install the module for use in your own Python scripts, you can use the command:
```console
pip3 install plotdevice
```

This will also install the `plotdevice` command line tool, which you can use to
[run `.pv` scripts](#running-scripts). See the note below about
[using a virtual environment](#installing-python-modules) if you don't want to install `plotdevice`
globally for your whole system.

#### Build from source

If you're interested in doing development work on the library itself, take a look at the full
[build instructions](BUILDING.md).

Documentation
-------------

The [PlotDevice Manual](https://plotdevice.io/manual) provides extensive documentation of the
various drawing commands and features sample code for nearly all of them. In addition to a
detailed Reference, the manual also contains a number of Tutorial chapters that explain
PlotDevice's inner workings concept-by-concept.

Beyond the core API, the Manual also collects documentation for the set of third-party Libraries
that were written by the NodeBox community and ported to work with PlotDevice.

Running scripts
---------------

Once you have installed PlotDevice and added the `plotdevice` command to your shell's path,
it can be used to run scripts in a window or export graphics to file using one of the
supported image/video formats. The command itself is just a shorthand for running the module
directly via `python3 -m plotdevice` (which accepts all the same command line arguments).


#### Command line usage
```console
# run a script
plotdevice [-h] [-t] [-f] [-b] [-q] [--version] [--live] [--virtualenv PATH]
           [--export/-o FILE] [--zoom PERCENT] [--colors PROFILE] [--frames N or M-N]
           [--fps N] [--rate N] [--loop [N]] [--codec NAME]
           script [-- SCRIPTARGS...]
```
```console
# install PyPI packages (app only)
plotdevice [-t] --install [package [package ...]]
```

> ##### Runtime arguments
> `-h`                  show the help message then quit\
> `-f`                  run full-screen\
> `-b`                  run PlotDevice in the background (i.e., leave focus in the active application)\
> `-q`                  run a PlotDevice script ‘quietly’ (without opening a window)\
> `-t`                  run using the free-threaded Python interpreter (set a `PYTHON_GIL=1` environment variable to re-enable the GIL)\
> `--virtualenv PATH`   path to a virtualenv whose libraries you want to use (this should point to the top-level virtualenv directory)\
> `-- [a [b ...]]`      the remainder of the command line will be passed to the script as its `sys.argv`
>
> ##### External editor integration
> `-b`                  run PlotDevice in the background (i.e., don't switch apps when the script is run)\
> `--live`              re-render graphics each time the file is saved
>
> ##### Image/animation export
> `--export FILE`       a destination filename ending in `pdf`, `eps`, `png`, `tiff`, `jpg`, `heic`, `gif`, `mov`, or `mp4`\
> `--codec NAME`        the video format to use for `.mp4` or `.mov` exports\
> `--colors PROFILE`    the RGB or CMYK color profile to convert to, case-insensitively matched against the color profile constant names
> (or read as the path to an `.icc` file if there's no match)\
> `--zoom PERCENT`      scale of the output (100 = regular size), which can also be specified by a filename ending in @2x/@3x/etc\
> `--cmyk`              deprecated: use `--colors=cmyk` (or `gracol`, `fogra39`, etc.) instead
>
> ##### Animation options
> `--frames N or M-N`   number of frames to render or a range specifying the first and last frames (default `1-150`)\
> `--fps N`             frames per second in exported video (default `60`)\
> `--rate N`            video bitrate in megabits per second (automatically chosen by default)\
> `--loop [N]`          number of times to loop an exported animated gif (omit `N` to loop forever)
>
> ##### Installing Packages from [PyPI](https://pypi.org):
> `--install [packages ...]` Use `pip install` to download libraries into the **~/Library/Application Support/PlotDevice/{version}**
> directory, making them `import`-able in the application and by scripts run from the command line. The free-threaded and standard
> interpreters use different directories, so include `-t` if you want to install for free-threaded usage.



#### Usage examples

```bash
# Run a script
plotdevice script.pv

# Run fullscreen
plotdevice -f script.pv

# Save script's output to pdf
plotdevice script.pv --export output.pdf

# Create an animated gif that loops every 2 seconds
plotdevice script.pv --export output.gif --frames 60 --fps 30 --loop

# Create a sequence of numbered png files – one for each frame in the animation
plotdevice script.pv --export output.png --frames 10

# Create a 5-second-long H.265 video at 2 megabits/sec
plotdevice script.pv --export output.mov --frames 300 --rate 2.0

# Pass some custom args to the script's sys.argv
plotdevice script.pv -- lorem -n 15 --theme=dark

# Install some useful modules
plotdevice --install urllib3 jinja2 numpy
```


Using external libraries
------------------------

Since PlotDevice scripts are pure Python, the entirety of the
[stdlib](https://docs.python.org/3/library/) and [PyPI](https://pypi.org)
are available to you. In addition, a wide array of PlotDevice Libraries have been contributed
by the community to solve more visualization-specific problems.

#### Installing PlotDevice Libraries

‘[Libraries](https://plotdevice.io/tut/Libraries)’ are Python modules that have been
written specifically for PlotDevice. To install a Library, copy its folder to
`~/Library/Application Support/PlotDevice` and then `import` it from your script.
Libraries can be installed individually or en masse using the archive
([35 MB](https://plotdevice.io/extras/plotdevice-libs.zip)) from the PlotDevice website.

#### Installing Python modules

The easiest way to use third-party modules from a PlotDevice script is to create a
[`virtualenv`](https://virtualenv.org) and use `pip3` to install your dependencies.
You can then launch your script with the `--virtualenv` option to add them to
the import path:

```bash
$ python3 -m venv env
$ source ./env/bin/activate
(env)$ pip3 install redis
(env)$ plotdevice script.pv --virtualenv ./env
```

If you're using PlotDevice as a module rather than an application, you have the option
of installing it directly into the virtualenv containing your script's other dependencies.
This places the `plotdevice` tool at a known location relative to your script and lets you
omit the `--virtualenv` option:

```bash
$ python3 -m venv env
$ source ./env/bin/activate
(env)$ pip3 install plotdevice
(env)$ pip3 install requests envoy bs4 # some other useful packages
(env)$ plotdevice script.pv # uses the tool found at ./env/bin/plotdevice
```

Using PlotDevice as a module
----------------------------

Though the `plotdevice` command provides a convenient way to launch scripts with the PlotDevice
interpreter, you may prefer to use the module's graphics context and export functions from within
your own script (and run with whichever `python` binary your system or virtualenv provides).
Importing the `plotdevice` module's contents initializes your script's namespace with one identical
to a script running with the app or command line tool. For instance, the following will draw a few
boxes:

```python
#!/usr/bin/env python3
from plotdevice import *
for x, y in grid(10,10,12,12):
    rect(x,y, 10,10)
```

You can then generate output files using the global `export` command. It takes a file path as an
argument and the format will be determined by the file extension (`pdf`, `eps`, `png`, `jpg`,
`heic`, `gif`, or `tiff`):

```python
export('~/Pictures/output.pdf')
```

If you plan to generate multiple images, be sure to call `clear()` to erase the canvas in between
frames. Depending on the task you may also want to reset the graphics state. Use one of:

```python
clear()    # erases the canvas
clear(all) # erases the canvas and resets colors, transforms, effects, etc.
```

If you would prefer to avoid `import *`, you can `import plotdevice as pd` and prefix each command
with `pd.`, or keep the PlotDevice API encapsulated in an object by creating a `Context` and
accessing its methods instead. For instance, the previous code snippets are equivalent to:

```python
#!/usr/bin/env python3
from plotdevice import Context

ctx = Context()
for x, y in ctx.grid(10,10,12,12):
    ctx.rect(x,y, 10,10)
ctx.export('~/Pictures/output.pdf')
ctx.clear()
```

Bitmaps are exported at 1× resolution unless you pass a `zoom` factor (or name the file to end with
`@2x`). Colors use the Display P3 color space unless you select an RGB or CMYK profile with
`colors`:

```python
export('retina.png', zoom=2)             # twice the pixel density
export('narrow.png', colors=SRGB)        # narrow-gamut RGB
export('press-ready.pdf', colors=GRACOL) # a CMYK PDF/X for printing
```

##### The `export` context manager
The `export` function returns a
[context manager](https://docs.python.org/3/reference/compound_stmts.html#the-with-statement) that
embodies this clear/draw/save cycle for both single images and animations. By enclosing your drawing
code in a `with` block, you can ensure that the correct sequence of `clear` and `export` calls is
generated automatically. For instance, these two methods of generating a png are equivalent:

```python
from plotdevice import *

# export an image
clear(all)
... # (do some drawing)
export('output.png')

# export an image (with the context manager clearing and saving the canvas automatically)
with export('output.png'):
    ... # (do some drawing)
```

###### Animations
If you specify a filename ending in `mov` or `mp4` – or `gif` if you also pass a `loop` or `fps`
argument – the `export` context manager will return a `Movie` object. Each time you call its `add`
method, a new frame with the contents of the canvas will be added to the end of the animation. Once
you've added the final frame, you must call `finish` to wait for the video encoder thread to
complete its work.

As with the single-image version of the `export` call, you can use the `with` statement in your code
to tidy up some of the frame-drawing boilerplate. All three examples produce equivalent output, but
the `with` versions run faster (especially with free-threading enabled). The final example, which
uses a nested `with movie.frame` block, also keeps memory use flat over long exports:

```python
# export a 100-frame movie
movie = export('anim.mov', fps=60)
for i in range(100):
    clear(all)  # erase the previous frame from the canvas
    ...         # (do some drawing)
    movie.add() # add the canvas to the movie
movie.finish()  # wait for i/o to complete
```
```python
# export a movie (with the context manager finishing the file when done)
with export('anim.mov', fps=60) as movie:
    for i in range(100):
        clear(all)  # erase the previous frame from the canvas
        ...         # (do some drawing)
        movie.add() # add the canvas to the movie
```
```python
# export a movie (with the context manager finishing the file when done)
# let the movie.frame context manager call clear() and add() for us
with export('anim.mov', fps=60) as movie:
    for i in range(100):
        with movie.frame:
            ... # draw the next frame
```

Video bitrates are chosen automatically from the canvas size and frame rate, but you can pass a
`bitrate` (in megabits per second) to override it. The `codec` argument selects the compression
scheme: `HEVC` (a.k.a. H.265, the default), `H264` (broader compatibility but lower quality at a
given bitrate), or `PRORES` (visually lossless, with transparency, but no bitrate control). For
animated GIFs, `loop` can be `True` to repeat forever or a number to limit the total number of
playthroughs.

###### Multi-page PDFs
Creating PDF documents works the same way, letting you either manually `clear`, `add`, and `finish`
the export or take advantage of the `with` statement to hide the repetitive bits. Note that PDF
exports use the `page` attribute rather than `frame`:

```python
# export a five-page pdf document
pdf = export('multipage.pdf')
for i in range(5):
    clear(all) # erase the previous page's graphics from the canvas
    ...        # (do some drawing)
    pdf.add()  # add the canvas to the pdf as a new page
pdf.finish()   # write the pdf document to disk
```
```python
# export a pdf document more succinctly
with export('multipage.pdf') as pdf:
    for i in range(5):
        with pdf.page:
            ... # draw the next page
```

###### Image sequences
If you're generating a series of images, `export` will automatically give them consecutive names
derived from the filename you pass as an argument. If the filename is a simple `"name.ext"` string,
the sequence number will be appended with four characters of padding (yielding `"name-0001.ext"`,
`"name-0002.ext"`, etc.).

If the filename contains a number between curly braces (e.g., `"name-{4}.ext"`), that substring will
be replaced with the sequence number and zero-padded to the specified number of digits:

```python
# export a sequence of images to output-0001.png, output-0002.png, ...
#                                output-0099.png, output-0100.png
with export('output.png') as img:
    for i in range(100):
        with img.frame:
            ... # draw the next image in the sequence
```
```python
# export a sequence of images to 01-img.png, 02-img.png, ...
#                                99-img.png, 100-img.png
with export('{2}-img.png') as img:
    for i in range(100):
        with img.frame:
            ... # draw the next image in the sequence
```

Lineage
-------
PlotDevice was derived from [NodeBox](https://nodebox.net/code/Home)'s 1.9.7 release. Its current
maintainer is [Christian Swinehart](mailto:drafting@samizdat.co).

NodeBox is a BSD-licensed graphics environment written by [Frederik De Bleser](mailto:frederik@burocrazy.com).\
The NodeBox manual and example code are by [Tom De Smedt](mailto:tomdesmedt@organisms.be).

NodeBox is a fork of [DrawBot](https://drawbot.com) by [Just van Rossum](mailto:just@letterror.com).

License
-------

PlotDevice is released under the [MIT license](https://opensource.org/licenses/MIT). Use it as you
see fit.

Contributing
------------
The PlotDevice source is available on GitHub: https://github.com/plotdevice/plotdevice
