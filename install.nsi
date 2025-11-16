; NSIS installer script example - adjust paths before use
Name "AI Highlight Extractor"
OutFile "AI_Highlight_Installer.exe"
InstallDir "$PROGRAMFILES\AI Highlight Extractor"
Page directory
Page instfiles

Section "MainSection" SEC01
  SetOutPath "$INSTDIR"
  File /r "dist\*.*"
  CreateShortCut "$DESKTOP\AI Highlight Extractor.lnk" "$INSTDIR\highlight_gui.exe"
SectionEnd
