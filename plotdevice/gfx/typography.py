# encoding: utf-8
import sys
import re
from collections import namedtuple
from operator import attrgetter
from plotdevice.util import odict
from ..lib.cocoa import *

from plotdevice import DeviceError
from .atoms import StyleMixin
from .colors import Color, Gradient, Pattern
from ..util import _copy_attrs
from ..lib.foundry import *

_ctx = None
__all__ = ("Family", "Font", "Stylesheet", )


class Font:
    def __init__(self, *args, **kwargs):

        # handle the bootstrap case where we're initializing the ctx's font
        if args==(None,):
            self._face = font_face("HelveticaNeue")
            self._metrics = dict(size=24.0, leading=1.2, tracking=0,
                                 indent=0, margin=(0,0), spacing=(0,0),
                                 hyphenate=0, align="left")
            self._features = {}
            return

        # accept Font objects or spec dicts as first positional arg
        first = args[0] if args else None
        if isinstance(first, Font):
            # make a copy of the existing font obj
            _copy_attrs(first, self, ('_face','_metrics','_features'))
            return
        elif hasattr(first, 'items'):
            # treat dict as output of a prior call to fontspec()
            new_spec = dict(first)
        else:
            # check for invalid kwarg names
            StyleMixin.validate(kwargs)

            # validate & standardize the kwargs first
            new_spec = fontspec(*args, **kwargs)

        # collect the attrs from the current font to fill in any gaps
        cur_spec = _ctx._font._spec

        # if called with positional args we're starting over; inherit just the weight and size
        if args and 'family' in new_spec:
            cur_spec['width'] = None
            cur_spec['variant'] = None
            cur_spec['italic'] = False

        # convert weight & width to integer values
        for axis, num_axis in dict(weight='wgt', width='wid').items():
            cur_spec[num_axis] = getattr(_ctx._font._face, num_axis)
            if axis in new_spec:
                name, val = standardized(axis, new_spec[axis])
                new_spec.update({axis:name, num_axis:val})

        # merge in changes from the new spec
        spec = cur_spec.copy()
        spec.update(new_spec) # our criteria

        # keep the requested (or current) face unless the combined spec changes its attributes
        face = font_face(spec['face'])
        axes = ('family','weight','width','variant')
        same_names = sanitized([spec[a] for a in axes]) == sanitized([getattr(face, a) for a in axes])
        same_slant = bool(spec['italic']) == face.italic
        self._face = face if same_names and same_slant else best_face(spec)
        self._metrics = line_metrics(spec)
        self._features = aat_features(spec)

    def __repr__(self):
        spec = [self.family, self.weight]
        if self._face.variant:
            spec.insert(2, self._face.variant)
        spec.insert(1, '/' if self._face.italic else '|')
        spec.insert(1, ("%.1fpt"%self._metrics['size']).replace('.0pt','pt'))
        return ('Font(%s)'%" ".join(spec))

    def __enter__(self):
        if _ctx._font is not getattr(self, '_installed', None):
            self._rollback, self._installed = _ctx._font, self.copy()
            _ctx._font = self._installed
        return self

    def __exit__(self, type, value, tb):
        _ctx._font = self._rollback

    def copy(self):
        return Font(self)

    ### face introspection ###

    @property
    def family(self):
        return self._face.family

    @property
    def weight(self):
        return self._face.weight

    @property
    def width(self):
        return self._face.width

    @property
    def variant(self):
        return self._face.variant

    @property
    def italic(self):
        return self._face.italic

    @property
    def face(self):
        return self._face.psname

    ### family introspection ###

    @property
    def weights(self):
        return Family(self.family).weights

    @property
    def widths(self):
        return Family(self.family).widths

    @property
    def variants(self):
        return Family(self.family).variants

    @property
    def siblings(self):
        return Family(self.family).fonts

    ### line metrics ###

    @property
    def ascender(self):
        return self._nsFont.ascender()

    @property
    def descender(self):
        return self._nsFont.descender()

    @property
    def xheight(self):
        return self._nsFont.xHeight()

    @property
    def capheight(self):
        return self._nsFont.capHeight()

    ### line layout ###

    @property
    def size(self):
        return self._metrics['size']

    @property
    def leading(self):
        return self._metrics['leading']

    @property
    def tracking(self):
        return self._metrics['tracking']

    @property
    def hyphenate(self):
        return self._metrics['hyphenate']

    @property
    def indent(self):
        return self._metrics['indent']

    @property
    def align(self):
        return self._metrics['align']

    @property
    def margin(self):
        return self._metrics['margin']

    @property
    def spacing(self):
        return self._metrics['spacing']

    ### OpenType features ###

    @property
    def features(self):
        return dict(self._features)

    ### internals ###

    @property
    def _nsFont(self):
        fd = NSFontDescriptor.fontDescriptorWithName_size_(self._face.psname, self._metrics['size'])
        if self._features:
            fd = fd.fontDescriptorByAddingAttributes_(aat_attrs(self._features))
        return NSFont.fontWithDescriptor_textTransform_(fd,None)

    @property
    def _spec(self):
        spec = {axis:getattr(self._face, axis) for axis in ('family','weight','width','variant','italic')}
        spec['face'] = self._face.psname
        spec.update(self._features)
        spec.update(self._metrics)
        return spec

    @property
    def _key(self):
        if not hasattr(self, '_sorted'):
            self._sorted = tuple(sorted((k, v) for k, v in self._spec.items() if k != 'margin'))
        return self._sorted

    @classmethod
    def validate(cls, kwargs):
        known = StyleMixin.fontOpts + StyleMixin.aatOpts
        remaining = [arg for arg in kwargs.keys() if arg not in known]
        if remaining:
            unknown = "Unknown Font argument%s: %s" % ('' if len(remaining)==1 else 's', ", ".join(remaining))
            raise DeviceError(unknown)


