from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Sample data for now. In a later step this moves into MySQL.
LAWYERS = [
    {"id": 1, "name": "Adv. Meera Rao", "specialization": "Family and Divorce", "city": "Mysuru", "experience": 12, "fee": 800, "languages": ["Kannada", "English"], "verified": True, "available": True},
    {"id": 2, "name": "Adv. Suresh Gowda", "specialization": "Property and Land", "city": "Bengaluru", "experience": 8, "fee": 600, "languages": ["Kannada", "English", "Hindi"], "verified": True, "available": True},
    {"id": 3, "name": "Adv. Anita Shetty", "specialization": "Consumer Protection", "city": "Mangaluru", "experience": 5, "fee": 500, "languages": ["Kannada", "Tulu", "English"], "verified": True, "available": False},
    {"id": 4, "name": "Adv. Rajesh Kumar", "specialization": "Criminal", "city": "Bengaluru", "experience": 15, "fee": 1500, "languages": ["Hindi", "English", "Kannada"], "verified": True, "available": True},
    {"id": 5, "name": "Adv. Lakshmi Narayan", "specialization": "Civil", "city": "Mysuru", "experience": 10, "fee": 700, "languages": ["Kannada", "Tamil"], "verified": True, "available": True},
    {"id": 6, "name": "Adv. Farhan Sheikh", "specialization": "Corporate and Business", "city": "Bengaluru", "experience": 9, "fee": 1800, "languages": ["English", "Hindi", "Urdu"], "verified": True, "available": True},
    {"id": 7, "name": "Adv. Divya Prakash", "specialization": "Labour and Employment", "city": "Hubballi", "experience": 6, "fee": 450, "languages": ["Kannada", "English"], "verified": False, "available": True},
    {"id": 8, "name": "Adv. Karthik Reddy", "specialization": "Cybercrime and IT", "city": "Hyderabad", "experience": 7, "fee": 1200, "languages": ["Telugu", "English"], "verified": True, "available": True},
    {"id": 9, "name": "Adv. Savitha Hegde", "specialization": "Family and Divorce", "city": "Mangaluru", "experience": 3, "fee": 400, "languages": ["Kannada", "Tulu"], "verified": False, "available": True},
    {"id": 10, "name": "Adv. Mohan Das", "specialization": "Property and Land", "city": "Mysuru", "experience": 20, "fee": 2000, "languages": ["Kannada", "English"], "verified": True, "available": False},
]


@app.route("/")
def home():
    return "Nyaya Setu backend is running."


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "project": "Nyaya Setu"})


@app.route("/api/lawyers")
def lawyers():
    spec = request.args.get("specialization", "").strip().lower()
    city = request.args.get("city", "").strip().lower()
    min_exp = request.args.get("experience", default=0, type=int)
    max_fee = request.args.get("max_fee", type=int)
    sort = request.args.get("sort", "")

    results = []
    for lw in LAWYERS:
        if spec and lw["specialization"].lower() != spec:
            continue
        if city and city not in lw["city"].lower():
            continue
        if lw["experience"] < min_exp:
            continue
        if max_fee is not None and lw["fee"] > max_fee:
            continue
        results.append(lw)

    if sort == "experience":
        results.sort(key=lambda x: x["experience"], reverse=True)
    elif sort == "fee_low":
        results.sort(key=lambda x: x["fee"])

    return jsonify(results)


@app.route("/api/lawyers/<int:lawyer_id>")
def lawyer_detail(lawyer_id):
    for lw in LAWYERS:
        if lw["id"] == lawyer_id:
            return jsonify(lw)
    return jsonify({"error": "Lawyer not found"}), 404


if __name__ == "__main__":
    app.run(debug=True, port=5001)
