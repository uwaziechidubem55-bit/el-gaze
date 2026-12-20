# EL gaze office and built-in app plan

## Working browser prototypes

- **EL Notepad:** multiple vertical document tabs, plain-text editing, opening local `.txt` files into separate tabs, local auto-save, modified marker, close-tab confirmation, word/character/line counts, and `.txt` download. Ctrl+Tab / Ctrl+Shift+Tab switch documents; Ctrl+N creates a tab; Ctrl+O opens a text file; Ctrl+S downloads the current tab as `.txt`. Close a tab with its × button. This follows familiar Windows Notepad tab behavior while preserving this prototype’s vertical tab layout. The layout uses the familiar editor essentials (document switching, editing surface, open/save, status) without copying another app's visual design. Microsoft's tabbed Notepad announcement was reviewed as a behavior reference: https://blogs.windows.com/windows-insider/2023/01/19/tabs-in-notepad-begins-rolling-out-to-windows-insiders/
- **EL Writer:** rich-text editing with bold/italic/underline, heading, lists, local auto-save, and HTML/text export.
- **EL Sheets:** editable grid, local auto-save, add row/column, CSV export, basic arithmetic/cell references, `SUM(range)`, and circular-reference detection.
- **Calculator:** local basic arithmetic.
- **Wallpaper Studio:** four built-in themes and a local image picker.
- **Gaze Search:** local app/help/note index plus an explicit external DuckDuckGo web-search action.

These run inside the browser prototype. They are not yet native Linux applications. EL Writer does not currently create or open DOCX; EL Sheets does not currently create or open XLSX. Their data is stored in this browser profile until exported.

## For a standard native OS

A robust first release should include or offer a maintained office suite rather than claim a small in-house editor is a full Microsoft Office replacement. **LibreOffice Writer and Calc** are the practical open-source candidates for native document and spreadsheet interoperability; verify package, licensing, compatibility, and update policy before choosing the image contents. EL Writer/Sheets can remain a lighter EL-branded quick-edit experience and hand off complex DOCX/XLSX documents to the full suite.

## Default OS apps (proposed)

Core install: browser, file manager, system search, settings, software/app center, text editor, office suite, calculator, calendar/clock, archive utility, screenshot tool, media viewer, accessibility controls, help, and update/recovery tools. Developer/administrator tools such as terminal are available but clearly separated from ordinary users. Optional apps remain installable from a signed, reviewed catalog.

Not all entries in this inventory exist in the current prototype. The shelf labels working items and planned native apps distinctly; no shell command or security-testing tool runs in this web UI.
