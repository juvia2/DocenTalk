import 'dart:math' as math;
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';

bool reduceMotion(BuildContext context) =>
    MediaQuery.disableAnimationsOf(context) ||
    // Flutter Web sets accessibleNavigation whenever its semantics tree is
    // enabled, including our always-available keyboard/screen-reader support.
    // The browser's prefers-reduced-motion maps to disableAnimations instead.
    (!kIsWeb && MediaQuery.accessibleNavigationOf(context));

/// Only the active route's outer scroll view drives the shared choreography.
/// Nested conversations, carousels and sheets never move the app header.
class PageMotionController extends ChangeNotifier {
  ScrollController? _scroll;
  double offset = 0, viewport = 0, extent = 0;
  bool _disposed = false;
  double get progress => extent <= 0 ? 0 : (offset / extent).clamp(0, 1);

  void returnToTop({required bool immediately}) {
    if (_scroll?.hasClients != true) return;
    if (immediately) {
      _scroll!.jumpTo(0);
    } else {
      _scroll!.animateTo(
        0,
        duration: const Duration(milliseconds: 650),
        curve: Curves.easeInOutCubic,
      );
    }
  }

  void bind(ScrollController scroll) {
    if (identical(_scroll, scroll)) return;
    _scroll?.removeListener(refresh);
    _scroll = scroll..addListener(refresh);
    offset = viewport = extent = 0;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_disposed && identical(_scroll, scroll)) refresh();
    });
  }

  void unbind(ScrollController scroll) {
    if (!identical(_scroll, scroll)) return;
    scroll.removeListener(refresh);
    _scroll = null;
  }

  void refresh() {
    if (_disposed || _scroll?.hasClients != true) return;
    final position = _scroll!.position;
    if (!position.hasContentDimensions) return;
    final nextOffset = position.pixels.clamp(0.0, position.maxScrollExtent);
    if (offset == nextOffset &&
        viewport == position.viewportDimension &&
        extent == position.maxScrollExtent) {
      return;
    }
    offset = nextOffset;
    viewport = position.viewportDimension;
    extent = position.maxScrollExtent;
    notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _scroll?.removeListener(refresh);
    super.dispose();
  }
}

class PageMotionScope extends InheritedWidget {
  const PageMotionScope({
    super.key,
    required this.controller,
    required super.child,
  });
  final PageMotionController controller;
  static PageMotionController? maybeOf(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<PageMotionScope>()?.controller;
  @override
  bool updateShouldNotify(PageMotionScope oldWidget) =>
      controller != oldWidget.controller;
}

/// Small opposing offsets give the three exhibition columns depth while keeping
/// their measured layout and each artwork's hit area intact.
class MuseumColumnMotion extends StatelessWidget {
  const MuseumColumnMotion({
    super.key,
    required this.column,
    required this.enabled,
    required this.child,
  });
  final int column;
  final bool enabled;
  final Widget child;
  @override
  Widget build(BuildContext context) {
    final motion = PageMotionScope.maybeOf(context);
    if (!enabled || reduceMotion(context) || motion == null) return child;
    return AnimatedBuilder(
      animation: motion,
      child: child,
      builder: (context, child) {
        final amount = (motion.offset / 1800).clamp(0.0, 1.0) * 22;
        return Transform.translate(
          offset: Offset(
            0,
            amount *
                (column == 1
                    ? 1
                    : column == 0
                    ? -.65
                    : -.3),
          ),
          child: child,
        );
      },
    );
  }
}

/// Reveals a section once when it enters the outer viewport. After completing,
/// it detaches from scrolling; there are no timers or perpetual frame callbacks.
class ScrollReveal extends StatefulWidget {
  const ScrollReveal({super.key, required this.child, this.order = 0});
  final Widget child;
  final int order;
  @override
  State<ScrollReveal> createState() => _ScrollRevealState();
}

class _ScrollRevealState extends State<ScrollReveal>
    with SingleTickerProviderStateMixin {
  late final animation = AnimationController(vsync: this, value: 1);
  PageMotionController? motion;
  bool initialized = false, revealed = false;
  double distance = 32;
  late Animation<double> eased;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final next = PageMotionScope.maybeOf(context);
    final reduced = reduceMotion(context);
    final mobile = MediaQuery.sizeOf(context).width < 850;
    distance = mobile ? 16 : 32;
    final delay = widget.order.clamp(0, 3) * (mobile ? 50 : 80);
    final duration = mobile ? 560 : 860;
    animation.duration = Duration(milliseconds: duration + delay);
    eased = animation.drive(
      CurveTween(
        curve: Interval(delay / (duration + delay), 1, curve: museumEase),
      ),
    );
    if (motion != next) {
      motion?.removeListener(checkVisibility);
      motion = next;
      if (!revealed) motion?.addListener(checkVisibility);
    }
    if (reduced || next == null) {
      reveal(immediately: true);
    } else if (!initialized) {
      animation.value = 0;
    }
    initialized = true;
    WidgetsBinding.instance.addPostFrameCallback((_) => checkVisibility());
  }

