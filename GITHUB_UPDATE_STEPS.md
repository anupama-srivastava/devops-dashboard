# GitHub Update Steps for DevOps Dashboard

## Complete Manual Steps to Update README.md on GitHub

### Step 1: Navigate to Project Directory
```bash
cd C:\Users\nupur\Desktop\devops-dashboard
```

### Step 2: Initialize Git Repository (if not already done)
```bash
git init
```

### Step 3: Create .env file with your GitHub token
```bash
# Create .env file
echo GITHUB_TOKEN=your_github_token_here > .env
# Replace 'your_github_token_here' with your actual GitHub token
```

### Step 4: Replace the old README.md with the updated one
```bash
# On Windows, use copy command
copy UPDATED_README.md README.md

# Or manually rename the file
ren UPDATED_README.md README.md
```

### Step 5: Add all files to git
```bash
git add .
```

### Step 6: Commit the changes
```bash
git commit -m "Update README.md with accurate project documentation"
```

### Step 7: Add your GitHub repository as remote
```bash
# Replace 'anupama-srivastava' with your actual GitHub username
git remote add origin https://github.com/anupama-srivastava/devops-dashboard.git
```

### Step 8: Push to GitHub
```bash
# Push to main branch
git branch -M main
git push -u origin main
```

### Step 9: Verify the update
1. Visit: https://github.com/anupama-srivastava/devops-dashboard
2. Check that the README.md displays the updated content
3. Verify all files are uploaded

## Alternative: Using GitHub CLI (if installed)

### Install GitHub CLI (if not installed)
```bash
# Download from: https://cli.github.com/
# Or use winget on Windows
winget install --id GitHub.cli
```

### Using GitHub CLI
```bash
# Login to GitHub
gh auth login

# Create repository and push
gh repo create anupama-srivastava/devops-dashboard --public --source=. --remote=origin --push
```

## Troubleshooting

### If repository already exists:
```bash
# Force push (be careful - this overwrites remote)
git push -f origin main
```

### If you get authentication errors:
1. Use GitHub Personal Access Token instead of password
2. Enable 2FA on your GitHub account
3. Use HTTPS with token: https://github.com/settings/tokens

### If you need to create the repository first:
1. Go to https://github.com/new
2. Create repository named "devops-dashboard"
3. Make it public
4. Don't initialize with README (you already have one)
5. Then run the git commands above

## Quick Verification Commands
```bash
# Check git status
git status

# Check remote URL
git remote -v

# Check if everything is committed
git log --oneline -5
```

## Complete One-Line Setup (Copy and Paste)
```bash
cd C:\Users\nupur\Desktop\devops-dashboard && git init && git add . && git commit -m "Update README.md with accurate project documentation" && git remote add origin https://github.com/anupama-srivastava/devops-dashboard.git && git branch -M main && git push -u origin main
