# encoding: utf-8
import os
import re
import sys
import json
import queue
import threading
import warnings
import math
import objc
from contextlib import contextmanager
from urllib.parse import urlparse
from ..lib.cocoa import *

from plotdevice import DeviceError, free_threaded
from ..util import _copy_attrs, autorelease
from ..util.readers import get_http_session, last_modified
from ..lib.io import MovieExportSession, ImageExportSession, HEVC, H264, PRORES
from .geometry import Region, Size, Point, Transform, CENTER, IDENTITY, parse_frame, _pivot, _hull, _finite
from .atoms import TransformMixin, EffectsMixin, FrameMixin, Grob
from .effects import Frob
from .profiles import Output
from .. import gfx

PDSVGImageRep = objc.lookUpClass('PDSVGImageRep')

_ctx = None
__all__ = ("Image", 'HEVC', 'H264', 'PRORES')

### The bitmap/vector image-container (a.k.a. NSImage proxy) ###

class Image(EffectsMixin, TransformMixin, FrameMixin, Grob):
    stateAttrs = ('_nsImage', '_tiles', '_center')
    opts = ('data', 'src', 'image')
    MASK_PPI = 300 # density of a vector stencil's mask in an exported pdf
    MASK_PIXELS = 16 * 2**20 # max size of a rasterized stencil's mask

    def __init__(self, *args, **kwargs):
        """
        Positional parameters:
          - src: the path to an image file, an existing Image object, or the `canvas` global
          - x & y: position of top-left corner
          - width & height: limit either or both dimensions to a maximum size
              If a width and height are both given, the narrower dimension is used
              If both are omitted default to full-size

        Optional keyword parameters:
          - data: the bytes of an image file, or a string beginning with the
                  characters "base64," whose remainder will be decoded
                  before loading
          - alpha: the image opacity (0-1.0)
          - blend: a blend mode name

         Example usage:
           x,y, w,h = 10,10, 200,200
           Image("foo.png", x, y, w, h)
           Image(<Image object>, x, y, height=h)
           Image(x, y, src='path-or-url')
           Image(x, y, data=b'<raw bytes from an image file>')
           Image(x, y, data='base64,<b64-encoded bytes>')
           Image(canvas, x, y)
        """
        # let the mixins handle transforms & effects
        super().__init__(**kwargs)

        # look for a path or Image as the first arg, or a `data` kwarg (plus `image` for compat)
        args = list(args)
        data = kwargs.get('data', None)
        src = kwargs.get('src', kwargs.get('image', None))
        if args and not (src or data):
            src = args.pop(0) # use first arg if image wasn't in kwargs
        elif args and args[0] is None:
            args.pop(0) # make image(None, 10,20, image=...) work properly for compat

        # get an NSImage reference (once way or another)
        if data:
            self._nsImage = self._lazyload(data=data)
        elif src:
            if isinstance(src, NSImage):
                self._nsImage = src.copy()
                self._nsImage.setFlipped_(True)
            elif hasattr(src, '_nsImage'):
                self._nsImage = src._nsImage
            elif isinstance(src, str):
                self._nsImage = self._lazyload(path=src)
            else:
                invalid = "Not a valid image source: %r" % type(src)
                raise DeviceError(invalid)
        else:
            undefined = "Image requires either a source (path/url/Image) or image data"
            raise DeviceError(undefined)
        self._tiles = getattr(src, '_tiles', {}) # pattern tiles by matrix & ink, shared with images made from this one
        self._center = getattr(src, '_center', None) # a custom CENTER-mode origin, stored as an offset from x & y

        # set the bounds (in phases)
        if isinstance(src, Image):
            # if working from an existing Image, inherit its bounds as the default
            for attr in ['x','y','width','height']:
                setattr(self, attr, getattr(src, attr))
        # override defaults with positional bounds args, then keyword args
        self._place(parse_frame(args, kwargs))

        # set a custom origin for CENTER-mode transforms
        if kwargs.get('center') is not None:
            self.center = kwargs['center']

    def copy(self):
        # pull all state from the original object (rather than inheriting from _ctx)
        clone = Image.__new__(Image)
        clone._nsImage = self._nsImage # never edited in place
        clone._tiles, clone._center = self._tiles, self._center
        clone._frame = self._frame.copy()
        clone._transform = self._transform.copy()
        clone._effects = self._effects.copy()
        clone._grid, clone._transformmode = self._grid, self._transformmode
        return clone

    def _lazyload(self, path=None, data=None):
        # loads either a `path` or `data` kwarg and returns an NSImage
        # `path` should be the path of a valid image file
        # `data` should be the bytestring contents of an image file, or base64-encoded
        #        with the characters "base64," prepended to it
        NSDataBase64DecodingIgnoreUnknownCharacters = 1
        _cache = _ctx._imagecache

        if data is not None:
            # convert the bytes into an NSData (possibly decoding along the way)
            if isinstance(data, str) and data.startswith('base64,'):
                data = NSData.alloc().initWithBase64EncodedString_options_(data[7:], NSDataBase64DecodingIgnoreUnknownCharacters)
            elif isinstance(data, str):
                invalid = "Image data should be bytes or a string starting with 'base64,' (not an unencoded str)"
                raise DeviceError(invalid)
            elif not isinstance(data, NSData):
                data = NSData.dataWithBytes_length_(data, len(data))
            key, mtime, err_info = data.hash(), None, type(data)

            # return a cached image if possible...
            if key in _cache:
                return _cache[key][0]
            # ...or load from the data
            if b'<svg' in data.getBytes_length_(None, 128):
                image = NSImage.svgFromData_(data)
            else:
                image = NSImage.alloc().initWithData_(data)
        elif path is not None:
            if re.match(r'https?:', path):
                # load from url
                key = err_info = path
                if path in _cache and path in _ctx._fetched:
                    return _cache[path][0] # only fetch once per frame
                resp = get_http_session().get(path)
                mtime = last_modified(resp)
                _ctx._fetched.add(path)
                # return a cached image if possible...
                if path in _cache and _cache[path][1] >= mtime:
                    return _cache[path][0]
                # ...or load from the data
                data = NSData.dataWithBytes_length_(resp.content, len(resp.content))
                if 'svg' in resp.headers['Content-Type'] or urlparse(path).path.lower().endswith('.svg'):
                    image = NSImage.svgFromData_(data)
                else:
                    image = NSImage.alloc().initWithData_(data)
            else:
                # load from file path
                try:
                    path = NSString.stringByExpandingTildeInPath(path)
                    mtime = os.path.getmtime(path)
                    # return a cached image if possible...
                    if path in _cache and _cache[path][1] >= mtime:
                        return _cache[path][0]
                except:
                    notfound = 'Image "%s" not found.' % path
                    raise DeviceError(notfound)
                key = err_info = path
                # ...or load from the file
                if path.lower().endswith('.svg'):
                    image = NSImage.svgFromURL_(NSURL.fileURLWithPath_(path))
                else:
                    image = NSImage.alloc().initWithContentsOfFile_(path)

        # if we wound up with a valid image, configure and cache the NSImage
        # before returning it
        if image is None:
            invalid = "Doesn't seem to contain image data: %r" % err_info
            raise DeviceError(invalid)
        image.setFlipped_(True)
        image.setCacheMode_(NSImageCacheNever)
        _cache[key] = (image, mtime)
        return _cache[key][0]

    @property
    def image(self):
        warnings.warn("The 'image' attribute is deprecated. Please use _nsImage instead.", FutureWarning, stacklevel=2)
        return self._nsImage

    @property
    def _nsBitmap(self):
        for bitmap in self._nsImage.representations():
            # if we already have a bitmap representation, use that...
            if isinstance(bitmap, NSBitmapImageRep):
                break
        else:
            # ...otherwise convert the vector image to a bitmap at its native size.
            # it will only be used for a hasAlpha() check in effects.py, so the actual
            # pixel data needn't match its _screen_size
            tiffdata = self._nsImage.TIFFRepresentation()
            image = NSImage.alloc().initWithData_(tiffdata)
            bitmap = image.representations()[0]
        return bitmap

    @property
    def _ciImage(self):
        """A CIImage suitable for use as a clip()/mask() stencil.

        Raster sources are used as-is. Vector sources are scaled to the size
        they'll actually occupy on the canvas before being rasterized.
        """

        # if the image is raster-based, use its bitmap as-is
        for bitmap in self._nsImage.representations():
            if isinstance(bitmap, NSBitmapImageRep):
                break
        else:
            # if vector-based, rasterize it at its 'actual' on-screen size
            w, h = self._screen_size

            # create an offscreen bitmap context and rasterize the scaled image into it
            bitmap_opts = kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Host
            bitmap_ctx = CGBitmapContextCreate(None, w, h, 8, w*4, CGColorSpaceCreateWithName(kCGColorSpaceDisplayP3), bitmap_opts)
            # flip the CTM itself, since flipped=True below only tells AppKit the context is flipped
            CGContextTranslateCTM(bitmap_ctx, 0, h)
            CGContextScaleCTM(bitmap_ctx, 1, -1)
            NSGraphicsContext.saveGraphicsState()
            NSGraphicsContext.setCurrentContext_(
              NSGraphicsContext.graphicsContextWithCGContext_flipped_(bitmap_ctx, True)
            )
            self._nsImage.drawInRect_fromRect_operation_fraction_(((0,0),(w,h)), NSZeroRect, NSCompositeSourceOver, 1.0)
            NSGraphicsContext.restoreGraphicsState() # NB: class-level restore also resets currentContext

            bitmap = NSBitmapImageRep.alloc().initWithCGImage_(CGBitmapContextCreateImage(bitmap_ctx))

        # core-image needs to be told to compensate for our flipped coords
        flip = NSAffineTransform.transform()
        flip.translateXBy_yBy_(0, bitmap.pixelsHigh())
        flip.scaleXBy_yBy_(1,-1)

        ciImage = CIImage.alloc().initWithBitmapImageRep_(bitmap)
        transform = CIFilter.filterWithName_("CIAffineTransform")
        transform.setValue_forKey_(ciImage, "inputImage")
        transform.setValue_forKey_(flip, "inputTransform")
        return transform.valueForKey_("outputImage")

    @property
    def bounds(self):
        w, h = self.size.w*self._scalefactor, self.size.h*self._scalefactor
        return Region(self.x, self.y, w, h)

    @property
    def size(self):
        """Returns the size of the source image in canvas units. Note that any magnification
        via the width and height parameters is not factored in. For the displayed size, see
        the .bounds property."""
        return self._from_px(self._nsImage.size())

    @property
    def _scalefactor(self):
        """Fits the image into any specified width & height constraints. If neither was
        included in the call to image(), defaults to the image file's full size."""
        src = self.size
        if not any([self.width, self.height]):
            factor = 1.0
        elif all([self.width, self.height]):
            factor = min(self.width/src.width, self.height/src.height)
        else:
            dim, src_dim = max((self.width or 0, src.width), (self.height or 0, src.height))
            factor = dim/src_dim
        return factor

    def _place(self, frame):
        # a lone width or height scales proportionally (by implictly setting the other to None)
        if ('width' in frame) != ('height' in frame):
            frame = {'width': None, 'height': None, **frame}
        super()._place(frame)

    def _get_center(self):
        """The origin point for CENTER-mode transforms (set it to None to use the middle of the bounds rect)"""
        if self._center is not None:
            return Point(self.x, self.y) + self._center
        (x, y), (w, h) = self.bounds
        return Point(x + w / 2, y + h / 2)
    def _set_center(self, pt):
        self._center = None if pt is None else _finite(pt) - Point(self.x, self.y)
    center = property(_get_center, _set_center)

    @property
    def _screen_matrix(self):
        """The matrix the image is drawn with.

        The transform incorporates the global context state but also accounts for
        centering and max width/height values set in the constructor."""

        # set scale factor so entire image fits in the given rect or dimension
        factor = self._scalefactor

        # calculate the pixel dimensions (accounting for the canvas's units)
        dx, dy = self._to_px(Point(self.x, self.y))

        matrix = tuple(self._transform.matrix)
        if self._transformmode == CENTER and matrix != IDENTITY:
            # apply the context's CTM at the image's center
            if self._center is None:
                w, h = self._to_px(self.size)
                cx, cy = w * factor / 2, h * factor / 2
            else:
                cx, cy = self._to_px(self._center)
            a, b, c, d, tx, ty = _pivot(matrix, cx, cy, dx, dy)
        else:
            # in CORNER mode (or if untransformed) simply apply the CTM
            a, b, c, d, mx, my = matrix
            tx, ty = mx + dx, my + dy
        return (a * factor, b * factor, c * factor, d * factor, tx, ty) # scale to fit size constraints (if any)

    @property
    def _screen_transform(self):
        """Returns the Transform object that will be used to draw the image."""
        return Transform(self._screen_matrix)

    @property
    def _screen_size(self):
        """Returns the image's real pixel dimensions.

        Raster-backed images return their native size, but vector-based images incorporate
        the canvas's current CTM and the image's scaling based on its _screen_matrix."""

        # if the image is raster-based, use its native size
        for bitmap in self._nsImage.representations():
            if isinstance(bitmap, NSBitmapImageRep):
                return bitmap.pixelsWide(), bitmap.pixelsHigh()

        # if vector-based, use the canvas's CTM and the image's _screen_matrix to
        # determine its 'actual' size (rather than just using its mediabox 1:1)
        ctm = CGContextGetCTM(gfx._state.port)
        ctm_scale = max(math.hypot(ctm.a, ctm.b), math.hypot(ctm.c, ctm.d))
        xf_a, xf_b, xf_c, xf_d, _, _ = self._screen_matrix
        xf_scale = max(math.hypot(xf_a, xf_b), math.hypot(xf_c, xf_d))
        scale = ctm_scale * xf_scale
        src_w, src_h = self._nsImage.size()
        if not gfx._state.is_bitmap and src_w * src_h:
            # for vector exports, rasterize at a print-friendly DPI
            budget = (self.MASK_PIXELS / (src_w * src_h)) ** 0.5
            scale = max(scale, min(scale * self.MASK_PPI / 72, budget))
        scale = max(scale, 1.0)

        return max(1, round(src_w * scale)), max(1, round(src_h * scale))

    @property
    def _outline(self):
        """A Bezier in the image's local pixel space tracing its shape(s), for use
        as a vector clip()/mask() stencil (channel='outline').

        Raster images get a rect matching their dimensions. PDF/SVG images get
        the union of every shape in the graphic (PDFs are traced from their raw
        content stream; SVGs are traced from the parsed shape/command list)."""
        from .bezier import Bezier
        from ..lib import pathmatics

        w, h = self._nsImage.size()
        for bitmap in self._nsImage.representations():
            if isinstance(bitmap, NSBitmapImageRep):
                outline = Bezier()
                outline.rect(0, 0, w, h)
                return outline
            if isinstance(bitmap, NSPDFImageRep):
                ns_path = pathmatics.pdf_outline(bitmap.PDFRepresentation())
                # pdf content streams are y-up/bottom-left; flip to match our y-down convention
                flip = Transform()
                flip.translate(0, h)
                flip.scale(1, -1)
                return flip.apply(Bezier(ns_path))
            if isinstance(bitmap, PDSVGImageRep):
                # svg paths are already y-down
                return Bezier(bitmap.outline())

        # no rep we know how to trace
        return Bezier()

    def _render_box(self):
        """The box its pixels cover where it's drawn"""
        w0, h0 = self._nsImage.size()
        if tuple(self._transform.matrix) == IDENTITY:
            dpx, factor = self._grid.dpx, self._scalefactor
            return (self.x * dpx, self.y * dpx, w0 * factor, h0 * factor)
        return _hull(self._screen_matrix, 0, 0, w0, h0)

    def _nsImage_as(self, cmyk):
        """The NSImage to draw, with a CMYK bitmap re-tagged as `cmyk` (keeping its numbers)"""
        image = self._nsImage
        if cmyk is not None:
            # preserve numbers for cmyk bitmaps and relabel to match the current press profile
            rep = next((r for r in image.representations() if isinstance(r, NSBitmapImageRep)), None)
            cg = rep.CGImage() if rep is not None else None
            if cg is not None and CGColorSpaceGetModel(CGImageGetColorSpace(cg)) == kCGColorSpaceModelCMYK:
                image = NSImage.alloc().initWithCGImage_size_(CGImageCreateCopyWithColorSpace(cg, cmyk), image.size())
                image.setFlipped_(True)
        return image

    def _draw(self):
        """Draw an image on the given coordinates."""

        saved = gfx._state.port
        CGContextSaveGState(saved)
        try:
            self._screen_transform.concat() # move the image into place via transforms
            frame = gfx._state.frame
            image = self._nsImage_as(frame.output.cmyk_space if frame is not None else None)
            bounds = ((0,0), image.size()) # draw the image at (0,0)
            reps = image.representations()
            bitmap = reps[0] if len(reps) == 1 and isinstance(reps[0], NSBitmapImageRep) else None
            vector = next((r for r in reps if isinstance(r, (NSPDFImageRep, PDSVGImageRep))), None)
            with self.effects.applied(self, layer=bitmap is None): # apply any blend/alpha/shadow effects
                port = gfx._state.port
                CGContextSetInterpolationQuality(port, kCGInterpolationHigh)

                # bitmaps and pdfs need a manual y-axis flip
                if bitmap or isinstance(vector, NSPDFImageRep):
                    CGContextTranslateCTM(port, 0, image.size().height)
                    CGContextScaleCTM(port, 1, -1)

                if bitmap:
                    # CGImage keeps the context's alpha and blend, so a lone bitmap needs no layer
                    CGContextDrawImage(port, bounds, bitmap.CGImage())
                elif vector:
                    # draw svg & pdf reps directly, otherwise NSImage rasterizes them in layers and pattern cells
                    vector.drawInRect_(bounds)
                else:
                    image.drawAtPoint_fromRect_operation_fraction_((0,0), bounds, NSCompositeSourceOver, 1.0)
        finally:
            CGContextRestoreGState(saved)

