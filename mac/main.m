// Plaintune: eigen Mac-venster om de speler. Bevat zelf de benodigde declaraties, zodat er geen SDK nodig is.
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
- (BOOL)hasPrefix:(NSString *)s;
@end
@interface NSConstantString : NSString @end
@interface NSArray : NSObject
+ (id)arrayWithObjects:(const id *)o count:(NSUInteger)n; - (id)firstObject; @end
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
+ (id)mainBundle; - (NSString *)resourcePath; - (NSArray *)preferredLocalizations; @end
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
static NSWindow *venster; static WKWebView *web; static int pogingen; static BOOL geladen, nl;
// Teksten in twee talen; macOS kiest op basis van nl.lproj en en.lproj.
#define T(ned, eng) (nl ? ned : eng)

static void voerUit(NSString *pad, const id *args, NSUInteger n, BOOL wacht) {
    NSTask *t = [NSTask new];
    NSMutableDictionary *env = [NSMutableDictionary dictionaryWithDictionary:[[NSProcessInfo processInfo] environment]];
    [env setObject:@"1" forKey:@"MM_NOOPEN"];
    [env setObject:[NSString stringWithFormat:@"%d", getpid()] forKey:@"MM_PID"];
    [env setObject:nl ? @"nl" : @"en" forKey:@"MM_LANG"];
    [t setLaunchPath:pad]; [t setArguments:[NSArray arrayWithObjects:args count:n]]; [t setEnvironment:env];
    @try { [t launch]; if (wacht) [t waitUntilExit]; } @catch (id e) { fprintf(stderr, "starten mislukt\n"); }
}

@interface Speler : NSObject @end
@implementation Speler
- (void)laad { [web loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:nl ? ADRES @"?lang=nl" : ADRES @"?lang=en"] cachePolicy:1 timeoutInterval:30]]; }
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
    // Eerst wachten: server-start neemt eenmalig de gegevens van Mijn Muziek over, voordat het venster die opent.
    id v[] = { a[0], @"--overnemen" };
    voerUit(@"/bin/bash", v, 2, YES);
    voerUit(@"/bin/bash", a, 1, NO);
    WKWebViewConfiguration *c = [WKWebViewConfiguration new];
    [c setMediaTypesRequiringUserActionForPlayback:0];
    // Muziek moet ook doorspelen als het venster dicht of verborgen is.
    if ([[c preferences] respondsToSelector:@selector(setInactiveSchedulingPolicy:)]) [[c preferences] setInactiveSchedulingPolicy:2];
    NSRect r = { 0, 0, 1240, 800 };
    web = [[WKWebView alloc] initWithFrame:r configuration:c];
    [web setNavigationDelegate:self]; [web setUIDelegate:self];
    venster = [[NSWindow alloc] initWithContentRect:r styleMask:15 backing:2 defer:NO];
    [venster setReleasedWhenClosed:NO]; [venster setTitle:@"Plaintune"]; [venster setTabbingMode:2];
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
    id a[] = { @"-s", @"-m", @"2", @"-o", @"/dev/null", @"-H", @"X-Plaintune: 1", @"-d", @"{}", ADRES @"api/quit" };
    voerUit(@"/usr/bin/curl", a, 10, YES);
}
- (void)webView:(id)w didFinishNavigation:(id)n { pogingen = 0; geladen = YES; }
- (void)webView:(id)w didFailProvisionalNavigation:(id)n withError:(NSError *)e {
    // De speler op de achtergrond is nog aan het opstarten.
    if (++pogingen < 60) { [self performSelector:@selector(laad) withObject:nil afterDelay:0.5]; return; }
    [web loadHTMLString:[@"<body style='font:16px -apple-system;padding:60px;color-scheme:light dark'>" stringByAppendingString:
        T(@"<h2>De speler start niet</h2><p>Kies in het menu Weergave voor Laad opnieuw. Helpt dat niet, sluit Plaintune dan helemaal af en open de app opnieuw.",
          @"<h2>The player isn't starting</h2><p>Choose Reload from the View menu. If that doesn't help, quit Plaintune and open it again.")] baseURL:nil];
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
        nl = [[[[NSBundle mainBundle] preferredLocalizations] firstObject] hasPrefix:@"nl"];
        NSApplication *app = [NSApplication sharedApplication]; Speler *s = [Speler new];
        [app setActivationPolicy:0]; [app setDelegate:s];
        NSMenu *b = [[NSMenu alloc] initWithTitle:@""], *m;
        m = menu(b, @"Plaintune");
        [m addItemWithTitle:T(@"Over Plaintune", @"About Plaintune") action:@selector(orderFrontStandardAboutPanel:) keyEquivalent:@""];
        [m addItem:[NSMenuItem separatorItem]];
        [m addItemWithTitle:T(@"Verberg Plaintune", @"Hide Plaintune") action:@selector(hide:) keyEquivalent:@"h"];
        [m addItemWithTitle:T(@"Verberg andere", @"Hide Others") action:@selector(hideOtherApplications:) keyEquivalent:@"H"];
        [m addItem:[NSMenuItem separatorItem]];
        [m addItemWithTitle:T(@"Stop Plaintune", @"Quit Plaintune") action:@selector(terminate:) keyEquivalent:@"q"];
        m = menu(b, T(@"Wijzig", @"Edit"));
        [m addItemWithTitle:T(@"Herstel", @"Undo") action:@selector(undo:) keyEquivalent:@"z"];
        [m addItem:[NSMenuItem separatorItem]];
        [m addItemWithTitle:T(@"Knip", @"Cut") action:@selector(cut:) keyEquivalent:@"x"];
        [m addItemWithTitle:T(@"Kopieer", @"Copy") action:@selector(copy:) keyEquivalent:@"c"];
        [m addItemWithTitle:T(@"Plak", @"Paste") action:@selector(paste:) keyEquivalent:@"v"];
        [m addItemWithTitle:T(@"Selecteer alles", @"Select All") action:@selector(selectAll:) keyEquivalent:@"a"];
        [m addItem:[NSMenuItem separatorItem]];
        [[m addItemWithTitle:T(@"Zoek", @"Find") action:@selector(zoek:) keyEquivalent:@"f"] setTarget:s];
        m = menu(b, T(@"Regelaars", @"Controls"));
        [[m addItemWithTitle:T(@"Speel af of pauzeer", @"Play or Pause") action:@selector(speel:) keyEquivalent:@"p"] setTarget:s];
        [[m addItemWithTitle:T(@"Volgende", @"Next") action:@selector(volgende:) keyEquivalent:@"\uF703"] setTarget:s];
        [[m addItemWithTitle:T(@"Vorige", @"Previous") action:@selector(vorige:) keyEquivalent:@"\uF702"] setTarget:s];
        m = menu(b, T(@"Weergave", @"View"));
        [[m addItemWithTitle:T(@"Laad opnieuw", @"Reload") action:@selector(opnieuw:) keyEquivalent:@"r"] setTarget:s];
        m = menu(b, T(@"Venster", @"Window")); 
        [m addItemWithTitle:T(@"Minimaliseer", @"Minimize") action:@selector(performMiniaturize:) keyEquivalent:@"m"];
        [m addItemWithTitle:T(@"Sluit venster", @"Close Window") action:@selector(performClose:) keyEquivalent:@"w"];
        [[m addItemWithTitle:T(@"Toon speler", @"Show Player") action:@selector(toon:) keyEquivalent:@"0"] setTarget:s];
        [app setMainMenu:b]; [app setWindowsMenu:m];
        [app run];
    }
    return 0;
}
