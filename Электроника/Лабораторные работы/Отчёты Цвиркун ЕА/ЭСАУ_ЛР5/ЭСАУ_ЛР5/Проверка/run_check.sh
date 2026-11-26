#!/bin/sh
set -eu
check_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
project_dir=$(dirname -- "$check_dir")
check_temp=$(mktemp -d /tmp/logisim-lr5-check.XXXXXX)
logisim_jar=/snap/logisim-evolution-snapcraft/current/jar/logisim-evolution.jar
javac -d "$check_temp" -cp "$logisim_jar" "$check_dir/Verify.java"
java -Djava.awt.headless=true -Djava.util.prefs.userRoot="$check_temp/prefs" -cp "$logisim_jar:$check_temp" Verify "$project_dir/Schemes_reworked.circ" "$check_temp"
printf '\nCSV-трассы проверки сохранены в: %s\n' "$check_temp"
