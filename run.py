import multiprocessing
import os

from app import app

if __name__ == '__main__':
    multiprocessing.freeze_support()
    port = int(os.environ.get('FLASK_PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
