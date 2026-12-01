import 'package:flutter/material.dart';
import 'design.dart';

ThemeData docentalkTheme() => ThemeData(
  useMaterial3: true,
  brightness: Brightness.dark,
  canvasColor: paper,
  scaffoldBackgroundColor: paper,
  fontFamily: 'ChironSungHK',
  colorScheme:
      ColorScheme.fromSeed(
        seedColor: green,
        brightness: Brightness.dark,
        surface: paper,
      ).copyWith(
        primary: ink,
        onPrimary: onInk,
        secondary: green,
        onSurface: ink,
        outline: line,
      ),
  dividerColor: line,
  textTheme: ThemeData.dark().textTheme.apply(
    fontFamily: 'ChironSungHK',
    bodyColor: ink,
    displayColor: ink,
  ),
  inputDecorationTheme: InputDecorationTheme(
    filled: true,
    fillColor: pearl,
    hoverColor: soft,
    prefixIconColor: muted,
    suffixIconColor: ink,
    labelStyle: sans(12, color: muted),
    hintStyle: sans(12, color: muted),
    floatingLabelStyle: sans(11, color: green, weight: FontWeight.w600),
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(4),
      borderSide: const BorderSide(color: line),
    ),
    enabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(4),
      borderSide: const BorderSide(color: line),
    ),
    focusedBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(4),
      borderSide: const BorderSide(color: ink, width: 1.5),
    ),
    disabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(4),
      borderSide: const BorderSide(color: line),
    ),
    contentPadding: const EdgeInsets.symmetric(horizontal: 18, vertical: 17),
  ),
  filledButtonTheme: FilledButtonThemeData(
    style: editorialButtonStyle(dark: true),
  ),
  elevatedButtonTheme: ElevatedButtonThemeData(
    style: editorialButtonStyle(dark: true),
  ),
  outlinedButtonTheme: OutlinedButtonThemeData(style: editorialButtonStyle()),
  textButtonTheme: TextButtonThemeData(
    style: editorialButtonStyle(
      quiet: true,
      minimumSize: const Size(44, 44),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
    ),
  ),
  iconButtonTheme: IconButtonThemeData(
    style: editorialButtonStyle(
      minimumSize: const Size(44, 44),
      padding: const EdgeInsets.all(11),
    ),
  ),
  segmentedButtonTheme: SegmentedButtonThemeData(
    style: editorialButtonStyle(quiet: true).copyWith(
      foregroundColor: WidgetStateProperty.resolveWith(
        (s) => s.contains(WidgetState.selected) ? green : muted,
      ),
    ),
  ),
  chipTheme: ChipThemeData(
    backgroundColor: soft,
    selectedColor: ink,
    disabledColor: soft,
    side: const BorderSide(color: line),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
    labelStyle: sans(11),
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
    elevation: 0,
    pressElevation: 0,
  ),
  cardTheme: CardThemeData(
    color: pearl,
    surfaceTintColor: Colors.transparent,
    elevation: 0,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(4),
      side: const BorderSide(color: line),
    ),
  ),
  dialogTheme: DialogThemeData(
    backgroundColor: pearl,
    surfaceTintColor: Colors.transparent,
    elevation: 2,
    shadowColor: const Color(0x80000000),
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(4),
      side: const BorderSide(color: line),
    ),
    titleTextStyle: serif(22),
    contentTextStyle: sans(13),
    barrierColor: const Color(0xb3000000),
  ),
  bottomSheetTheme: const BottomSheetThemeData(
    backgroundColor: pearl,
    surfaceTintColor: Colors.transparent,
    elevation: 2,
    shadowColor: Color(0x80000000),
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(16)),
      side: BorderSide(color: line),
    ),
  ),
  popupMenuTheme: PopupMenuThemeData(
    color: pearl,
    surfaceTintColor: Colors.transparent,
    elevation: 2,
    shadowColor: const Color(0x80000000),
    textStyle: sans(12),
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(4),
      side: const BorderSide(color: line),
    ),
  ),
  dropdownMenuTheme: DropdownMenuThemeData(
    textStyle: sans(12),
    menuStyle: MenuStyle(
      backgroundColor: const WidgetStatePropertyAll(pearl),
      surfaceTintColor: const WidgetStatePropertyAll(Colors.transparent),
      elevation: const WidgetStatePropertyAll(8),
      shape: WidgetStatePropertyAll(
        RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
      ),
    ),
  ),
  switchTheme: SwitchThemeData(
    thumbColor: WidgetStateProperty.resolveWith(
      (s) => s.contains(WidgetState.selected) ? onInk : muted,
    ),
    trackColor: WidgetStateProperty.resolveWith(
      (s) => s.contains(WidgetState.selected) ? green : line,
    ),
    trackOutlineColor: const WidgetStatePropertyAll(Colors.transparent),
    thumbIcon: WidgetStateProperty.resolveWith(
      (s) => s.contains(WidgetState.selected)
          ? const Icon(Icons.check, size: 13, color: green)
          : null,
    ),
  ),
  checkboxTheme: CheckboxThemeData(
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
    side: const BorderSide(color: sage, width: 1.2),
  ),
  datePickerTheme: DatePickerThemeData(
    backgroundColor: pearl,
    surfaceTintColor: Colors.transparent,
    headerBackgroundColor: soft,
    headerForegroundColor: ink,
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
  ),
  snackBarTheme: SnackBarThemeData(
    behavior: SnackBarBehavior.floating,
    backgroundColor: ink,
    contentTextStyle: sans(12, color: onInk),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
    elevation: 4,
  ),
  tooltipTheme: TooltipThemeData(
    decoration: BoxDecoration(
      color: ink,
      borderRadius: BorderRadius.circular(4),
    ),
    textStyle: sans(10, color: onInk),
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
  ),
  listTileTheme: ListTileThemeData(
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
    selectedTileColor: soft,
    iconColor: green,
  ),
  progressIndicatorTheme: const ProgressIndicatorThemeData(
    color: green,
    linearTrackColor: line,
  ),
  scrollbarTheme: ScrollbarThemeData(
    radius: const Radius.circular(100),
    thickness: const WidgetStatePropertyAll(5),
    thumbColor: WidgetStatePropertyAll(sage.withValues(alpha: .35)),
  ),
);
