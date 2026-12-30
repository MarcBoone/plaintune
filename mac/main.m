// Mijn Muziek: eigen Mac-venster om de speler. Bevat zelf de benodigde declaraties, zodat er geen SDK nodig is.
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <stdbool.h>
#define YES ((BOOL)1)
#define NO ((BOOL)0)
#define nil ((id)0)
typedef bool BOOL;
typedef unsigned long NSUInteger; typedef long NSInteger;
typedef struct { double x, y, w, h; } NSRect;
typedef struct { double w, h; } NSSize;
@class NSString, NSURL, NSMenu, NSWindow, WKWebView, NSArray, NSError;
__attribute__((objc_root_class)) @interface NSObject { Class isa; }
+ (id)alloc; + (id)new; - (id)init; - (id)retain;
- (BOOL)respondsToSelector:(SEL)s;
- (void)performSelector:(SEL)s withObject:(id)o afterDelay:(double)d;
@end
@interface NSString : NSObject
+ (id)stringWithFormat:(NSString *)f, ...; + (id)stringWithUTF8String:(const char *)s;
- (const char *)UTF8String; - (NSString *)stringByAppendingString:(NSString *)s;
@end
@interface NSConstantString : NSString @end
@interface NSArray : NSObject
+ (id)arrayWithObjects:(const id *)o count:(NSUInteger)n; @end
@interface NSDictionary : NSObject @end
@interface NSMutableDictionary : NSDictionary
+ (id)dictionaryWithDictionary:(id)d; - (void)setObject:(id)o forKey:(id)k; @end
@interface NSProcessInfo : NSObject
+ (id)processInfo; - (id)environment; @end
@interface NSURL : NSObject
+ (id)URLWithString:(NSString *)s; @end
@interface NSURLRequest : NSObject
+ (id)requestWithURL:(id)u cachePolicy:(NSUInteger)p timeoutInterval:(double)t; @end
@interface NSBundle : NSObject
+ (id)mainBundle; - (NSString *)resourcePath; - (NSString *)bundlePath; @end
@interface NSTask : NSObject
- (void)setLaunchPath:(NSString *)p; - (void)setArguments:(id)a; - (void)setEnvironment:(id)e;
- (void)launch; - (void)waitUntilExit; @end
@interface NSMenuItem : NSObject
- (void)setSubmenu:(id)m; - (void)setTarget:(id)t; - (void)setKeyEquivalentModifierMask:(NSUInteger)m;
+ (id)separatorItem; @end
@interface NSMenu : NSObject
- (id)initWithTitle:(NSString *)t; - (void)addItem:(id)i;
- (id)addItemWithTitle:(NSString *)t action:(SEL)a keyEquivalent:(NSString *)k; @end
@interface NSWindow : NSObject
- (id)initWithContentRect:(NSRect)r styleMask:(NSUInteger)m backing:(NSUInteger)b defer:(BOOL)d;
- (void)setContentView:(id)v; - (void)setTitle:(NSString *)t; - (void)center; - (void)setContentMinSize:(NSSize)s;
- (BOOL)setFrameAutosaveName:(NSString *)n; - (BOOL)setFrameUsingName:(NSString *)n;
- (void)setReleasedWhenClosed:(BOOL)b; - (void)makeKeyAndOrderFront:(id)s; - (BOOL)makeFirstResponder:(id)v;
- (void)setTabbingMode:(NSInteger)m; - (void)setCollectionBehavior:(NSUInteger)b; @end
@interface NSOpenPanel : NSWindow
+ (id)openPanel; - (void)setAllowsMultipleSelection:(BOOL)b; - (NSInteger)runModal; - (id)URLs; @end
@interface NSApplication : NSObject
+ (id)sharedApplication; - (void)setDelegate:(id)d; - (BOOL)setActivationPolicy:(NSInteger)p;
- (void)setMainMenu:(id)m; - (void)setWindowsMenu:(id)m; - (void)activateIgnoringOtherApps:(BOOL)b; - (void)run;
- (void)terminate:(id)s; @end
@interface WKPreferences : NSObject
- (void)setInactiveSchedulingPolicy:(NSInteger)p; @end
@interface WKWebViewConfiguration : NSObject
- (void)setMediaTypesRequiringUserActionForPlayback:(NSUInteger)t; - (WKPreferences *)preferences; @end
@interface WKOpenPanelParameters : NSObject
- (BOOL)allowsMultipleSelection; @end
@interface WKWebView : NSObject
- (id)initWithFrame:(NSRect)r configuration:(id)c; - (void)setNavigationDelegate:(id)d; - (void)setUIDelegate:(id)d;
- (id)loadRequest:(id)r; - (id)loadHTMLString:(NSString *)h baseURL:(id)u; - (id)reload;
- (void)evaluateJavaScript:(NSString *)s completionHandler:(void (^)(id, id))h; @end

