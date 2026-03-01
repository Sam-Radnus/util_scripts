#!/bin/sh
exec /opt/homebrew/bin/python3 /Users/samsundar/projects/util_scripts/file_mover/main.py \
    move \
    "/Users/samsundar/Sam's Stuff/" \
    "/Users/samsundar/Sam's Stuff/images/" \
    --pattern "Screenshot*.png" \
    --delete-source
