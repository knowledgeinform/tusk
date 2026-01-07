#!/bin/bash

echo "FIXING uProcess_x64 PACKAGE INSTALL"
cd .venv/Lib/site-packages/
echo "Moving uProcess_x64.pyd to site-packages/"
mv uProcess_x64/uProcess_x64.pyd .
echo "Deleting uProcess_x64/"
rm -r uProcess_x64

echo "Completed uProcess_x64 install fix!"

