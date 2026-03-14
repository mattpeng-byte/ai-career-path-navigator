"""求職者入口 → http://localhost:5000"""
import os
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'), override=True)
os.environ['APP_MODE'] = 'seeker'
os.environ['PORT'] = '5000'
from app import socketio, app
socketio.run(app, debug=True, port=5000, use_reloader=False)
