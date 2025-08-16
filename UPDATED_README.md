# DevOps Dashboard

A comprehensive GitHub repository analytics dashboard built with Flask, providing real-time insights into repository statistics, contributor information, and development trends.

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- GitHub Personal Access Token

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-username/devops-dashboard.git
   cd devops-dashboard
   ```

2. **Install dependencies**
   ```bash
   # For basic version
   pip install -r requirements.txt
   
   # For enhanced version with caching
   pip install -r requirements_enhanced.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env and add your GitHub token
   ```

4. **Run the application**
   ```bash
   # Basic version
   python app.py
   
   # Enhanced version with Redis caching
   python enhanced_app.py
   ```

## 📁 Project Structure

```
devops-dashboard/
├── app.py                    # Basic Flask application
├── enhanced_app.py           # Enhanced version with Redis caching
├── requirements.txt          # Basic dependencies
├── requirements_enhanced.txt # Enhanced dependencies
├── .env.example             # Environment variables template
├── README.md               # Project documentation
├── GITHUB_SETUP.md         # GitHub setup guide
├── TODO.md                 # Planned improvements
├── static/
│   ├── css/
│   │   ├── style.css       # Basic styling
│   │   └── enhanced_style.css # Enhanced styling
│   └── js/
│       ├── dashboard.js     # Basic dashboard functionality
│       └── enhanced_dashboard.js # Enhanced features
├── templates/
│   └── dashboard.html       # Main dashboard template
└── logs/                    # Application logs directory
```

## 🎯 Features

### Basic Version (app.py)
- **GitHub Repository Analytics**: View repository statistics, stars, forks, issues
- **User Repository Listing**: Browse all repositories for any GitHub user
- **Real-time Data**: Live GitHub API integration
- **Responsive Design**: Mobile-friendly interface
- **Error Handling**: Basic error handling and validation

### Enhanced Version (enhanced_app.py)
- **Redis Caching**: Intelligent caching for improved performance
- **Rate Limiting**: Prevents API abuse with configurable limits
- **Advanced Validation**: Username and repository name validation
- **Security Headers**: XSS protection and security best practices
- **Comprehensive Logging**: Detailed application logs
- **Health Monitoring**: System health check endpoints
- **Cache Management**: Clear cache and view cache statistics

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the project root:

```env
GITHUB_TOKEN=your_github_personal_access_token
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your_secret_key
CACHE_TIMEOUT=300
RATE_LIMIT_PER_MINUTE=60
PORT=5000
```

### GitHub Token Setup
1. Go to [GitHub Settings → Developer settings → Personal access tokens](https://github.com/settings/tokens)
2. Create a new token with `public_repo` scope
3. Copy the token to your `.env` file

## 📊 API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | Main dashboard |
| `GET /api/repositories/<username>` | Get all repositories for a user |
| `GET /api/repository/<owner>/<repo>` | Get detailed repository stats |
| `GET /api/health` | System health check |
| `GET /api/cache/stats` | Cache statistics (enhanced version) |
| `POST /api/cache/clear` | Clear cache (enhanced version) |

## 🧪 Testing

### Manual Testing
1. Start the application
2. Visit `http://localhost:5000`
3. Enter a GitHub username (e.g., "octocat")
4. Optionally enter a repository name
5. View the analytics dashboard

### Automated Testing
```bash
# Run tests for basic version
python test_phase_3_4.py

# Run tests for enhanced version
python test_phase6.py
```

## 🚀 Deployment

### Local Development
```bash
python app.py
# or
python enhanced_app.py
```

### Production Deployment
```bash
gunicorn app:app -b 0.0.0.0:5000
# or
gunicorn enhanced_app:app -b 0.0.0.0:5000
```

## 🔄 Switching Between Versions

The project supports two versions:

- **Basic Version**: `python app.py` - Simple, no Redis required
- **Enhanced Version**: `python enhanced_app.py` - Requires Redis, includes caching and rate limiting

## 📈 Planned Improvements

See [TODO.md](TODO.md) for planned features and improvements.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

For issues and questions:
1. Check the [TODO.md](TODO.md) for known issues
2. Review the logs in the `logs/` directory
3. Open an issue on GitHub
