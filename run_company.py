"""企業入口 → http://localhost:5002"""
import os
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'), override=True)
os.environ['APP_MODE'] = 'company'
os.environ['PORT'] = '5002'
from app import socketio, app
socketio.run(app, debug=True, port=5002, use_reloader=False)
