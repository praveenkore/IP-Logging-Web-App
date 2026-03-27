"""
IP Logging Web App with SQLite, Basic Auth, JSON API, and HTML Dashboard.
Captures incoming and outgoing IP hits with timestamps.
"""

from flask import Flask, request, jsonify, Response, render_template_string, make_response
from flask_httpauth import HTTPBasicAuth
from datetime import datetime
import os
import csv
import io
import json
from functools import wraps

import database as db

app = Flask(__name__)
auth = HTTPBasicAuth()

# Configuration - override via environment variables
USERNAME = os.environ.get('APP_USERNAME', 'admin')
PASSWORD = os.environ.get('APP_PASSWORD', 'changeme')

# ============================================================================
# Authentication
# ============================================================================

@auth.verify_password
def verify_password(username, password):
    """Verify basic authentication credentials."""
    if username == USERNAME and password == PASSWORD:
        return username
    return None

@auth.error_handler
def unauthorized():
    """Return JSON error for unauthorized access."""
    return jsonify({'error': 'Unauthorized access', 'message': 'Invalid credentials'}), 401

# ============================================================================
# Logging Functions
# ============================================================================

def log_hit(event_type: str, ip: str, path: str, method: str = None, status: int = None):
    """Log a hit to the database."""
    user_agent = request.headers.get('User-Agent', 'Unknown')
    
    # Log to database
    log_id = db.insert_log(
        event_type=event_type,
        ip_address=ip,
        path=path,
        method=method or request.method,
        user_agent=user_agent,
        status_code=status
    )
    
    # Also print to console for debugging
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
    entry = f"{timestamp} | {event_type} | IP: {ip} | Path: {path} | UA: {user_agent}"
    if status:
        entry += f" | Status: {status}"
    print(f"[LOG] {entry} (ID: {log_id})")
    
    return log_id

# ============================================================================
# Request Hooks
# ============================================================================

@app.before_request
def log_incoming():
    """Logs every incoming hit (request) with client IP and timestamp."""
    # Skip logging for static files and certain paths
    if request.path.startswith('/static') or request.path == '/favicon.ico':
        return
    
    ip = request.remote_addr or 'Unknown'
    log_hit("INCOMING", ip, request.path, request.method)

@app.after_request
def log_outgoing(response):
    """Logs the outgoing response with status code."""
    # Skip logging for static files
    if request.path.startswith('/static') or request.path == '/favicon.ico':
        return response
    
    ip = request.remote_addr or 'Unknown'
    log_hit("OUTGOING", ip, request.path, request.method, response.status_code)
    return response

# ============================================================================
# Public Routes (no auth required)
# ============================================================================

@app.route('/')
def home():
    """Home page - accessible without authentication."""
    return render_template_string('''
<!DOCTYPE html>
<html>
<head>
    <title>IP Logging Web App</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
        h1 { color: #2e7d32; text-align: center; }
        .info { background: #e8f5e9; padding: 20px; border-radius: 8px; margin: 20px 0; }
        .endpoints { background: #f5f5f5; padding: 20px; border-radius: 8px; }
        code { background: #e0e0e0; padding: 2px 6px; border-radius: 4px; }
        .endpoint { margin: 10px 0; }
        a { color: #1976d2; }
    </style>
</head>
<body>
    <h1>✅ IP Logging Web App is Running!</h1>
    
    <div class="info">
        <p><strong>Every visit is automatically logged with IP and timestamp.</strong></p>
        <p>Access from your network: <code>http://YOUR_SERVER_IP:5000</code></p>
    </div>
    
    <div class="endpoints">
        <h3>Available Endpoints:</h3>
        <div class="endpoint">📊 <a href="/dashboard">/dashboard</a> - HTML Dashboard (requires auth)</div>
        <div class="endpoint">📋 <a href="/logs">/logs</a> - HTML Log Viewer (requires auth)</div>
        <div class="endpoint">📈 <a href="/api/stats">/api/stats</a> - Statistics JSON (requires auth)</div>
        <div class="endpoint">📝 <a href="/api/logs">/api/logs</a> - Logs JSON API (requires auth)</div>
        <div class="endpoint">📥 <a href="/api/export/csv">/api/export/csv</a> - Export as CSV (requires auth)</div>
        <div class="endpoint">📥 <a href="/api/export/json">/api/export/json</a> - Export as JSON (requires auth)</div>
    </div>
    
    <p style="text-align: center; color: #666; margin-top: 30px;">
        Default credentials: <code>admin / changeme</code><br>
        Set via environment variables: <code>APP_USERNAME</code> and <code>APP_PASSWORD</code>
    </p>
</body>
</html>
    ''')

