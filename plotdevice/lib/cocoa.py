# all the NSBits and NSPieces

from Quartz import CALayer, CGAffineTransformConcat, CGAffineTransformInvert, CGAffineTransformMakeScale, \
                   CGAffineTransformMakeTranslation, CGBitmapContextCreate, CGBitmapContextCreateImage, \
                   CGBitmapContextGetAlphaInfo, CGBitmapContextGetColorSpace, CGBitmapContextGetHeight, \
                   CGBitmapContextGetWidth, CGColorCreate, CGColorCreateCopyByMatchingToColorSpace, \
                   CGColorCreateCopyWithAlpha, CGColorCreateWithPattern, CGColorGetColorSpace, CGColorGetComponents, \
                   CGColorGetNumberOfComponents, CGColorRef, CGColorSpaceCopyICCData, CGColorSpaceCopyName, \
                   CGColorSpaceCreateDeviceCMYK, CGColorSpaceCreateDeviceRGB, CGColorSpaceCreatePattern, \
                   CGColorSpaceCreateWithICCData, CGColorSpaceCreateWithName, CGColorSpaceGetModel, \
                   CGColorSpaceGetNumberOfComponents, CGContextAddPath, CGContextAddRect, CGContextBeginPage, \
                   CGContextBeginPath, CGContextBeginTransparencyLayer, CGContextBeginTransparencyLayerWithRect, \
                   CGContextClearRect, CGContextClip, CGContextClipToMask, CGContextClipToRect, CGContextConcatCTM, \
                   CGContextDrawImage, CGContextDrawLayerInRect, CGContextDrawPath, CGContextEndPage, \
                   CGContextEndTransparencyLayer, CGContextEOClip, CGContextFillRect, CGContextFlush, \
                   CGContextGetClipBoundingBox, \
                   CGContextGetCTM, CGContextGetPathBoundingBox, CGContextReplacePathWithStrokedPath, \
                   CGContextRestoreGState, CGContextSaveGState, CGContextScaleCTM, CGContextSetAlpha, \
                   CGContextSetBlendMode, CGContextSetFillColorWithColor, CGContextSetInterpolationQuality, \
                   CGContextSetLineCap, CGContextSetLineDash, CGContextSetLineJoin, CGContextSetLineWidth, \
                   CGContextSetPatternPhase, CGContextSetRenderingIntent, CGContextSetShadowWithColor, \
                   CGContextSetStrokeColorWithColor, \
                   CGContextTranslateCTM, CGDataConsumerCreateWithCFData, CGImageCreateCopyWithColorSpace, \
                   CGImageCreateWithImageInRect, CGImageDestinationAddImage, CGImageDestinationCreateWithData, \
                   CGImageDestinationFinalize, CGImageDestinationSetProperties, CGImageGetBitsPerComponent, \
                   CGImageGetBitsPerPixel, \
                   CGImageGetBytesPerRow, CGImageGetColorSpace, CGImageGetDataProvider, CGImageGetHeight, \
                   CGImageGetWidth, CGImageMaskCreate, CGLayerCreateWithContext, CGLayerGetContext, \
                   CGPathAddCurveToPoint, CGPathAddLineToPoint, CGPathCloseSubpath, CGPathCreateCopy, \
                   CGPathCreateMutable, CGPathMoveToPoint, CGPathRelease, CGPatternCreate, CGPDFContextBeginPage, \
                   CGPDFContextClose, CGPDFContextCreate, CGPDFContextCreateWithURL, CGPDFContextEndPage, \
                   CGRectApplyAffineTransform, CGRectInset, CGRectIntegral, CGRectIntersection, CGRectIsEmpty, \
                   CGRectMake, CGSizeMake, kCAGravityCenter, kCAGravityResize, kCAGravityResizeAspect, \
                   kCGBitmapByteOrder32Host, kCGBlendModeClear, kCGBlendModeColor, kCGBlendModeColorBurn, \
                   kCGBlendModeColorDodge, kCGBlendModeCopy, kCGBlendModeDarken, kCGBlendModeDestinationAtop, \
                   kCGBlendModeDestinationIn, kCGBlendModeDestinationOut, kCGBlendModeDestinationOver, \
                   kCGBlendModeDifference, kCGBlendModeExclusion, kCGBlendModeHardLight, kCGBlendModeHue, \
                   kCGBlendModeLighten, kCGBlendModeLuminosity, kCGBlendModeMultiply, kCGBlendModeNormal, \
                   kCGBlendModeOverlay, kCGBlendModePlusDarker, kCGBlendModePlusLighter, kCGBlendModeSaturation, \
                   kCGBlendModeScreen, kCGBlendModeSoftLight, kCGBlendModeSourceAtop, kCGBlendModeSourceIn, \
                   kCGBlendModeSourceOut, kCGBlendModeXOR, kCGColorSpaceDisplayP3, kCGColorSpaceExtendedDisplayP3, \
                   kCGColorSpaceExtendedSRGB, kCGColorSpaceGenericCMYK, kCGColorSpaceModelCMYK, \
                   kCGColorSpaceModelRGB, kCGColorSpaceSRGB, kCGImageAlphaNone, kCGImageAlphaNoneSkipFirst, \
                   kCGImageAlphaNoneSkipLast, kCGImageAlphaOnly, kCGImageAlphaPremultipliedFirst, \
                   kCGImageAlphaPremultipliedLast, kCGImageDestinationLossyCompressionQuality, \
                   kCGImagePropertyDPIHeight, kCGImagePropertyDPIWidth, kCGInterpolationHigh, kCGLineCapButt, \
                   kCGLineCapRound, kCGLineCapSquare, kCGLineJoinBevel, kCGLineJoinMiter, kCGLineJoinRound, \
                   kCGPathFill, kCGPathFillStroke, kCGPathStroke, kCGPatternTilingConstantSpacing, \
                   kCGRenderingIntentDefault, kCGRenderingIntentRelativeColorimetric, kCIContextOutputColorSpace, \
                   kCIContextWorkingColorSpace, kCIInputImageKey