### a canvas plotted as vectors ###

class Snapshot(Image):
    stateAttrs = ('_canvas', '_source', '_shadowed')

    def __init__(self, src, *coords, **kwargs):
        super(Image, self).__init__(**kwargs)
        if isinstance(src, Snapshot):
            # inherit cached tiles as well as content
            self._source, self._shadowed, self._tiles, self._center = src._source, src._shadowed, src._tiles, src._center
            for attr in ['x','y','width','height']:
                setattr(self, attr, getattr(src, attr))
        else:
            self._source = src.commit() if hasattr(src, 'commit') else src # the canvas as it was plotted
            self._tiles = {} # CGColors containing pattern tiles (for using the snapshot as a fill/stroke/background)
            self._center = None

            # check for nested grobs with shadows (which layer drawing doesn't automatically scale)
            nested, self._shadowed = list(self._source.grobs), False
            while nested and not self._shadowed:
                grob = nested.pop()
                effects = grob if isinstance(grob, Frob) else getattr(grob, '_effects', None)
                self._shadowed = getattr(effects, '_fx', {}).get('shadow') is not None or getattr(grob, '_shadowed', False)
                nested.extend(grob.contents if isinstance(grob, Frob) else ())
        self._canvas = self._source # the canvas in the colors of the frame it's eventually drawn in

        self._place(parse_frame(coords, kwargs))

    def copy(self):
        clone = Snapshot.__new__(Snapshot)
        clone._canvas, clone._source, clone._shadowed, clone._tiles, clone._center = self._canvas, self._source, self._shadowed, self._tiles, self._center
        clone._frame = self._frame.copy()
        clone._transform = self._transform.copy()
        clone._effects = self._effects.copy()
        clone._grid, clone._transformmode = self._grid, self._transformmode
        return clone

    def _commit(self, held):
        # resolve its colors as the frame being committed does
        snapshot = self.copy() if held else self
        frame = gfx._state.committing
        recolor = frame is not None and frame.output != self._canvas.output
        if recolor:
            from .canvas import Frame
            snapshot = snapshot if held else self.copy()
            snapshot._canvas = Frame(self._source, frame.output)
        return snapshot

    @property
    def _nsImage(self):
        # return a 2x bitmap for use by image(snapshot)
        return self._canvas._nsImage

    @property
    def _outline(self):
        # the canvas's shapes, as a vector stencil
        from .bezier import Bezier
        return Bezier(self._canvas._traced(self._canvas.grobs))

    @property
    def size(self):
        return self._from_px(self._canvas.pagesize)

    def _render_box(self):
        w0, h0 = self._canvas.pagesize
        if tuple(self._transform.matrix) == IDENTITY:
            dpx, factor = self._grid.dpx, self._scalefactor
            return (self.x * dpx, self.y * dpx, w0 * factor, h0 * factor)
        return _hull(self._screen_matrix, 0, 0, w0, h0)

    def _draw(self):
        saved = gfx._state.port
        CGContextSaveGState(saved)
        try:
            self._screen_transform.concat() # position the snapshot
            with self.effects.applied(self): # apply blend/alpha/shadow (if any)
                # if this isn't a PDF, draw the grobs directly
                (doc, layers), port = gfx._state.pdf, gfx._state.port
                if doc is None or CGBitmapContextGetWidth(port) > 0:
                    self._canvas.draw() # re-enters the render lock
                    return

                # in a PDF, draw into a layer once then reuse that reference for subsequent draws
                ctm = CGContextGetCTM(port)
                linear = (ctm.a, ctm.b, ctm.c, ctm.d, 0, 0) if self._shadowed else (1, 0, 0, -1, 0, 0)
                w, h = self._canvas.pagesize
                (bx, by), (bw, bh) = CGRectApplyAffineTransform(((0, 0), (w, h)), linear)
                key = self._source, self._canvas.output, linear
                if key not in layers:
                    layer = CGLayerCreateWithContext(doc, (bw, bh), None)
                    ctx = CGLayerGetContext(layer)
                    CGContextTranslateCTM(ctx, -bx, -by)
                    CGContextConcatCTM(ctx, linear)
                    NSGraphicsContext.saveGraphicsState()
                    NSGraphicsContext.setCurrentContext_(NSGraphicsContext.graphicsContextWithCGContext_flipped_(ctx, True))
                    try:
                        self._canvas.draw()
                    finally:
                        NSGraphicsContext.restoreGraphicsState()
                    layers[key] = layer
                CGContextConcatCTM(port, CGAffineTransformInvert(linear))
                CGContextDrawLayerInRect(port, ((bx, by), (bw, bh)), layers[key])
        finally:
            CGContextRestoreGState(saved)

