@echo off
echo ===================================================
echo Setting up Mermaid CLI for Local Image Generation...
echo ===================================================
call npm install -g @mermaid-js/mermaid-cli

echo.
echo Generating sequence.png...
call mmdc -i sequence.mmd -o sequence.png -b transparent

echo Generating preprocessing_state.png...
call mmdc -i preprocessing_state.mmd -o preprocessing_state.png -b transparent

echo Generating architecture.png...
call mmdc -i architecture.mmd -o architecture.png -b transparent

echo Generating usecase.png...
call mmdc -i usecase.mmd -o usecase.png -b transparent

echo Generating activity.png...
call mmdc -i activity.mmd -o activity.png -b transparent

echo Generating agile.png...
call mmdc -i agile.mmd -o agile.png -b transparent

echo.
echo ===================================================
echo All diagrams successfully generated locally!
echo You can now find the .png files in this folder.
echo ===================================================
pause