  void checkVisibility() {
    if (!mounted || revealed || motion == null || motion!.viewport <= 0) return;
    final box = context.findRenderObject();
    if (box is! RenderBox || !box.hasSize || !box.attached) return;
    final viewport = RenderAbstractViewport.maybeOf(box);
    if (viewport == null) return;
    final top = viewport.getOffsetToReveal(box, 0).offset;
    final threshold = math.min(box.size.height * .12, 64);
    if (top + threshold <= motion!.offset + motion!.viewport) reveal();
  }

  void reveal({bool immediately = false}) {
    revealed = true;
    motion?.removeListener(checkVisibility);
    if (immediately) {
      animation.value = 1;
    } else {
      animation.forward();
    }
  }

  @override
  void dispose() {
    motion?.removeListener(checkVisibility);
    animation.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Focus(
    canRequestFocus: false,
    onFocusChange: (focused) {
      if (focused && !revealed) reveal(immediately: true);
    },
    child: AnimatedBuilder(
      animation: animation,
      child: RevealProgress(animation: eased, child: widget.child),
      builder: (context, child) => Opacity(
        // The fade finishes early so the last stretch is pure movement.
        opacity: (eased.value * 1.6).clamp(0, 1),
        alwaysIncludeSemantics: true,
        child: Transform.translate(
          offset: Offset(0, distance * (1 - eased.value)),
          child: child,
        ),
      ),
    ),
  );
}

/// Button content reacts to pointer and keyboard states while its native hit
/// area, focus ring and disabled behavior remain unchanged.
Widget buttonMotionBuilder(
  BuildContext context,
  Set<WidgetState> states,
  Widget? child,
) {
  if (reduceMotion(context)) return child ?? const SizedBox.shrink();
  final pressed = states.contains(WidgetState.pressed);
  final hovered =
      states.contains(WidgetState.hovered) &&
      !states.contains(WidgetState.disabled);
  return AnimatedScale(
    scale: pressed ? .97 : 1,
    duration: const Duration(milliseconds: 160),
    curve: Curves.easeOutCubic,
    child: AnimatedSlide(
      offset: Offset(0, hovered && !pressed ? -.035 : 0),
      duration: const Duration(milliseconds: 180),
      curve: Curves.easeOutCubic,
      child: child,
    ),
  );
}

/// One soft landing shared by every entrance, so the whole site moves with the
/// same hand: quick to leave, slow to settle.
const museumEase = Cubic(.16, 1, .3, 1);

/// Lets descendants follow the progress of the [ScrollReveal] around them.
class RevealProgress extends InheritedWidget {
  const RevealProgress({
    super.key,
    required this.animation,
    required super.child,
  });
  final Animation<double> animation;
  static Animation<double>? maybeOf(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<RevealProgress>()?.animation;
  @override
  bool updateShouldNotify(RevealProgress oldWidget) =>
      animation != oldWidget.animation;
}

/// An artwork starts slightly enlarged inside its frame and settles to its
/// true size while the surrounding reveal fades in. The frame itself (and the
/// hit area) never moves.
class RevealSettle extends StatelessWidget {
  const RevealSettle({super.key, required this.child, this.amount = .09});
  final Widget child;
  final double amount;
  @override
  Widget build(BuildContext context) {
    final animation = RevealProgress.maybeOf(context);
    if (animation == null || reduceMotion(context)) return child;
    return AnimatedBuilder(
      animation: animation,
      child: child,
      builder: (context, child) => Transform.scale(
        scale: 1 + amount * (1 - animation.value),
        child: child,
      ),
    );
  }
}

/// Plays once when the widget is first built: a fade with a short rise.
/// [delay] staggers siblings; [animate] false shows the child immediately
/// (used for items that were already seen, e.g. recycled list rows).
class Entrance extends StatefulWidget {
  const Entrance({
    super.key,
    required this.child,
    this.delay = Duration.zero,
    this.duration = const Duration(milliseconds: 720),
    this.rise = 18,
    this.animate = true,
  });
  final Widget child;
  final Duration delay, duration;
  final double rise;
  final bool animate;
  @override
  State<Entrance> createState() => _EntranceState();
}

class _EntranceState extends State<Entrance>
    with SingleTickerProviderStateMixin {
  late final controller = AnimationController(
    vsync: this,
    duration: widget.delay + widget.duration,
    value: widget.animate ? 0 : 1,
  );
  late final Animation<double> eased = CurvedAnimation(
    parent: controller,
    curve: Interval(
      widget.delay.inMicroseconds /
          (widget.delay + widget.duration).inMicroseconds,
      1,
      curve: museumEase,
    ),
  );
  bool started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (started) return;
    started = true;
    if (!widget.animate || reduceMotion(context)) {
      controller.value = 1;
    } else {
      controller.forward();
    }
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => FadeTransition(
    opacity: eased,
    alwaysIncludeSemantics: true,
    child: AnimatedBuilder(
      animation: eased,
      child: widget.child,
      builder: (context, child) => Transform.translate(
        offset: Offset(0, widget.rise * (1 - eased.value)),
        child: child,
      ),
    ),
  );
}

/// A column whose lines arrive one after another.
class StaggeredColumn extends StatelessWidget {
  const StaggeredColumn({
    super.key,
    required this.children,
    this.step = const Duration(milliseconds: 90),
    this.start = Duration.zero,
    this.crossAxisAlignment = CrossAxisAlignment.start,
  });
  final List<Widget> children;
  final Duration step, start;
  final CrossAxisAlignment crossAxisAlignment;
  @override
  Widget build(BuildContext context) {
    var line = 0;
    return Column(
      crossAxisAlignment: crossAxisAlignment,
      mainAxisSize: MainAxisSize.min,
      children: [
        for (final child in children)
          // Spacers keep their place in the rhythm without taking a beat.
          child is SizedBox && child.child == null
              ? child
              : Entrance(delay: start + step * line++, child: child),
      ],
    );
  }
}

/// A slow, one-shot drift toward the picture while it is the selected slide.
/// It runs once per selection and then rests; nothing loops.
class SlowZoom extends StatefulWidget {
  const SlowZoom({super.key, required this.active, required this.child});
  final bool active;
  final Widget child;
  @override
  State<SlowZoom> createState() => _SlowZoomState();
}

class _SlowZoomState extends State<SlowZoom>
    with SingleTickerProviderStateMixin {
  late final controller = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 12),
  );
  late final Animation<double> eased = CurvedAnimation(
    parent: controller,
    curve: Curves.easeOutSine,
  );
  bool started = false;