#define ADRES @"http://127.0.0.1:47816/"
static NSWindow *venster; static WKWebView *web; static int pogingen; static BOOL geladen;

static void voerUit(NSString *pad, const id *args, NSUInteger n, BOOL wacht) {
    NSTask *t = [NSTask new];
    NSMutableDictionary *env = [NSMutableDictionary dictionaryWithDictionary:[[NSProcessInfo processInfo] environment]];
    [env setObject:@"1" forKey:@"MM_NOOPEN"];
    [env setObject:[NSString stringWithFormat:@"%d", getpid()] forKey:@"MM_PID"];
    [t setLaunchPath:pad]; [t setArguments:[NSArray arrayWithObjects:args count:n]]; [t setEnvironment:env];
    @try { [t launch]; if (wacht) [t waitUntilExit]; } @catch (id e) { fprintf(stderr, "starten mislukt\n"); }
}

@interface Speler : NSObject @end
@implementation Speler
- (void)laad { [web loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:ADRES] cachePolicy:1 timeoutInterval:30]]; }
- (void)opnieuw:(id)s { pogingen = 0; [self laad]; }
- (void)speel:(id)s { [web evaluateJavaScript:@"toggle();0" completionHandler:0]; }
- (void)volgende:(id)s { [web evaluateJavaScript:@"next();0" completionHandler:0]; }
- (void)vorige:(id)s { [web evaluateJavaScript:@"prev();0" completionHandler:0]; }
- (void)zoek:(id)s { [web evaluateJavaScript:@"document.getElementById('q').focus();0" completionHandler:0]; }
- (void)toon:(id)s {
    [venster makeKeyAndOrderFront:nil]; [venster makeFirstResponder:web];
    [[NSApplication sharedApplication] activateIgnoringOtherApps:YES];
}
- (void)applicationDidFinishLaunching:(id)n {
    id a[] = { [[[NSBundle mainBundle] resourcePath] stringByAppendingString:@"/server-start"] };
    voerUit(@"/bin/bash", a, 1, NO);
    WKWebViewConfiguration *c = [WKWebViewConfiguration new];
    [c setMediaTypesRequiringUserActionForPlayback:0];
    // Muziek moet ook doorspelen als het venster dicht of verborgen is.
    if ([[c preferences] respondsToSelector:@selector(setInactiveSchedulingPolicy:)]) [[c preferences] setInactiveSchedulingPolicy:2];
    NSRect r = { 0, 0, 1240, 800 };
    web = [[WKWebView alloc] initWithFrame:r configuration:c];
    [web setNavigationDelegate:self]; [web setUIDelegate:self];
    venster = [[NSWindow alloc] initWithContentRect:r styleMask:15 backing:2 defer:NO];
    [venster setReleasedWhenClosed:NO]; [venster setTitle:@"Mijn Muziek"]; [venster setTabbingMode:2];
    NSSize m = { 560, 460 }; [venster setContentMinSize:m]; [venster setCollectionBehavior:1 << 7];
    [venster setContentView:web];
    if (![venster setFrameUsingName:@"speler"]) [venster center];
    [venster setFrameAutosaveName:@"speler"];
    [self toon:nil];
    [self performSelector:@selector(laad) withObject:nil afterDelay:0.8];
}
- (BOOL)applicationShouldHandleReopen:(id)app hasVisibleWindows:(BOOL)v { [self toon:nil]; return NO; }
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(id)app { return NO; }
- (BOOL)applicationSupportsSecureRestorableState:(id)app { return YES; }
- (void)applicationWillTerminate:(id)n {
    id a[] = { @"-s", @"-m", @"2", @"-o", @"/dev/null", @"-H", @"X-Mijn-Muziek: 1", @"-d", @"{}", ADRES @"api/quit" };
    voerUit(@"/usr/bin/curl", a, 10, YES);
}
- (void)webView:(id)w didFinishNavigation:(id)n { pogingen = 0; geladen = YES; }
- (void)webView:(id)w didFailProvisionalNavigation:(id)n withError:(NSError *)e {
    // De speler op de achtergrond is nog aan het opstarten.
    if (++pogingen < 60) { [self performSelector:@selector(laad) withObject:nil afterDelay:0.5]; return; }
    [web loadHTMLString:@"<body style='font:16px -apple-system;padding:60px;color-scheme:light dark'><h2>De speler start niet</h2><p>Kies in het menu Weergave voor Laad opnieuw. Helpt dat niet, sluit Mijn Muziek dan helemaal af en open de app opnieuw." baseURL:nil];
}
- (void)webViewWebContentProcessDidTerminate:(id)w { [self laad]; }
- (void)webView:(id)w runOpenPanelWithParameters:(WKOpenPanelParameters *)p initiatedByFrame:(id)f completionHandler:(void (^)(id))klaar {
    NSOpenPanel *o = [NSOpenPanel openPanel]; [o setAllowsMultipleSelection:[p allowsMultipleSelection]];
    klaar([o runModal] == 1 ? [o URLs] : nil);
}
@end

