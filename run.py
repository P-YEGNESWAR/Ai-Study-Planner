import os
from study_planner import create_app

app = create_app()

if __name__ == "__main__":
    # local only, not for deployment
    app.run(host="127.0.0.1", port=5001)