import 'package:flutter/material.dart';

class UzDubTheme {
  static const obsidian = Color(0xFF07090F);
  static const surface = Color(0xFF0F131F);
  static const elevated = Color(0xFF161D2F);
  static const cinemaGold = Color(0xFFF5C451);
  static const skyAccent = Color(0xFF38BDF8);
  static const violetAccent = Color(0xFF8B5CF6);
  static const emerald = Color(0xFF34D399);

  static ThemeData build() {
    final scheme = ColorScheme.fromSeed(
      seedColor: cinemaGold,
      brightness: Brightness.dark,
      surface: surface,
      primary: cinemaGold,
      secondary: skyAccent,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: scheme,
      scaffoldBackgroundColor: obsidian,
      appBarTheme: const AppBarTheme(
        backgroundColor: obsidian,
        elevation: 0,
        scrolledUnderElevation: 0,
        titleTextStyle: TextStyle(
          color: Colors.white,
          fontSize: 18,
          fontWeight: FontWeight.w700,
        ),
      ),
      cardTheme: CardThemeData(
        color: surface,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: BorderSide(color: Colors.white.withValues(alpha: 0.08)),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: const Color(0xFF090C14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(color: Colors.white.withValues(alpha: 0.12)),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(color: Colors.white.withValues(alpha: 0.12)),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: cinemaGold, width: 1.4),
        ),
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      ),
    );
  }
}
