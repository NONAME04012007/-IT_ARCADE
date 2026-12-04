#!/usr/bin/env bash
if [ ! -f "$JAVA_HOME/bin/javac" ] && [ ! -f "$JAVA_HOME/bin/javac.exe" ]; then
    if [ -d "/c/Program Files/Eclipse Adoptium/jdk-25.0.4.101-hotspot" ]; then
        export JAVA_HOME="/c/Program Files/Eclipse Adoptium/jdk-25.0.4.101-hotspot"
    fi
fi
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$DIR/tools/apache-maven-3.9.9/bin/mvn" "$@"