LineLayout = namedtuple('Layout', ['align','leading','hyphenate','indent','margin','spacing'])
class Layout(LineLayout):
    def __new__(cls, font):
        self = super().__new__(cls, *[getattr(font, k) for k in LineLayout._fields])
        return self

    def __enter__(self):
        if _ctx._font is not getattr(self, '_installed', None):
            self._rollback = _ctx._font
            _ctx._font = self._installed = Font(**self._asdict())
        return self

    def __exit__(self, type, value, tb):
        _ctx._font = self._rollback

    @classmethod
    def validate(cls, kwargs):
        known = LineLayout._fields + ('lineheight',)
        remaining = [arg for arg in kwargs.keys() if arg not in known]
        if remaining:
            unknown = "Unknown Layout argument%s: %s" % ('' if len(remaining)==1 else 's', ", ".join(remaining))
            raise DeviceError(unknown)


class Family:
    def __init__(self, famname):
        if isinstance(famname, Font):
            famname = famname.family

        self._name = family_name(famname)
        self._faces = odict( (f.psname,f) for f in family_members(self._name) )
        self.encoding = font_encoding(list(self._faces.keys())[0])

    def __repr__(self):
        contents = ['"%s"'%self._name, ]
        for group in 'weights', 'widths', 'variants', 'faces':
            n = len(getattr(self, group))
            if n:
                contents.append('%i %s%s' % (n, group[:-1], '' if n==1 else 's'))
        return ('Family(%s)'%", ".join(contents))

    @property
    def name(self):
        return self._name

    @property
    def faces(self):
        return odict(self._faces)

    @property
    def fonts(self):
        return odict( (k,Font(face=v.psname)) for k,v in self._faces.items())

    @property
    def has_italic(self):
        for f in self._faces.values():
            if f.italic:
                return True
        return False

    @property
    def weights(self):
        w_names = []
        for f in sorted(self._faces.values(), key=attrgetter('wgt')):
            if f.weight not in w_names:
                w_names.append(f.weight)
        return tuple(w_names)

    @property
    def variants(self):
        v_names = []
        for f in sorted(self._faces.values(), key=attrgetter('wgt')):
            if f.variant not in v_names:
                v_names.append(f.variant)
        if any(v_names) and None in v_names:
            return tuple([None, *filter(None, v_names)])
        return tuple(v_names)

    @property
    def widths(self):
        w_names = []
        for f in sorted(self._faces.values(), key=attrgetter('wid')):
            if f.width not in w_names:
                w_names.append(f.width)
        if w_names==[None]:
            return ()
        return tuple(w_names)

    @classmethod
    def find(cls, like=None, encoding="western"):
        all_fams = family_names()
        if like:
            all_fams = [name for name in all_fams if sanitized(like) in sanitized(name)]

        if encoding is all:
            return all_fams

        regions = {}
        for fam in all_fams:
            fnt = family_members(fam, names=True)[0]
            enc = font_encoding(fnt)
            regions[enc] = regions.get(enc, []) + [fam]

        try:
            return regions[encoding.title()]
        except:
            if like:
                nosuchzone = "Couldn't find any fonts matching %r with an encoding of %r" % (like, encoding)
            else:
                nosuchzone = "Couldn't find any fonts with an encoding of %r, choose from: %s" % (encoding, ', '.join(regions))
            raise DeviceError(nosuchzone)


class Stylesheet:
    kwargs = StyleMixin.opts

    def __init__(self, styles=None):
        self._styles = dict(styles or {})

    def __repr__(self):
        return "Stylesheet(%r)"%(self._styles)

    def __iter__(self):
        return iter(self._styles.keys())

    def __len__(self):
        return len(self._styles)

    def __getitem__(self, key):
        if key is all:
            return {name:dict(spec) for name, spec in self._styles.items()}
        item = self._styles.get(key)
        return dict(item) if item else None

    def __setitem__(self, key, val):
        if val is None:
            del self[key]
        elif hasattr(val, 'items'):
            self.style(key, **val)
        else:
            badtype = 'Stylesheet: when directly assigning styles, pass them as dictionaries (not %s)'%type(val)
            raise DeviceError(badtype)

    def __delitem__(self, key):
        if key is all:
            self._styles = {}
        elif key in self._styles:
            self._styles = {k:v for k,v in self._styles.items() if k != key}

    def copy(self):
        new = Stylesheet.__new__(Stylesheet)
        new._styles = self._styles # styles are immutable, so share them
        return new

    @property
    def styles(self):
        return dict(self._styles)

    def style(self, name, *args, **kwargs):
        if not kwargs and any(a in (None,'inherit') for a in args[:1]):
            del self[name]
        elif args or kwargs:
            if name is all:
                unnamed = "stylesheet(all, ...) only takes None, to delete every style"
                raise DeviceError(unnamed)
            spec = {}
            spec.update(self._styles.get( kwargs.get('style'), {} ))
            spec.update(fontspec(*args, **kwargs))
            color = kwargs.get('fill')
            if color and not isinstance(color, (Color, Pattern)):
                color = _ctx._color_arg((color,), for_command='fill')
                if isinstance(color, Gradient):
                    color = Color(color) # text uses the gradient's first color
            if color:
                spec['fill'] = color
            self._styles = dict(self._styles)
            self._styles[name] = spec
        return self[name]