# ============================================================================
# Protected HTML Routes (auth required)
# ============================================================================

@app.route('/logs')
@auth.login_required
def show_logs():
    """HTML log viewer with filtering."""
    # Get filter parameters
    ip = request.args.get('ip', '')
    event_type = request.args.get('type', '')
    limit = request.args.get('limit', '100')
    
    logs = db.get_logs(ip=ip or None, event_type=event_type or None, limit=int(limit))
    total = db.get_total_count(ip=ip or None, event_type=event_type or None)
    
    return render_template_string('''
<!DOCTYPE html>
<html>
<head>
    <title>Access Logs</title>
    <style>
        body { font-family: 'Courier New', monospace; margin: 0; padding: 20px; background: #1a1a2e; color: #eee; }
        h1 { color: #00ff88; }
        .filters { background: #16213e; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
        input, select { padding: 8px; margin: 5px; border: 1px solid #0f3460; background: #1a1a2e; color: #eee; border-radius: 4px; }
        button { padding: 8px 16px; background: #0f3460; color: #00ff88; border: none; border-radius: 4px; cursor: pointer; }
        button:hover { background: #00ff88; color: #1a1a2e; }
        .stats { color: #888; margin-bottom: 10px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #0f3460; }
        th { background: #16213e; color: #00ff88; }
        .incoming { color: #00ff88; }
        .outgoing { color: #ff6b6b; }
        a { color: #4fc3f7; }
    </style>
</head>
<body>
    <h1>📋 Access Logs</h1>
    
    <div class="filters">
        <form method="get">
            IP: <input type="text" name="ip" value="{{ ip }}" placeholder="Filter by IP">
            Type: <select name="type">
                <option value="">All</option>
                <option value="INCOMING" {% if type == 'INCOMING' %}selected{% endif %}>INCOMING</option>
                <option value="OUTGOING" {% if type == 'OUTGOING' %}selected{% endif %}>OUTGOING</option>
            </select>
            Limit: <input type="number" name="limit" value="{{ limit }}" min="1" max="1000" style="width: 80px;">
            <button type="submit">Filter</button>
            <a href="/logs"><button type="button">Reset</button></a>
        </form>
    </div>
    
    <div class="stats">Showing {{ logs|length }} of {{ total }} total records</div>
    
    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Timestamp</th>
                <th>Type</th>
                <th>IP Address</th>
                <th>Method</th>
                <th>Path</th>
                <th>Status</th>
            </tr>
        </thead>
        <tbody>
        {% for log in logs %}
            <tr>
                <td>{{ log.id }}</td>
                <td>{{ log.timestamp }}</td>
                <td class="{{ log.event_type.lower() }}">{{ log.event_type }}</td>
                <td>{{ log.ip_address }}</td>
                <td>{{ log.method or '-' }}</td>
                <td>{{ log.path }}</td>
                <td>{{ log.status_code or '-' }}</td>
            </tr>
        {% endfor %}
        </tbody>
    </table>
    
    <p style="margin-top: 20px;">
        <a href="/dashboard">← Back to Dashboard</a> | 
        <a href="/api/export/csv?ip={{ ip }}&type={{ type }}">Export CSV</a> | 
        <a href="/api/export/json?ip={{ ip }}&type={{ type }}">Export JSON</a>
    </p>
</body>
</html>
    ''', logs=logs, total=total, ip=ip, type=event_type, limit=limit)

