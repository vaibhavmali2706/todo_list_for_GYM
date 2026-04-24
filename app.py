from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime
import os
import certifi

app = Flask(__name__)
app.secret_key = 'super_secret_key_fitness'

# MongoDB Configuration
# User will manually provide the connection string here or via environment variable
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb+srv://malivaibhav436_db_user:Vaibhav%402706@cluster0.69hcse0.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0')

try:
    client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
    db = client.get_database('fitness_app')
    users_collection = db.users
    tasks_collection = db.tasks
    print("MongoDB Connected Successfully")
except Exception as e:
    print(f"Error connecting to MongoDB: {e}")
    # Fallbacks for syntax check without connection
    db = None
    users_collection = None
    tasks_collection = None

DEFAULT_TASKS = {
    "Pre-workout": [
        "Pack gym bag (shoes, towel, water)",
        "Eat light snack (banana / eggs)",
        "Wear proper workout clothes",
        "Decide workout plan"
    ],
    "🔥 Warm-Up (5–10 min)": [
        "Light cardio (jogging / skipping)",
        "Arm circles",
        "Leg stretches"
    ],
    "💪 Workout": [
        "Do 3–4 exercises per muscle",
        "3 sets each exercise",
        "8–12 reps per set",
        "Focus on correct form"
    ],
    "🧘 Cool Down": [
        "Full body stretching",
        "Deep breathing"
    ],
    "🥤 After Gym": [
        "Drink water",
        "Take protein (eggs / paneer / shake)",
        "Eat proper meal"
    ],
    "📅 Weekly": [
        "Take 1–2 rest days",
        "Increase weight slowly",
        "Sleep 7–8 hours"
    ],
    "⚠️ Rules": [
        "Don’t skip warm-up",
        "Don’t lift too heavy",
        "Be consistent"
    ]
}

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        name = request.form.get('name')
        weight = request.form.get('weight')
        height = request.form.get('height')
        blood_group = request.form.get('blood_group')
        
        # Capture the start date when the user first logs in (device time logic can be added in frontend, but server side is good too)
        # Using server time as a reliable start point
        start_date = datetime.now()
        
        user_doc = {
            "name": name,
            "weight": float(weight),
            "height": float(height),
            "blood_group": blood_group,
            "start_date": start_date
        }
        
        if users_collection is not None:
            result = users_collection.insert_one(user_doc)
            user_id = result.inserted_id
            
            # Populate default tasks
            task_docs = []
            for category, tasks in DEFAULT_TASKS.items():
                for task_content in tasks:
                    task_docs.append({
                        "user_id": user_id,
                        "category": category,
                        "content": task_content,
                        "completed": False
                    })
            if task_docs:
                tasks_collection.insert_many(task_docs)
                
            session['user_id'] = str(user_id)
            return redirect(url_for('dashboard'))
        else:
            return "MongoDB connection error. Please configure MONGO_URI.", 500
            
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if users_collection is None:
         return "MongoDB connection error. Please configure MONGO_URI.", 500

    user_id = ObjectId(session['user_id'])
    user = users_collection.find_one({"_id": user_id})
    
    if not user:
        session.pop('user_id', None)
        return redirect(url_for('login'))
        
    # Group tasks by category
    tasks_cursor = tasks_collection.find({"user_id": user_id})
    tasks = list(tasks_cursor)
    
    grouped_tasks = {}
    # To maintain the order of the original categories
    for category in DEFAULT_TASKS.keys():
        grouped_tasks[category] = []
        
    for task in tasks:
        # Convert ObjectId to string so it can be used in templates easily
        task['id'] = str(task['_id'])
        if task['category'] in grouped_tasks:
            grouped_tasks[task['category']].append(task)
        else:
            grouped_tasks[task['category']] = [task]
            
    return render_template('dashboard.html', user=user, grouped_tasks=grouped_tasks)

@app.route('/api/toggle_task/<task_id>', methods=['POST'])
def toggle_task(task_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    if tasks_collection is None:
        return jsonify({'error': 'Database error'}), 500

    user_id = ObjectId(session['user_id'])
    
    try:
        task_obj_id = ObjectId(task_id)
        task = tasks_collection.find_one({"_id": task_obj_id})
        
        if not task or task.get('user_id') != user_id:
            return jsonify({'error': 'Unauthorized or task not found'}), 401
            
        new_status = not task.get('completed', False)
        tasks_collection.update_one({"_id": task_obj_id}, {"$set": {"completed": new_status}})
        
        return jsonify({'success': True, 'completed': new_status})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('admin', None)
    return redirect(url_for('login'))

@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Hardcoded simple admin credentials
        if username == 'Admin' and password == 'Admin@0607':
            session['admin'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            return render_template('admin_login.html', error="Invalid Credentials")
            
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
        
    if users_collection is None:
         return "MongoDB connection error.", 500

    # Aggregation Pipeline to get users and their task completion percentage
    pipeline = [
        {
            '$lookup': {
                'from': 'tasks',
                'localField': '_id',
                'foreignField': 'user_id',
                'as': 'user_tasks'
            }
        },
        {
            '$addFields': {
                'total_tasks': {'$size': '$user_tasks'},
                'completed_tasks': {
                    '$size': {
                        '$filter': {
                            'input': '$user_tasks',
                            'as': 'task',
                            'cond': {'$eq': ['$$task.completed', True]}
                        }
                    }
                }
            }
        },
        {
            '$addFields': {
                'completion_percentage': {
                    '$cond': [
                        {'$eq': ['$total_tasks', 0]}, 
                        0, 
                        {'$round': [{'$multiply': [{'$divide': ['$completed_tasks', '$total_tasks']}, 100]}, 0]}
                    ]
                }
            }
        },
        {
            '$sort': {'completion_percentage': -1}
        },
        {
            '$project': {
                'name': 1,
                'weight': 1,
                'height': 1,
                'blood_group': 1,
                'completion_percentage': 1
            }
        }
    ]
    
    users_ranking = list(users_collection.aggregate(pipeline))
    
    return render_template('admin_dashboard.html', users=users_ranking)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
