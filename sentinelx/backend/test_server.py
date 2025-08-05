from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI(title='SentinelX API', version='1.0.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3000', 'http://localhost:5173'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

@app.get('/health')
async def health():
    return {'status': 'healthy', 'message': 'SentinelX Backend is running!'}

@app.get('/api/v1/dashboard/metrics')
async def get_metrics():
    return {
        'total_users': 1248,
        'active_users_24h': 3456,
        'total_reports': 8932,
        'verified_reports': 7841,
        'active_alerts': 23,
        'critical_alerts': 3,
        'weather_stations': 156,
        'ml_predictions_today': 234,
        'system_health': {
            'api': 'healthy',
            'database': 'healthy',
            'ml_models': 'healthy',
            'external_apis': 'degraded'
        }
    }

@app.get('/api/v1/alerts/stats')
async def get_alert_stats():
    return {
        'total_alerts': 45,
        'active_alerts': 23,
        'resolved_alerts': 22,
        'by_type': {'flood': 15, 'fire': 8, 'earthquake': 12, 'storm': 10},
        'by_severity': {'low': 10, 'medium': 15, 'high': 12, 'critical': 8},
        'weekly_trend': [
            {'date': '2024-01-15', 'alerts': 4, 'resolved': 3},
            {'date': '2024-01-16', 'alerts': 8, 'resolved': 6},
            {'date': '2024-01-17', 'alerts': 12, 'resolved': 8},
            {'date': '2024-01-18', 'alerts': 6, 'resolved': 5},
            {'date': '2024-01-19', 'alerts': 15, 'resolved': 12},
            {'date': '2024-01-20', 'alerts': 9, 'resolved': 8},
            {'date': '2024-01-21', 'alerts': 7, 'resolved': 6}
        ]
    }

if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=8000)
