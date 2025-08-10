# GitHub Setup Guide for DevOps Dashboard

This guide provides step-by-step instructions to set up your DevOps Dashboard project on GitHub.

## Quick Setup Options

### Option 1: Automated Setup (Windows)
Run the provided batch file:
```bash
cd C:\Users\nupur\Desktop\devops-dashboard
setup_github.bat
```

### Option 2: Manual Setup (Cross-platform)

#### Step 1: Navigate to Project Directory
```bash
cd C:\Users\nupur\Desktop\devops-dashboard
```

#### Step 2: Initialize Git Repository
```bash
git init
```

#### Step 3: Add All Files to Git
```bash
git add .
```

#### Step 4: Create Initial Commit
```bash
git commit -m "Initial commit: DevOps Dashboard for GitHub repository analytics"
```

#### Step 5: Create GitHub Repository

**Using GitHub CLI:**
```bash
gh repo create devops-dashboard --public --source=. --remote=origin --push
```

**Manual Creation:**
1. Go to https://github.com/new
2. Create a new repository named "devops-dashboard"
3. Make it public
4. Don't initialize with README (you already have one)
5. Then run:
```bash
git remote add origin https://github.com/YOUR_USERNAME/devops-dashboard.git
git branch -M main
git push -u origin main
```

## Verification Steps

After setup, verify:
1. Repository is visible at: `https://github.com/YOUR_USERNAME/devops-dashboard`
2. All files are uploaded
3. README.md displays correctly on the repository page

## Environment Setup

### Create .env file
Create a `.env` file in the project root:
```env
GITHUB_TOKEN=your_github_personal_access_token_here
```

### Get GitHub Token
1. Go to https://github.com/settings/tokens
2. Create new token with `public_repo` scope
3. Copy token to your `.env` file

## Files Already Created
- ✅ `.gitignore` - Python/Flask ignore rules
- ✅ `.env.example` - Environment variables template
- ✅ `setup_github.bat` - Windows automated setup script
- ✅ `GITHUB_SETUP.md` - This setup guide

## Next Steps
1. Run the setup script or follow manual steps
2. Add your GitHub token to `.env`
3. Test the application locally: `python app.py`
4. Consider setting up GitHub Actions for CI/CD
5. Deploy to your preferred platform (Heroku, AWS, etc.)
