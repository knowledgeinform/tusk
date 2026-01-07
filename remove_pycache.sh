#!/bin/bash

git ls-files --full-name :/ | grep -E "(__pycache__|\.pyc$)" | xargs git rm --cached -rf --ignore-unmatch