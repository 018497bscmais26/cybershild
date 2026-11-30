# Third-party runtime notices

The source uses Python standard-library modules only. There are no third-party pip/npm dependencies in the application. No external images, icons, models or paid APIs are bundled. Interface symbols are Unicode characters rendered with installed system fonts.

The portable runtime redistributes the installed CPython 3.13 runtime under its Python Software Foundation license. The exact copied Python `LICENSE.txt` is included under `runtime/LICENSE.txt`. Its component notices cover applicable bundled library licenses. Tcl/Tk is redistributed with its installed runtime and license files under `runtime/tcl`. SQLite is part of Python's standard `_sqlite3` runtime distribution. Review the bundled component notices before public redistribution.

The small C# launchers target the Windows .NET Framework already supplied by Windows. Microsoft Visual C runtime support DLLs, when included from the installed Python directory, are required by CPython and retain their original metadata. A formal third-party redistribution review and signed public installer remain pending.

No license for this group's original source has been selected. Do not assume an open-source license or third-party source ownership.