  void sync() {
    if (widget.active && !reduceMotion(context)) {
      controller.forward(from: 0);
    } else {
      controller.value = 0;
    }
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!started) {
      started = true;
      sync();
    }
  }

  @override
  void didUpdateWidget(SlowZoom oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.active != widget.active) sync();
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: eased,
    child: widget.child,
    builder: (context, child) =>
        Transform.scale(scale: 1 + .06 * eased.value, child: child),
  );
}

/// Fades a decoded image in once instead of popping it over its placeholder.
class ImageFadeIn extends StatefulWidget {
  const ImageFadeIn({super.key, required this.child});
  final Widget child;
  @override
  State<ImageFadeIn> createState() => _ImageFadeInState();
}

class _ImageFadeInState extends State<ImageFadeIn>
    with SingleTickerProviderStateMixin {
  late final controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 520),
  );
  bool started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (started) return;
    started = true;
    if (reduceMotion(context)) {
      controller.value = 1;
    } else {
      controller.forward();
    }
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => FadeTransition(
    opacity: CurvedAnimation(parent: controller, curve: Curves.easeOut),
    alwaysIncludeSemantics: true,
    child: widget.child,
  );
}

/// A short overshoot when [active] turns on, e.g. a like landing. It never
/// plays on first build, so a page of already-liked works stays still.
class Pop extends StatefulWidget {
  const Pop({super.key, required this.active, required this.child});
  final bool active;
  final Widget child;
  @override
  State<Pop> createState() => _PopState();
}

