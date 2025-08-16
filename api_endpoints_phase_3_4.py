from flask import Flask, request, jsonify, send_file, Response
from flask_cors import CORS
from search_history_service import SearchHistoryService
from export_service import ExportService
from user_preferences_service import UserPreferencesService
import redis
import os
from datetime import datetime
import io

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize Redis client
redis_client = redis.from_url(os.getenv('REDIS_URL', 'redis://localhost:6379/0'))

# Initialize services
search_service = SearchHistoryService(redis_client)
export_service = ExportService(search_service)
preferences_service = UserPreferencesService(redis_client)

def get_user_id():
    """Get user ID from session or generate a unique one"""
    # In a real application, this would come from authentication
    # For now, we'll use a session-based approach
    session_id = request.headers.get('X-Session-ID', 'default_user')
    return session_id

# Phase 3: Search History & Favorites API Endpoints

@app.route('/api/favorites', methods=['GET'])
def get_favorites():
    """Get user's favorite repositories"""
    user_id = get_user_id()
    favorites = search_service.get_favorites(user_id)
    return jsonify({'favorites': favorites})

@app.route('/api/favorites', methods=['POST'])
def add_favorite():
    """Add a repository to favorites"""
    user_id = get_user_id()
    data = request.json
    
    if not data or 'owner' not in data or 'repo' not in data:
        return jsonify({'error': 'Missing required fields: owner, repo'}), 400
    
    success = search_service.add_favorite(
        user_id, 
        data['owner'], 
        data['repo'], 
        data.get('data', {})
    )
    
    if success:
        return jsonify({'message': 'Favorite added successfully'}), 201
    else:
        return jsonify({'error': 'Failed to add favorite or already exists'}), 400

@app.route('/api/favorites/<owner>/<repo>', methods=['DELETE'])
def remove_favorite(owner, repo):
    """Remove a repository from favorites"""
    user_id = get_user_id()
    success = search_service.remove_favorite(user_id, owner, repo)
    
    if success:
        return jsonify({'message': 'Favorite removed successfully'})
    else:
        return jsonify({'error': 'Favorite not found'}), 404

@app.route('/api/favorites/check/<owner>/<repo>', methods=['GET'])
def check_favorite(owner, repo):
    """Check if a repository is in favorites"""
    user_id = get_user_id()
    is_fav = search_service.is_favorite(user_id, owner, repo)
    return jsonify({'is_favorite': is_fav})

@app.route('/api/search-history', methods=['GET'])
def get_search_history():
    """Get user's search history"""
    user_id = get_user_id()
    limit = request.args.get('limit', 20, type=int)
    history = search_service.get_search_history(user_id, limit)
    return jsonify({'search_history': history})

@app.route('/api/search-history', methods=['POST'])
def add_search_history():
    """Add a search to history"""
    user_id = get_user_id()
    data = request.json
    
    if not data or 'type' not in data or 'query' not in data:
        return jsonify({'error': 'Missing required fields: type, query'}), 400
    
    success = search_service.add_search(
        user_id,
        data['type'],
        data['query'],
        data.get('metadata', {})
    )
    
    if success:
        return jsonify({'message': 'Search added to history'}), 201
    else:
        return jsonify({'error': 'Failed to add search'}), 400

@app.route('/api/search-history', methods=['DELETE'])
def clear_search_history():
    """Clear user's search history"""
    user_id = get_user_id()
    success = search_service.clear_search_history(user_id)
    
    if success:
        return jsonify({'message': 'Search history cleared'})
    else:
        return jsonify({'error': 'Failed to clear search history'}), 400

@app.route('/api/search-analytics', methods=['GET'])
def get_search_analytics():
    """Get search analytics for user"""
    user_id = get_user_id()
    analytics = search_service.get_search_analytics(user_id)
    return jsonify({'analytics': analytics})

# Phase 4: Export Features API Endpoints

@app.route('/api/export/favorites/csv', methods=['GET'])
def export_favorites_csv():
    """Export favorites as CSV"""
    user_id = get_user_id()
    csv_data = export_service.export_favorites_to_csv(user_id)
    
    if csv_data == "No favorites found":
        return jsonify({'error': 'No favorites found'}), 404
    
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': 'attachment; filename=favorites.csv'
        }
    )

@app.route('/api/export/search-history/csv', methods=['GET'])
def export_search_history_csv():
    """Export search history as CSV"""
    user_id = get_user_id()
    csv_data = export_service.export_search_history_to_csv(user_id)
    
    if csv_data == "No search history found":
        return jsonify({'error': 'No search history found'}), 404
    
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': 'attachment; filename=search_history.csv'
        }
    )

