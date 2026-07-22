from flask import Flask, render_template, request, jsonify, send_file
import sqlite3
import csv
from datetime import datetime
import os
import re

app = Flask(__name__)

# Ensure static folder exists for images
os.makedirs('static', exist_ok=True)

# Initialize database
def init_db():
    conn = sqlite3.connect('submissions.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS submissions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  timestamp TEXT,
                  first_name TEXT,
                  last_name TEXT,
                  email TEXT,
                  phone TEXT,
                  message TEXT,
                  package_tier TEXT,
                  package_price TEXT,
                  card_name TEXT,
                  card_last4 TEXT)''')
    conn.commit()
    conn.close()

def parse_price(price_str):
    """Convert price string like '$1,000.00' to float"""
    if not price_str:
        return 0.0
    # Remove $ and commas, then convert to float
    clean_price = re.sub(r'[,$]', '', str(price_str))
    try:
        return float(clean_price)
    except:
        return 0.0

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/submit', methods=['POST'])
def submit():
    data = request.json
    card_number = data.get('cardNumber', '').replace(' ', '')
    card_last4 = card_number[-4:] if len(card_number) >= 4 else ''
    
    conn = sqlite3.connect('submissions.db')
    c = conn.cursor()
    c.execute('''INSERT INTO submissions 
                 (timestamp, first_name, last_name, email, phone, message, 
                  package_tier, package_price, card_name, card_last4)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
              (datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
               data.get('firstName'), data.get('lastName'), data.get('email'),
               data.get('phone'), data.get('message'), data.get('package'),
               data.get('amount'), data.get('cardName'), card_last4))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Booking submitted successfully!'})

@app.route('/admin')
def admin():
    conn = sqlite3.connect('submissions.db')
    c = conn.cursor()
    c.execute('SELECT * FROM submissions ORDER BY timestamp DESC')
    submissions = c.fetchall()
    conn.close()
    
    # Calculate total revenue properly
    total_revenue = sum(parse_price(sub[8]) for sub in submissions)
    
    return render_template('admin.html', submissions=submissions, total_revenue=total_revenue)

@app.route('/export')
def export():
    conn = sqlite3.connect('submissions.db')
    c = conn.cursor()
    c.execute('SELECT * FROM submissions ORDER BY timestamp DESC')
    submissions = c.fetchall()
    conn.close()
    
    filename = f'meetgreet_submissions_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['ID', 'Timestamp', 'First Name', 'Last Name', 'Email', 
                        'Phone', 'Message', 'Package', 'Price', 'Card Name', 'Card Last 4'])
        writer.writerows(submissions)
    return send_file(filename, as_attachment=True)

@app.route('/upload-image', methods=['POST'])
def upload_image():
    if 'image' not in request.files:
        return jsonify({'success': False, 'message': 'No file part'})
    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No selected file'})
    if file:
        file.save(os.path.join('static', 'profile.jpg'))
        return jsonify({'success': True, 'message': 'Image updated successfully!'})
    return jsonify({'success': False, 'message': 'Upload failed'})

if __name__ == '__main__':
    init_db()
    print("=" * 60)
    print("MEET & GREET SERVER IS RUNNING!")
    print("=" * 60)
    print(f"Fan Page: http://localhost:2233/")
    print(f"Admin Dashboard: http://localhost:2233/admin")
    print("=" * 60)
    app.run(debug=True, port=2233)