### context manager for calls to `with export(...)` ###

import time
re_padded = re.compile(r'{(\d+)}')

class ExportRenderer:
    """Renders an export's frames one at a time on a thread of its own"""
    def __init__(self):
        self._error = None
        self._failed = False
        self._jobs = queue.Queue(maxsize=1)
        self._thread = threading.Thread(target=self._loop, daemon=True, name='export-render')
        self._thread.start()

    def __call__(self, frame, work):
        self.check()
        self._jobs.put((frame, work))

    def check(self):
        if self._error is not None:
            error, self._error = self._error, None
            raise error

    def finish(self):
        """Wait for the remaining frames and end the thread"""
        self._jobs.put(None)
        self._thread.join()

    def _loop(self):
        while (job := self._jobs.get()) is not None:
            frame, work = job
            closing = frame is None # done()'s job, which closes the file even after a failure
            if self._failed and not closing:
                continue
            try:
                with autorelease():
                    work(cancelled=None)
            except Exception as err:
                self._failed, self._error = True, err

class ImageWriter:
    def __init__(self, fname, format, **opts):
        self.fname = os.path.expanduser(fname)
        self.format = format
        self.opts = opts
        self.anim = 'fps' in opts
        if format == 'pdf' and not self.anim:
            # one document unless the name is numbered
            self.opts['single'] = not re_padded.search(self.fname)
        self.session = None
        self.renderer = None # used only with the GIL off
        self._finished = False

    def __enter__(self):
        self._pool = NSAutoreleasePool.alloc().init()
        _ctx._saveContext()
        _ctx._output = Output(self.opts['output'].profile, None) # for scripts' reads
        return self

    def __exit__(self, type, value, tb):
        if not self.session and not self.anim:
            #
            # with export('out.png'):
            #     ... # draw a single frame
            #
            self.opts['single'] = True
            self._session().add(_ctx.canvas)
        _ctx._restoreContext()
        try:
            self.finish()
        except Exception:
            if type is None:
                raise # else report the script's error
        del self._pool


    def __del__(self):
        if not self.session and not self._finished:
            #
            # ... # draw a single frame
            # export('out.png')
            #
            m = re_padded.search(self.fname)
            fn = re_padded.sub('0'*int(m.group(1)), self.fname, count=1) if m else self.fname
            _ctx.canvas.save(fn, self.format, self.opts['zoom'], colors=self.opts['output'].profile.key)

    @property
    def page(self):
        """Clears the canvas, runs the code in the `with` block, then adds the canvas as a new pdf page.
        In a PDF export `frame` does the same, but `page` also checks that the export is a document: a numbered
        file name like 'page-{4}.pdf' writes a sequence of single-page files instead, and `page` refuses it.

        For example, to create a pdf with two pages, you could write:

            with export("multipage.pdf") as pdf:
                clear(all)
                ... # draw first page
                pdf.add()
                clear(all)
                ... # draw the next page
                pdf.add()

        With the `page` context manager it simplifies to:

            with export("multipage.pdf") as pdf:
                with pdf.page:
                    ... # draw first page
                with pdf.page:
                    ... # draw the next page
        """
        if self.format != 'pdf':
            badform = 'The `page` property can only be used in PDF exports (not %r)'%self.format
            raise DeviceError(badform)
        if not self.opts['single']:
            numbered = 'The `page` property makes pages of one PDF, but %r is numbered for a sequence of files (use `frame`)' % os.path.basename(self.fname)
            raise DeviceError(numbered)
        return self.frame

    @property
    @contextmanager
    def frame(self):
        """Clears the canvas, runs the code in the `with` block, then adds the canvas to the
        animation or image sequence.

        For example, to create a quicktime movie and write a single frame to it you could write:

            with export("anim.mov") as movie:
                canvas.clear()
                ... # draw the frame
                movie.add()

        With the `frame` context manager, this simplifies to:

            with export("anim.mov") as movie:
                with movie.frame:
                    ... # draw the frame

        In a PDF export, each frame is a page of the document (as with `page`), unless the file name
        is numbered (see below), which writes each to a file of its own.

        You can also use the `frame` property when writing to a series of sequentially-named
        files. For example, to generate 'output-0001.png' through 'output-0100.png':

            with export('output.png') as seq:
                for i in range(100):
                    with seq.frame:
                        ... # draw the next image in the sequence

        Or if you'd like to control the numbering, specify a padding-width and location in
        the file name by including a '{n}' in the call to export(). The following will
        generate files named '01-output.png' through '100-output.png':

            with export('{2}-output.png') as seq:
                for i in range(100):
                    with seq.frame:
                        ... # draw the next image in the sequence
        """
        with autorelease():
            _ctx._saveContext()
            yield
            self.add()
            _ctx._restoreContext()

    def add(self):
        """Add a new frame or page with the current contents of the canvas."""
        gil_off = free_threaded and not sys._is_gil_enabled()
        if self.renderer is None and gil_off:
            self.renderer = ExportRenderer()
        self._session().add(_ctx.canvas, self.renderer)

    def _session(self):
        if not self.session:
            if self.anim:
                self.session = MovieExportSession(self.fname, self.format, **self.opts)
            else:
                self.session = ImageExportSession(self.fname, self.format, **self.opts)
        return self.session

    def finish(self):
        """Blocks until disk I/O is complete"""
        self._finished = True
        if not self.session:
            nothing = "Nothing was added to %r (call add() for each frame or page)" % os.path.basename(self.fname)
            raise DeviceError(nothing)
        self.session.done(self.renderer)
        if self.renderer is not None:
            self.renderer.finish()
        while True:
            if self.session.writer.doneWriting():
                break
            time.sleep(0.1)
        if self.renderer is not None:
            self.renderer.check()
        if isinstance(self.session, MovieExportSession) and self.session.discard_if_failed():
            raise DeviceError("Export failed: encoding error")
