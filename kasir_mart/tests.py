import unittest
from app import app, db, Product, Transaction, TransactionItem

class MartTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app = app.test_client()
        with app.app_context():
            db.create_all()

            # Add dummy product
            p1 = Product(barcode='123', name='Test Product 1', price=10000, stock=10)
            p2 = Product(barcode='456', name='Test Product 2', price=5000, stock=5)
            db.session.add(p1)
            db.session.add(p2)
            db.session.commit()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def test_index(self):
        rv = self.app.get('/')
        self.assertEqual(rv.status_code, 200)

    def test_add_product(self):
        rv = self.app.post('/products/add', data=dict(
            barcode='789',
            name='New Product',
            price=2000,
            stock=20
        ), follow_redirects=True)
        self.assertEqual(rv.status_code, 200)

        with app.app_context():
            p = Product.query.filter_by(barcode='789').first()
            self.assertIsNotNone(p)
            self.assertEqual(p.name, 'New Product')

    def test_get_product_api(self):
        rv = self.app.get('/api/product/123')
        self.assertEqual(rv.status_code, 200)
        json_data = rv.get_json()
        self.assertEqual(json_data['name'], 'Test Product 1')

    def test_checkout_success(self):
        with app.app_context():
            p1 = Product.query.filter_by(barcode='123').first()
            cart = [{'id': p1.id, 'quantity': 2}]

        rv = self.app.post('/checkout', json={'cart': cart})
        self.assertEqual(rv.status_code, 200)
        json_data = rv.get_json()
        self.assertTrue(json_data['success'])

        with app.app_context():
            t = Transaction.query.first()
            self.assertIsNotNone(t)
            self.assertEqual(t.total_amount, 20000)

            p1 = Product.query.filter_by(barcode='123').first()
            self.assertEqual(p1.stock, 8) # 10 - 2

    def test_checkout_insufficient_stock(self):
        with app.app_context():
            p1 = Product.query.filter_by(barcode='123').first()
            cart = [{'id': p1.id, 'quantity': 100}]

        rv = self.app.post('/checkout', json={'cart': cart})
        self.assertEqual(rv.status_code, 400)
        json_data = rv.get_json()
        self.assertFalse(json_data['success'])

if __name__ == '__main__':
    unittest.main()
