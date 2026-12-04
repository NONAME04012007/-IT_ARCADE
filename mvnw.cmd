@echo off
setlocal
set "VALID_JDK=0"
if defined JAVA_HOME (
    if exist "%JAVA_HOME%\bin\javac.exe" set "VALID_JDK=1"
)
if "%VALID_JDK%"=="0" (
    if exist "C:\Program Files\Eclipse Adoptium\jdk-25.0.4.101-hotspot\bin\javac.exe" (
        set "JAVA_HOME=C:\Program Files\Eclipse Adoptium\jdk-25.0.4.101-hotspot"
    )
)
"%~dp0tools\apache-maven-3.9.9\bin\mvn.cmd" %*
