import certifi
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash, make_response
from pymongo import MongoClient
import pandas as pd
from io import BytesIO
from flask import send_file
from bson.objectid import ObjectId
from datetime import datetime
import collections
import re
import resend  # <-- 1. Resend import kiya

app = Flask(__name__)
app.secret_key = "shubham_secret_key_2026"

# --- CONFIGURATION ---
resend.api_key = "re_Fyh4Xt69_66nECxopCSKiLzA91cFAKMoY" # <-- 2. Apni Resend Key yahan dalein
ADMIN_EMAIL = "shubham.srivastava4971@gmail.com" # <-- Apna Email yahan dalein

# --- MONGODB SETUP ---
MONGO_URI = "mongodb+srv://shubham_new:shubham_new@cluster0.89snqls.mongodb.net/?retryWrites=true&w=majority"

try:
    ca = certifi.where()
    client = MongoClient(MONGO_URI, tlsCAFile=ca)
    db = client["survey_database"]
    collection = db["responses"]
    admin_collection = db['admins'] 
    config_collection = db['settings'] # <-- 3. Toggle save karne ke liye
    
    client.admin.command('ping')
    print("✅ MongoDB Atlas se connect ho gaya!")
except Exception as e:
    print(f"❌ Connection Error: {e}")

# --- HELPERS ---
def is_email_enabled():
    config = config_collection.find_one({"name": "email_notifications"})
    return config.get('enabled', True) if config else True

# --- ROUTES ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username_input = request.form.get('username')
        password_input = request.form.get('password')
        admin_user = admin_collection.find_one({"username": username_input})
        if admin_user and admin_user['password'] == password_input:
            session['logged_in'] = True
            session['admin_user'] = username_input
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid Username or Password! ❌")
            return redirect(url_for('login'))
    return render_template('login.html')

# --- TOGGLE API (For Email Feature) ---
@app.route('/toggle-feature', methods=['POST'])
def toggle_feature():
    if not session.get('logged_in'): return jsonify({"status": "unauthorized"}), 401
    data = request.get_json()
    status = data.get('status')
    config_collection.update_one({"name": "email_notifications"}, {"$set": {"enabled": status}}, upsert=True)
    return jsonify({"status": "success"})

@app.route('/export')
def export_data():
    if not session.get('logged_in'): return redirect(url_for('login'))
    try:
        feedbacks = list(collection.find().sort("submitted_at", -1)) 
        if not feedbacks:
            flash("No data available! ⚠️")
            return redirect(url_for('admin_dashboard'))
        export_list = []
        for f in feedbacks:
            export_list.append({
                "Customer Name": f.get('name', 'N/A'),
                "Mobile": f.get('mobile', 'N/A'),
                "Rating": f.get('rating', 0),
                "Feedback Message": f.get('feedback', ''),
                "Submitted At": f.get('submitted_at', '')
            })
        df = pd.DataFrame(export_list)
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Survey_Responses')
        output.seek(0)
        return send_file(output, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                         as_attachment=True, download_name=f"Report_{datetime.now().strftime('%Y%m%d')}.xlsx")
    except Exception as e: return f"Export Error: {str(e)}"

@app.route('/logout')
def logout():
    session.clear()
    response = make_response(redirect('/login'))
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return response

