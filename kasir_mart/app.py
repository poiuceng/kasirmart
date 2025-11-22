from flask import Flask, render_template, request, redirect, url_for, jsonify
from models import db, Product, Transaction, TransactionItem
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mart.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/products')
def products():
    all_products = Product.query.all()
    return render_template('products.html', products=all_products)

@app.route('/products/add', methods=['POST'])
def add_product():
    barcode = request.form.get('barcode')
    name = request.form.get('name')
    price = float(request.form.get('price'))
    stock = int(request.form.get('stock'))

    existing = Product.query.filter_by(barcode=barcode).first()
    if existing:
        # Handle error or update? Let's just redirect for now with error (maybe flash later)
        return redirect(url_for('products'))

    new_product = Product(barcode=barcode, name=name, price=price, stock=stock)
    db.session.add(new_product)
    db.session.commit()
    return redirect(url_for('products'))

@app.route('/products/delete/<int:id>', methods=['POST'])
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    return redirect(url_for('products'))

@app.route('/products/edit/<int:id>', methods=['POST'])
def edit_product(id):
    product = Product.query.get_or_404(id)
    product.barcode = request.form.get('barcode')
    product.name = request.form.get('name')
    product.price = float(request.form.get('price'))
    product.stock = int(request.form.get('stock'))
    db.session.commit()
    return redirect(url_for('products'))

@app.route('/api/product/<barcode>')
def get_product_by_barcode(barcode):
    product = Product.query.filter_by(barcode=barcode).first()
    if product:
        return jsonify(product.to_dict())
    return jsonify(None), 404

@app.route('/checkout', methods=['POST'])
def checkout():
    data = request.json
    cart = data.get('cart', [])

    if not cart:
        return jsonify({'success': False, 'message': 'Cart is empty'})

    total_amount = 0
    new_transaction = Transaction(total_amount=0) # Calculate later
    db.session.add(new_transaction)

    try:
        for item in cart:
            product = Product.query.get(item['id'])
            if not product:
                raise Exception(f"Product ID {item['id']} not found")

            if product.stock < item['quantity']:
                raise Exception(f"Not enough stock for {product.name}")

            product.stock -= item['quantity']

            transaction_item = TransactionItem(
                transaction=new_transaction,
                product_id=product.id,
                product_name=product.name,
                quantity=item['quantity'],
                price_at_purchase=product.price
            )
            db.session.add(transaction_item)
            total_amount += product.price * item['quantity']

        new_transaction.total_amount = total_amount
        db.session.commit()
        return jsonify({'success': True, 'transaction_id': new_transaction.id})

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/history')
def history():
    transactions = Transaction.query.order_by(Transaction.timestamp.desc()).all()
    return render_template('history.html', transactions=transactions)

@app.route('/history/<int:id>')
def transaction_detail(id):
    transaction = Transaction.query.get_or_404(id)
    return render_template('transaction_detail.html', transaction=transaction)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=False, host='0.0.0.0', port=5000)