class _PopState extends State<Pop> with SingleTickerProviderStateMixin {
  late final controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 420),
    value: 1,
  );
  late final Animation<double> scale = Tween<double>(
    begin: .55,
    end: 1,
  ).animate(CurvedAnimation(parent: controller, curve: Curves.easeOutBack));

  @override
  void didUpdateWidget(Pop oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (!oldWidget.active && widget.active && !reduceMotion(context)) {
      controller.forward(from: 0);
    }
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) =>
      ScaleTransition(scale: scale, child: widget.child);
}

/// Cards rise a few pixels under the pointer; layout and hit area stay put.
class HoverLift extends StatefulWidget {
  const HoverLift({super.key, required this.child});
  final Widget child;
  @override
  State<HoverLift> createState() => _HoverLiftState();
}

class _HoverLiftState extends State<HoverLift> {
  bool hover = false;
  @override
  Widget build(BuildContext context) => MouseRegion(
    onEnter: (_) => setState(() => hover = true),
    onExit: (_) => setState(() => hover = false),
    child: AnimatedContainer(
      duration: const Duration(milliseconds: 520),
      curve: museumEase,
      transform: Matrix4.translationValues(
        0,
        hover && !reduceMotion(context) ? -6 : 0,
        0,
      ),
      child: widget.child,
    ),
  );
}

/// Three dots breathing in turn while an answer is on its way. The one
/// repeating motion on the site: it lasts only as long as the wait, and stays
/// still under reduced motion.
class TypingDots extends StatefulWidget {
  const TypingDots({super.key, required this.color});
  final Color color;
  @override
  State<TypingDots> createState() => _TypingDotsState();
}

class _TypingDotsState extends State<TypingDots>
    with SingleTickerProviderStateMixin {
  late final controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1300),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (reduceMotion(context)) {
      controller.stop();
    } else if (!controller.isAnimating) {
      controller.repeat();
    }
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: controller,
    builder: (context, _) => Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        for (var i = 0; i < 3; i++)
          Builder(
            builder: (context) {
              final wave =
                  (math.sin((controller.value - i * .16) * 2 * math.pi) + 1) /
                  2;
              return Padding(
                padding: const EdgeInsets.only(right: 5),
                child: Transform.translate(
                  offset: Offset(0, -3 * wave),
                  child: Opacity(
                    opacity: .3 + .7 * wave,
                    child: DecoratedBox(
                      decoration: BoxDecoration(
                        color: widget.color,
                        shape: BoxShape.circle,
                      ),
                      child: const SizedBox(width: 6, height: 6),
                    ),
                  ),
                ),
              );
            },
          ),
      ],
    ),
  );
}