static NSMenu *menu(NSMenu *balk, NSString *titel) {
    NSMenuItem *i = [balk addItemWithTitle:titel action:0 keyEquivalent:@""];
    NSMenu *m = [[NSMenu alloc] initWithTitle:titel]; [i setSubmenu:m]; return m;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc > 1 && !strcmp(argv[1], "--speler")) {   // aanroep door het oude Dock-programmaatje
            execl("/usr/bin/open", "open", [[[NSBundle mainBundle] bundlePath] UTF8String], (char *)0);
            return 1;
        }
        NSApplication *app = [NSApplication sharedApplication]; Speler *s = [Speler new];
        [app setActivationPolicy:0]; [app setDelegate:s];
        NSMenu *b = [[NSMenu alloc] initWithTitle:@""], *m;
        m = menu(b, @"Mijn Muziek");
        [m addItemWithTitle:@"Over Mijn Muziek" action:@selector(orderFrontStandardAboutPanel:) keyEquivalent:@""];
        [m addItem:[NSMenuItem separatorItem]];
        [m addItemWithTitle:@"Verberg Mijn Muziek" action:@selector(hide:) keyEquivalent:@"h"];
        [m addItemWithTitle:@"Verberg andere" action:@selector(hideOtherApplications:) keyEquivalent:@"H"];
        [m addItem:[NSMenuItem separatorItem]];
        [m addItemWithTitle:@"Stop Mijn Muziek" action:@selector(terminate:) keyEquivalent:@"q"];
        m = menu(b, @"Wijzig");
        [m addItemWithTitle:@"Herstel" action:@selector(undo:) keyEquivalent:@"z"];
        [m addItem:[NSMenuItem separatorItem]];
        [m addItemWithTitle:@"Knip" action:@selector(cut:) keyEquivalent:@"x"];
        [m addItemWithTitle:@"Kopieer" action:@selector(copy:) keyEquivalent:@"c"];
        [m addItemWithTitle:@"Plak" action:@selector(paste:) keyEquivalent:@"v"];
        [m addItemWithTitle:@"Selecteer alles" action:@selector(selectAll:) keyEquivalent:@"a"];
        [m addItem:[NSMenuItem separatorItem]];
        [[m addItemWithTitle:@"Zoek" action:@selector(zoek:) keyEquivalent:@"f"] setTarget:s];
        m = menu(b, @"Regelaars");
        [[m addItemWithTitle:@"Speel af of pauzeer" action:@selector(speel:) keyEquivalent:@"p"] setTarget:s];
        [[m addItemWithTitle:@"Volgende" action:@selector(volgende:) keyEquivalent:@"\uF703"] setTarget:s];
        [[m addItemWithTitle:@"Vorige" action:@selector(vorige:) keyEquivalent:@"\uF702"] setTarget:s];
        m = menu(b, @"Weergave");
        [[m addItemWithTitle:@"Laad opnieuw" action:@selector(opnieuw:) keyEquivalent:@"r"] setTarget:s];
        m = menu(b, @"Venster"); 
        [m addItemWithTitle:@"Minimaliseer" action:@selector(performMiniaturize:) keyEquivalent:@"m"];
        [m addItemWithTitle:@"Sluit venster" action:@selector(performClose:) keyEquivalent:@"w"];
        [[m addItemWithTitle:@"Toon speler" action:@selector(toon:) keyEquivalent:@"0"] setTarget:s];
        [app setMainMenu:b]; [app setWindowsMenu:m];
        [app run];
    }
    return 0;
}
