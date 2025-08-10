@echo off
echo Setting up DevOps Dashboard on GitHub...
echo.

REM Initialize git repository
echo Initializing git repository...
git init

REM Add all files to git
echo Adding files to git...
git add .

REM Create initial commit
echo Creating initial commit...
git commit -m "Initial commit: DevOps Dashboard for GitHub repository analytics"

REM Create new GitHub repository
echo Creating GitHub repository...
gh repo create devops-dashboard --public --source=. --remote=origin --push

REM Set up branch
git branch -M main

REM Push to GitHub
echo Pushing to GitHub...
git push -u origin main

echo.
echo Setup complete! Your repository is now available on GitHub.
echo You can view it at: https://github.com/%USERNAME%/devops-dashboard
pause