@app.route('/submit', methods=['POST'])
def submit():
    try:
        data = request.get_json()
        name = data.get('name')
        rating = data.get('rating')
        feedback_text = data.get('feedback')
        survey_entry = {
            "name": name,
            "mobile": data.get('mobile'),
            "rating": int(rating),
            "feedback": feedback_text,
            "submitted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        collection.insert_one(survey_entry)

        # 4. EMAIL LOGIC (Toggle Check ke saath)
        # EMAIL LOGIC
        if is_email_enabled():
            try:
                # Beautiful HTML Template
                email_content = f"""
                <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: auto; border: 1px solid #e2e8f0; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <div style="background: linear-gradient(to right, #6366f1, #ec4899); padding: 20px; text-align: center;">
                        <h2 style="color: white; margin: 0; font-size: 24px;">New Feedback Received! 🚀</h2>
                    </div>
                    <div style="padding: 30px; background-color: #ffffff;">
                        <p style="color: #64748b; font-size: 14px; margin-bottom: 25px;">You have received a new customer review. Here are the details:</p>
                        
                        <table style="width: 100%; border-collapse: collapse;">
                            <tr>
                                <td style="padding: 10px 0; border-bottom: 1px solid #f1f5f9; color: #1e293b; font-weight: bold; width: 120px;">Customer Name</td>
                                <td style="padding: 10px 0; border-bottom: 1px solid #f1f5f9; color: #475569;">{name}</td>
                            </tr>
                            <tr>
                                <td style="padding: 10px 0; border-bottom: 1px solid #f1f5f9; color: #1e293b; font-weight: bold;">Mobile No.</td>
                                <td style="padding: 10px 0; border-bottom: 1px solid #f1f5f9; color: #475569;">{data.get('mobile')}</td>
                            </tr>
                            <tr>
                                <td style="padding: 10px 0; border-bottom: 1px solid #f1f5f9; color: #1e293b; font-weight: bold;">Rating Given</td>
                                <td style="padding: 10px 0; border-bottom: 1px solid #f1f5f9;">
                                    <span style="background: #fef3c7; color: #b45309; padding: 4px 12px; border-radius: 20px; font-weight: bold; font-size: 14px;">
                                        {rating} / 5 ⭐
                                    </span>
                                </td>
                            </tr>
                        </table>

                        <div style="margin-top: 25px; padding: 15px; background: #f8fafc; border-left: 4px solid #6366f1; border-radius: 4px;">
                            <strong style="color: #1e293b; display: block; margin-bottom: 5px;">Feedback Message:</strong>
                            <p style="color: #475569; margin: 0; font-style: italic; line-height: 1.6;">"{feedback_text}"</p>
                        </div>

                        <div style="margin-top: 30px; text-align: center;">
                            <a href="https://your-dashboard-link.com/admin" style="background: #6366f1; color: white; padding: 12px 25px; text-decoration: none; border-radius: 8px; font-weight: bold; font-size: 14px; display: inline-block;">View on Dashboard</a>
                        </div>
                    </div>
                    <div style="background: #f1f5f9; padding: 15px; text-align: center; color: #94a3b8; font-size: 12px;">
                        Sent automatically via Insights Dashboard • {datetime.now().strftime("%I:%M %p")}
                    </div>
                </div>
                """

                r = resend.Emails.send({
                    "from": "Feedback App <noreply@shubham4971.online>",
                    "to": [ADMIN_EMAIL],
                    "subject": f"⭐ {rating}/5 Feedback from {name}",
                    "html": email_content
                })
                print("✅ Beautiful Email Sent:", r)
            except Exception as e:
                print("❌ Email Error:", str(e))
         
        return jsonify({"status": "success"}), 200
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/admin')
def admin_dashboard():
    if not session.get('logged_in'): return redirect(url_for('login'))
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        query = {}
        if start_date and end_date:
            query = {"submitted_at": {"$gte": f"{start_date} 00:00:00", "$lte": f"{end_date} 23:59:59"}}

        feedbacks = list(collection.find(query).sort("submitted_at", -1))
        total = len(feedbacks)
        counts = [0, 0, 0, 0, 0]
        sum_rating = 0
        all_feedback_text = ""

        for f in feedbacks:
            r = int(f.get('rating', 0))
            sum_rating += r
            if 1 <= r <= 5: counts[r-1] += 1
            all_feedback_text += " " + f.get('feedback', '')

        avg = round(sum_rating / total, 1) if total > 0 else 0

        # Word Cloud logic (Aapka original logic touch nahi kiya)
        words = re.findall(r'\w+', all_feedback_text.lower())
        stop_words = {'the', 'is', 'and', 'to', 'in', 'it', 'was', 'very', 'this', 'for', 'with'}
        filtered_words = [w for w in words if w not in stop_words and len(w) > 3]
        word_counts = collections.Counter(filtered_words).most_common(8)
        cloud_data = [{"word": w, "size": 15 + (c * 5)} for w, c in word_counts]

        return render_template('dashboard.html',
                               feedbacks=feedbacks, total=total, avg=avg,
                               chart_data=counts, cloud_data=cloud_data,
                               start_date=start_date, end_date=end_date,
                               email_enabled=is_email_enabled()) # <-- 5. Toggle status pass kiya
    except Exception as e: return f"Error: {str(e)}"

@app.route('/delete/<id>')
def delete_feedback(id):
    if not session.get('logged_in'): return redirect(url_for('login'))
    collection.delete_one({"_id": ObjectId(id)})
    return redirect(url_for('admin_dashboard'))

# Settings save karne ke liye
@app.route('/save-settings', methods=['POST'])
def save_settings():
    data = request.json
    # Hum ek single document mein shop settings save karenge
    db.settings.update_one(
        {"type": "config"}, 
        {"$set": {"shopName": data['shopName'], "questions": data['questions']}}, 
        upsert=True
    )
    return jsonify({"status": "success"})


if __name__ == '__main__':
    app.run(debug=True)