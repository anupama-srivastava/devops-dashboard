# DevOps Dashboard - GitHub Repository Analytics

A comprehensive Flask-based web application that provides real-time visualization and analytics for GitHub repositories. Built with modern web technologies including Chart.js for interactive visualizations and RESTful API endpoints.

## 🚀 Features

- **Real-time GitHub Repository Analytics**
  - Repository statistics (stars, forks, issues, size)
  - Language distribution charts
  - Contributor insights
  - Activity tracking

- **Interactive Visualizations**
  - Pie charts for language distribution
  - Bar charts for repository metrics
  - Responsive design for all devices

- **RESTful API**
  - `/api/repositories/{username}` - Get all repositories for a user
  - `/api/repository/{owner}/{repo}` - Get detailed repository stats
  - `/api/health` - Health check endpoint

- **Modern UI/UX**
  - Bootstrap 5 responsive design
  - Dark theme navigation
  - Loading states and error handling
  - Mobile-friendly interface

## 🛠️ Technology Stack

### Backend
- **Flask** - Python web framework
- **Flask-CORS** - Cross-origin resource sharing
- **Requests** - HTTP library for GitHub API
- **Gunicorn** - WSGI HTTP Server

### Frontend
- **Bootstrap 5** - CSS framework
- **Chart.js** - Interactive charts
- **Font Awesome** - Icons
- **Vanilla JavaScript** - Frontend logic

### APIs
- **GitHub REST API v3** - Repository data
- **GitHub GraphQL API** - Advanced queries (future enhancement)

## 📋 Prerequisites

- Python 3.7+
- GitHub Personal Access Token
- Modern web browser

## 🔧 Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/devops-dashboard.git
cd devops-dashboard
```

### 2. Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the root directory:
```env
GITHUB_TOKEN=your_github_personal_access_token_here
```

### 5. Run the Application
```bash
# Development
python app.py

# Production
gunicorn app:app
```

### 6. Access the Dashboard
Open your browser and navigate to `http://localhost:5000`

## 🔑 GitHub Token Setup

1. Go to [GitHub Settings](https://github.com/settings/tokens)
2. Click "Generate new token (classic)"
3. Select scopes:
   - `public_repo` (for public repositories)
   - `repo` (for private repositories)
4. Copy the token to your `.env` file

## 📊 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main dashboard |
| `/api/repositories/{username}` | GET | Get all repositories for user |
| `/api/repository/{owner}/{repo}` | GET | Get detailed repository stats |
| `/api/health` | GET | Health check |

## 🎯 Usage

1. **Search for Repositories**:
   - Enter GitHub username
   - Optionally specify repository name
   - Click "Search" to load data

2. **View Analytics**:
   - Repository statistics cards
   - Language distribution pie chart
   - Activity metrics
   - Contributor information

3. **Interactive Features**:
   - Hover over charts for details
   - Responsive design adapts to screen size
   - Real-time data updates

## 🚀 Deployment Options

### Heroku
```bash
# Install Heroku CLI
heroku create your-app-name
git push heroku main
```

### Docker
```bash
docker build -t devops-dashboard .
docker run -p 5000:5000 -e GITHUB_TOKEN=your_token devops-dashboard
```

### AWS EC2
```bash
# Install on EC2 instance
sudo apt update && sudo apt install python3-pip
# Follow installation steps above
```

## 🧪 Testing

```bash
# Run basic tests
python -m pytest tests/

# Manual testing
# 1. Test with valid GitHub username
# 2. Test with invalid username
# 3. Test with private repository (requires token)
# 4. Test rate limiting
```

## 🔍 Troubleshooting

### Common Issues

1. **"GitHub token not configured"**
   - Ensure `.env` file exists with valid token
   - Restart the application after adding token

2. **"Repository not found"**
   - Check repository name spelling
   - Ensure repository is public (or token has access)

3. **Rate limiting**
   - GitHub API has rate limits (60/hour for unauthenticated)
   - Use authenticated requests for higher limits

### Debug Mode
```bash
export FLASK_DEBUG=1  # Linux/macOS
set FLASK_DEBUG=1     # Windows
python app.py
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## 📈 Future Enhancements

- [ ] GitHub Actions integration
- [ ] Advanced filtering and search
- [ ] Export data to CSV/JSON
- [ ] Real-time updates via WebSocket
- [ ] Docker containerization
- [ ] Kubernetes deployment
- [ ] Multi-user support
- [ ] Historical data tracking
- [ ] Performance metrics
- [ ] Security scanning integration

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