from AppKit import NSAlert, NSAlternateKeyMask, NSApp, NSAppearance, NSAppearanceNameAqua, \
                   NSAppearanceNameDarkAqua, NSApplication, \
                   NSApplicationActivationPolicyAccessory, NSApplicationActivationPolicyRegular, \
                   NSApplicationPresentationAutoHideMenuBar, NSApplicationPresentationAutoHideToolbar, \
                   NSApplicationPresentationFullScreen, NSBackingStoreBuffered, NSBeep, NSBezierPath, \
                   NSBitmapImageRep, NSBorderlessWindowMask, NSButton, NSCenterTextAlignment, NSChangeAutosaved, \
                   NSChangeCleared, NSChangeDone, NSChangeReadOtherContents, NSChangeRedone, NSChangeUndone, \
                   NSClipView, NSClosePathBezierPathElement, NSColor, NSColorSpace, NSCommandKeyMask, \
                   NSCompositeCopy, NSCompositeSourceOver, NSContentsCellMask, NSControlKeyMask, NSCriticalAlertStyle, NSCursor, \
                   NSCurveToBezierPathElement, NSDeviceCMYKColorSpace, NSDeviceIndependentModifierFlagsMask, \
                   NSDeviceRGBColorSpace, NSDocument, NSDocumentController, NSDownArrowFunctionKey, NSDragOperationCopy, NSEventTypeKeyDown, \
                   NSFindPboard, NSFixedPitchFontMask, NSFocusRingTypeExterior, NSFont, NSFontDescriptor, NSFontFaceAttribute, \
                   NSFontManager, NSForegroundColorAttributeName, NSGIFFileType, NSGraphicsContext, \
                   NSGraphiteControlTint, NSHTMLTextDocumentType, NSImage, NSImageCacheNever, NSImageCompressionFactor, \
                   NSImageInterpolationHigh, NSItalicFontMask, NSJPEGFileType, NSJustifiedTextAlignment, \
                   NSKernAttributeName, NSKeyValueObservingOptionNew, NSLayoutConstraint, NSLayoutManager, NSLeftArrowFunctionKey, \
                   NSLeftTextAlignment, NSLineBreakByWordWrapping, NSLineToBezierPathElement, NSLinkAttributeName, \
                   NSMenu, NSMenuDidAddItemNotification, NSMenuDidBeginTrackingNotification, NSMenuItem, \
                   NSMiniControlSize, NSMoveToBezierPathElement, NSMutableParagraphStyle, NSNib, \
                   NSOffState, NSOnState, NSParagraphStyleAttributeName, NSPasteboard, NSPasteboardTypePDF, \
                   NSPasteboardTypeTIFF, NSPasteboardURLReadingContentsConformToTypesKey, \
                   NSPasteboardURLReadingFileURLsOnlyKey, NSPDFImageRep, NSPNGFileType, \
                   NSPreferredScrollerStyleDidChangeNotification, NSPrintOperation, \
                   NSRectFill, NSRectFillUsingOperation, NSResponder, NSRightArrowFunctionKey, NSRightTextAlignment, NSRTFTextDocumentType, NSSavePanel, NSScreen, \
                   NSScrollElasticityAllowed, NSScrollElasticityNone, NSScrollViewDidEndLiveMagnifyNotification, \
                   NSScrollViewWillStartLiveMagnifyNotification, NSShadow, NSShiftKeyMask, NSSlider, NSSmallControlSize, \
                   NSSplitView, NSStringPboardType, NSSwitch, NSTerminateLater, NSTerminateNow, NSTextContainer, \
                   NSTextField, NSTextFinder, NSTextStorage, NSTextView, NSTIFFFileType, NSToolbarItem, \
                   NSTrackingActiveInActiveApp, NSTrackingActiveInKeyWindow, NSTrackingArea, \
                   NSTrackingMouseEnteredAndExited, NSTrackingMouseMoved, NSUnboldFontMask, NSUnionRect, \
                   NSUnitalicFontMask, NSUpArrowFunctionKey, NSView, NSViewBoundsDidChangeNotification, NSViewFrameDidChangeNotification, \
                   NSViewMinXMargin, NSViewWidthSizable, NSVisualEffectMaterialPopover, \
                   NSVisualEffectMaterialTitlebar, NSVisualEffectMaterialUnderWindowBackground, NSVisualEffectView, \
                   NSWindow, NSWindowBackingLocationVideoMemory, NSWindowController, \
                   NSWindowStyleMaskFullScreen, NSWindowStyleMaskFullSizeContentView, NSWindowTabbingModeAutomatic, NSWindowTabbingModePreferred, \
                   NSWorkspace
