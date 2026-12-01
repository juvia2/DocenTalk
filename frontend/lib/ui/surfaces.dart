import 'package:flutter/material.dart';
import 'motion.dart';

// One gallery-wall palette for every page. The names predate it: `paper` is
// the wall, `ink` the text on it, `green` the brass accent.
const paper = Color(0xff080808);
const ink = Color(0xfff5f3ee);
const green = Color(0xffd5c4a5);
const muted = Color(0xffb6b5af);
const line = Color(0xff333330);
const sage = Color(0xff90998b);
const pearl = Color(0xff121211);
const soft = Color(0xff1c1c1a);

/// Text and icons on an `ink` or `green` fill.
const onInk = Color(0xff080808);
const warn = Color(0xffe6a08c);
const museumBlack = paper;
const museumText = ink;
const museumMuted = muted;
const museumLine = line;

BoxDecoration surfaceDecoration({
  double radius = 4,
  bool dark = false,
  bool tinted = false,
}) => BoxDecoration(
  color: dark
      ? ink
      : tinted
      ? soft
      : pearl,
  borderRadius: BorderRadius.circular(radius.clamp(0, 4)),
  border: Border.all(color: dark ? ink : line),
);

/// One opaque wall colour keeps artwork colours and text contrast predictable.
class AppBackdrop extends StatelessWidget {
  const AppBackdrop({super.key, required this.child});
  final Widget child;
  @override
  Widget build(BuildContext context) => ColoredBox(color: paper, child: child);
}

class SurfacePanel extends StatelessWidget {
  const SurfacePanel({
    super.key,
    required this.child,
    this.padding = EdgeInsets.zero,
    this.radius = 4,
    this.dark = false,
    this.tinted = false,
  });
  final Widget child;
  final EdgeInsetsGeometry padding;
  final double radius;
  final bool dark, tinted;
  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: surfaceDecoration(radius: radius, dark: dark, tinted: tinted),
    child: Padding(padding: padding, child: child),
  );
}

ButtonStyle editorialButtonStyle({
  bool dark = false,
  bool quiet = false,
  bool tinted = false,
  double radius = 4,
  Size minimumSize = const Size(44, 46),
  EdgeInsetsGeometry padding = const EdgeInsets.symmetric(
    horizontal: 18,
    vertical: 12,
  ),
}) => ButtonStyle(
  minimumSize: WidgetStatePropertyAll(minimumSize),
  padding: WidgetStatePropertyAll(padding),
  elevation: const WidgetStatePropertyAll(0),
  shadowColor: const WidgetStatePropertyAll(Colors.transparent),
  surfaceTintColor: const WidgetStatePropertyAll(Colors.transparent),
  textStyle: const WidgetStatePropertyAll(
    TextStyle(
      fontFamily: 'ChironSungHK',
      fontSize: 13,
      fontWeight: FontWeight.w500,
      height: 1.2,
      leadingDistribution: TextLeadingDistribution.even,
    ),
  ),
  iconSize: const WidgetStatePropertyAll(17),
  backgroundColor: WidgetStateProperty.resolveWith(
    (s) => s.contains(WidgetState.disabled)
        ? (quiet ? Colors.transparent : soft)
        : quiet
        ? Colors.transparent
        : dark
        ? ink
        : tinted
        ? soft
        : Colors.transparent,
  ),
  foregroundColor: WidgetStateProperty.resolveWith(
    (s) => s.contains(WidgetState.disabled)
        ? muted
        : dark && !quiet
        ? onInk
        : ink,
  ),
  overlayColor: WidgetStateProperty.resolveWith(
    (s) => s.contains(WidgetState.pressed)
        ? (dark && !quiet ? const Color(0x25080808) : const Color(0x25ffffff))
        : s.contains(WidgetState.hovered)
        ? (dark && !quiet ? const Color(0x15080808) : const Color(0x12ffffff))
        : Colors.transparent,
  ),
  side: WidgetStateProperty.resolveWith(
    // Keyboard focus only: a mouse click must not leave a rounded ring behind.
    (s) =>
        s.contains(WidgetState.focused) &&
            FocusManager.instance.highlightMode ==
                FocusHighlightMode.traditional
        ? BorderSide(color: dark ? sage : green, width: 2)
        : BorderSide(color: dark || quiet ? Colors.transparent : line),
  ),
  shape: WidgetStatePropertyAll(
    RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(radius.clamp(0, 10)),
    ),
  ),
  animationDuration: Duration.zero,
  foregroundBuilder: buttonMotionBuilder,
  splashFactory: NoSplash.splashFactory,
);

class FilterPill extends StatelessWidget {
  const FilterPill({
    super.key,
    required this.label,
    required this.selected,
    required this.onSelected,
    this.avatar,
  });
  final Widget label;
  final Widget? avatar;
  final bool selected;
  final ValueChanged<bool>? onSelected;
  @override
  Widget build(BuildContext context) => Theme(
    data: Theme.of(context).copyWith(canvasColor: Colors.transparent),
    child: ChoiceChip(
      label: label,
      avatar: avatar,
      selected: selected,
      onSelected: onSelected,
      showCheckmark: false,
      color: WidgetStatePropertyAll(selected ? ink : Colors.transparent),
      side: BorderSide(color: selected ? ink : line),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
      elevation: 0,
      pressElevation: 0,
      shadowColor: Colors.transparent,
      selectedShadowColor: Colors.transparent,
      labelStyle: TextStyle(
        fontFamily: 'ChironSungHK',
        fontSize: 12,
        fontWeight: selected ? FontWeight.w600 : FontWeight.w400,
        color: selected ? onInk : ink,
      ),
      iconTheme: IconThemeData(color: selected ? onInk : muted, size: 16),
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
    ),
  );
}

class SourceChip extends StatelessWidget {
  const SourceChip({
    super.key,
    required this.label,
    required this.onPressed,
    this.avatar,
  });
  final Widget label;
  final Widget? avatar;
  final VoidCallback? onPressed;
  @override
  Widget build(BuildContext context) => ActionChip(
    label: label,
    avatar: avatar,
    onPressed: onPressed,
    backgroundColor: soft,
    disabledColor: soft,
    side: const BorderSide(color: line),
    elevation: 0,
    pressElevation: 0,
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
  );
}

class SurfaceDialog extends AlertDialog {
  const SurfaceDialog({
    super.key,
    super.title,
    super.content,
    super.actions,
    super.insetPadding,
    super.backgroundColor,
    super.scrollable,
    super.contentPadding,
    super.actionsPadding,
    super.titlePadding,
    super.constraints,
    super.semanticLabel,
  });
}
