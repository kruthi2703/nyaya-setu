from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route("/")
def home():
    return "Nyaya Setu backend is running."

@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "project": "Nyaya Setu"})

@app.route("/api/lawyers")
def lawyers():
    sample = [
        {"id": 1, "name": "Adv. Meera Rao", "specialization": "Family and Divorce", "city": "Mysuru", "experience": 12, "fee": 800},
        {"id": 2, "name": "Adv. Suresh Gowda", "specialization": "Property and Land", "city": "Bengaluru", "experience": 8, "fee": 600},
        {"id": 3, "name": "Adv. Anita Shetty", "specialization": "Consumer Protection", "city": "Mangaluru", "experience": 5, "fee": 500},
    ]
    return jsonify(sample)

if __name__ == "__main__":
    app.run(debug=True, port=5001)
