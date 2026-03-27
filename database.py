"""
Database module for IP Logging Web App.
Handles SQLite database operations for access logs.
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Any
from contextlib import contextmanager

DB_FILE = 'access_logs.db'


def get_connection() -> sqlite3.Connection:
    """Create a database connection."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db():
    """Context manager for database connections."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """Initialize the database schema."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS access_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                event_type TEXT NOT NULL,
                ip_address TEXT NOT NULL,
                path TEXT,
                method TEXT,
                user_agent TEXT,
                status_code INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create indexes for better query performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ip ON access_logs(ip_address)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON access_logs(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_event_type ON access_logs(event_type)')
        
        conn.commit()
        print(f"📁 Database initialized: {DB_FILE}")


def insert_log(
    event_type: str,
    ip_address: str,
    path: str,
    method: str = None,
    user_agent: str = None,
    status_code: int = None
) -> int:
    """Insert a new log entry into the database."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO access_logs (event_type, ip_address, path, method, user_agent, status_code)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (event_type, ip_address, path, method, user_agent, status_code))
        conn.commit()
        return cursor.lastrowid


def get_logs(
    ip: str = None,
    event_type: str = None,
    path: str = None,
    start_date: str = None,
    end_date: str = None,
    limit: int = 100,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Get logs with optional filtering."""
    query = 'SELECT * FROM access_logs WHERE 1=1'
    params = []
    
    if ip:
        query += ' AND ip_address LIKE ?'
        params.append(f'%{ip}%')
    
    if event_type:
        query += ' AND event_type = ?'
        params.append(event_type.upper())
    
    if path:
        query += ' AND path LIKE ?'
        params.append(f'%{path}%')
    
    if start_date:
        query += ' AND timestamp >= ?'
        params.append(start_date)
    
    if end_date:
        query += ' AND timestamp <= ?'
        params.append(end_date)
    
    query += ' ORDER BY timestamp DESC LIMIT ? OFFSET ?'
    params.extend([limit, offset])
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_log_by_id(log_id: int) -> Optional[Dict[str, Any]]:
    """Get a single log entry by ID."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM access_logs WHERE id = ?', (log_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_total_count(
    ip: str = None,
    event_type: str = None,
    path: str = None,
    start_date: str = None,
    end_date: str = None
) -> int:
    """Get total count of logs matching filters."""
    query = 'SELECT COUNT(*) FROM access_logs WHERE 1=1'
    params = []
    
    if ip:
        query += ' AND ip_address LIKE ?'
        params.append(f'%{ip}%')
    
    if event_type:
        query += ' AND event_type = ?'
        params.append(event_type.upper())
    
    if path:
        query += ' AND path LIKE ?'
        params.append(f'%{path}%')
    
    if start_date:
        query += ' AND timestamp >= ?'
        params.append(start_date)
    
    if end_date:
        query += ' AND timestamp <= ?'
        params.append(end_date)
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchone()[0]


def get_statistics() -> Dict[str, Any]:
    """Get comprehensive statistics from the logs."""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Total requests
        cursor.execute('SELECT COUNT(*) FROM access_logs')
        total_requests = cursor.fetchone()[0]
        
        # Unique IPs
        cursor.execute('SELECT COUNT(DISTINCT ip_address) FROM access_logs')
        unique_ips = cursor.fetchone()[0]
        
        # Incoming vs Outgoing
        cursor.execute('SELECT COUNT(*) FROM access_logs WHERE event_type = ?', ('INCOMING',))
        incoming_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM access_logs WHERE event_type = ?', ('OUTGOING',))
        outgoing_count = cursor.fetchone()[0]
        
        # Top 10 IPs
        cursor.execute('''
            SELECT ip_address, COUNT(*) as count 
            FROM access_logs 
            GROUP BY ip_address 
            ORDER BY count DESC 
            LIMIT 10
        ''')
        top_ips = [{'ip': row[0], 'count': row[1]} for row in cursor.fetchall()]
        
        # Top 10 paths
        cursor.execute('''
            SELECT path, COUNT(*) as count 
            FROM access_logs 
            GROUP BY path 
            ORDER BY count DESC 
            LIMIT 10
        ''')
        top_paths = [{'path': row[0], 'count': row[1]} for row in cursor.fetchall()]
        
        # Status code distribution
        cursor.execute('''
            SELECT status_code, COUNT(*) as count 
            FROM access_logs 
            WHERE status_code IS NOT NULL
            GROUP BY status_code 
            ORDER BY count DESC
        ''')
        status_codes = [{'code': row[0], 'count': row[1]} for row in cursor.fetchall()]
        
        # Requests per hour (last 24 hours)
        cursor.execute('''
            SELECT strftime('%Y-%m-%d %H:00', timestamp) as hour, COUNT(*) as count
            FROM access_logs
            WHERE timestamp >= datetime('now', '-24 hours')
            GROUP BY hour
            ORDER BY hour DESC
        ''')
        hourly_requests = [{'hour': row[0], 'count': row[1]} for row in cursor.fetchall()]
        
        return {
            'total_requests': total_requests,
            'unique_ips': unique_ips,
            'incoming_count': incoming_count,
            'outgoing_count': outgoing_count,
            'top_ips': top_ips,
            'top_paths': top_paths,
            'status_codes': status_codes,
            'hourly_requests': hourly_requests
        }


def get_all_logs_for_export(
    ip: str = None,
    event_type: str = None,
    start_date: str = None,
    end_date: str = None
) -> List[Dict[str, Any]]:
    """Get all logs for export (no pagination)."""
    query = 'SELECT * FROM access_logs WHERE 1=1'
    params = []
    
    if ip:
        query += ' AND ip_address LIKE ?'
        params.append(f'%{ip}%')
    
    if event_type:
        query += ' AND event_type = ?'
        params.append(event_type.upper())
    
    if start_date:
        query += ' AND timestamp >= ?'
        params.append(start_date)
    
    if end_date:
        query += ' AND timestamp <= ?'
        params.append(end_date)
    
    query += ' ORDER BY timestamp DESC'
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


# Initialize database on module load
if __name__ != '__main__':
    init_db()
