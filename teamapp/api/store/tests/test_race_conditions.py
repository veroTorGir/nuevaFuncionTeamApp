import threading
import time
import json
import os
import sys
import random

from django.utils import timezone
from django.test import TransactionTestCase
from django.urls import reverse
from django.contrib.auth.models import User, Group
from django.db import connection, transaction
from django.db.models import Sum
from rest_framework.test import APIClient
from store.models import Stock, Store, Product, Balance, BalanceTransaction, StockHistory, Coupon
from dashboard.models import Colaborator


class TrustPurchaseRaceConditionTest(TransactionTestCase):
    """Test for race conditions in the trust_purchase endpoint"""

    def setUp(self):
        """Set up test data"""
        # Create admin group
        self.admin_group, _ = Group.objects.get_or_create(name='admin')
        
        # Create test users
        self.regular_user = User.objects.create_user(
            username='regular_user',
            password='password123'
        )
        self.regular_user2 = User.objects.create_user(
            username='regular_user2',
            password='password123',
        )
        
        # Create colaborator for the regular user
        self.colaborator = Colaborator.objects.create(
            user=self.regular_user,
            discord_id='123456789',
            birthday='2000-01-01'
        )
        self.colaborator2 = Colaborator.objects.create(
            user=self.regular_user2,
            discord_id='234567890',
            birthday='2000-01-01'
        )
        
        # Create balance for the colaborator with enough funds
        self.balance_value = 10_000

        self.balance = Balance.objects.create(
            colaborator=self.colaborator,
            value=self.balance_value  
        )
        self.balance2 = Balance.objects.create(
            colaborator=self.colaborator2,
            value=self.balance_value  
        )
        self.list_of_balances = [self.balance, self.balance2]

        # Create store
        self.store = Store.objects.create(
            name='Test Store',
            description='Test Store Description'
        )
        
        # Create product
        self.product = Product.objects.create(
            name='Test Product',
            description='Test Product Description'
        )
        
        # Create stock with limited quantity
        self.stock_cost = 10_000
        self.stock_value = 10_000
        self.stock_quantity = 10
        
        self.stock = Stock.objects.create(
            store=self.store,
            product=self.product,
            quantity=self.stock_quantity,
            cost=self.stock_cost,
            value=self.stock_value,
            active=True
        )

        self.coupon = Coupon.objects.create(
            code='TEST',
            discount_percentage=50,
            expires_at=timezone.now() + timezone.timedelta(days=1),
            only_one_use=False
        )
        self.coupon.product.add(self.product)

        self.coupon2 = Coupon.objects.create(
            code='TEST2',
            discount_percentage=50,
            expires_at=timezone.now() + timezone.timedelta(days=1),
            only_one_use=True
        )
        self.coupon2.product.add(self.product)

        self.list_of_coupons = [self.coupon, self.coupon2]
        
        token = self.get_auth_token('regular_user', 'password123')
        token2 = self.get_auth_token('regular_user2', 'password123')
        self.tokens = [token, token2]

        # API client
        self.client = APIClient()
    
    def get_auth_token(self, username, password):
        """Get JWT auth token for a user"""
        response = self.client.post(
            reverse('token_obtain_pair'),
            {'username': username, 'password': password},
            format='json'
        )
        return response.data['access']
    
    def make_purchase_request(self, user_id, stock_id, quantity, token, coupon_code=None):
        """Make a purchase request to the trust_purchase endpoint"""
        # Create a new client for each request to avoid connection sharing issues
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        try:
            # Añadir un identificador único para depuración
            request_id = random.randint(1000, 9999)
            print(f"[Request {request_id}] Iniciando solicitud de compra para {quantity} items")
            
            request = {
                'user': user_id,
                'stock_quantity': [
                    {
                        'id': stock_id,
                        'quantity': quantity
                    }
                ]
            }
            if coupon_code:
                request['coupon_code'] = coupon_code
            
            response = client.post(
                reverse('stock-trust-purchase'),
                request,
                format='json'
            )
            
            print(f"[Request {request_id}] Respuesta recibida: {response.status_code}")
            print(f"Respuesta data: {response.data}")
            return response
        except Exception as e:
            print(f"Error en solicitud: {str(e)}")
            # Return a mock response with the error
            class MockResponse:
                def __init__(self, error):
                    self.error = error
                    self.status_code = 500
                    self.data = {'error': str(error)}
            return MockResponse(e)
    
    def test_race_condition(self):
        """Test for race conditions when multiple requests try to purchase the same stock"""
        # Define the number of concurrent requests
        num_requests = 2
        # Each request will try to purchase 3 items (total would be 15, but we only have 10)
        quantity_per_request = 1
        # Define if the coupon will be used
        use_coupon = True

        # Store responses from all threads
        responses = []
        
        # Create a barrier to synchronize thread start
        barrier = threading.Barrier(num_requests)
        
        def purchase_worker(token_to_use, coupon_code):
            # Wait for all threads to be ready
            barrier.wait()
            # Add a small random delay to simulate real-world conditions
            time.sleep(random.uniform(0.01, 0.05))
            try:
                response = self.make_purchase_request(
                    self.regular_user.id, 
                    self.stock.id, 
                    quantity_per_request,
                    token_to_use,
                    coupon_code=coupon_code
                )
                responses.append(response)
            except Exception as e:
                print(f"Thread error: {str(e)}")
            finally:
                # Close any open connections to avoid database locks
                connection.close()
        
        # Create and start threads
        threads = []
        for _ in range(num_requests):
            for token, coupon in zip(self.tokens, self.list_of_coupons):
                thread = threading.Thread(target=purchase_worker, args=(token, coupon.code))
                threads.append(thread)
                thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Refresh stock from database
        self.stock.refresh_from_db()
        
        # Refresh balance from database
        for balance in self.list_of_balances:
            balance.refresh_from_db()
        
        # Count successful purchases
        successful_purchases = sum(1 for response in responses if response.status_code == 200)
        
        # Count how many items were actually purchased
        stock_history_count = StockHistory.objects.filter(
            product=self.product,
            store=self.store
        ).count()
        
        quantity_purchased_1 = sum(
            sh.quantity for sh in StockHistory.objects.filter(
                product=self.product,
                store=self.store,
                balance_transaction__balance__colaborator=self.colaborator
            )
        )
        quantity_purchased_2 = sum(
            sh.quantity for sh in StockHistory.objects.filter(
                product=self.product,
                store=self.store,
                balance_transaction__balance__colaborator=self.colaborator2
            )
        )
        list_quantity_purchased = [quantity_purchased_1, quantity_purchased_2]
        total_quantity_purchased = sum(list_quantity_purchased)

        # Count Balance Transactions 
        balance_transactions_query = BalanceTransaction.objects.filter(
            balance__colaborator=self.colaborator
        )
        balance_transactions_query2 = BalanceTransaction.objects.filter(
            balance__colaborator=self.colaborator2
        )

        # Count Sum Balance Transactions
        balance_transactions_sum = balance_transactions_query.aggregate(
            total=Sum('value')
        )['total']
        balance_transactions_sum2 = balance_transactions_query2.aggregate(
            total=Sum('value')
        )['total']
        balance_transactions_sum_total = balance_transactions_sum + balance_transactions_sum2

        # Count quantity Balance Transactions
        balance_transactions_quantity = balance_transactions_query.count()
        balance_transactions_quantity2 = balance_transactions_query2.count()
        balance_transactions_quantity_total = balance_transactions_quantity + balance_transactions_quantity2
        
        # Assertions to verify race condition handling
        
        # 1. The stock quantity should not be negative
        self.assertGreaterEqual(self.stock.quantity, 0)
        
        # 2. The total purchased quantity should not exceed the original stock
        self.assertLessEqual(total_quantity_purchased, self.stock_quantity)
        
        # 3. The balance should be consistent with the purchases
        total_discount = 0
        expected_balance_list = []
        for balance, coupon, quantity_purchased in zip(self.list_of_balances, self.list_of_coupons, list_quantity_purchased):
            discount = self.stock_value * quantity_purchased * (coupon.discount_percentage / 100) if use_coupon else 0
            expected_balance = self.balance_value - (self.stock_value * quantity_purchased) + discount
            self.assertEqual(balance.value, expected_balance)
            total_discount += discount
            expected_balance_list.append(expected_balance)

        # 4. The number of successful purchases should match the stock history records
        self.assertEqual(successful_purchases, stock_history_count)
        
        # 5. The number of successful purchases should match the balance transactions records
        self.assertEqual(successful_purchases, balance_transactions_quantity_total)
        
        # 6. The sum of the balance transactions should match the expected balance
        self.assertEqual(self.stock_value * total_quantity_purchased - total_discount, balance_transactions_sum_total)
        
        # Print debug information
        print(f"Original stock quantity: 10")
        print(f"Final stock quantity: {self.stock.quantity}")
        print(f"Total purchased quantity: {total_quantity_purchased}")
        print(f"Successful purchases: {successful_purchases}")
        print(f"Failed purchases: {num_requests * len(self.list_of_balances) - successful_purchases}")
        print(f"Total discount: {total_discount}")
                
        # Verify that we didn't oversell
        self.assertGreaterEqual(self.stock.quantity, 0, "Stock quantity should not be negative")
        
        # Verify that the total purchased quantity doesn't exceed original stock
        self.assertLessEqual(total_quantity_purchased, 10, "Total purchased quantity should not exceed original stock")
        
        # Verify that the balance is consistent with purchases
        for balance, expected_balance in zip(self.list_of_balances, expected_balance_list):
            self.assertEqual(balance.value, expected_balance, "Balance should be consistent with purchases")