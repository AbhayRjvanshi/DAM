# Application entry point
from flask import Flask, request, jsonify
from dam_processor import process_database_action

app = Flask(__name__)

@app.route('/api/db-action', methods=['POST'])
def handle_database_action():
    """
    Single API endpoint for all database actions through DAM system.
    Contains no DAM logic - delegates to process_database_action().
    """
    if not request.is_json:
        return jsonify({"error": "Request must be JSON"}), 400
    
    request_data = request.get_json()
    
    # Call main DAM processor
    response = process_database_action(request_data)
    
    # Return response with appropriate HTTP status
    if response.get("status") == "DENIED_NOT_EXECUTED":
        return jsonify(response), 403
    elif "error" in response:
        return jsonify(response), 400
    else:
        return jsonify(response), 200

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy"}), 200

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)