@app.route('/dashboard')
@auth.login_required
def dashboard():
    """HTML statistics dashboard."""
    stats = db.get_statistics()
    
    return render_template_string('''
<!DOCTYPE html>
<html>
<head>
    <title>Dashboard - IP Logger</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        h1 { color: #333; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }
        .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .card h3 { margin: 0 0 10px 0; color: #666; font-size: 14px; }
        .card .value { font-size: 32px; font-weight: bold; color: #2e7d32; }
        .card.incoming .value { color: #2e7d32; }
        .card.outgoing .value { color: #d32f2f; }
        .section { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 20px; }
        .section h2 { margin-top: 0; color: #333; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #eee; }
        th { background: #f5f5f5; font-weight: bold; }
        a { color: #1976d2; text-decoration: none; }
        a:hover { text-decoration: underline; }
        .nav { margin-bottom: 20px; }
        .nav a { margin-right: 15px; }
    </style>
</head>
<body>
    <h1>📊 IP Logger Dashboard</h1>
    
    <div class="nav">
        <a href="/logs">📋 View Logs</a>
        <a href="/api/stats">📈 JSON Stats</a>
        <a href="/api/export/csv">📥 Export CSV</a>
        <a href="/api/export/json">📥 Export JSON</a>
    </div>
    
    <div class="grid">
        <div class="card">
            <h3>Total Requests</h3>
            <div class="value">{{ stats.total_requests }}</div>
        </div>
        <div class="card">
            <h3>Unique IPs</h3>
            <div class="value">{{ stats.unique_ips }}</div>
        </div>
        <div class="card incoming">
            <h3>Incoming Requests</h3>
            <div class="value">{{ stats.incoming_count }}</div>
        </div>
        <div class="card outgoing">
            <h3>Outgoing Responses</h3>
            <div class="value">{{ stats.outgoing_count }}</div>
        </div>
    </div>
    
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
        <div class="section">
            <h2>🌐 Top 10 IPs</h2>
            <table>
                <thead><tr><th>IP Address</th><th>Requests</th></tr></thead>
                <tbody>
                {% for item in stats.top_ips %}
                    <tr>
                        <td><a href="/logs?ip={{ item.ip }}">{{ item.ip }}</a></td>
                        <td>{{ item.count }}</td>
                    </tr>
                {% endfor %}
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>📍 Top 10 Paths</h2>
            <table>
                <thead><tr><th>Path</th><th>Requests</th></tr></thead>
                <tbody>
                {% for item in stats.top_paths %}
                    <tr>
                        <td><a href="/logs?path={{ item.path }}">{{ item.path }}</a></td>
                        <td>{{ item.count }}</td>
                    </tr>
                {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    
    <div class="section">
        <h2>📊 Status Codes</h2>
        <table>
            <thead><tr><th>Status Code</th><th>Count</th></tr></thead>
            <tbody>
            {% for item in stats.status_codes %}
                <tr>
                    <td>{{ item.code }}</td>
                    <td>{{ item.count }}</td>
                </tr>
            {% endfor %}
            </tbody>
        </table>
    </div>
    
    <div class="section">
        <h2>⏰ Hourly Requests (Last 24 Hours)</h2>
        <table>
            <thead><tr><th>Hour</th><th>Requests</th></tr></thead>
            <tbody>
            {% for item in stats.hourly_requests %}
                <tr>
                    <td>{{ item.hour }}</td>
                    <td>{{ item.count }}</td>
                </tr>
            {% endfor %}
            </tbody>
        </table>
    </div>
</body>
</html>
    ''', stats=stats)

# ============================================================================
# JSON API Routes (auth required)
# ============================================================================

