# backend/app.py
from flask import Flask, request, jsonify
from inference_engine import analyze_text
from flask_cors import CORS


app = Flask(__name__)
CORS(app)

# ----------------------------
#  ROUTES
# ----------------------------

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        "message": "Welcome to the Learning Style Recommendation API (RSBP Project)",
        "usage": "Send a POST request to /analyze with JSON { 'text': 'your input here' }"
    }), 200


@app.route('/analyze', methods=['POST'])
def analyze():
    """
    Endpoint utama untuk menganalisis gaya belajar.
    Input JSON: { "text": "..." }
    Output JSON: hasil dari inference engine.
    """
    data = request.get_json()

    if not data or "text" not in data:
        return jsonify({
            "error": "Missing field 'text'. Please send JSON: { 'text': 'your input here' }"
        }), 400

    user_text = data["text"].strip()

    if len(user_text) == 0:
        return jsonify({
            "error": "Input text cannot be empty."
        }), 400

    try:
        result = analyze_text(user_text)
        return jsonify({
            "status": "success",
            "input_text": user_text,
            "language_detected": result["language"],
            "learning_style": result["learning_style"],
            "scores": result["scores"],
            "recommendations": result["recommendations"],
            "message": result["message"]
        }), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "error_message": str(e)
        }), 500


# ----------------------------
#  RUN SERVER
# ----------------------------
if __name__ == "__main__":
    # Jalankan server di localhost:5000
    print("🚀 Running RSBP Learning Style Chatbot API...")
    app.run(host="0.0.0.0", port=5000, debug=True)
