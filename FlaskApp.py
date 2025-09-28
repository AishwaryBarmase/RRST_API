import json
from flask import Flask, jsonify, request

# Initialize the Flask application
app = Flask(__name__)

# --- Mock In-Memory Database ---
# In a real application, you would connect to a database like PostgreSQL or MongoDB here.
# For simplicity, we use a dictionary to simulate data storage.
users = {}
# Counter for generating unique user IDs
user_id_counter = 1

# --- Helper Functions ---

def get_next_user_id():
    """Increments and returns the next available user ID."""
    global user_id_counter
    current_id = user_id_counter
    user_id_counter += 1
    return current_id

def validate_user_data(data, is_new=False):
    """
    Validates required fields in the incoming JSON data.
    Returns (True, None) on success, or (False, error_message) on failure.
    """
    if not isinstance(data, dict):
        return False, "Invalid JSON format."

    required_fields = ['name', 'email']

    # Check for presence of all required fields when creating a new user
    if is_new:
        for field in required_fields:
            if field not in data or not data[field]:
                return False, f"Missing required field: '{field}'"

    # Check for empty values in fields that are present during update or creation
    for field in required_fields:
        if field in data and not data[field]:
             return False, f"Field '{field}' cannot be empty."

    # Basic email format check (optional but good practice)
    if 'email' in data and '@' not in data['email']:
        return False, "Invalid email format."

    return True, None


# --- API Routes ---

@app.route('/users', methods=['GET'])
def get_all_users():
    """
    GET: Retrieves a list of all users.
    Example: GET /users
    """
    # Convert the users dictionary values into a list for the JSON response
    user_list = list(users.values())
    app.logger.info(f"Retrieved {len(user_list)} users.")
    return jsonify({
        "status": "success",
        "data": user_list
    }), 200

@app.route('/users', methods=['POST'])
def create_user():
    """
    POST: Creates a new user.
    Required data: {"name": "...", "email": "..."}
    Example: POST /users with JSON body
    """
    try:
        # Get the JSON data from the request body
        data = request.json
    except Exception:
        return jsonify({"status": "error", "message": "Invalid JSON format in request body."}), 400

    if data is None:
        return jsonify({"status": "error", "message": "Request body must be valid JSON."}), 400

    # Validate incoming data
    is_valid, error_msg = validate_user_data(data, is_new=True)
    if not is_valid:
        app.logger.warning(f"Validation failed for POST request: {error_msg}")
        return jsonify({"status": "error", "message": error_msg}), 400

    # Generate a unique ID for the new user
    user_id = get_next_user_id()

    # Create the new user object
    new_user = {
        "id": user_id,
        "name": data['name'],
        "email": data['email'],
        "created_at": request.environ.get('HTTP_X_REQUEST_START', 'Now') # Mock timestamp
    }

    # Store the user in the mock database
    users[user_id] = new_user

    app.logger.info(f"User created with ID: {user_id}")
    return jsonify({
        "status": "success",
        "message": "User created successfully",
        "user": new_user
    }), 201 # 201 Created

@app.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """
    GET: Retrieves a single user by ID.
    Example: GET /users/1
    """
    user = users.get(user_id)

    if user:
        app.logger.info(f"User retrieved with ID: {user_id}")
        return jsonify({
            "status": "success",
            "data": user
        }), 200
    else:
        app.logger.warning(f"User not found with ID: {user_id}")
        return jsonify({
            "status": "error",
            "message": f"User with ID {user_id} not found"
        }), 404 # 404 Not Found

@app.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    """
    PUT: Updates an existing user by ID.
    Required data (at least one): {"name": "...", "email": "..."}
    Example: PUT /users/1 with JSON body
    """
    user = users.get(user_id)
    if not user:
        return jsonify({
            "status": "error",
            "message": f"User with ID {user_id} not found"
        }), 404

    try:
        data = request.json
    except Exception:
        return jsonify({"status": "error", "message": "Invalid JSON format in request body."}), 400

    if data is None or not data:
        return jsonify({"status": "error", "message": "Request body must be valid JSON with update fields."}), 400

    # Validate incoming data for potential issues
    is_valid, error_msg = validate_user_data(data, is_new=False)
    if not is_valid:
        app.logger.warning(f"Validation failed for PUT request for user {user_id}: {error_msg}")
        return jsonify({"status": "error", "message": error_msg}), 400

    # Update fields if they exist in the incoming data
    if 'name' in data:
        user['name'] = data['name']
    if 'email' in data:
        user['email'] = data['email']

    # Overwrite the user in the database (dictionary update is automatic since it's mutable)
    users[user_id] = user

    app.logger.info(f"User updated with ID: {user_id}")
    return jsonify({
        "status": "success",
        "message": f"User {user_id} updated successfully",
        "user": user
    }), 200

@app.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    """
    DELETE: Deletes a user by ID.
    Example: DELETE /users/1
    """
    if user_id in users:
        # Remove the user from the dictionary
        deleted_user = users.pop(user_id)
        app.logger.info(f"User deleted with ID: {user_id}")
        return jsonify({
            "status": "success",
            "message": f"User {user_id} ({deleted_user['name']}) deleted successfully"
        }), 200
    else:
        app.logger.warning(f"Attempted to delete non-existent user with ID: {user_id}")
        return jsonify({
            "status": "error",
            "message": f"User with ID {user_id} not found"
        }), 404

# --- Run the application ---
if __name__ == '__main__':
    # Set host='0.0.0.0' to make it publicly accessible for testing in environments like Canvas.
    # debug=True allows for auto-reloading and better error reporting.
    app.run(debug=True, host='0.0.0.0')
