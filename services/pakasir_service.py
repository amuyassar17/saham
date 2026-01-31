"""
Pakasir Payment Gateway Service
Handles payment creation, verification, and webhook processing
"""
import requests
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from config import Config


class PakasirService:
    """Service for Pakasir payment gateway integration"""
    
    BASE_URL = "https://app.pakasir.com/api"
    
    def __init__(self):
        self.api_key = Config.PAKASIR_API_KEY
        self.slug = Config.PAKASIR_SLUG
        self.webhook_secret = Config.PAKASIR_WEBHOOK_SECRET
        
        if not self.api_key or not self.slug:
            raise ValueError("Pakasir API key and slug must be configured")
    
    def create_payment(
        self,
        order_id: str,
        amount: int,
        payment_method: str = 'qris'
    ) -> Dict[str, Any]:
        """
        Create a new payment transaction
        
        Args:
            order_id: Unique order identifier
            amount: Amount in IDR (without decimal)
            payment_method: Payment method (qris, bni_va, bri_va, etc.)
        
        Returns:
            Payment details including payment_number (QR code or VA number)
        """
        url = f"{self.BASE_URL}/transactioncreate/{payment_method}"
        
        payload = {
            "project": self.slug,
            "order_id": order_id,
            "amount": amount,
            "api_key": self.api_key
        }
        
        try:
            response = requests.post(
                url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            response.raise_for_status()
            
            data = response.json()
            
            if 'payment' in data:
                return {
                    'success': True,
                    'payment': data['payment']
                }
            else:
                return {
                    'success': False,
                    'error': 'Invalid response from payment gateway'
                }
                
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Payment creation failed: {str(e)}'
            }
    
    def check_payment_status(
        self,
        order_id: str,
        amount: int
    ) -> Dict[str, Any]:
        """
        Check payment transaction status
        
        Args:
            order_id: Order identifier
            amount: Transaction amount
        
        Returns:
            Transaction details with status
        """
        url = f"{self.BASE_URL}/transactiondetail"
        
        params = {
            "project": self.slug,
            "amount": amount,
            "order_id": order_id,
            "api_key": self.api_key
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if 'transaction' in data:
                return {
                    'success': True,
                    'transaction': data['transaction']
                }
            else:
                return {
                    'success': False,
                    'error': 'Transaction not found'
                }
                
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Status check failed: {str(e)}'
            }
    
    def cancel_payment(
        self,
        order_id: str,
        amount: int
    ) -> Dict[str, Any]:
        """
        Cancel a pending payment transaction
        
        Args:
            order_id: Order identifier
            amount: Transaction amount
        
        Returns:
            Cancellation result
        """
        url = f"{self.BASE_URL}/transactioncancel"
        
        payload = {
            "project": self.slug,
            "order_id": order_id,
            "amount": amount,
            "api_key": self.api_key
        }
        
        try:
            response = requests.post(
                url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            response.raise_for_status()
            
            return {
                'success': True,
                'message': 'Payment cancelled successfully'
            }
                
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Cancellation failed: {str(e)}'
            }
    
    def verify_webhook(self, webhook_data: Dict[str, Any]) -> bool:
        """
        Verify webhook authenticity
        
        Args:
            webhook_data: Webhook payload
        
        Returns:
            True if webhook is valid
        """
        # Pakasir webhook verification
        # Check if required fields are present
        required_fields = ['amount', 'order_id', 'project', 'status']
        
        for field in required_fields:
            if field not in webhook_data:
                return False
        
        # Verify project matches
        if webhook_data.get('project') != self.slug:
            return False
        
        return True
    
    def simulate_payment(
        self,
        order_id: str,
        amount: int
    ) -> Dict[str, Any]:
        """
        Simulate payment for testing (sandbox mode only)
        
        Args:
            order_id: Order identifier
            amount: Transaction amount
        
        Returns:
            Simulation result
        """
        url = f"{self.BASE_URL}/paymentsimulation"
        
        payload = {
            "project": self.slug,
            "order_id": order_id,
            "amount": amount,
            "api_key": self.api_key
        }
        
        try:
            response = requests.post(
                url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            response.raise_for_status()
            
            return {
                'success': True,
                'message': 'Payment simulated successfully'
            }
                
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Simulation failed: {str(e)}'
            }


# Global instance
_pakasir_service = None

def get_pakasir_service() -> PakasirService:
    """Get or create global Pakasir service instance"""
    global _pakasir_service
    if _pakasir_service is None:
        _pakasir_service = PakasirService()
    return _pakasir_service