@app.route('/api/logs')
@auth.login_required
def api_logs():
    """Get logs as JSON with optional filtering."""
    # Get query parameters
    ip = request.args.get('ip')
    event_type = request.args.get('type')
    path = request.args.get('path')
    start_date = request.args.get('start')
    end_date = request.args.get('end')
    limit = request.args.get('limit', '100')
    offset = request.args.get('offset', '0')
    
    try:
        limit = int(limit)
        offset = int(offset)
    except ValueError:
        return jsonify({'error': 'Invalid limit or offset parameter'}), 400
    
    logs = db.get_logs(
        ip=ip,
        event_type=event_type,
        path=path,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        offset=offset
    )
    
    total = db.get_total_count(
        ip=ip,
        event_type=event_type,
        path=path,
        start_date=start_date,
        end_date=end_date
    )
    
    return jsonify({
        'total': total,
        'limit': limit,
        'offset': offset,
        'count': len(logs),
        'logs': logs
    })

@app.route('/api/logs/<int:log_id>')
@auth.login_required
def api_log_by_id(log_id):
    """Get a single log entry by ID."""
    log = db.get_log_by_id(log_id)
    if log:
        return jsonify(log)
    return jsonify({'error': 'Log not found'}), 404

@app.route('/api/stats')
@auth.login_required
def api_stats():
    """Get statistics as JSON."""
    stats = db.get_statistics()
    return jsonify(stats)

# ============================================================================
# Export Routes (auth required)
# ============================================================================

@app.route('/api/export/csv')
@auth.login_required
def export_csv():
    """Export logs as CSV file."""
    # Get filter parameters
    ip = request.args.get('ip')
    event_type = request.args.get('type')
    start_date = request.args.get('start')
    end_date = request.args.get('end')
    
    logs = db.get_all_logs_for_export(
        ip=ip,
        event_type=event_type,
        start_date=start_date,
        end_date=end_date
    )
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['ID', 'Timestamp', 'Event Type', 'IP Address', 'Method', 'Path', 'User Agent', 'Status Code'])
    
    # Write data
    for log in logs:
        writer.writerow([
            log['id'],
            log['timestamp'],
            log['event_type'],
            log['ip_address'],
            log['method'] or '',
            log['path'],
            log['user_agent'] or '',
            log['status_code'] or ''
        ])
    
    # Create response
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=access_logs_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    
    return response

@app.route('/api/export/json')
@auth.login_required
def export_json():
    """Export logs as JSON file."""
    # Get filter parameters
    ip = request.args.get('ip')
    event_type = request.args.get('type')
    start_date = request.args.get('start')
    end_date = request.args.get('end')
    
    logs = db.get_all_logs_for_export(
        ip=ip,
        event_type=event_type,
        start_date=start_date,
        end_date=end_date
    )
    
    # Create response
    response = make_response(json.dumps(logs, indent=2))
    response.headers['Content-Type'] = 'application/json'
    response.headers['Content-Disposition'] = f'attachment; filename=access_logs_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    
    return response

# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Not found'}), 404
    return '<h1>404 - Page Not Found</h1><p><a href="/">Go Home</a></p>', 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Internal server error'}), 500
    return '<h1>500 - Internal Server Error</h1>', 500

# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 Starting IP Logging Web Server")
    print("=" * 60)
    print(f"📁 Database: {db.DB_FILE}")
    print(f"🔐 Authentication: {USERNAME} / {'*' * len(PASSWORD)}")
    print(f"🌐 Server: http://0.0.0.0:5000")
    print(f"🔗 Local: http://localhost:5000")
    print("=" * 60)
    print("Endpoints:")
    print("  /              - Home page (public)")
    print("  /dashboard     - Statistics dashboard (auth required)")
    print("  /logs          - Log viewer (auth required)")
    print("  /api/logs      - Logs JSON API (auth required)")
    print("  /api/stats     - Statistics JSON (auth required)")
    print("  /api/export/csv  - Export CSV (auth required)")
    print("  /api/export/json - Export JSON (auth required)")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=False)
