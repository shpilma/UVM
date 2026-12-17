@echo off
if "%~1"=="" (
    py -m src.assembler tests\data\spec_tests.asm out.bin --test
) else (
    py -m src.assembler %*
)
pause