@app.route('/api/export/favorites/pdf', methods=['GET'])
def export_favorites_pdf():
    """Export favorites as PDF"""
    user_id = get_user_id()
    pdf_data = export_service.generate_favorites_pdf_report(user_id)
    
    if pdf_data == b"No favorites found":
        return jsonify({'error': 'No favorites found'}), 404
    
    return send_file(
        io.BytesIO(pdf_data),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'favorites_report_{datetime.now().strftime("%Y%m%d")}.pdf'
    )

@app.route('/api/export/search-analytics/pdf', methods=['GET'])
def export_search_analytics_pdf():
    """Export search analytics as PDF"""
    user_id = get_user_id()
    pdf_data = export_service.generate_search_analytics_pdf(user_id)
    
    if pdf_data == b"No search analytics found":
        return jsonify({'error': 'No search analytics found'}), 404
    
    return send_file(
        io.BytesIO(pdf_data),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'search_analytics_{datetime.now().strftime("%Y%m%d")}.pdf'
    )

@app.route('/api/export/bulk', methods=['GET'])
def bulk_export():
    """Export all user data in multiple formats"""
    user_id = get_user_id()
    format_type = request.args.get('format', 'json')
    
    try:
        if format_type == 'json':
            data = export_service.bulk_export_all_data(user_id)
            return jsonify(data)
        elif format_type == 'zip':
            # TODO: Implement ZIP export with multiple files
            return jsonify({'error': 'ZIP export not implemented yet'}), 501
        else:
            return jsonify({'error': 'Invalid format type'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Phase 3: User Preferences API Endpoints

@app.route('/api/preferences', methods=['GET'])
def get_preferences():
    """Get user preferences"""
    user_id = get_user_id()
    preferences = preferences_service.get_preferences(user_id)
    return jsonify({'preferences': preferences})

@app.route('/api/preferences', methods=['POST'])
def update_preferences():
    """Update user preferences"""
    user_id = get_user_id()
    data = request.json
    
    if not data:
        return jsonify({'error': 'No preferences provided'}), 400
    
    success = preferences_service.update_preferences(user_id, data)
    
    if success:
        return jsonify({'message': 'Preferences updated successfully'})
    else:
        return jsonify({'error': 'Failed to update preferences'}), 400

@app.route('/api/preferences/<key>', methods=['GET'])
def get_preference(key):
    """Get a specific preference value"""
    user_id = get_user_id()
    value = preferences_service.get_preference(user_id, key)
    
    if value is None:
        return jsonify({'error': 'Preference not found'}), 404
    
    return jsonify({'key': key, 'value': value})

@app.route('/api/preferences/<key>', methods=['PUT'])
def set_preference(key):
    """Set a specific preference value"""
    user_id = get_user_id()
    data = request.json
    
    if not data or 'value' not in data:
        return jsonify({'error': 'Missing value field'}), 400
    
    success = preferences_service.set_preference(user_id, key, data['value'])
    
    if success:
        return jsonify({'message': f'Preference {key} updated successfully'})
    else:
        return jsonify({'error': 'Failed to update preference'}), 400

@app.route('/api/preferences/reset', methods=['POST'])
def reset_preferences():
    """Reset preferences to defaults"""
    user_id = get_user_id()
    success = preferences_service.reset_preferences(user_id)
    
    if success:
        return jsonify({'message': 'Preferences reset to defaults'})
    else:
        return jsonify({'error': 'Failed to reset preferences'}), 400

@app.route('/api/preferences/export', methods=['GET'])
def export_preferences():
    """Export user preferences as JSON"""
    user_id = get_user_id()
    preferences_json = preferences_service.export_preferences(user_id)
    
    return Response(
        preferences_json,
        mimetype='application/json',
        headers={
            'Content-Disposition': 'attachment; filename=preferences.json'
        }
    )

@app.route('/api/preferences/import', methods=['POST'])
def import_preferences():
    """Import user preferences from JSON"""
    user_id = get_user_id()
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        preferences_json = file.read().decode('utf-8')
        success = preferences_service.import_preferences(user_id, preferences_json)
        
        if success:
            return jsonify({'message': 'Preferences imported successfully'})
        else:
            return jsonify({'error': 'Failed to import preferences'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# Health check endpoint
@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'services': {
            'redis': redis_client.ping() if redis_client else False,
            'search_history': True,
            'export': True,
            'preferences': True
        }
    })

if __name__ == '__main__':
    app.run(debug=True, port=5001)
