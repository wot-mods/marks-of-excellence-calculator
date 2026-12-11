#!/bin/bash

# This will make the script executable:
# $ chmod +x ./clean-git.sh

# In this script, $? -ne 0 is used to get the exit status of the last command executed.
# An exit status of 0 indicates success, while a non-zero status indicates an error.
# The -ne operator is a comparison operator in bash scripts, and it means "not equal".
# So, the condition $? -ne 0 can be read as "if the exit status of the last command
# is not equal to 0", or in simpler terms, "if the last command failed".

# Check if git is installed
if ! git --version > /dev/null 2>&1; then
  echo "==> Git is not installed. Please install git to use this script."
  exit 1
fi



echo "==> Squash all git commits..."
git checkout --orphan new-main main
git commit -am "chore: initial commit"
# Overwrite the old main branch reference with the new one
git branch -M new-main main
git push origin main --force

if [ $? -ne 0 ]; then
  echo "==> Error during the Squash operation. Exiting..."
  exit 1
fi

# Reclaim space
echo "==> Reclaiming space..."
rm -rf .git/refs/original/ && git reflog expire --expire=now --all && git gc --prune=now --aggressive
if [ $? -ne 0 ]; then
  echo "==> Error during the reclaiming space operation. Exiting..."
  exit 1
fi

# git repack
echo "==> Repacking git objects..."
git repack -a -d -f --depth=250 --window=250
if [ $? -ne 0 ]; then
  echo "==> Error during the git repack operation. Exiting..."
  exit 1
fi

echo "==> Force pushing repository..."
  git push origin --force --all

echo "==> Script finished."
