"""
Rate Limiting Utility for User Tiers
Implements per-tier rate limits for AI requests and other features
"""
from datetime import date
from functools import wraps
from flask import jsonify
from flask_login import current_user
from models import db


# Tier limits configuration
TIER_LIMITS = {
    'free': {
        'ai_requests': 50,
        'stock_searches': 100,
        'portfolio_updates': 10
    },
    'supporter': {
        'ai_requests': 200,
        'stock_searches': 500,
        'portfolio_updates': 50
    },
    'premium': {
        'ai_requests': -1,  # Unlimited
        'stock_searches': -1,
        'portfolio_updates': -1
    }
}


def check_rate_limit(limit_type='ai_requests'):
    """
    Decorator to check rate limits for different actions
    
    Args:
        limit_type: Type of limit to check (ai_requests, stock_searches, portfolio_updates)
    
    Returns:
        Decorator function
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({'error': 'Authentication required'}), 401
            
            # Reset counter if new day
            today = date.today()
            if current_user.last_ai_request_date != today:
                current_user.ai_requests_today = 0
                current_user.last_ai_request_date = today
                db.session.commit()
            
            # Get limit for user tier
            tier = current_user.tier or 'free'
            limit = TIER_LIMITS.get(tier, TIER_LIMITS['free'])[limit_type]
            
            # Check if unlimited
            if limit == -1:
                return f(*args, **kwargs)
            
            # Check limit
            if current_user.ai_requests_today >= limit:
                return jsonify({
                    'error': 'Rate limit exceeded',
                    'limit': limit,
                    'used': current_user.ai_requests_today,
                    'tier': tier,
                    'message': f'Limit harian tercapai ({limit} requests). Upgrade ke Supporter untuk limit lebih tinggi!',
                    'upgrade_url': '/support'
                }), 429
            
            # Increment counter
            current_user.ai_requests_today += 1
            db.session.commit()
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def get_user_limits(user):
    """
    Get current limits and usage for a user
    
    Args:
        user: User object
    
    Returns:
        Dictionary with limits and usage
    """
    tier = user.tier or 'free'
    limits = TIER_LIMITS.get(tier, TIER_LIMITS['free'])
    
    # Reset counter if new day
    today = date.today()
    if user.last_ai_request_date != today:
        user.ai_requests_today = 0
        user.last_ai_request_date = today
        db.session.commit()
    
    return {
        'tier': tier,
        'limits': {
            'ai_requests': {
                'limit': limits['ai_requests'],
                'used': user.ai_requests_today,
                'remaining': limits['ai_requests'] - user.ai_requests_today if limits['ai_requests'] != -1 else -1
            },
            'stock_searches': {
                'limit': limits['stock_searches'],
                'used': 0,  # TODO: Implement tracking
                'remaining': limits['stock_searches']
            },
            'portfolio_updates': {
                'limit': limits['portfolio_updates'],
                'used': 0,  # TODO: Implement tracking
                'remaining': limits['portfolio_updates']
            }
        },
        'tier_expires_at': user.tier_expires_at.isoformat() if user.tier_expires_at else None
    }


def check_tier_expiry(user):
    """
    Check if user's tier has expired and downgrade if necessary
    
    Args:
        user: User object
    
    Returns:
        Boolean indicating if tier was downgraded
    """
    from datetime import datetime
    
    if user.tier in ['supporter', 'premium'] and user.tier_expires_at:
        if datetime.utcnow() > user.tier_expires_at:
            # Downgrade to free
            user.tier = 'free'
            user.tier_expires_at = None
            db.session.commit()
            return True
    
    return False
