#!/usr/bin/env python3
"""
AirType Launcher
Choose which version to run.
"""

import sys
import os

def main():
    print("=" * 50)
    print("AirType — Contactless Mouse & Keyboard")
    print("=" * 50)
    print()
    print("Select version:")
    print("  1. Original (simple, stable)")
    print("  2. Enhanced (advanced gestures, config UI, calibration)")
    print("  3. Exit")
    print()

    choice = input("Enter choice [1-3]: ").strip()

    if choice == "1":
        print("\nStarting Original AirType...")
        os.system(f"{sys.executable} main.py")
    elif choice == "2":
        print("\nStarting Enhanced AirType...")
        os.system(f"{sys.executable} enhanced_main.py")
    elif choice == "3":
        print("Goodbye!")
        return
    else:
        print("Invalid choice. Please run again and select 1, 2, or 3.")

if __name__ == "__main__":
    main()