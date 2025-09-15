# =============================
# Lecturer Dashboard HTML & Route
# =============================
# This section serves the lecturer dashboard at /lecturer
# Lecturers can view the attendance list (name and school ID) live.
lecturer_dashboard_html = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Lecturer Attendance Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; background: #f7f7f7; }
        .container { max-width: 500px; margin: 40px auto; background: #fff; padding: 24px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        h2 { text-align: center; color: #2c3e50; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 10px; border-bottom: 1px solid #ddd; text-align: left; }
        th { background: #27ae60; color: #fff; }
    </style>
</head>
<body>
    <div class="container">
        <h2>Attendance List</h2>
        <table id="attendanceTable">
            <thead>
                <tr><th>Name</th><th>School ID</th></tr>
            </thead>
            <tbody></tbody>
        </table>
    </div>
    <script>
        function loadAttendance() {
            fetch('/get_attendance')
                .then(response => response.json())
                .then(data => {
                    var tbody = document.querySelector('#attendanceTable tbody');
                    tbody.innerHTML = '';
                    data.students.forEach(function(student) {
                        var row = document.createElement('tr');
                        var nameCell = document.createElement('td');
                        nameCell.textContent = student.name;
                        var idCell = document.createElement('td');
                        idCell.textContent = student.school_id;
                        row.appendChild(nameCell);
                        row.appendChild(idCell);
                        tbody.appendChild(row);
                    });
                });
        }
        loadAttendance();
        setInterval(loadAttendance, 5000); // Refresh every 5 seconds
    </script>
</body>
</html>
'''
# Route to serve the lecturer dashboard HTML
@app.route('/lecturer')
def lecturer_dashboard():
    """
    Lecturer dashboard route (/lecturer)
    Displays a table of all students who have marked attendance (name and school ID).
    """
    return render_template_string(lecturer_dashboard_html)

# =============================
# Flask Setup & Shared Data
# =============================
# Import necessary modules from Flask
from flask import Flask, request, jsonify, render_template_string

# Create a Flask web application instance
app = Flask(__name__)

# List to store attendance records as dictionaries with name and school_id
# This is shared by both dashboards and the backend
attendance = []

# =============================
# Student Dashboard HTML & Route
# =============================
# This section serves the student dashboard at /
# Students use this page to mark their attendance by submitting their name, school ID, and location.
student_dashboard_html = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Student Attendance Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; background: #f7f7f7; }
        .container { max-width: 400px; margin: 40px auto; background: #fff; padding: 24px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        h2 { text-align: center; color: #2c3e50; }
        label { display: block; margin-top: 16px; }
        input { width: 100%; padding: 8px; margin-top: 4px; border-radius: 4px; border: 1px solid #ccc; }
        button { width: 100%; padding: 10px; margin-top: 20px; background: #27ae60; color: #fff; border: none; border-radius: 4px; font-size: 16px; cursor: pointer; }
        button:disabled { background: #aaa; }
        .message { margin-top: 16px; text-align: center; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">
        <h2>Mark Attendance</h2>
        <form id="attendanceForm">
            <label for="name">Name:</label>
            <input type="text" id="name" name="name" required>
            <label for="school_id">School ID:</label>
            <input type="text" id="school_id" name="school_id" required>
            <button type="submit">Mark Attendance</button>
        </form>
        <div class="message" id="message"></div>
    </div>
    <script>
        document.getElementById('attendanceForm').addEventListener('submit', function(e) {
            e.preventDefault();
            var name = document.getElementById('name').value;
            var school_id = document.getElementById('school_id').value;
            if (!navigator.geolocation) {
                document.getElementById('message').textContent = 'Geolocation is not supported.';
                return;
            }
            document.getElementById('message').textContent = 'Getting location...';
            navigator.geolocation.getCurrentPosition(function(position) {
                var lat = position.coords.latitude;
                var lon = position.coords.longitude;
                fetch('/mark_attendance', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name: name, school_id: school_id, lat: lat, lon: lon })
                })
                .then(response => response.json())
                .then(data => {
                    document.getElementById('message').textContent = data.message;
                })
                .catch(() => {
                    document.getElementById('message').textContent = 'Error marking attendance.';
                });
            }, function() {
                document.getElementById('message').textContent = 'Unable to get location.';
            });
        });
    </script>
</body>
</html>
'''
# Route to serve the student dashboard HTML
@app.route('/')
def student_dashboard():
    """
    Student dashboard route (/)
    Allows students to enter their name, school ID, and mark attendance using their device's location.
    """
    return render_template_string(student_dashboard_html)

# =============================
# Attendance Marking Endpoint
# =============================
# This endpoint receives POST requests from the student dashboard to mark attendance.
@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    """
    Receives student name, school ID, and location.
    Validates input, checks location, and prevents duplicate attendance for the same school ID.
    """
    # Get JSON data from the request
    data = request.json
    name = data.get('name')  # Student's name
    school_id = data.get('school_id')  # Student's school ID
    lat = data.get('lat')    # Latitude from student's device
    lon = data.get('lon')    # Longitude from student's device

    # Validate that all required data is present
    if not name or not school_id or lat is None or lon is None:
        return jsonify({'status': 'fail', 'message': 'Missing name, school ID, or location.'})

    # Classroom GPS coordinates (example: Accra, Ghana)
    class_lat, class_lon = 5.6037, -0.1870

    # Check if student is within 0.01 degrees of classroom (about 1km)
    if abs(lat - class_lat) < 0.01 and abs(lon - class_lon) < 0.01:
        # Prevent marking attendance twice for the same school ID
        already_marked = any(record['school_id'] == school_id for record in attendance)
        if not already_marked:
            attendance.append({'name': name, 'school_id': school_id})
            return jsonify({'status': 'success', 'message': 'Attendance marked!'})
        else:
            return jsonify({'status': 'info', 'message': 'Attendance already marked for this school ID.'})
    # If not in location, attendance is not marked
    return jsonify({'status': 'fail', 'message': 'Not in class location.'})

# =============================
# Attendance List Endpoint
# =============================
# This endpoint provides the attendance list as JSON for the lecturer dashboard.
@app.route('/get_attendance')
def get_attendance():
    """
    Returns the list of students who have marked attendance (name and school ID).
    Used by the lecturer dashboard to display the attendance table.
    """
    return jsonify({'students': attendance})

# =============================
# Run the Flask app (for local development)
# =============================
if __name__ == '__main__':
    app.run(debug=True)