from Foundation import CIAffineTransform, CIColorMatrix, CIContext, CIFilter, CIImage, CIVector, Foundation, NO, \
                       NSAffineTransform, NSAffineTransformStruct, NSArray, NSAttributedString, NSAutoreleasePool, \
                       NSBundle, NSCharacterSet, NSData, NSDate, NSDateFormatter, NSDictionary, NSFileCoordinator, \
                       NSFileHandle, NSFileHandleDataAvailableNotification, NSHeight, NSInsetRect, \
                       NSIntersectionRange, NSIntersectionRect, NSLocale, NSLog, NSMacOSRomanStringEncoding, \
                       NSMakeRange, NSMapTable, NSMidX, NSMidY, NSMutableAttributedString, NSMutableData, \
                       NSNotFound, NSNotificationCenter, NSNull, NSObject, NSOffsetRect, NSOperationQueue, NSPoint, \
                       NSPointInRect, NSProcessInfo, NSRect, NSRectFromString, NSSelectorFromString, NSSize, \
                       NSString, \
                       NSStringFromRect, NSTimer, NSTimeZone, NSURL, NSURLContentModificationDateKey, NSUndoManager, \
                       NSUserDefaults, NSUTF8StringEncoding, NSWidth, NSZeroRect
from WebKit import WKUserScript, WKUserScriptInjectionTimeAtDocumentStart, WKWebView, WKWebViewConfiguration
from ColorSync import ColorSyncProfileCreate, ColorSyncProfileCreateWithName, ColorSyncTransformConvert, \
                      ColorSyncTransformCreate, kColorSync32BitFloat, kColorSyncAlphaNone, \
                      kColorSyncDisplayP3Profile, kColorSyncProfile, \
                      kColorSyncRenderingIntent, kColorSyncRenderingIntentRelative, kColorSyncTransformDeviceToPCS, \
                      kColorSyncTransformPCSToDevice, kColorSyncTransformTag
from objc import IBAction, IBOutlet

NSObject.new().copy # invoke copy once so pyobjc 11 will be able to look it up successfully
nscopy = NSObject.pyobjc_instanceMethods.copy # cache the lookup for faster copies in the future
